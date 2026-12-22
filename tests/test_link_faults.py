"""Each frame fault and each link state, seen from the receiver."""
import asyncio
import json
import threading

import pytest
from hivemind_bus_client.message import HiveMessage, HiveMessageType
from ovos_bus_client.message import Message

from hivescope import Close, FakeClock, Link

UTTERANCE = "recognizer_loop:utterance"
TAMPERED = "invalid Noise transport message (tampered, replayed or out-of-order)"


@pytest.fixture
def link():
    return Link()


@pytest.fixture
def master(topology):
    return topology.add_master("M0")


@pytest.fixture
def sat(topology, master, link):
    node = topology.add_satellite("S0", master, link=link,
                                  allowed_types=[UTTERANCE])
    topology.start_all()
    return node


def say(sat, *texts):
    for text in texts:
        sat.send(Message(UTTERANCE, {"utterances": [text]}))


def heard(master):
    return [m.data["utterances"][0] for m in master.agent_protocol.injected
            if m.msg_type == UTTERANCE]


def answer(conn, *texts):
    for text in texts:
        conn.send(HiveMessage(HiveMessageType.BUS,
                              payload=Message("speak", {"utterance": text})))


def spoken(sat):
    return [r.payload["data"]["utterance"] if isinstance(r.payload, dict)
            else r.payload.data["utterance"]
            for r in sat.recorder.received("bus", direction="in")]


def errors(node):
    return [r.payload["error"] for r in node.recorder.received("_decode_error")]


def test_the_link_carries_the_real_frames_of_the_whole_session(master, sat, link):
    say(sat, "one")
    answer(sat._connection, "two")
    assert heard(master) == ["one"]
    assert spoken(sat) == ["two"]
    assert [f.msg_type for f in link.down.frames[:3]] == ["hello", "shake", "shake"]
    assert isinstance(link.down.frames[-1].data, bytes)
    # Noise messages 1 and 3, then the encrypted HELLO and the utterance
    assert [f.msg_type for f in link.up.frames] == ["shake", "shake", None, None]
    assert all(isinstance(f.data, bytes) for f in link.up.frames[2:])
    assert b"one" not in link.up.frames[3].data


# --- faults on the frames to the server ---

def test_drop_loses_the_frame_and_breaks_the_nonce_order(master, sat, link):
    fault = link.up.drop()
    say(sat, "lost")
    assert (fault.frame.delivered, heard(master)) == (False, [])
    assert link.connection.closes == {"client": None, "server": None}
    say(sat, "after the gap")
    assert heard(master) == []
    assert link.connection.closes["client"] == Close(1008, TAMPERED)


def test_hold_delays_the_frame_until_release(master, sat, link):
    fault = link.up.hold()
    say(sat, "late")
    assert (fault.frame.delivered, heard(master)) == (False, [])
    link.up.release()
    assert (fault.frame.delivered, heard(master)) == (True, ["late"])


@pytest.mark.clause("CRYPTO-1/3.5/2")
def test_reorder_swaps_two_frames_and_the_server_refuses_the_early_one(
        master, sat, link):
    fault = link.up.reorder()
    say(sat, "first")
    assert not fault.frame.delivered
    say(sat, "second")
    # "first" is still at the right nonce when it arrives behind "second"
    assert heard(master) == ["first"]
    assert len(errors(master)) == 1 and "rejected" in errors(master)[0]
    assert link.connection.closes["client"] == Close(1008, TAMPERED)


@pytest.mark.clause("CRYPTO-1/3.5/2")
def test_a_duplicate_is_handled_once_and_ends_the_session(master, sat, link):
    link.up.duplicate()
    say(sat, "twice")
    assert heard(master) == ["twice"]
    assert link.connection.closes["client"] == Close(1008, TAMPERED)


@pytest.mark.clause("CRYPTO-1/3.5/2")
def test_a_replayed_frame_is_refused(master, sat, link):
    say(sat, "one", "two")
    replayed = link.up.replay(link.up.frames[-2])
    assert replayed.delivered
    assert heard(master) == ["one", "two"]
    assert master.hm_protocol.get_recent_rejections()[-1]["reason"] == "invalid_noise_frame"
    assert master.connected_peers() == []


@pytest.mark.clause("CRYPTO-1/3.5/6")
def test_a_flipped_byte_fails_authentication_and_is_not_delivered(master, sat, link):
    fault = link.up.flip()
    say(sat, "tampered")
    assert fault.frame.delivered
    assert heard(master) == []
    assert "rejected (tampered" in errors(master)[0]
    assert link.connection.closes["client"] == Close(1008, TAMPERED)


@pytest.mark.clause("CRYPTO-1/3.5/6")
@pytest.mark.parametrize("size", [0, 15, 40])
def test_a_truncated_frame_is_refused(master, sat, link, size):
    link.up.truncate(size)
    say(sat, "cut short")
    assert heard(master) == []
    assert link.connection.closes["client"] == Close(1008, TAMPERED)


@pytest.mark.clause("CRYPTO-1/3.5/5")
def test_an_injected_cleartext_frame_is_refused_on_a_running_session(master, sat, link):
    frame = link.up.inject(json.dumps(
        {"msg_type": "bus", "payload": {"type": UTTERANCE,
                                        "data": {"utterances": ["forged"]},
                                        "context": {}}}))
    assert frame.delivered
    assert heard(master) == []
    assert link.connection.closes["client"] == Close(
        1008, "non-Noise message received on a protocol v3 session")


# --- the same faults on the frames to the client ---

@pytest.mark.clause("CRYPTO-1/3.5/2", "CRYPTO-1/3.5/6")
@pytest.mark.parametrize("arm, expected", [
    (lambda lane: lane.drop(), []),
    (lambda lane: lane.reorder(), []),
    (lambda lane: lane.duplicate(), ["one"]),
    (lambda lane: lane.flip(0), []),
    (lambda lane: lane.truncate(20), []),
], ids=["drop", "reorder", "duplicate", "flip", "truncate"])
def test_the_client_refuses_the_frame_and_closes(sat, link, arm, expected):
    arm(link.down)
    answer(sat._connection, "one")
    if sat._connection is not None:
        answer(sat._connection, "two")
    assert spoken(sat) == expected
    assert len(errors(sat)) == 1 and "rejected (tampered" in errors(sat)[0]
    assert link.connection.closes == {"client": Close(1000), "server": Close(1000)}
    assert sat.shim.noise_transport is None


def test_hold_and_release_work_towards_the_client(sat, link):
    link.down.hold(nth=2)
    answer(sat._connection, "one", "two")
    assert spoken(sat) == ["one"]
    link.down.release()
    assert spoken(sat) == ["one", "two"]


def test_two_threads_that_send_at_once_keep_the_nonce_order(master, sat, link):
    texts = {name: [f"{name}{n}" for n in range(20)] for name in "ab"}
    threads = [threading.Thread(target=say, args=(sat, *texts[name])) for name in "ab"]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert errors(master) == []
    for name in "ab":
        assert [t for t in heard(master) if t[0] == name] == texts[name]


# --- choosing the frame ---

def test_nth_counts_the_frames_that_match(sat, link, master):
    fault = link.up.drop(nth=2, when=lambda f: len(f.data) > 5000)
    say(sat, "a", "b" * 6000, "c", "d" * 6000)
    assert heard(master) == ["a", "b" * 6000, "c"]
    assert fault.frame is link.up.frames[-1]
    with pytest.raises(ValueError):
        link.up.drop(nth=0)


def test_two_faults_can_hit_one_frame(sat, link, master):
    link.up.flip()
    link.up.drop()
    say(sat, "x")
    assert errors(master) == []


# --- faults during the handshake ---

def noise_message(frame):
    return frame.msg_type == "shake" and "msg" in json.loads(frame.data)["payload"]["noise"]


def flip_noise(data):
    frame = json.loads(data)
    msg = bytearray.fromhex(frame["payload"]["noise"]["msg"])
    msg[-1] ^= 1
    frame["payload"]["noise"]["msg"] = msg.hex()
    return json.dumps(frame)


@pytest.mark.clause("CRYPTO-1/3.3/8")
def test_a_tampered_offer_aborts_the_handshake(topology, master, link):
    def add_a_suite(data):
        frame = json.loads(data)
        frame["payload"]["noise"]["suites"].append("25519_AESGCM_SHA256")
        return json.dumps(frame)

    fault = link.down.alter(add_a_suite, nth=2)
    topology.add_satellite("S0", master, link=link)
    with pytest.raises(RuntimeError, match="Handshake did not complete"):
        topology.start_all()
    assert fault.frame.msg_type == "shake" and fault.frame.delivered
    assert master.connected_peers() == []
    assert link.connection.closes["client"].code == 1008
    # the server answered nothing after its offer
    assert [f.msg_type for f in link.down.frames] == ["hello", "shake"]


@pytest.mark.parametrize("lane, nth", [("up", 1), ("down", 1), ("up", 2)],
                         ids=["message 1", "message 2", "message 3"])
def test_a_flipped_byte_in_each_noise_message_ends_the_handshake(
        topology, master, link, lane, nth):
    fault = getattr(link, lane).alter(flip_noise, nth, when=noise_message)
    sat = topology.add_satellite("S0", master, link=link, expect_handshake=False)
    topology.start_all()
    assert fault.frame.delivered
    assert master.connected_peers() == []
    assert sat.shim.noise_transport is None
    assert None not in link.connection.closes.values()


def test_a_held_noise_message_delays_the_handshake(topology, master, link):
    link.down.hold(when=noise_message)
    sat = topology.add_satellite("S0", master, link=link, expect_handshake=False)
    topology.start_all()
    assert not sat.shim.handshake_event.is_set()
    link.down.release()
    assert sat.shim.handshake_event.is_set()
    assert master.connected_peers() == [sat.peer]


# --- link states ---

def test_a_clean_close_of_the_server(master, sat, link):
    link.close(1001, "going away")
    assert link.connection.closes == {"client": Close(1001, "going away"),
                                      "server": Close(1001, "going away")}
    assert master.connected_peers() == [] and sat.peer is None


def test_a_clean_close_of_the_client(master, sat, link):
    sat.disconnect()
    assert link.connection.closes == {"client": Close(1000), "server": Close(1000)}
    assert master.connected_peers() == []
    with pytest.raises(RuntimeError, match="not connected"):
        say(sat, "too late")


def test_a_cut_loses_the_frames_in_flight(master, sat, link):
    link.up.hold()
    say(sat, "in flight")
    link.cut()
    assert link.connection.closes == {"client": Close(1006), "server": Close(1006)}
    link.up.release()
    assert heard(master) == [] and not link.up.frames[-1].delivered


@pytest.mark.parametrize("side", ["client", "server"])
def test_half_open_tells_only_the_other_side(master, sat, link, side):
    conn, peer = sat._connection, sat.peer
    link.half_open(side)
    other = "server" if side == "client" else "client"
    assert link.connection.closes == {side: None, other: Close(1006)}
    assert master.connected_peers() == ([peer] if side == "server" else [])
    if side == "client":
        say(sat, "into the void")
        assert not link.up.frames[-1].delivered
    else:
        answer(conn, "into the void")
        assert not link.down.frames[-1].delivered
    assert heard(master) == [] and spoken(sat) == []
    link.cut()
    assert link.connection.closes[side] == Close(1006)
    assert master.connected_peers() == []


def test_a_stall_tells_nobody(master, sat, link):
    link.stall()
    say(sat, "x")
    answer(sat._connection, "y")
    assert heard(master) == [] and spoken(sat) == []
    assert link.connection.closes == {"client": None, "server": None}


def test_a_reconnect_runs_a_new_handshake_with_the_pinned_keys(master, sat, link):
    first = sat.shim.noise_transport.handshake_hash
    old_frame = link.up.frames[-1]
    link.cut()
    sat.connect(master, allowed_types=[UTTERANCE])
    assert sat.slave_protocol._noise_pattern == "KKpsk0"
    assert sat.shim.noise_transport.handshake_hash != first
    say(sat, "again")
    assert heard(master) == ["again"]
    assert [f.connection for f in link.up.frames[-2:]] == [2, 2]
    # a frame of the first session means nothing to the second
    link.up.replay(old_frame)
    assert link.connection.closes["client"] == Close(1008, TAMPERED)


def test_a_reconnect_with_another_identity(topology, master, sat, link):
    peer = sat.peer
    sat.disconnect()
    other = topology.add_satellite("S1", master)
    other.connect(master, link=link, allowed_types=[UTTERANCE])
    say(other, "me")
    assert heard(master) == ["me"]
    assert master.connected_peers() == [other.peer] and other.peer != peer
    assert other.slave_protocol._noise_pattern == "XXpsk2"


def test_two_live_connections_of_one_identity(topology, master, sat, link):
    twin = topology.add_satellite("S0b", master, identity=sat.identity, link=Link(),
                                  allowed_types=[UTTERANCE])
    topology.start_all()
    assert twin._connection.key == sat._connection.key
    assert len(master.connected_peers()) == 2 and twin.peer != sat.peer
    answer(twin._connection, "for the twin")
    assert (spoken(sat), spoken(twin)) == ([], ["for the twin"])


def test_a_ghost_connection_stays_beside_the_reconnect(master, sat, link):
    ghost = link.connection
    link.half_open("server")
    sat.connect(master, allowed_types=[UTTERANCE])
    assert len(master.connected_peers()) == 2
    ghost.cut()
    assert master.connected_peers() == [sat.peer]
    say(sat, "alive")
    assert heard(master) == ["alive"]


def test_a_server_restart_keeps_the_database_and_the_keys(master, sat, link):
    old_protocol, peer = master.hm_protocol, sat.peer
    key = sat.shim.noise_transport.remote_static_key
    master.restart()
    assert master.hm_protocol is not old_protocol
    assert master.connected_peers() == [] and sat.peer is None
    assert link.connection.closes["client"] == Close(1006)
    sat.connect(master, register=False)
    assert sat.slave_protocol._noise_pattern == "KKpsk0"
    assert sat.shim.noise_transport.remote_static_key == key
    say(sat, "back")
    assert heard(master) == ["back"]


def test_restart_also_ends_a_satellite_that_has_no_link(topology, master):
    sat = topology.add_satellite("S0", master)
    topology.start_all()
    master.restart()
    assert sat.peer is None and not sat.shim.handshake_event.is_set()
    sat.connect(master)
    assert master.connected_peers() == [sat.peer]


def test_restart_of_a_relay_is_refused(topology, master):
    relay = topology.add_relay("R1", master)
    with pytest.raises(NotImplementedError):
        relay.listener.restart()


def test_a_relay_works_over_a_link(topology, master, link):
    relay = topology.add_relay("R1", master, link=link, allowed_types=[UTTERANCE])
    leaf = topology.add_satellite("S0", relay, allowed_types=[UTTERANCE])
    topology.start_all()
    fault = link.up.hold()
    say(leaf, "through the relay")
    assert fault.frame is not None and heard(master) == []
    link.up.release()
    assert heard(master) == ["through the relay"]


# --- provisioning during a session ---

def denials(sat):
    return [r.payload["data"]["code"] if isinstance(r.payload, dict)
            else r.payload.data["code"]
            for r in sat.recorder.received("bus", direction="in")
            if "hive.policy.denied" in str(r.payload)]


def test_a_revoked_client_is_refused(master, sat, link):
    with FakeClock() as clock:
        say(sat, "before")
        master.revoke_satellite(sat.identity.access_key)
        clock.advance(6)
        say(sat, "after")
        assert heard(master) == ["before"]
        assert len(denials(sat)) == 1
        link.cut()
        sat.connect(master, register=False, expect_handshake=False)
    assert link.connection.closes["client"] == Close(1008, "invalid api key")
    assert sat.shim.noise_transport is None
    with pytest.raises(KeyError):
        master.revoke_satellite(sat.identity.access_key)


@pytest.mark.clause("POLICY-1/4/3")
def test_a_grant_changes_on_a_live_session(master, sat):
    with FakeClock() as clock:
        say(sat, "allowed")
        master.update_satellite(sat.identity.access_key, allowed_types=["speak"])
        clock.advance(6)
        say(sat, "forbidden")
        assert heard(master) == ["allowed"] and len(denials(sat)) == 1
        master.update_satellite(sat.identity.access_key, allowed_types=[UTTERANCE])
        clock.advance(6)
        say(sat, "allowed again")
    assert heard(master) == ["allowed", "allowed again"]


def test_a_changed_password_ends_no_session_but_refuses_the_next(master, sat, link):
    new = "another-long-pass-phrase-7c1e5a90"
    master.update_satellite(sat.identity.access_key, password=new)
    say(sat, "still here")
    assert heard(master) == ["still here"]
    link.cut()
    sat.connect(master, register=False, expect_handshake=False)
    assert link.connection.closes["client"].code == 1008
    assert master.connected_peers() == []
    sat.identity.password = new
    sat.connect(master, register=False)
    say(sat, "with the new one")
    assert heard(master) == ["still here", "with the new one"]


# --- the same lanes on a real WebSocket ---

class SocketClient:
    """The real asyncio client, on a thread of its own."""

    def __init__(self, master):
        from hivemind_bus_client.async_client import AsyncHiveMessageBusClient
        from hivescope.utils import make_identity
        self.identity = make_identity("ws-client")
        master.register_satellite(self.identity.access_key, self.identity.password,
                                  allowed_types=[UTTERANCE])
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self.loop.run_forever, daemon=True)
        self.thread.start()
        port = int(master.network_protocol.url.rstrip("/").rsplit(":", 1)[1])

        async def connect():
            self.client = AsyncHiveMessageBusClient(
                key=self.identity.access_key, password=self.identity.password,
                host="ws://127.0.0.1", port=port, identity=self.identity)
            await self.client.connect(handshake_max_retries=4)
        self.run(connect())

    def run(self, coroutine):
        return asyncio.run_coroutine_threadsafe(coroutine, self.loop).result(20)

    def say(self, text):
        self.run(self.client.emit(Message(UTTERANCE, {"utterances": [text]})))

    def close(self):
        self.run(self.client.close())
        self.loop.call_soon_threadsafe(self.loop.stop)
        self.thread.join(5)
        self.loop.close()


@pytest.fixture
def socket_master(topology):
    master = topology.add_master("M0", use_loopback=True)
    master.network_protocol.link = Link()
    topology.start_all()
    return master


@pytest.fixture
def socket_client(socket_master):
    client = SocketClient(socket_master)
    # the client's encrypted HELLO registers it
    assert socket_master.wait_for("hello", direction="in", timeout=20)
    yield client
    client.close()


@pytest.mark.timeout(90)
def test_hold_and_release_on_a_real_websocket(socket_master, socket_client):
    lane = socket_master.network_protocol.link.up
    fault = lane.hold()
    socket_client.say("late")
    socket_client.say("later")
    # the second frame overtook the held one, so its nonce is wrong
    error = socket_master.wait_for("_decode_error", timeout=20)
    assert "rejected (tampered" in error.payload["error"]
    assert fault.frame is lane.frames[-2] and not fault.frame.delivered
    assert heard(socket_master) == []


@pytest.mark.timeout(90)
def test_a_flipped_byte_on_a_real_websocket(socket_master, socket_client):
    socket_master.network_protocol.link.up.flip()
    socket_client.say("tampered")
    error = socket_master.wait_for("_decode_error", timeout=20)
    assert "rejected (tampered" in error.payload["error"]
    assert heard(socket_master) == []


@pytest.mark.timeout(90)
def test_a_cut_on_a_real_websocket(socket_master, socket_client):
    gone = threading.Event()
    socket_master.agent_protocol.bus.on("hive.client.disconnect",
                                        lambda message: gone.set())
    with pytest.raises(NotImplementedError):
        socket_master.network_protocol.link.half_open("client")
    socket_master.network_protocol.link.cut()
    assert gone.wait(20)


@pytest.mark.timeout(90)
def test_restart_listens_on_the_same_port(socket_master, socket_client):
    url = socket_master.network_protocol.url
    socket_master.restart()
    assert socket_master.network_protocol.url == url
    assert socket_master.network_protocol.port == 0
