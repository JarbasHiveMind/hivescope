"""Peers that are not our client and not our server.

A raw peer sits on one end of a :class:`~hivescope.link.Link` and does only
what a test tells it: each step of the Noise handshake is one call, each call
takes wrong values, and any frame can go out at any time. Frames that arrive
wait in ``frames`` until the peer reads them. The cryptography is that of
hivemind-bus-client and poorman-handshake.
"""
import json
import os
from collections import deque
from typing import Deque, Optional, Union

from hivemind_bus_client.identity import NodeIdentity
from hivemind_bus_client.message import HiveMessage, HiveMessageType
from hivemind_bus_client.noise import (
    NOISE_PATTERN_KK,
    NOISE_PATTERN_XX,
    NOISE_SUITE_CHACHA,
    NoiseTransport,
    build_prologue,
    noise_protocol_name,
    start_noise_handshake,
)
from hivemind_bus_client.serialization import decode_bitstring
from ovos_bus_client.session import Session

from hivescope.link import Close, Connection, Data, Link
from hivescope.node import _deliver, _rooted
from hivescope.utils import make_identity, remove_identity_tmpdir


class _RawPeer:
    _side = ""

    def __init__(self, name: str, identity: Optional[NodeIdentity]):
        self.name = name
        if identity is None:
            identity = make_identity(name)
            identity.noise_key = os.path.join(
                os.path.dirname(identity.private_key), "noise.key")
        self.identity = identity
        #: frames that arrived and were not read, as they came off the link
        self.frames: Deque[Data] = deque()
        self.link: Optional[Link] = None
        self.connection: Optional[Connection] = None
        self._reset()

    def _reset(self) -> None:
        self.frames.clear()
        #: payloads of the server's cleartext HELLO and parameter HANDSHAKE
        self.hello: dict = {}
        self.offer: dict = {}
        #: ``NoiseHandShake`` in progress, and the session it led to
        self.noise = None
        self.transport: Optional[NoiseTransport] = None

    @property
    def closed(self) -> Optional[Close]:
        """How this side saw the connection end, None while it is open."""
        return self.connection.closes[self._side]

    # --- link end ---

    def on_open(self, connection: Connection) -> None:
        self._reset()
        self.connection = connection

    def on_frame(self, data: Data) -> None:
        self.frames.append(data)

    def on_close(self, close: Close) -> None:
        """Nothing to do: ``closed`` tells it."""

    # --- frames ---

    def _lane(self):
        return self.link.up if self._side == "client" else self.link.down

    def send_raw(self, data: Data) -> None:
        """Put ``data`` on the link as it is."""
        _rooted(self._lane().send, data, self.connection)

    def send(self, message: Union[HiveMessage, dict, Data]) -> None:
        """Send a message, in the clear before the Noise session exists and
        encrypted after. A dict goes out as JSON; str and bytes go out as the
        text or binary encoding of a message, valid or not."""
        if isinstance(message, HiveMessage):
            message = message.serialize()
        elif isinstance(message, dict):
            message = json.dumps(message)
        if self.transport is None:
            self.send_raw(message)
        else:
            _rooted(self.transport.send_message, message,
                    lambda data: self._lane().send(data, self.connection))

    def send_plaintext(self, plaintext: bytes) -> None:
        """Encrypt ``plaintext`` as one Noise transport message.

        Unlike :meth:`send` it adds no segment marker, so ``plaintext`` can
        start with a wrong one.
        """
        self.send_raw(self.noise.encrypt(plaintext))

    def read(self) -> Optional[HiveMessage]:
        """The next message that arrived, or None when none is complete.

        Raises:
            NoiseTransportFailed: The frame does not decrypt.
        """
        while self.frames:
            data = self.frames.popleft()
            if self.transport is not None:
                data = self.transport.decrypt_frame(data)
                if data is None:  # a segment of a longer message
                    continue
            if isinstance(data, bytes):
                return decode_bitstring(data)
            return HiveMessage(**json.loads(data))
        return None

    # --- handshake ---

    def _start_noise(self, initiator: bool, pattern: str, suite: str,
                     password: Optional[str], prologue: Optional[bytes],
                     remote_key: Optional[str]) -> None:
        if prologue is None:
            prologue = build_prologue(self.hello, self.offer,
                                      noise_protocol_name(pattern, suite))
        self.noise = start_noise_handshake(
            initiator=initiator, pattern=pattern, suite=suite,
            password=password or self.identity.password,
            node_id=self.hello["node_id"], prologue=prologue,
            key_path=self.identity.noise_key, remote_pubkey=remote_key,
            cache_scope=self.identity.access_key)

    def _send_noise(self, **fields) -> None:
        self.send(HiveMessage(HiveMessageType.HANDSHAKE, {"noise": fields}))

    def _read_noise(self) -> dict:
        """Read the peer's next Noise message; return its ``noise`` object."""
        message = self.read()
        if message is None:
            raise RuntimeError(f"{self.name}: no Noise message arrived "
                               f"(closed: {self.closed})")
        return message.payload["noise"]

    def split(self) -> None:
        """End the handshake: ``send`` and ``read`` use the session from here."""
        self.transport = NoiseTransport(self.noise)

    def cleanup(self) -> None:
        """Remove the files of the identity that this peer made."""
        remove_identity_tmpdir(self.identity)


class RawClient(_RawPeer):
    """Plays a client against a real ``MasterNode``.

    ::

        client = RawClient()
        client.open(master)
        client.handshake()
        client.send_plaintext(b"\\x07")     # no such segment marker
        assert client.closed.code == 1008
    """

    _side = "client"

    def __init__(self, name: str = "raw-client",
                 identity: Optional[NodeIdentity] = None):
        super().__init__(name, identity)

    def open(self, master, link: Optional[Link] = None, register: bool = True,
             **grants) -> None:
        """Connect. ``grants`` go to ``MasterNode.register_satellite``."""
        self.link = link or self.link or Link()
        key = self.identity.access_key
        if register:
            master.register_satellite(key, self.identity.password, **grants)
        _deliver(lambda: self.link._open(
            self, master._server_end(self.link, key, self.name)))

    def close(self) -> None:
        self.connection._client_close()

    def handshake(self, pattern: str = NOISE_PATTERN_XX) -> None:
        """Do every step right, from the server's HELLO to the own HELLO."""
        self.read_offer()
        self.send_noise_1(pattern)
        self.read_noise_2()
        if not self.noise.handshake_finished:
            self.send_noise_3()
        self.split()
        self.send_session_hello()

    def read_offer(self) -> None:
        """Read the server's cleartext HELLO and parameter HANDSHAKE."""
        self.hello = self.read().payload
        self.offer = self.read().payload

    def send_noise_1(self, pattern: str = NOISE_PATTERN_XX,
                     suite: str = NOISE_SUITE_CHACHA,
                     password: Optional[str] = None,
                     prologue: Optional[bytes] = None,
                     server_key: Optional[str] = None, **fields) -> None:
        """Send Noise message 1. ``fields`` replace fields of its envelope,
        for example ``msg="zz"``; ``server_key`` is needed for KKpsk0."""
        self._start_noise(True, pattern, suite, password, prologue, server_key)
        msg = self.noise.write_message(b'{"binarize":false,"encodings":["JSON-HEX"]}')
        self._send_noise(**{"pattern": pattern, "suite": suite,
                            "msg": msg.hex(), **fields})

    def read_noise_2(self) -> None:
        """Read the server's Noise message."""
        self.noise.read_message(bytes.fromhex(self._read_noise()["msg"]))

    def send_noise_3(self, **fields) -> None:
        """Send Noise message 3 of XXpsk2."""
        self._send_noise(**{"msg": self.noise.write_message(b"").hex(), **fields})

    def send_session_hello(self, **fields) -> None:
        """Send the first encrypted message, the own HELLO."""
        self.send(HiveMessage(HiveMessageType.HELLO, {
            "pubkey": self.identity.public_key,
            "session": Session().serialize(),
            "site_id": self.identity.site_id, **fields}))


class RawServer(_RawPeer):
    """Plays a server against a real satellite.

    ::

        server = RawServer()
        satellite.connect(server, link=Link())
        server.handshake()
    """

    _side = "server"

    def __init__(self, name: str = "raw-server",
                 password: Optional[str] = None,
                 identity: Optional[NodeIdentity] = None):
        super().__init__(name, identity)
        self._own_password = password is not None
        if password is not None:
            self.identity.password = password
        #: static key of the last client, offered as the pin for KKpsk0
        self.client_key: Optional[str] = None

    def register_satellite(self, key: str, password: Optional[str] = None,
                           **grants) -> None:
        """A raw server has no database. It takes the client's password,
        unless it was built with one."""
        if not self._own_password:
            self.identity.password = password

    def _server_end(self, link: Link, key: str, name: str) -> "RawServer":
        self.link = link
        return self

    def close(self, code: int = 1000, reason: str = "") -> None:
        self.connection.close(code, reason)

    def handshake(self) -> None:
        """Do every step right, from the cleartext HELLO to the encrypted one."""
        self.send_hello()
        self.send_offer()
        self.read_noise_1()
        self.send_noise_2()
        if not self.noise.handshake_finished:
            self.read_noise_3()
        self.split()
        self.client_key = self.transport.remote_static_key
        self.send_session_hello()

    def send_hello(self, **fields) -> None:
        """Send the cleartext HELLO. ``fields`` replace fields of its payload."""
        self.hello = {"pubkey": self.identity.public_key, "peer": "raw::client",
                      "node_id": self.name, **fields}
        self.send(HiveMessage(HiveMessageType.HELLO, self.hello))

    def send_offer(self, **fields) -> None:
        """Send the parameter HANDSHAKE. ``fields`` replace fields of its payload."""
        patterns = [NOISE_PATTERN_XX]
        if self.client_key:
            patterns.insert(0, NOISE_PATTERN_KK)
        self.offer = {"max_protocol_version": 3, "binarize": False,
                      "encodings": ["JSON-HEX"], "ciphers": ["AES-GCM"],
                      "noise": {"patterns": patterns,
                                "suites": [NOISE_SUITE_CHACHA]}, **fields}
        self.send(HiveMessage(HiveMessageType.HANDSHAKE, self.offer))

    def read_noise_1(self, password: Optional[str] = None,
                     prologue: Optional[bytes] = None) -> dict:
        """Read the client's Noise message 1; return its envelope."""
        chosen = self._read_noise()
        self._start_noise(
            False, chosen["pattern"], chosen["suite"], password, prologue,
            self.client_key if chosen["pattern"] == NOISE_PATTERN_KK else None)
        self.noise.read_message(bytes.fromhex(chosen["msg"]))
        return chosen

    def send_noise_2(self, **fields) -> None:
        """Send Noise message 2. ``fields`` replace fields of its envelope."""
        msg = self.noise.write_message(b'{"encoding":"JSON-HEX"}')
        self._send_noise(**{"msg": msg.hex(), **fields})

    def read_noise_3(self) -> None:
        """Read the client's Noise message 3 of XXpsk2."""
        self.noise.read_message(bytes.fromhex(self._read_noise()["msg"]))

    def send_session_hello(self, **fields) -> None:
        """Send the encrypted HELLO that confirms the session."""
        self.send(HiveMessage(HiveMessageType.HELLO, {**self.hello, **fields}))
