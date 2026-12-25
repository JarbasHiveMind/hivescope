[![Ask DeepWiki](https://deepwiki.com/badge.svg)](https://deepwiki.com/JarbasHiveMind/hivescope)

# Hivescope

<!-- agent-hint
covers: what hivescope is, how to install it, one end-to-end test, the pytest plugin, the page list
source: hivescope/, pyproject.toml, templates/
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

Hivescope is a test library for [HiveMind](https://github.com/JarbasHiveMind). It runs hivemind-core
servers, relays and satellites inside one pytest process, and records the messages that they
exchange. The default transport uses no socket and no server process. The handshake, the Noise
session and the permission checks are the ones of
[hivemind-core](https://github.com/JarbasHiveMind/HiveMind-core) and
[hivemind-websocket-client](https://github.com/JarbasHiveMind/hivemind-websocket-client).

The end-to-end tests of hivemind-core and of
[hivemind-test-harness](https://github.com/JarbasHiveMind/hivemind-test-harness) use it.

## Install

```bash
uv pip install --prerelease=allow hivescope
```

The flag is necessary. The newest stable release on PyPI does not have the features that these
pages describe.

| Extra | Adds | You need it for |
| :--- | :--- | :--- |
| `hivescope[ovos]` | `ovoscope`, `ovos-core` | real skills behind a server |
| `hivescope[plot]` | `matplotlib`, `networkx` | pictures of a topology |

## One test

Save this as `test_mesh.py`, then run `pytest test_mesh.py`.

```python
from ovos_bus_client.message import Message

from hivescope.assertions import assert_handshake_complete
from hivescope.scenarios import single_satellite


def test_utterance_reaches_the_agent():
    topology = single_satellite(allowed_types=["recognizer_loop:utterance"])
    topology.start_all()
    try:
        server = topology.get_master("M0")
        satellite = topology.get_satellite("S0")
        assert_handshake_complete(server, satellite)

        satellite.send(Message("recognizer_loop:utterance",
                               {"utterances": ["what time is it"]}))

        server.agent_protocol.assert_injected("recognizer_loop:utterance")
    finally:
        topology.stop_all()
```

`MasterNode` is the name in the code for a hivemind-core server. By default the `allowed_types`
list of a satellite is empty, and hivemind-core then denies each bus message that it sends.

## The pytest plugin changes the XDG directories

When hivescope is installed, pytest loads its plugin in every session of that environment. The
plugin points `XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_CACHE_HOME` and `XDG_STATE_HOME` at a
temporary directory. Set `HIVESCOPE_NO_XDG_ISOLATION=1` to turn it off. See
[Use hivescope with pytest](docs/pytest.md).

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Pages of this repository](docs/index.md) | topologies, assertions, fixtures, templates, real skills, faults |
| [Testing, in the HiveMind community docs](https://jarbashivemind.github.io/HiveMind-community-docs/developers/testing/) | how to test a HiveMind component, from one server to a mesh |

## License

Apache-2.0. See [LICENSE](LICENSE).
