# Assert what happened

<!-- agent-hint
covers: the message recorder, the agent and binary protocol records, the denial signal, all assertion helpers
source: hivescope/recorder.py, hivescope/assertions.py, hivescope/plugins/agent.py, hivescope/plugins/binary.py, hivescope/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: topologies.md, pytest.md
-->

A test can look at three places: the recorder of a node, the agent bus of a server and the binary
handler of a server. This page shows what each place proves.

## A denied message

A recorded message is not a delivered message. To prove that a server denied a message, assert the
`hive.policy.denied` answer that the satellite gets:

```python
from ovos_bus_client.message import Message

from hivescope.assertions import assert_policy_denied
from hivescope.scenarios import single_satellite


def test_a_type_that_is_not_allowed():
    topology = single_satellite(allowed_types=["speak"])
    topology.start_all()
    try:
        server = topology.get_master("M0")
        satellite = topology.get_satellite("S0")

        satellite.send(Message("recognizer_loop:utterance", {"utterances": ["hello"]}))

        assert_policy_denied(server, satellite, "recognizer_loop:utterance",
                             deny_code="acl_disallowed_type")
        server.agent_protocol.assert_not_injected("recognizer_loop:utterance")
    finally:
        topology.stop_all()
```

## The recorder

`MasterNode` and `SatelliteNode` each have a `recorder`. A record is a `RecordedMessage` with
`direction`, `msg_type`, `payload`, `peer` and `timestamp`.

```mermaid
flowchart LR
    A[satellite: out] --> B[server: in] --> C{policy chain}
    C -->|admitted| D[server: bus_inject] --> E[agent bus]
    C -->|denied| F[satellite: in, hive.policy.denied]
```

| `direction` | Meaning |
| :--- | :--- |
| `in` | the node got the message. A server records it before the policy chain runs |
| `out` | the node sent the message |
| `bus_inject` | the server emits an admitted message on its agent bus |

`msg_type` is the value of the `HiveMessageType`, for example `bus` or `propagate`. In a
`bus_inject` record it is the type of the bus message, for example `speak`. A server records an
encrypted frame that it sends as `_raw`. To see what a server sent, read the recorder of the
satellite. A frame that does not decode gets a `_decode_error` record.

| Recorder method | What it does |
| :--- | :--- |
| `record(direction, msg_type, payload, peer)` | adds a record. The nodes call it |
| `wait_for(msg_type, direction=None, timeout=5.0)` | returns the last matching record, or `None` after the timeout |
| `assert_received(msg_type, count=1, direction=None)` | checks the number of matching records. It does not wait |
| `assert_not_received(msg_type, direction=None)` | checks that no record matches |
| `received(msg_type, direction=None)` | returns all matching records |
| `snapshot()` | returns a copy of all records |
| `clear()` | removes all records |

With `direction=None`, a count includes both directions. `node.wait_for()` calls the recorder. On a
satellite its default direction is `in`.

## The agent bus and the binary handler

`server.agent_protocol` keeps each `Message` that the agent bus carries.

| Call | Checks or returns |
| :--- | :--- |
| `assert_injected(msg_type, count=1)` | exactly `count` messages of this type |
| `assert_not_injected(msg_type)` | no message of this type |
| `last_injected(msg_type)` | the last message of this type, or `None` |
| `clear()` | removes the list |

`server.binary_protocol.calls` lists each call of a binary handler as `handler`, `data`, `meta`
and `bin_type`. The handler names are `microphone_input`, `stt_transcribe`, `stt_handle`,
`numpy_image`, `receive_tts` and `receive_file`. Use `assert_called(handler, count=1)`,
`assert_not_called(handler)` or `last_call(handler)`.

## Assertion helpers

All helpers are in `hivescope.assertions`. A check that fails raises `AssertionError`.
`hivescope` exports most of the helpers too.

Import these from `hivescope.assertions`: `assert_query_routed`, `assert_cascade_routed`,
`assert_ping_responded`, `assert_rendezvous_handled`, `assert_passthrough_message_delivered`.

### Connection

| Helper | It passes when |
| :--- | :--- |
| `assert_handshake_complete(master, satellite, timeout=5.0)` | the satellite has a Noise session and the server lists its peer |
| `assert_encryption_match(master, satellite)` | the cipher and the encoding fields of both sides are equal |
| `assert_client_registered(master, peer)` | the server has a connection for the peer |
| `assert_client_not_registered(master, peer)` | the server has no connection for the peer |

### Delivery

These helpers count records. They do not read the payload, unless the row says so.

| Helper | It passes when |
| :--- | :--- |
| `assert_message_routed(node, msg_type, count=1, direction=None, timeout=2.0)` | the node has `count` records of the type. It waits up to `timeout` |
| `assert_message_received_by(node, msg_type, count=1)` | the same, for `in` records |
| `assert_message_sent_by(node, msg_type, count=1)` | the same, for `out` records |
| `assert_hello_received(master, count=1)` | the server got `count` `HELLO` messages |
| `assert_bus_message_routed(master, count=1)` | the server got `count` `BUS` messages, denied ones included |
| `assert_shared_bus_received(node, count=1, direction=None)` | the node has `count` `SHARED_BUS` records |
| `assert_broadcast_delivered(*recipients, count=1, inner_msg_type=None)` | each recipient got `count` messages. Without `inner_msg_type`, it counts each incoming message except handshake, `HELLO`, `PING` and denials |
| `assert_broadcast_blocked(node)` | the node got no `BROADCAST` |
| `assert_propagate_delivered(*recipients, count=1)` | each recipient got `count` `PROPAGATE` messages |
| `assert_escalate_delivered(master, count=1)` | the server got `count` `ESCALATE` messages |
| `assert_intercom_delivered(recipient, count=1)` | the satellite got `count` `INTERCOM` messages |
| `assert_binary_delivered(master, expected_payload=None, count=1)` | the server got `count` binary messages. It also looks for `expected_payload` |
| `assert_query_routed(master, satellite, count=1, timeout=5.0, since=None)` | the server got `count` queries and the satellite got the answers |
| `assert_cascade_routed(*nodes, count=1)` | each node has `count` `CASCADE` records |
| `assert_ping_responded(master, satellite, timeout=2.0, since=None)` | the satellite got a `PING` back |
| `assert_rendezvous_handled(master, count=1)` | the server has `count` `RENDEZVOUS` records. It does not check the answer |
| `assert_passthrough_message_delivered(node, message_type, count=1, direction=None)` | the node has `count` records of the given `HiveMessageType` |

The payload of a `QUERY` or a `CASCADE` must be a `HiveMessage`, not a bare `Message`.
`assert_query_routed` counts `speak`, `hive.query.complete` and `hive.query.timeout` as answers. So
it can pass when no agent answered.

HiveMind has no `PONG` type. A node answers a `PING` flood with its own `PING`. Send the `PING`
inside a `PROPAGATE`. `since=` takes the value of `hivescope.assertions.recorder_mark()`. Then only
later records count.

### Permissions

| Helper | It passes when |
| :--- | :--- |
| `assert_policy_denied(master, satellite, msg_type, deny_code=None, strict=True)` | the satellite got a denial that names the type, with `deny_code` if you give it |
| `assert_acl_enforced(master, satellite, msg_type, allowed=False, strict=True)` | with `allowed=False`, a denial came. With `allowed=True`, no denial came and a `bus_inject` record exists |
| `assert_session_blacklists_injected(master, satellite, msg_type, expected_skills=None, expected_intents=None)` | the session on the agent bus lists the expected skills and intents |

`strict=False` also accepts a denial that names no type. For the first two helpers, `msg_type` is a
bus message type. A `HiveMessageType` value such as `bus` raises `ValueError`.

### Bridge and session conformance

These helpers read the `bus_inject` records of the server, or the messages that reached a
satellite.

| Helper | It passes when |
| :--- | :--- |
| `assert_msg1_envelope(master, msg_type, count=1)` | at least `count` injected messages of the type have a type and a `context` dict |
| `assert_source_stamped(master, satellite, other_satellites=None)` | the messages of the satellite carry one `context.source`, and no other satellite has it |
| `assert_destination_routed(master, target_satellite, other_satellites, msg_type, timeout=2.0, settle=0.2, since=None)` | the target got a message of the `HiveMessageType` value `msg_type`, for example `bus`, and the others did not. It does not check the bus message type |
| `assert_session_inbound_preserved(master, satellite, expected_session)` | the given session fields are on the agent bus. It refuses `session_id` |
| `assert_session_id_natted(master, satellite, declared_id, *, admin=False)` | the session id on the agent bus is `<namespace>:<declared_id>`. For an admin it is `declared_id` |
| `assert_sessions_isolated(master, satellite, declared_ids)` | each declared id has its own session id, all with one prefix |
| `assert_session_contents_merged_over_baseline(master, satellite, expected_baseline)` | the last message keeps the given session fields |
| `assert_session_outbound_preserved(satellite, expected_session, timeout=2.0)` | the satellite gets the given session fields |
| `assert_fifo_order(master, satellite, msg_type, count, timeout=5.0)` | the last `count` messages have an increasing `data["_fifo_seq"]` |
| `assert_session_propagated_unchanged(master, field, value, msg_type=None)` | each injected message has `session[field] == value` |
| `assert_source_hidden(satellite, generic_id="hive", msg_type=None, timeout=2.0)` | `context.source` of the last incoming message of the type at the satellite is `generic_id`. `msg_type` is a `HiveMessageType` value, and `None` means `bus` |

---
[← Build a topology](topologies.md) · [Home](index.md) · [Next →](pytest.md)
