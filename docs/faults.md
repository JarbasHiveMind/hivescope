# Faults, broken peers and time

<!-- agent-hint
covers: Link and its frame faults and states, RawClient, RawServer, FakeClock, restart and provisioning on a server
source: hivescope/link.py, hivescope/raw.py, hivescope/clock.py, hivescope/node.py, tests/test_docs_faults.py
generated: no
verify: python3 docs/check_examples.py
see: topologies.md, backends.md
-->

A test of the protocol must show what happens when a frame is lost, when a peer breaks a rule, or when a timeout ends. This page describes the tools for that: `Link`, `RawClient`, `RawServer`, `FakeClock` and three methods of `MasterNode`.

## The link

`Link` is the path between one satellite and one server. Give it to `connect()`, `add_satellite()` or `add_relay()`:

```python
from ovos_bus_client.message import Message
from hivescope import Link, TopologyBuilder

topology = TopologyBuilder()
master = topology.add_master("M0")
link = Link()
satellite = topology.add_satellite("S0", master, link=link, allowed_types=["speak"])
topology.start_all()

fault = link.up.flip()
satellite.send(Message("speak", {"utterance": "hello"}))

assert fault.frame.delivered
assert master.agent_protocol.last_injected("speak") is None
assert link.connection.closes["client"].code == 1008
topology.stop_all()
```

With a link, the satellite runs the real `HiveMessageBusClient` in `satellite.shim`, and the server decodes each frame as `hivemind-websocket-protocol` does. Each frame crosses the link in its wire form, in both directions. Without a link, only the frames to the satellite are encrypted: a message to the server goes straight to `handle_message()`, and the server gets the sender's own object. A test that compares what arrived with what it sent then compares an object with itself.

The link has no thread and no socket. When a call that sends returns, each frame that it caused is handled or lost. A test therefore needs no sleep and no wait.

### Faults on a frame

`link.up` carries the frames to the server. `link.down` carries the frames to the client. Both have the same methods:

| Method | Effect on the chosen frame |
| :--- | :--- |
| `drop()` | The frame is lost. |
| `hold()`, then `release()` | The frame waits until `release()`. |
| `reorder()` | The frame arrives after the frame that follows it. If no frame follows, it does not arrive. |
| `duplicate()` | The frame arrives twice. |
| `truncate(size)` | Only the first `size` bytes arrive. |
| `flip(position)` | The lowest bit of one byte changes. The default is the last byte. |
| `alter(change)` | `change(data)` arrives in place of the frame. |

Each call arms one fault for one frame. The default is the next frame. `nth=2` selects the second frame after the call, and `when=` counts only the frames for which a function is true. The call returns a `Fault`, and `fault.frame` is the frame that it hit, or `None`. Assert it, so that a test cannot pass because its fault never applied.

Two methods deliver data that no sender sent: `inject(data)` and `replay(frame)`. Armed faults do not apply to it.

`link.up.frames` lists each frame that a sender put on the link. A `Frame` has `data`, `index`, `connection`, `delivered` and `msg_type`. `msg_type` is `None` for an encrypted frame.

Arm a fault before `connect()` to hit the handshake. `expect_handshake=False` makes `connect()` return when the handshake does not complete:

```python
from hivescope import Link, MasterNode, SatelliteNode

master, satellite, link = MasterNode.create("M0"), SatelliteNode.create("S0"), Link()

# the server sends HELLO, its offer, and then Noise message 2
link.down.hold(nth=3)
satellite.connect(master, link=link, expect_handshake=False)
assert not satellite.shim.handshake_event.is_set()

link.down.release()
assert satellite.shim.handshake_event.is_set()
```

### States of the link

| Call | The client sees | The server sees |
| :--- | :--- | :--- |
| `link.close(code, reason)` | the code and the reason | the code and the reason |
| `satellite.disconnect()` | 1000 | 1000 |
| `link.cut()` | 1006 | 1006 |
| `link.half_open("client")` | nothing | 1006 |
| `link.half_open("server")` | 1006 | nothing |
| `link.stall()` | nothing | nothing |

After `cut()`, `half_open()` and `stall()` no frame arrives on either side. `link.connection.closes` holds what each side saw, as a `Close(code, reason)`, or `None` for a side that believes that the connection is open.

The satellite does not reconnect by itself. Call `connect()` again. The link stays in use. `link.connections` keeps the earlier connections, so a test can end a half-open one after the reconnect with `link.connections[0].cut()`.

To get two live connections of one identity, give the identity of the first satellite to a second one:

```python
from hivescope import Link, MasterNode, SatelliteNode

master = MasterNode.create("M0")
first = SatelliteNode.create("S0")
second = SatelliteNode.create("S0", identity=first.identity)
first.connect(master, link=Link())
second.connect(master, link=Link())
assert len(master.connected_peers()) == 2

master.restart()
assert master.connected_peers() == []
first.connect(master, register=False)
assert first.slave_protocol._noise_pattern == "KKpsk0"
```

`master.restart()` stops the server with no goodbye and starts it again. The database, the identity, the keys and the agent bus stay. `master.hm_protocol` is another object after the restart. A relay cannot restart this way.

## Provisioning during a session

`master.update_satellite(key, **fields)` changes a grant or the password. `master.revoke_satellite(key)` deletes the client. Both leave a live connection open. hivemind-core reads the row of a live client again after 5 seconds, so move a `FakeClock` to see the effect. `connect()` writes the row again: use `register=False` to connect with the changed row.

## Peers that break a rule

`RawClient` plays a client against a real `MasterNode`, and `RawServer` plays a server against a real satellite. Each step of the handshake is one method, and `handshake()` does all the steps right:

```python
from hivescope import MasterNode, RawClient

master, client = MasterNode.create("M0"), RawClient()

client.open(master)
client.read_offer()
client.send_noise_1(pattern="NNpsk0")
assert client.closed.code == 1008

client.open(master)
client.handshake()
client.send_plaintext(b"\x04no message is open")
assert client.closed.code == 1008
client.cleanup()
```

| Method | Sends |
| :--- | :--- |
| `send(message)` | a `HiveMessage`, a dict, text or bytes, encrypted when the session exists |
| `send_plaintext(data)` | one Noise transport message with exactly this content, segment marker included |
| `send_raw(data)` | the data as it is |

Named arguments of a handshake method replace fields of what it sends, for example `send_noise_1(msg="zz")` or `send_offer(noise={})`. `password=` and `prologue=` give a peer with a wrong password, or a peer that saw another negotiation.

`read()` returns the next message that arrived, or `None`. `frames` holds the unread frames, and `closed` is the `Close` that the peer saw.

A satellite connects to a `RawServer` as to a master. The test then drives the handshake:

```python
from hivescope import Link, RawServer, SatelliteNode

satellite, server = SatelliteNode.create("S0"), RawServer()
satellite.connect(server, link=Link())
server.send_hello()
server.send_offer()
server.read_noise_1()
server.send_noise_2(msg="00")
assert satellite.shim.noise_transport is None
assert server.closed.code == 1000

satellite.connect(server)
server.handshake()
assert server.read().msg_type == "hello"
server.cleanup()
```

## Time

Inside `with FakeClock() as clock:` time stands still for hivemind-core and hivemind-bus-client. The clock patches only the modules that are imported when the block starts. `clock.advance(seconds)` moves the time, and runs the timers that become due on the calling thread:

```python
from ovos_bus_client.message import Message
from hivescope import FakeClock, Link, MasterNode, SatelliteNode

master, satellite = MasterNode.create("M0"), SatelliteNode.create("S0")
with FakeClock() as clock:
    satellite.connect(master, link=Link(), allowed_types=["speak"])
    master.revoke_satellite(satellite.identity.access_key)
    clock.advance(6)
    satellite.send(Message("speak", {"utterance": "hello"}))
assert master.agent_protocol.last_injected("speak") is None
```

The clock covers the row cache, the handshake rate limit, the flood caches, the query and cascade timers of the client, and each other use of `time.time()`, `time.monotonic()` and `threading.Timer` in the two packages. It does not cover a wait on an `Event`, a `Queue` or an event loop:

- the wait of the server for the next chunk of an agent's answer
- `wait_for_handshake()` and the `wait_for_*` methods of the client
- the reconnect delay and the connect watchdog of the client
- the ping timeout of a WebSocket

Give those a short timeout where they take one.

## On a real WebSocket

`LoopbackNetworkProtocol` also takes a link. Set it before `start_all()`:

```python
from hivescope import Link, TopologyBuilder

topology = TopologyBuilder()
master = topology.add_master("M0", use_loopback=True)
master.network_protocol.link = Link()
topology.start_all()
url = master.network_protocol.url
master.restart()
assert master.network_protocol.url == url
topology.stop_all()
```

The faults on a frame, `inject()`, `replay()`, `close()`, `cut()`, `stall()` and `master.restart()` work there. The frames change between the socket and the server, so a client on a socket sees the same bytes as in process. Delivery takes time: wait for an event of the receiver, for example `master.wait_for("_decode_error")`. `connection.closes` holds `None` for both sides, because the socket reports the close to each side.

These cases need a real socket and are not covered in process: ping and pong, a half-open TCP connection, a close handshake that stalls, TLS, WebSocket fragments and compression, invalid UTF-8 in a text frame, the frame size limit of a WebSocket server, and a proxy between the peers.

---
[← Agents, skills and real clients](backends.md) · [Home](index.md)
