# Use hivescope with pytest

<!-- agent-hint
covers: the pytest fixtures, the test templates, the XDG isolation plugin
source: hivescope/pytest_fixtures.py, hivescope/xdg_isolation.py, templates/, tests/test_templates_contract.py, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: topologies.md, assertions.md
-->

This page shows the ready-made fixtures, the tests that you can copy and the XDG isolation.

## Fixtures

Add this line to your root `conftest.py`:

```python
pytest_plugins = ["hivescope.pytest_fixtures"]
```

Then a test can take the fixtures as arguments:

```python
from ovos_bus_client.message import Message

from hivescope.assertions import assert_policy_denied


def test_speak_is_denied(master_node, restricted_satellite):
    restricted_satellite.send(Message("speak", {"utterance": "hello"}))
    assert_policy_denied(master_node, restricted_satellite, "speak")
```

| Fixture | What you get |
| :--- | :--- |
| `topology` | an empty `TopologyBuilder`. Call `start_all()` yourself. The fixture calls `stop_all()` |
| `master_node` | a started server `M0` |
| `satellite_node` | satellite `S0`, connected to `master_node`, with no `allowed_types` |
| `admin_satellite` | admin satellite `S_ADMIN`, with no `allowed_types` |
| `restricted_satellite` | satellite `S_RESTRICTED` that can send `recognizer_loop:utterance` only, with no escalate or propagate |

hivemind-core denies each bus message of `satellite_node` and `admin_satellite`, because their
list is empty. To inject a message, add your own satellite to `topology` with `allowed_types`,
then call `start_all()`.

## Templates

The [`templates/`](https://github.com/JarbasHiveMind/hivescope/tree/dev/templates) directory has
test files to copy into `tests/e2e/` of your repository. The installed package does not contain
them, so copy them from the repository.

| Template | What it tests |
| :--- | :--- |
| `test_template_handshake.py` | the handshake completes, and cipher and encoding agree |
| `test_template_routing.py` | a `BUS` message reaches the server |
| `test_template_acl.py` | a denied type, and a skill blacklist in the session |
| `test_template_binary.py` | an untyped and a typed binary payload |
| `test_template_bridge1.py` | source, destination, session, order and blacklist rules of a bridge |
| `test_template_cascade.py` | a `CASCADE` reaches the server and the other satellites |
| `test_template_ping.py` | a `PING` inside a `PROPAGATE` gets a `PING` back |
| `test_template_query.py` | a `QUERY` reaches the server and an answer comes back |
| `test_template_rendezvous.py` | a `RENDEZVOUS` record at the server, marked `xfail` |
| `test_template_passthrough.py` | a `RENDEZVOUS` message from a satellite is recorded at the server |

In this repository, `tests/test_templates_contract.py` imports each template and runs each test
that is not marked `xfail`.

## XDG isolation

HiveMind keeps an identity, keys and pinned server keys under the XDG config directory. Hivescope
registers the pytest plugin `hivescope_xdg_isolation`, so each pytest session in an environment
with hivescope uses it. The plugin does this:

1. At the start of the session it makes a temporary directory.
2. It points `XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_CACHE_HOME` and `XDG_STATE_HOME` into it.
3. At the end of the session it restores the variables and removes the directory.

The plugin acts after pytest imports the root `conftest.py`. A module that reads an XDG path at
import time can get the real directory. Read such paths inside a fixture or a test.

To use your real directories, set the variable to `1`, `true` or `yes`:

```bash
HIVESCOPE_NO_XDG_ISOLATION=1 pytest
```

---
[← Assert what happened](assertions.md) · [Home](index.md) · [Next →](backends.md)
