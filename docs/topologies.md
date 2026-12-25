# Build a topology

<!-- agent-hint
covers: TopologyBuilder, the permissions of connect(), sending, relays, preset topologies, topology plots
source: hivescope/topology.py, hivescope/node.py, hivescope/scenarios.py, hivescope/database.py, hivescope/topology_plot.py
generated: no
verify: python3 docs/check_examples.py
see: assertions.md, faults.md
-->

This page shows how to build servers, satellites and relays, and how to make them talk.

## Example

A server, a relay below it, and a satellite below the relay:

```python
from ovos_bus_client.message import Message

from hivescope import TopologyBuilder


def test_an_utterance_goes_up_through_a_relay():
    grants = {"allowed_types": ["recognizer_loop:utterance"]}
    topology = TopologyBuilder()
    server = topology.add_master("M0")
    relay = topology.add_relay("R0", upstream=server, **grants)
    satellite = topology.add_satellite("S0", upstream=relay, **grants)
    topology.start_all()
    try:
        satellite.send(Message("recognizer_loop:utterance",
                               {"utterances": ["what time is it"]}))

        relay.listener.agent_protocol.assert_injected("recognizer_loop:utterance")
        server.agent_protocol.assert_injected("recognizer_loop:utterance")
    finally:
        topology.stop_all()
```

The relay forwards the bus message of its satellite to its own server. It sends the answer back
down to the satellite that asked, and matches it by session id. Events that start with `hive.`
stay at the relay.

```mermaid
flowchart LR
    S0[S0 satellite] --> R0l[R0 listener]
    R0l --- R0u[R0 upstream]
    R0u --> M0[M0 server]
```

## The builder

| Builder method | What it does |
| :--- | :--- |
| `add_master(name, use_loopback=False, **kwargs)` | adds a hivemind-core server, a `MasterNode` |
| `add_satellite(name, upstream, shared_bus=False, identity=None, **connect_kwargs)` | adds a satellite below a server or a relay |
| `add_relay(name, upstream, **connect_kwargs)` | adds a node that is a satellite of `upstream` and a server for its own satellites |
| `start_all()` | starts the servers, then connects each satellite in the order of the calls |
| `stop_all()` | disconnects each satellite, stops each server and removes the temporary identity files |
| `get_master(name)` | returns a server |
| `get_satellite(name)` | returns a satellite |
| `get_relay(name)` | returns a relay |

The properties `masters`, `satellites` and `relays` return the lists. A second `start_all()`
connects only the satellites that are not connected.

`add_master()` passes `agent_protocol=` and `db=` to `MasterNode.create()`. It accepts
`require_crypto=` and `handshake_enabled=` and ignores them, because the Noise handshake is
always on. Another name raises `TypeError`.

`shared_bus=True` makes a satellite send each message of its internal bus to the server.
`identity=` takes the identity of another satellite: the same access key, password and keys.

`add_relay("R0", ...)` also registers the two halves as `R0_sat` and `R0_master`. A `RelayNode`
has `upstream` (the satellite half), `listener` (the server half) and `bus`. It has no recorder of
its own: use `relay.upstream.recorder` or `relay.listener.recorder`. `upstream=` accepts a relay,
so relays nest.

## Permissions of a satellite

The extra keyword arguments of `add_satellite()` and `add_relay()` go to
`SatelliteNode.connect()`. It writes the permissions to the database of the server.

| Argument of `connect()` | Default | Effect |
| :--- | :--- | :--- |
| `is_admin` | `False` | marks the client as admin |
| `can_escalate` | `True` | `ESCALATE` and `QUERY` are allowed |
| `can_propagate` | `True` | `PROPAGATE` and `CASCADE` are allowed |
| `can_broadcast` | `True` | an admin can send `BROADCAST` |
| `allowed_types` | `None` | the bus message types that the satellite can send |
| `msg_blacklist` | `None` | no effect: the in-memory database does not store it |
| `skill_blacklist` | `None` | skills that the policy chain writes into the session |
| `intent_blacklist` | `None` | intents that the policy chain writes into the session |
| `link` | `None` | puts the connection on a `Link`, see [faults](faults.md) |
| `register` | `True` | `False` leaves the database row of this client as it is |
| `expect_handshake` | `True` | with `False`, an incomplete handshake raises no error |

With the defaults, hivemind-core denies each bus message and each binary payload of the
satellite. An admin needs `allowed_types` too. `BROADCAST` needs `is_admin=True` and
`can_broadcast`. When a client sends a `BROADCAST`, `ESCALATE`, `QUERY`, `PROPAGATE` or `CASCADE`
that it does not have the permission for, hivemind-core closes its connection.

Each satellite gets a random access key and a random password of its own.
`connect()` raises `RuntimeError` when the handshake does not complete.

## Send and receive

| Call | Effect |
| :--- | :--- |
| `satellite.send(message)` | sends a `Message` or a `HiveMessage` to the server |
| `server.emit_on_bus(message)` | emits a `Message` on the agent bus of the server |
| `server.send_to_satellite(peer, message)` | sends a `HiveMessage` to one connected peer |
| `server.send_to_all(message)` | sends a `HiveMessage` to each connected peer |
| `server.connected_peers()` | returns the peer ids of the connected clients |
| `satellite.disconnect()` | ends the connection |

`send()` wraps a bare `Message` in a `BUS` message. It adds the session of the satellite when the
message has none. It raises `RuntimeError` when the satellite is not connected.

To answer a satellite from the server, name its peer in `context["destination"]`:

```python
from ovos_bus_client.message import Message

from hivescope.assertions import assert_message_received_by
from hivescope.scenarios import three_satellites


def test_an_answer_reaches_one_satellite():
    topology = three_satellites()
    topology.start_all()
    try:
        server = topology.get_master("M0")
        satellite = topology.get_satellite("S0")

        server.emit_on_bus(Message("speak", {"utterance": "hello"},
                                   {"destination": [satellite.peer]}))

        assert_message_received_by(satellite, "bus", count=1)
    finally:
        topology.stop_all()
```

The satellite gets the message on `satellite.internal_bus` too. In-process delivery is
synchronous, and `satellite.wait_for_bus()` sees only a message that arrives after the call. So
register a handler on `satellite.internal_bus` before you send.

Without a link, a message to the server skips the encoder and the decoder. The server gets the
object of the sender. Use a `Link` to test the wire form, see [faults](faults.md).

## Preset topologies

`hivescope.scenarios` returns builders that are not started. Call `start_all()`, then
`stop_all()` in a `finally` block.

| Preset | Nodes | Permissions |
| :--- | :--- | :--- |
| `single_satellite(allowed_types=None)` | `M0`, `S0` | the given `allowed_types` |
| `admin_satellite(allowed_types=None)` | `M0`, admin `S0` | the given `allowed_types` |
| `three_satellites()` | `M0`, `S0` to `S2` | defaults |
| `star_topology(num_satellites=5)` | `M0`, `S0` and up | defaults |
| `with_relay()` | `M0`, relay `R0`, `S0` and `S1` below it | defaults |
| `chain_topology(allowed_types=("recognizer_loop:utterance",))` | `M0`, relay `R0`, `S0` below it | each server admits `allowed_types` from the node below |
| `with_acl_enforcement()` | `M0`, `S_ADMIN`, `S_RESTRICTED_TYPE`, `S_RESTRICTED_SKILL` | see below |
| `with_multiple_agent_protocols(agent_protocol=None)` | `M0`, `S0` | defaults, with your agent protocol on `M0` |

In `with_acl_enforcement()`, `S_ADMIN` is an admin that can send
`recognizer_loop:utterance` and `speak`. `S_RESTRICTED_TYPE` can send `speak` only.
`S_RESTRICTED_SKILL` can send `recognizer_loop:utterance` and has `skill-weather` in its skill
blacklist.

`hivescope/scenarios.py` has one more preset, for a chain of nested relays.

## Draw a topology

With the `plot` extra, `hivescope.topology_plot` writes a PNG file:

```python
from hivescope.scenarios import with_relay
from hivescope.topology_plot import plot_topology_builder

topology = with_relay()
plot_topology_builder(topology, "topology.png")
topology.stop_all()
```

`plot_hive_mapper(server.hm_protocol.hive_mapper, "mesh.png")` draws the nodes that a server
learned from `PING` floods.

---
[Home](index.md) · [Next →](assertions.md)
