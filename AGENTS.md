# AGENTS.md: hivescope

Hivescope is a pytest library for end-to-end tests of HiveMind. It runs hivemind-core servers,
relays and satellites in one process. The tests of other repositories import it.

## Map

| Path | Content |
| :--- | :--- |
| `hivescope/topology.py`, `scenarios.py` | the builder, the relay node, the preset topologies |
| `hivescope/node.py` | `MasterNode`, `SatelliteNode`, the in-process client shim, the delivery pump |
| `hivescope/assertions.py`, `recorder.py` | the assertion helpers and the message records |
| `hivescope/link.py`, `raw.py`, `clock.py` | frame faults, peers that break a rule, a clock that a test moves |
| `hivescope/database.py`, `utils.py` | the in-memory client database, the test identities |
| `hivescope/plugins/` | the agent, binary and network protocols |
| `hivescope/pytest_fixtures.py`, `xdg_isolation.py` | the fixtures and the `pytest11` plugin |
| `hivescope/topology_plot.py` | topology pictures (`plot` extra) |
| `templates/` | tests that users copy, not part of the installed package |
| `tests/` | the tests of this repository |
| `docs/` | the pages. `docs/index.md` gives the order |

## Set up and test

```bash
uv venv
uv pip install --python .venv/bin/python --prerelease=allow -e ".[plot,test]"
.venv/bin/pytest tests -q      # .github/workflows/build-tests.yml
ruff check                     # .github/workflows/lint.yml
python3 docs/check_examples.py
```

The `test` extra is necessary: `pyproject.toml` sets `--strict-config` and a 30 second timeout.
The `ovos` extra is for `OvoscopeAgentProtocol`.

## Rules that the tests enforce

- `tests/test_docs_faults.py` runs each Python block of `docs/faults.md`. The page has exactly
  seven blocks.
- `tests/test_templates_contract.py` imports each file in `templates/` and runs each test that is
  not marked `xfail`. It needs at least ten templates.
- `tests/test_shim_surface.py` lists the attributes that `InProcessHiveShim` must have.
- `tests/test_database_contract.py` compares `InMemoryClientDatabase` with the SQLite database
  plugin. Each case runs on both databases with one expected result. Never give a case a
  different result for each database.
- `tests/conftest.py` prints a warning when an `xfail` test passes. Then remove the marker.

## Rules that the code and the pages rely on

- `InProcessHiveShim`, `InMemoryClientDatabase` and `LoopbackNetworkProtocol` stand in for real
  objects. When hivemind-core or hivemind-websocket-client reads another field, add it here.
- A record with direction `in` exists before the policy chain runs. A test of a denial asserts the
  `hive.policy.denied` answer. A `bus_inject` record proves an emit on the agent bus.
- A change to the handshake or the framing keeps `Link`, `RawClient`, `RawServer` and `FakeClock`
  in step with `docs/faults.md`.
- `docs/check_examples.py` compares the tables of the pages with the source. CI does not run it.
  Run it after a change to a helper, a preset, a fixture, a template or a `connect()` argument.
- The release workflow writes `hivescope/version.py`. Do not edit it.
