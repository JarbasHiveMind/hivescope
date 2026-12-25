# Hivescope pages

<!-- agent-hint
covers: the reading order of the hivescope pages
source: hivescope/
generated: no
verify: python3 docs/check_examples.py
see: ../README.md
-->

Test what a HiveMind mesh does with a message, in one pytest process. The
[README](../README.md) has the install line and a first test.

| Page | What you get there |
| :--- | :--- |
| [Build a topology](topologies.md) | servers, satellites and relays, their permissions, the preset topologies |
| [Assert what happened](assertions.md) | the records of each node, the denial signal, every assertion helper |
| [Use hivescope with pytest](pytest.md) | the fixtures, the templates to copy, the XDG isolation |
| [Agents, skills and real clients](backends.md) | the fake agent bus, real skills, a real WebSocket |
| [Faults, broken peers and time](faults.md) | lost and changed frames, peers that break a rule, a clock that you move |
