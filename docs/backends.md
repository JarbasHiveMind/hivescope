# Agents, skills and real clients

<!-- agent-hint
covers: TestAgentProtocol routing and queries, OvoscopeAgentProtocol for real skills, LoopbackNetworkProtocol for real WebSocket clients
source: hivescope/plugins/agent.py, hivescope/plugins/ovoscope_agent.py, hivescope/plugins/loopback.py
generated: no
verify: python3 docs/check_examples.py
see: topologies.md, assertions.md
-->

A server in a test has a fake agent by default. This page shows what that agent does, how to run
real skills, and how to connect a client over a real WebSocket.

## The default agent

`TestAgentProtocol` uses a `FakeBus`. It routes messages from the agent bus to clients:

- A message whose `context["destination"]` names a connected peer goes to that peer, with
  `context["source"]` set to `hive`.
- A message whose `context["source"]` names a connected peer is a request. The agent does not
  deliver it to any peer.
- `hive.send.downstream` sends the payload to all peers for `PROPAGATE` and `BROADCAST`. It
  ignores `ESCALATE`. For other types it uses `data["peer"]`.

hivemind-core asks the agent to answer a `QUERY` or a `CASCADE` that carries a natural-language
utterance. The test agent emits `recognizer_loop:utterance` with a `query_id` in the context. It
takes each `speak` with that `query_id` as a part of the answer. `ovos.utterance.handled` with the
`query_id` ends the answer. After 10 seconds with no part, the answer is empty. Your test emits
those messages, for example from a handler on `server.agent_protocol.bus`.

## Real skills

With the `ovos` extra, `OvoscopeAgentProtocol` puts a MiniCroft from
[ovoscope](https://github.com/OpenVoiceOS/ovoscope) behind the server. `skill_ids` names the
installed skills to load. This example needs `ovos-skill-hello-world`:

```python
from ovos_bus_client.message import Message

from hivescope import TopologyBuilder
from hivescope.plugins.ovoscope_agent import OvoscopeAgentProtocol


def test_a_skill_answers():
    agent = OvoscopeAgentProtocol(skill_ids=["ovos-skill-hello-world.openvoiceos"])
    topology = TopologyBuilder()
    server = topology.add_master("M0", agent_protocol=agent)
    satellite = topology.add_satellite("S0", upstream=server,
                                       allowed_types=["recognizer_loop:utterance"])
    topology.start_all()
    try:
        satellite.send(Message("recognizer_loop:utterance",
                               {"utterances": ["hello world"]}))
        agent.wait_for_skill_emission("ovos.utterance.speak", timeout=10)
    finally:
        topology.stop_all()
```

`stop_all()` shuts the agent down, and the agent stops its MiniCroft. The constructor also takes
`extra_skills`, a map of skill id to skill, and `minicroft`, a MiniCroft that you started.

| Method | What it does |
| :--- | :--- |
| `assert_skill_emitted(msg_type, count=1)` | checks the exact number of messages of a type |
| `assert_skill_not_emitted(msg_type)` | checks that no message of the type exists |
| `skill_messages(msg_type)` | returns the messages of a type |
| `last_speak()` | returns the last `speak` message |
| `spoken_utterances()` | returns the text of the `speak` messages |
| `wait_for_skill_emission(msg_type, count=1, timeout=10.0)` | returns when at least `count` messages exist. If the timeout ends first, it raises `AssertionError` |
| `wait_last_injected(msg_type, timeout=10.0)` | waits for a message of the type and returns it, or `None` |
| `new_capture(eof_msgs=None, ignore_messages=None)` | starts an ovoscope capture of the bus |
| `shutdown()` | removes the bus handlers and stops the MiniCroft |

Two limits apply:

- `last_speak()` and `spoken_utterances()` match the type `speak` only. For a skill that emits
  `ovos.utterance.speak`, use `skill_messages("ovos.utterance.speak")`.
- With ovoscope 1.6.3a1 or later, `wait()` of a capture from `new_capture()` does not see the end
  message. It returns after its full timeout and sets `timed_out`. Use
  `wait_for_skill_emission()`.

## A real WebSocket

`use_loopback=True` gives a server a WebSocket on `127.0.0.1`, on a port that the system selects.
An external client connects to it. Register the client first:

```python
from hivescope import TopologyBuilder

topology = TopologyBuilder()
server = topology.add_master("M0", use_loopback=True)
server.register_satellite("my-access-key", "a-long-random-password-for-this-test",
                          allowed_types=["recognizer_loop:utterance"])
topology.start_all()
url = server.network_protocol.url  # ws://127.0.0.1:<port>/
topology.stop_all()
```

Connect the client between `start_all()` and `stop_all()`. It sends `base64(name:key)` in the
`authorization` query parameter or in a `Basic` `Authorization` header. A missing value or an
unknown key closes the connection with code 1008. The client then does the same Noise handshake
as with a real server.

A satellite of the builder does not use this socket. To connect one to a loopback server, give it
`link=Link()`, see [faults](faults.md).

`start_all()` writes `min_protocol_version` to the `server.json` of hivemind-core under
`XDG_CONFIG_HOME`. pytest with the [XDG isolation](pytest.md) uses a temporary directory. Outside
pytest, set `XDG_CONFIG_HOME` to a scratch directory first.

---
[← Use hivescope with pytest](pytest.md) · [Home](index.md) · [Next →](faults.md)
