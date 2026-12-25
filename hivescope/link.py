"""One link between a client and a server, with faults on its raw frames.

``SatelliteNode.connect(master, link=Link())`` puts a real
``HiveMessageBusClient`` and the real server receive path on the two ends of a
:class:`Link`. Every frame crosses it as the bytes or text that a socket would
carry, in both directions. Delivery is synchronous: when a call that sends
returns, each frame it caused has been handled or lost.
"""
import json
import sys
import threading
from collections import deque
from dataclasses import dataclass, field
from itertools import count
from typing import Callable, List, NamedTuple, Optional, Union

from websocket import WebSocketConnectionClosedException

from hivemind_bus_client.client import HiveMessageBusClient
from hivemind_bus_client.message import HiveMessage
from hivemind_core.protocol import HiveMindClientConnection

from hivescope.node import _deliver, _rooted
from hivescope.plugins.network import build_connection

Data = Union[str, bytes]

#: RFC 6455 code for a connection that ended with no close frame.
ABNORMAL_CLOSE = 1006


class Close(NamedTuple):
    """How one side saw its connection end."""
    code: int
    reason: str = ""


@dataclass(eq=False)
class Frame:
    """One frame as its sender put it on the link."""
    direction: str              # "up" (to the server) | "down" (to the client)
    index: Optional[int]        # position in ``Lane.frames``; None when injected
    connection: int             # number of the connection that carried it
    data: Data = field(repr=False)
    delivered: bool = False     # a receiver got the frame, altered or not

    @property
    def msg_type(self) -> Optional[str]:
        """Type of a cleartext message, or None for a Noise transport frame."""
        if isinstance(self.data, bytes):
            return None
        try:
            return json.loads(self.data)["msg_type"]
        except (ValueError, KeyError, TypeError):
            return None


class Fault:
    """A fault that waits for its frame. ``frame`` is the one it hit."""

    def __init__(self, effect, nth: int, when: Optional[Callable[[Frame], bool]]):
        if nth < 1:
            raise ValueError("nth counts from 1")
        self.frame: Optional[Frame] = None
        self._effect = effect
        self._left = nth
        self._when = when

    def _takes(self, frame: Frame) -> bool:
        if self._when is None or self._when(frame):
            self._left -= 1
        if self._left:
            return False
        self.frame = frame
        return True


class Lane:
    """One direction of a :class:`Link`.

    Each fault method arms one fault for one frame: the ``nth`` frame, counted
    from 1 when the fault is armed, for which ``when(frame)`` is true. Faults
    that hit the same frame apply in the order in which they were armed.
    """

    def __init__(self, link: "Link", direction: str):
        self.frames: List[Frame] = []
        self._link = link
        self._direction = direction
        self._faults: List[Fault] = []
        self._held: list = []
        self._late: list = []
        self._lock = threading.Lock()

    # --- faults ---

    def drop(self, nth: int = 1, when=None) -> Fault:
        """Lose the frame."""
        return self._arm(lambda parcels: [], nth, when)

    def hold(self, nth: int = 1, when=None) -> Fault:
        """Delay the frame until :meth:`release`."""
        return self._arm(lambda parcels: self._held.extend(parcels) or [], nth, when)

    def reorder(self, nth: int = 1, when=None) -> Fault:
        """Deliver the frame after the frame that follows it."""
        return self._arm(lambda parcels: self._late.extend(parcels) or [], nth, when)

    def duplicate(self, nth: int = 1, when=None) -> Fault:
        """Deliver the frame twice."""
        return self._arm(lambda parcels: parcels * 2, nth, when)

    def alter(self, change: Callable[[Data], Data], nth: int = 1, when=None) -> Fault:
        """Deliver ``change(data)`` in place of the frame."""
        return self._arm(
            lambda parcels: [(c, f, change(data)) for c, f, data in parcels],
            nth, when)

    def truncate(self, size: int, nth: int = 1, when=None) -> Fault:
        """Deliver only the first ``size`` bytes, or characters of a text frame."""
        return self.alter(lambda data: data[:size], nth, when)

    def flip(self, position: int = -1, nth: int = 1, when=None) -> Fault:
        """Flip the lowest bit of the byte at ``position``."""
        def change(data: Data) -> Data:
            raw = bytearray(data.encode() if isinstance(data, str) else data)
            raw[position] ^= 1
            return raw.decode() if isinstance(data, str) else bytes(raw)
        return self.alter(change, nth, when)

    def _arm(self, effect, nth, when) -> Fault:
        fault = Fault(effect, nth, when)
        with self._lock:
            self._faults.append(fault)
        return fault

    # --- frames that no sender sent ---

    def inject(self, data: Data) -> Frame:
        """Deliver ``data`` on the current connection. Armed faults skip it."""
        connection = self._link.connection
        frame = Frame(self._direction, None, connection.number, data)
        self._put([(connection, frame, data)])
        return frame

    def replay(self, frame: Frame) -> Frame:
        """Deliver an earlier frame again, on the current connection."""
        return self.inject(frame.data)

    def release(self) -> None:
        """Deliver the held frames, in the order in which they were sent.

        A frame whose connection has ended is lost.
        """
        with self._lock:
            held, self._held = self._held, []
        self._put(held)

    # --- transport side ---

    def send(self, data: Data, connection: "Connection") -> None:
        """Carry one frame of a sender. Called by the ends of the link."""
        with self._lock:
            frame = Frame(self._direction, len(self.frames), connection.number, data)
            self.frames.append(frame)
            late, self._late = self._late, []
            parcels = [(connection, frame, data)]
            for fault in [f for f in self._faults if f._takes(frame)]:
                self._faults.remove(fault)
                parcels = fault._effect(parcels)
            parcels = parcels + late
            for parcel in parcels:
                self._queue(*parcel)
        self._kick(parcels)

    def _put(self, parcels: list) -> None:
        with self._lock:
            for parcel in parcels:
                self._queue(*parcel)
        self._kick(parcels)

    def _queue(self, connection, frame, data) -> None:
        connection._inbox[self._direction].append((frame, data))

    def _kick(self, parcels: list) -> None:
        for connection, _, _ in parcels:
            connection._run(lambda c=connection: c._receive(self._direction))


class Connection:
    """One connection over a :class:`Link`, from its open to its end.

    ``closes["client"]`` and ``closes["server"]`` hold the :class:`Close` that
    each side saw, or None while that side believes the connection is open.
    """

    def __init__(self, link: "Link", number: int, client, server):
        self.number = number
        self.closes = {"client": None, "server": None}
        #: the server's ``HiveMindClientConnection``, None when it refused
        self.conn: Optional[HiveMindClientConnection] = None
        self._link = link
        self._ends = {"client": client, "server": server}
        self._inbox = {"up": deque(), "down": deque()}
        # one receive loop per side, as each real side has
        self._locks = {"client": threading.RLock(), "server": threading.RLock()}
        self._carries = True
        # A client that closes its socket reads nothing more. A server that
        # closes still reads until the client answers the close frame.
        self._client_reads = True

    def close(self, code: int = 1000, reason: str = "") -> None:
        """The server closes. Frames that were sent before still arrive."""
        self._run(lambda: self._end("server", Close(code, reason)))

    def cut(self) -> None:
        """Break the connection. Frames in flight are lost; both sides see 1006."""
        self._carries = False
        self._run(lambda: self._tell("client", "server"))

    def half_open(self, side: str) -> None:
        """Only ``side`` ("client" or "server") still believes it is open.

        Nothing arrives at ``side`` and nothing it sends is delivered. The
        other side sees an abrupt end. :meth:`cut` ends it for ``side`` too.
        """
        other = {"client": "server", "server": "client"}[side]
        self._carries = False
        self._run(lambda: self._tell(other))

    def stall(self) -> None:
        """Lose every frame from here on, and tell neither side."""
        self._carries = False

    # --- internals ---

    def _run(self, action) -> None:
        _deliver(action)

    def _client_close(self) -> None:
        self._client_reads = False
        self._run(lambda: self._end("client", Close(1000)))

    def _end(self, side: str, close: Close) -> None:
        # a close frame does not cross a dead link either
        self._tell(*(("client", "server") if self._carries else (side,)), close=close)

    def _tell(self, *sides: str, close: Close = Close(ABNORMAL_CLOSE)) -> None:
        for side in sides:
            with self._locks[side]:
                if self.closes[side] is None:
                    self.closes[side] = close
                    self._ends[side].on_close(close)

    def _receive(self, direction: str) -> None:
        side = "server" if direction == "up" else "client"
        with self._locks[side]:
            frame, data = self._inbox[direction].popleft()
            if (self._carries and self.closes[side] is None
                    and (side == "server" or self._client_reads)):
                frame.delivered = True
                self._hand_over(side, data)

    def _hand_over(self, side: str, data: Data) -> None:
        self._ends[side].on_frame(data)


class Link:
    """The path between one client and one server address.

    ``up`` carries client frames and ``down`` carries server frames. Both keep
    their frames and their armed faults across a reconnect. ``host`` is the
    address under which the client pins the server key, so two servers behind
    one link answer at one address.
    """

    _numbers = count(1)

    def __init__(self, host: Optional[str] = None, ip: str = "127.0.0.1"):
        self.host = host or f"link{next(self._numbers)}"
        self.ip = ip
        self.up = Lane(self, "up")
        self.down = Lane(self, "down")
        self.connections: List[Connection] = []

    @property
    def connection(self) -> Connection:
        """The latest connection."""
        if not self.connections:
            raise RuntimeError("nothing connected over this link")
        return self.connections[-1]

    def close(self, code: int = 1000, reason: str = "") -> None:
        """See :meth:`Connection.close`."""
        self.connection.close(code, reason)

    def cut(self) -> None:
        """See :meth:`Connection.cut`."""
        self.connection.cut()

    def half_open(self, side: str) -> None:
        """See :meth:`Connection.half_open`."""
        self.connection.half_open(side)

    def stall(self) -> None:
        """See :meth:`Connection.stall`."""
        self.connection.stall()

    def _open(self, client, server) -> Connection:
        """Connect two ends. Call it inside the delivery pump."""
        connection = Connection(self, len(self.connections) + 1, client, server)
        self.connections.append(connection)
        client.on_open(connection)
        server.on_open(connection)
        return connection


class SocketConnection(Connection):
    """A client of ``LoopbackNetworkProtocol`` whose frames cross a link.

    The frames change between the socket and the server, on the server's event
    loop. The socket itself is real, so the two sides see its real close.
    """

    def __init__(self, link: Link, loop, websocket, to_client, to_server, disconnect):
        super().__init__(link, len(link.connections) + 1, None, None)
        link.connections.append(self)
        self._loop = loop
        self._loop_thread = threading.get_ident()
        self._websocket = websocket
        self._to = {"client": to_client, "server": to_server}
        self._disconnect = disconnect

    def close(self, code: int = 1000, reason: str = "") -> None:
        self._disconnect(code, reason)

    def cut(self) -> None:
        self._carries = False
        self._run(self._websocket.transport.abort)

    def half_open(self, side: str) -> None:
        raise NotImplementedError("half_open needs the in-process link")

    def _run(self, action) -> None:
        if threading.get_ident() == self._loop_thread:
            action()
        else:
            self._loop.call_soon_threadsafe(action)

    def _hand_over(self, side: str, data: Data) -> None:
        self._to[side](data)


# ---------------------------------------------------------------------------
# The two real ends
# ---------------------------------------------------------------------------

class _Socket:
    """The part of ``websocket.WebSocketApp`` that the client uses."""

    sock = None
    keep_running = False

    def __init__(self):
        self.connection: Optional[Connection] = None

    def send(self, data: Data, opcode=None) -> None:
        if self.connection is None or self.connection.closes["client"]:
            raise WebSocketConnectionClosedException("the link is closed")
        self.connection._link.up.send(data, self.connection)

    def close(self) -> None:
        if self.connection is not None:
            self.connection._client_close()


class WireClient(HiveMessageBusClient):
    """The real bus client, on a :class:`Link` in place of a WebSocket.

    It takes the place of the satellite's ``shim``. It does not reconnect by
    itself: a test calls ``SatelliteNode.connect`` again.
    """

    def __init__(self, satellite, host: str):
        self._satellite = satellite
        identity = satellite.identity
        super().__init__(key=identity.access_key, password=identity.password,
                         host=f"ws://{host}", useragent=identity.name,
                         identity=identity)
        # handlers that the slave protocol and the test registered on the shim
        self.emitter = satellite.shim.emitter
        self.protocol = satellite.slave_protocol
        self.started_running = True

    def create_client(self) -> _Socket:
        return _Socket()

    def emit(self, message, *args, **kwargs):
        if not isinstance(message, HiveMessage):
            message = HiveMessage("bus", payload=message)
        self._satellite.recorder.record("out", message.msg_type,
                                        message._payload, "master")
        return _rooted(super().emit, message, *args, **kwargs)

    def close_connection(self):
        error = sys.exc_info()[1]
        if error is not None:
            self._record("_decode_error", {"error": str(error)})
        super().close_connection()

    def _handle_hive_protocol(self, message: HiveMessage):
        self._record(message.msg_type, message._payload)
        super()._handle_hive_protocol(message)

    def _handle_binary(self, message: HiveMessage):
        self._record(message.msg_type, message._payload)
        super()._handle_binary(message)

    def _record(self, msg_type, payload) -> None:
        self._satellite.recorder.record("in", msg_type, payload,
                                        self._satellite.peer or "master")


class _ClientEnd:
    """Drives a :class:`WireClient` as ``WebSocketApp.run_forever`` does."""

    def __init__(self, satellite):
        self.satellite = satellite
        self.client: WireClient = satellite.shim
        self.app = self.client.client = self.client.create_client()

    def on_open(self, connection: Connection) -> None:
        self.app.connection = connection
        self.app.keep_running = True
        self.client.on_open(self.app)

    def on_frame(self, data: Data) -> None:
        try:
            self.client.on_message(self.app, data)
        except Exception as error:
            self.client._record("_decode_error", {"error": str(error)})
            self.client.on_error(self.app, error)

    def on_close(self, close: Close) -> None:
        self.app.keep_running = False
        # websocket-client gives None when no close frame arrived
        code = None if close.code == ABNORMAL_CLOSE else close.code
        self.client.on_close(self.app, code, close.reason)
        self.satellite._connection = None


class _ServerEnd:
    """Drives a master as hivemind-websocket-protocol does."""

    def __init__(self, master, link: Link, key: str, name: str):
        self.master = master
        self.link = link
        self.key = key
        self.name = name
        self.conn: Optional[HiveMindClientConnection] = None

    def on_open(self, connection: Connection) -> None:
        self.connection = connection
        protocol = self.master.hm_protocol
        protocol.db.sync()
        user = protocol.db.get_client_by_api_key(self.key)
        conn = build_connection(
            protocol, user, self.key, self.name,
            send_msg=lambda data, is_bin: self.link.down.send(data, connection),
            disconnect=connection.close)
        conn.ip = self.link.ip
        if user is None:
            protocol.handle_invalid_key_connected(conn)
            connection.close(1008, "invalid api key")
            return
        self.conn = connection.conn = conn
        self.master._link_ends.append(self)
        protocol.handle_new_client(conn)

    def on_frame(self, data: Data) -> None:
        if self.conn is None:
            return
        try:
            message = self.conn.decode(data)
        except Exception as error:
            self.master.recorder.record("in", "_decode_error",
                                        {"error": str(error)}, self.conn.peer)
            self.connection.close(1008, "invalid message")
            return
        if message is not None:
            self.master.hm_protocol.handle_message(message, self.conn)

    def on_close(self, close: Close) -> None:
        if self.conn is not None:
            self.master._link_ends.remove(self)
            self.master.hm_protocol.handle_client_disconnected(self.conn)

    def die(self) -> None:
        """The server process is gone: only the client can notice."""
        self.connection.closes["server"] = Close(ABNORMAL_CLOSE)
        self.master._link_ends.remove(self)
        self.connection.cut()
