"""Peers that break a rule, and how the real other side answers."""
import json

import pytest
from cryptography.exceptions import InvalidTag
from hivemind_bus_client.message import HiveMessage, HiveMessageType
from hivemind_bus_client.noise import MAX_REASSEMBLY_BYTES
from ovos_bus_client.message import Message
from ovos_bus_client.session import Session

from hivescope import Close, FakeClock, Link, RawClient, RawServer, SatelliteNode

UTTERANCE = "recognizer_loop:utterance"


@pytest.fixture
def master(topology):
    return topology.add_master("M0")


@pytest.fixture
def client(master):
    peer = RawClient()
    peer.open(master, allowed_types=[UTTERANCE])
    yield peer
    peer.cleanup()


@pytest.fixture
def server():
    peer = RawServer()
    yield peer
    peer.cleanup()


@pytest.fixture
def sat(topology, server):
    node = SatelliteNode.create("S0")
    node.connect(server, link=Link())
    yield node
    node.cleanup()


def utterance(text):
    return {"msg_type": "bus", "payload": {
        "type": UTTERANCE, "data": {"utterances": [text]}, "context": {}}}


def master_bus(text):
    return HiveMessage(HiveMessageType.BUS,
                       payload=Message("speak", {"utterance": text}))


def heard(master):
    return [m.data["utterances"][0] for m in master.agent_protocol.injected
            if m.msg_type == UTTERANCE]


def read_bus(peer):
    """The data of the next BUS message, or None when no other arrived."""
    while (message := peer.read()) is not None:
        if message.msg_type == HiveMessageType.BUS:
            return message.payload.data


def rejections(master):
    return [r["reason"] for r in master.hm_protocol.get_recent_rejections()]


# --- a raw client against the real server ---

@pytest.mark.clause("CRYPTO-1/3.2/1")
def test_a_raw_client_completes_the_handshake_and_talks(master, client):
    client.handshake()
    client.send(utterance("hi"))
    assert heard(master) == ["hi"]
    assert client.closed is None
    conn = master.hm_protocol.clients[master.connected_peers()[0]]
    assert conn.noise_transport.handshake_hash == client.transport.handshake_hash
    conn.send(master_bus("hello back"))
    assert read_bus(client) == {"utterance": "hello back"}
    assert read_bus(client) is None


@pytest.mark.clause("CRYPTO-1/3/2", "CRYPTO-1/3.5/5")
def test_a_bus_message_before_the_handshake_is_refused(master, client):
    client.send(utterance("too early"))
    assert client.closed == Close(1008, "unencrypted message rejected: crypto is required")
    assert heard(master) == [] and rejections(master) == ["unencrypted_frame"]


@pytest.mark.clause("CRYPTO-1/3/1")
def test_a_client_without_a_password_is_refused(master, client):
    client.handshake()
    master.update_satellite(client.identity.access_key, password=None)
    client.open(master, register=False)
    assert client.closed == Close(
        1008, "this node requires protocol v3 (the Noise handshake)")
    assert not client.frames


@pytest.mark.clause("BRIDGE-1/3.1/3")
def test_two_connections_that_declare_one_session_are_two_peers(master, client):
    twin = RawClient(client.name, identity=client.identity)
    twin.open(master, register=False)
    session = Session().serialize()
    for peer in (client, twin):
        peer.read_offer()
        peer.send_noise_1()
        peer.read_noise_2()
        peer.send_noise_3()
        peer.split()
        peer.send_session_hello(session=session)
    first, second = master.connected_peers()
    assert second.startswith(first)
    master.hm_protocol.clients[second].send(master_bus("for the twin"))
    assert read_bus(twin) == {"utterance": "for the twin"}
    assert read_bus(client) is None
    twin.cleanup()


def test_a_wrong_password_in_message_1_is_refused(master, client):
    client.read_offer()
    client.send_noise_1(password="not-the-password-of-this-client-91")
    # XXpsk2 mixes the PSK into message 2, so the client finds out
    with pytest.raises(InvalidTag):
        client.read_noise_2()
    client.close()
    assert master.connected_peers() == []
    assert client.transport is None


@pytest.mark.clause("CRYPTO-1/3.3/8")
def test_a_prologue_that_differs_ends_the_handshake(master, client):
    client.read_offer()
    client.send_noise_1(prologue=b"something else")
    assert client.closed.code == 1008 and not client.frames
    assert rejections(master) == ["noise_handshake_failed"]


@pytest.mark.parametrize("fields, reason", [
    ({"msg": "zz"}, "malformed Noise envelope"),
    ({"msg": None}, "malformed Noise envelope"),
    ({"pattern": "NNpsk0"}, "pattern/suite not offered: NNpsk0/25519_ChaChaPoly_SHA256"),
])
def test_a_broken_message_1_is_refused(master, client, fields, reason):
    client.read_offer()
    client.send_noise_1(**fields)
    assert client.closed == Close(1008, reason)


def test_a_missing_message_3_leaves_no_session(master, client):
    client.read_offer()
    client.send_noise_1()
    client.read_noise_2()
    assert master.connected_peers() == [] and client.closed is None
    client.send_noise_3(msg="00")
    assert client.closed.code == 1008
    assert rejections(master) == ["noise_handshake_failed"]


def fail(master, client):
    client.open(master)
    client.read_offer()
    client.send_noise_1()
    client.read_noise_2()
    client.send_noise_3(msg="00")


@pytest.mark.clause("CRYPTO-1/3.4/6")
def test_failed_handshakes_of_many_keys_are_limited_by_address(master, client):
    with FakeClock():
        for n in range(4):
            attacker = RawClient(f"attacker{n}")
            for _ in range(5):
                fail(master, attacker)
            attacker.cleanup()
        client.open(master)
        client.read_offer()
        client.send_noise_1()
        assert client.closed == Close(1008, "too many failed handshakes")
        client.open(master, Link(ip="10.0.0.9"))
        client.handshake()
        assert client.closed is None and len(master.connected_peers()) == 1


@pytest.mark.clause("CRYPTO-1/3.4/6", "CRYPTO-1/3.4/7")
def test_failed_handshakes_are_limited_for_a_window_of_time(master, client):
    with FakeClock() as clock:
        for _ in range(5):
            fail(master, client)
        client.open(master, register=False)
        client.read_offer()
        client.send_noise_1()
        assert client.closed == Close(1008, "too many failed handshakes")
        assert not client.frames      # refused before message 2
        clock.advance(61)
        client.open(master, register=False)
        client.handshake()
        assert client.closed is None and len(master.connected_peers()) == 1


@pytest.mark.clause("CRYPTO-1/3.5/8")
def test_the_same_credentials_with_another_static_key_are_refused(master, client):
    client.handshake()
    client.close()
    thief = RawClient("thief")
    thief.identity.access_key = client.identity.access_key
    thief.identity.password = client.identity.password
    thief.open(master, register=False)
    thief.handshake()
    assert thief.closed == Close(
        1008, "client Noise static key contradicts the pinned key")
    assert rejections(master)[-1] == "noise_pin_mismatch"
    thief.cleanup()


@pytest.mark.clause("WIRE-1/7/2")
@pytest.mark.parametrize("frames", [
    [b"\x04rest"], [b"\x05rest"], [b"\x02{", b"\x00{}"], [b"\x02{", b"\x02{"],
    [b"\x7f"], [b""],
], ids=["more", "last", "single inside", "first inside", "unknown", "empty"])
def test_a_wrong_segment_order_is_fatal(master, client, frames):
    client.handshake()
    for plaintext in frames:
        assert client.closed is None
        client.send_plaintext(plaintext)
    assert client.closed.code == 1008
    assert rejections(master) == ["invalid_noise_frame"]


@pytest.mark.clause("WIRE-1/7/2")
def test_a_message_that_never_ends_is_refused_at_the_byte_cap(master, client):
    client.handshake()
    client.send_plaintext(b"\x02" + b"x" * 65_000)
    segments = 1
    while client.closed is None and segments < 600:
        client.send_plaintext(b"\x04" + b"x" * 65_000)
        segments += 1
    assert client.closed.code == 1008
    assert segments == MAX_REASSEMBLY_BYTES // 65_000 + 1
    assert rejections(master) == ["invalid_noise_frame"]


@pytest.mark.clause("MSG-1/3/4")
@pytest.mark.parametrize("message", [
    "not json", "[1, 2]", '{"msg_type": "no such type", "payload": {}}', b"\xff\xff",
])
def test_an_unreadable_message_is_dropped_and_the_session_stays(master, client, message):
    client.handshake()
    client.send(message)
    client.send(utterance("still here"))
    assert client.closed is None
    assert heard(master) == ["still here"]


def test_a_long_message_is_read_from_its_segments(master, client):
    client.handshake()
    conn = master.hm_protocol.clients[master.connected_peers()[0]]
    assert read_bus(client) is None
    conn.send(master_bus("x" * 200_000))
    assert len(client.frames) == 4
    assert read_bus(client) == {"utterance": "x" * 200_000}


# --- a raw server against the real client ---

def test_a_raw_server_completes_the_handshake_and_talks(sat, server):
    server.handshake()
    assert sat.shim.handshake_event.is_set()
    hello = server.read()
    assert (hello.msg_type, hello.payload["site_id"]) == ("hello", "S0-site")
    server.send(master_bus("hi"))
    assert [r.payload["data"] for r in sat.recorder.received("bus", direction="in")] \
        == [{"utterance": "hi"}]
    sat.send(Message(UTTERANCE, {"utterances": ["yes"]}))
    assert read_bus(server) == {"utterances": ["yes"]}


def test_the_pinned_client_is_offered_kkpsk0(sat, server):
    server.handshake()
    sat.disconnect()
    sat.connect(server)
    server.handshake()
    assert sat.slave_protocol._noise_pattern == "KKpsk0"
    assert server.read().msg_type == "hello"


@pytest.mark.clause("CRYPTO-1/3.5/8", "CRYPTO-1/3.5/9")
def test_another_server_at_the_same_address_is_refused(sat, server):
    server.handshake()
    pinned = dict(sat.identity.pinned_noise_keys)
    sat.disconnect()
    impostor = RawServer("raw-server")
    sat.connect(impostor)
    with pytest.raises(RuntimeError, match="no Noise message arrived"):
        impostor.handshake()
        impostor.read_noise_3()
    assert sat.shim.noise_transport is None
    assert "does not match the pinned key" in sat.shim._auth_rejected
    assert sat.identity.pinned_noise_keys == pinned
    impostor.cleanup()


def test_the_client_refuses_a_server_that_does_not_know_the_password(sat, server):
    server.send_hello()
    server.send_offer()
    server.read_noise_1(password="not-the-password-of-this-client-91")
    server.send_noise_2()
    assert not sat.shim.handshake_event.is_set()
    assert server.closed == Close(1000)


@pytest.mark.parametrize("msg", ["zz", "", None])
def test_the_client_refuses_a_malformed_message_2(sat, server, msg):
    server.send_hello()
    server.send_offer()
    server.read_noise_1()
    server.send_noise_2(msg=msg)
    assert sat.shim.noise_transport is None
    assert server.closed == Close(1000)


@pytest.mark.clause("CRYPTO-1/3.5/5")
def test_the_client_drops_cleartext_on_a_running_session(sat, server):
    server.handshake()
    server.send_raw(json.dumps({"msg_type": "bus", "payload": {
        "type": "speak", "data": {"utterance": "forged"}, "context": {}}}))
    assert sat.recorder.received("bus", direction="in") == []


# --- clauses that core and the client do not meet ---

@pytest.mark.clause("CRYPTO-1/3.3/6")
@pytest.mark.xfail(strict=True, reason="HiveMind-core#432")
def test_the_server_confirms_the_handshake_with_a_hello(master, client):
    client.handshake()
    assert client.closed is None
    message = client.read()
    assert message is not None and message.msg_type == "hello"


@pytest.mark.clause("CRYPTO-1/3.3/1")
@pytest.mark.xfail(strict=True, reason="hivemind-websocket-client#364")
def test_the_client_waits_for_the_confirmation_of_the_server(sat, server):
    server.send_hello()
    server.send_offer()
    server.read_noise_1()
    server.send_noise_2()
    server.read_noise_3()
    server.split()
    confirmed_early = sat.shim.handshake_event.is_set()
    server.send_session_hello()
    assert sat.shim.handshake_event.is_set()
    assert not confirmed_early
