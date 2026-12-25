# Changelog

## [0.10.0a2](https://github.com/JarbasHiveMind/hivescope/tree/0.10.0a2) (2026-12-25)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.10.0a1...0.10.0a2)

**Merged pull requests:**

- docs: rewrite the README and add a docs folder [\#106](https://github.com/JarbasHiveMind/hivescope/pull/106) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.10.0a1](https://github.com/JarbasHiveMind/hivescope/tree/0.10.0a1) (2026-12-24)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.9.1a1...0.10.0a1)

**Merged pull requests:**

- feat: add edit\_client and touch\_client to the in-memory database [\#104](https://github.com/JarbasHiveMind/hivescope/pull/104) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.9.1a1](https://github.com/JarbasHiveMind/hivescope/tree/0.9.1a1) (2026-12-23)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.9.0a1...0.9.1a1)

**Merged pull requests:**

- fix: record bus\_inject when the message reaches the agent bus [\#102](https://github.com/JarbasHiveMind/hivescope/pull/102) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.9.0a1](https://github.com/JarbasHiveMind/hivescope/tree/0.9.0a1) (2026-12-23)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.8.14a1...0.9.0a1)

**Merged pull requests:**

- feat: links with frame faults, raw peers and a fake clock [\#100](https://github.com/JarbasHiveMind/hivescope/pull/100) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.8.14a1](https://github.com/JarbasHiveMind/hivescope/tree/0.8.14a1) (2026-11-27)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.8.13a1...0.8.14a1)

**Merged pull requests:**

- fix: relay forwards downstream BUS messages to its master [\#96](https://github.com/JarbasHiveMind/hivescope/pull/96) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.8.13a1](https://github.com/JarbasHiveMind/hivescope/tree/0.8.13a1) (2026-11-27)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.8.12a1...0.8.13a1)

**Merged pull requests:**

- fix\(tests\): give test client identities an app\_name [\#97](https://github.com/JarbasHiveMind/hivescope/pull/97) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.8.12a1](https://github.com/JarbasHiveMind/hivescope/tree/0.8.12a1) (2026-11-27)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.8.11a1...0.8.12a1)

**Merged pull requests:**

- fix\(tests\): the flood cell gets its own cap, and the cap gets its plugin [\#85](https://github.com/JarbasHiveMind/hivescope/pull/85) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.8.11a1](https://github.com/JarbasHiveMind/hivescope/tree/0.8.11a1) (2026-11-13)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.8.10a1...0.8.11a1)

**Merged pull requests:**

- fix: decode a connection's frames in the order they were sent [\#92](https://github.com/JarbasHiveMind/hivescope/pull/92) ([JarbasAl](https://github.com/JarbasAl))

## [0.8.10a1](https://github.com/JarbasHiveMind/hivescope/tree/0.8.10a1) (2026-11-13)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.8.9a1...0.8.10a1)

**Merged pull requests:**

- fix: the loopback hub refuses a key with 1008, as the binding does [\#83](https://github.com/JarbasHiveMind/hivescope/pull/83) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.8.9a1](https://github.com/JarbasHiveMind/hivescope/tree/0.8.9a1) (2026-11-13)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.8.8a1...0.8.9a1)

**Merged pull requests:**

- fix: a request is never relayed to a peer, whatever its destination says [\#88](https://github.com/JarbasHiveMind/hivescope/pull/88) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.8.8a1](https://github.com/JarbasHiveMind/hivescope/tree/0.8.8a1) (2026-10-02)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.8.7a2...0.8.8a1)

**Merged pull requests:**

- fix\(node\): a satellite can reconnect, and its KKpsk0 session carries traffic [\#84](https://github.com/JarbasHiveMind/hivescope/pull/84) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.8.7a2](https://github.com/JarbasHiveMind/hivescope/tree/0.8.7a2) (2026-09-26)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.8.7a1...0.8.7a2)

**Merged pull requests:**

- test: build the bare-query frame without the Message branch [\#86](https://github.com/JarbasHiveMind/hivescope/pull/86) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.8.7a1](https://github.com/JarbasHiveMind/hivescope/tree/0.8.7a1) (2026-09-16)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.8.6a1...0.8.7a1)

**Merged pull requests:**

- fix: shut the listener down in stop\_all [\#81](https://github.com/JarbasHiveMind/hivescope/pull/81) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.8.6a1](https://github.com/JarbasHiveMind/hivescope/tree/0.8.6a1) (2026-09-13)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.8.5a2...0.8.6a1)

**Merged pull requests:**

- fix: expose the access key on InProcessHiveShim [\#79](https://github.com/JarbasHiveMind/hivescope/pull/79) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [0.8.5a2](https://github.com/JarbasHiveMind/hivescope/tree/0.8.5a2) (2026-09-10)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.8.5a1...0.8.5a2)

**Merged pull requests:**

- test: QUERY and CASCADE routing are implemented, so the tests assert them [\#74](https://github.com/JarbasHiveMind/hivescope/pull/74) ([JarbasAl](https://github.com/JarbasAl))

## [0.8.5a1](https://github.com/JarbasHiveMind/hivescope/tree/0.8.5a1) (2026-09-09)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.8.4a3...0.8.5a1)

**Merged pull requests:**

- fix: route a direct connection send through the delivery pump [\#73](https://github.com/JarbasHiveMind/hivescope/pull/73) ([JarbasAl](https://github.com/JarbasAl))

## [0.8.4a3](https://github.com/JarbasHiveMind/hivescope/tree/0.8.4a3) (2026-09-09)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.8.4a2...0.8.4a3)

**Merged pull requests:**

- ci: install the plot extra by its name in the coverage job [\#75](https://github.com/JarbasHiveMind/hivescope/pull/75) ([JarbasAl](https://github.com/JarbasAl))

## [0.8.4a2](https://github.com/JarbasHiveMind/hivescope/tree/0.8.4a2) (2026-09-04)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.8.4a1...0.8.4a2)

**Merged pull requests:**

- refactor: drop the dead crypto\_key from InMemoryClientDatabase [\#71](https://github.com/JarbasHiveMind/hivescope/pull/71) ([JarbasAl](https://github.com/JarbasAl))

## [0.8.4a1](https://github.com/JarbasHiveMind/hivescope/tree/0.8.4a1) (2026-09-04)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.8.3a1...0.8.4a1)

**Merged pull requests:**

- fix: deliver in-process shim messages non-reentrantly so a send cannot re-enter the Noise send lock [\#69](https://github.com/JarbasHiveMind/hivescope/pull/69) ([JarbasAl](https://github.com/JarbasAl))

## [0.8.3a1](https://github.com/JarbasHiveMind/hivescope/tree/0.8.3a1) (2026-09-04)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.8.2a1...0.8.3a1)

**Merged pull requests:**

- fix: allow hivemind-core 5.x [\#67](https://github.com/JarbasHiveMind/hivescope/pull/67) ([JarbasAl](https://github.com/JarbasAl))

## [0.8.2a1](https://github.com/JarbasHiveMind/hivescope/tree/0.8.2a1) (2026-09-03)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.8.1a1...0.8.2a1)

**Merged pull requests:**

- fix: v3-Noise-only compat — stop forwarding removed core kwargs \(companion to hivemind-core \#309\) [\#65](https://github.com/JarbasHiveMind/hivescope/pull/65) ([JarbasAl](https://github.com/JarbasAl))

## [0.8.1a1](https://github.com/JarbasHiveMind/hivescope/tree/0.8.1a1) (2026-09-01)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.8.0a1...0.8.1a1)

**Merged pull requests:**

- fix: accept an optional close code in disconnect callbacks [\#63](https://github.com/JarbasHiveMind/hivescope/pull/63) ([JarbasAl](https://github.com/JarbasAl))

## [0.8.0a1](https://github.com/JarbasHiveMind/hivescope/tree/0.8.0a1) (2026-09-01)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.7.2a1...0.8.0a1)

**Merged pull requests:**

- feat: NAT-aware session assertions for the shipped session model [\#61](https://github.com/JarbasHiveMind/hivescope/pull/61) ([JarbasAl](https://github.com/JarbasAl))

## [0.7.2a1](https://github.com/JarbasHiveMind/hivescope/tree/0.7.2a1) (2026-08-15)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.7.1a2...0.7.2a1)

**Merged pull requests:**

- Update dependency cryptography to v50 [\#40](https://github.com/JarbasHiveMind/hivescope/pull/40) ([renovate[bot]](https://github.com/apps/renovate))

## [0.7.1a2](https://github.com/JarbasHiveMind/hivescope/tree/0.7.1a2) (2026-08-15)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.7.1a1...0.7.1a2)

**Merged pull requests:**

- docs: add AGENTS.md with per-repo agent conventions [\#58](https://github.com/JarbasHiveMind/hivescope/pull/58) ([JarbasAl](https://github.com/JarbasAl))

## [0.7.1a1](https://github.com/JarbasHiveMind/hivescope/tree/0.7.1a1) (2026-08-13)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.7.0a1...0.7.1a1)

**Merged pull requests:**

- fix: the client shim reports the link password [\#56](https://github.com/JarbasHiveMind/hivescope/pull/56) ([JarbasAl](https://github.com/JarbasAl))

## [0.7.0a1](https://github.com/JarbasHiveMind/hivescope/tree/0.7.0a1) (2026-08-10)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.6.6a1...0.7.0a1)

**Merged pull requests:**

- docs: QUERY and CASCADE are supported, and fix their templates [\#50](https://github.com/JarbasHiveMind/hivescope/pull/50) ([JarbasAl](https://github.com/JarbasAl))
- feat: forward can\_broadcast onto the client connection [\#30](https://github.com/JarbasHiveMind/hivescope/pull/30) ([JarbasAl](https://github.com/JarbasAl))

## [0.6.6a1](https://github.com/JarbasHiveMind/hivescope/tree/0.6.6a1) (2026-08-10)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.6.5a3...0.6.6a1)

**Merged pull requests:**

- fix: a forwarded BROADCAST keeps its envelope, so assert through it [\#53](https://github.com/JarbasHiveMind/hivescope/pull/53) ([JarbasAl](https://github.com/JarbasAl))

## [0.6.5a3](https://github.com/JarbasHiveMind/hivescope/tree/0.6.5a3) (2026-08-03)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.6.5a2...0.6.5a3)

**Merged pull requests:**

- refactor: replace assert\_thirdparty\_passed with type-neutral passthrough assertion [\#51](https://github.com/JarbasHiveMind/hivescope/pull/51) ([JarbasAl](https://github.com/JarbasAl))

## [0.6.5a2](https://github.com/JarbasHiveMind/hivescope/tree/0.6.5a2) (2026-08-02)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.6.5a1...0.6.5a2)

**Merged pull requests:**

- chore: relicense to Apache-2.0 \(no AGPL\) [\#48](https://github.com/JarbasHiveMind/hivescope/pull/48) ([JarbasAl](https://github.com/JarbasAl))

## [0.6.5a1](https://github.com/JarbasHiveMind/hivescope/tree/0.6.5a1) (2026-07-31)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.6.4a1...0.6.5a1)

**Merged pull requests:**

- fix: plot\_hive\_mapper crashes on any populated hive \(NodeInfo has no rtt\_ms\) [\#46](https://github.com/JarbasHiveMind/hivescope/pull/46) ([JarbasAl](https://github.com/JarbasAl))

## [0.6.4a1](https://github.com/JarbasHiveMind/hivescope/tree/0.6.4a1) (2026-07-31)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.6.3a1...0.6.4a1)

**Merged pull requests:**

- fix: a failed loopback run\(\) marks the instance broken [\#44](https://github.com/JarbasHiveMind/hivescope/pull/44) ([JarbasAl](https://github.com/JarbasAl))

## [0.6.3a1](https://github.com/JarbasHiveMind/hivescope/tree/0.6.3a1) (2026-07-31)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.6.2a1...0.6.3a1)

**Merged pull requests:**

- fix: Han audit round 3 — loopback floor isolation, ping correlation, doc corrections [\#42](https://github.com/JarbasHiveMind/hivescope/pull/42) ([JarbasAl](https://github.com/JarbasAl))

## [0.6.2a1](https://github.com/JarbasHiveMind/hivescope/tree/0.6.2a1) (2026-07-31)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.6.1a3...0.6.2a1)

**Merged pull requests:**

- fix: Han audit round 2 — regression fix, template repairs, assertion honesty, agent fidelity [\#37](https://github.com/JarbasHiveMind/hivescope/pull/37) ([JarbasAl](https://github.com/JarbasAl))

## [0.6.1a3](https://github.com/JarbasHiveMind/hivescope/tree/0.6.1a3) (2026-07-31)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.6.1a2...0.6.1a3)

**Merged pull requests:**

- docs: rewrite README in Simplified Technical English [\#38](https://github.com/JarbasHiveMind/hivescope/pull/38) ([JarbasAl](https://github.com/JarbasAl))

## [0.6.1a2](https://github.com/JarbasHiveMind/hivescope/tree/0.6.1a2) (2026-07-31)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.6.1a1...0.6.1a2)

**Merged pull requests:**

- docs: correct API reference and examples to match code \(Han audit round 1\) [\#35](https://github.com/JarbasHiveMind/hivescope/pull/35) ([JarbasAl](https://github.com/JarbasAl))

## [0.6.1a1](https://github.com/JarbasHiveMind/hivescope/tree/0.6.1a1) (2026-07-31)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.6.0a1...0.6.1a1)

**Merged pull requests:**

- fix: Han audit round 1 — concurrency, lifecycle, and assertion correctness [\#33](https://github.com/JarbasHiveMind/hivescope/pull/33) ([JarbasAl](https://github.com/JarbasAl))

## [0.6.0a1](https://github.com/JarbasHiveMind/hivescope/tree/0.6.0a1) (2026-07-16)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.5.2a1...0.6.0a1)

**Merged pull requests:**

- feat: auto-isolate XDG dirs for every pytest session [\#31](https://github.com/JarbasHiveMind/hivescope/pull/31) ([JarbasAl](https://github.com/JarbasAl))

## [0.5.2a1](https://github.com/JarbasHiveMind/hivescope/tree/0.5.2a1) (2026-06-23)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.5.1a1...0.5.2a1)

**Merged pull requests:**

- fix: floor hivemind-core to the 2.x line \(collapse the consumer prerelease cascade\) [\#28](https://github.com/JarbasHiveMind/hivescope/pull/28) ([JarbasAl](https://github.com/JarbasAl))

## [0.5.1a1](https://github.com/JarbasHiveMind/hivescope/tree/0.5.1a1) (2026-06-23)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.5.0a2...0.5.1a1)

**Merged pull requests:**

- fix\(loopback\): drop removed blacklist kwargs \(real-socket handshake hang\) [\#26](https://github.com/JarbasHiveMind/hivescope/pull/26) ([JarbasAl](https://github.com/JarbasAl))

## [0.5.0a2](https://github.com/JarbasHiveMind/hivescope/tree/0.5.0a2) (2026-06-05)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.5.0a1...0.5.0a2)

**Merged pull requests:**

- docs: zero-to-hero README rewrite [\#23](https://github.com/JarbasHiveMind/hivescope/pull/23) ([JarbasAl](https://github.com/JarbasAl))

## [0.5.0a1](https://github.com/JarbasHiveMind/hivescope/tree/0.5.0a1) (2026-06-05)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.4.0a2...0.5.0a1)

**Merged pull requests:**

- feat: TestAgentProtocol.natural\_language\_query [\#21](https://github.com/JarbasHiveMind/hivescope/pull/21) ([JarbasAl](https://github.com/JarbasAl))

## [0.4.0a2](https://github.com/JarbasHiveMind/hivescope/tree/0.4.0a2) (2026-06-05)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.4.0a1...0.4.0a2)

**Merged pull requests:**

- Release 0.4.0a2 [\#20](https://github.com/JarbasHiveMind/hivescope/pull/20) ([github-actions[bot]](https://github.com/apps/github-actions))

## [0.4.0a1](https://github.com/JarbasHiveMind/hivescope/tree/0.4.0a1) (2026-06-05)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.3.0a3...0.4.0a1)

**Merged pull requests:**

- Release 0.4.0a1 [\#19](https://github.com/JarbasHiveMind/hivescope/pull/19) ([github-actions[bot]](https://github.com/apps/github-actions))
- feat: inject a real DB backend into MasterNode \(db=\) [\#18](https://github.com/JarbasHiveMind/hivescope/pull/18) ([JarbasAl](https://github.com/JarbasAl))

## [0.3.0a3](https://github.com/JarbasHiveMind/hivescope/tree/0.3.0a3) (2026-06-05)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.3.0a2...0.3.0a3)

**Merged pull requests:**

- Release 0.3.0a3 [\#17](https://github.com/JarbasHiveMind/hivescope/pull/17) ([github-actions[bot]](https://github.com/apps/github-actions))
- test: XPASS warning + §6 MAY → skip [\#16](https://github.com/JarbasHiveMind/hivescope/pull/16) ([JarbasAl](https://github.com/JarbasAl))

## [0.3.0a2](https://github.com/JarbasHiveMind/hivescope/tree/0.3.0a2) (2026-06-05)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.3.0a1...0.3.0a2)

**Merged pull requests:**

- Release 0.3.0a2 [\#15](https://github.com/JarbasHiveMind/hivescope/pull/15) ([github-actions[bot]](https://github.com/apps/github-actions))

## [0.3.0a1](https://github.com/JarbasHiveMind/hivescope/tree/0.3.0a1) (2026-06-05)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.2.2a2...0.3.0a1)

**Merged pull requests:**

- Release 0.3.0a1 [\#14](https://github.com/JarbasHiveMind/hivescope/pull/14) ([github-actions[bot]](https://github.com/apps/github-actions))
- feat: OVOS-BRIDGE-1 conformance assertions + test suite [\#13](https://github.com/JarbasHiveMind/hivescope/pull/13) ([JarbasAl](https://github.com/JarbasAl))

## [0.2.2a2](https://github.com/JarbasHiveMind/hivescope/tree/0.2.2a2) (2026-06-04)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.2.2a1...0.2.2a2)

**Merged pull requests:**

- Release 0.2.2a2 [\#12](https://github.com/JarbasHiveMind/hivescope/pull/12) ([github-actions[bot]](https://github.com/apps/github-actions))

## [0.2.2a1](https://github.com/JarbasHiveMind/hivescope/tree/0.2.2a1) (2026-06-04)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.2.1a1...0.2.2a1)

**Merged pull requests:**

- Release 0.2.2a1 [\#11](https://github.com/JarbasHiveMind/hivescope/pull/11) ([github-actions[bot]](https://github.com/apps/github-actions))
- fix: dynamic version from version.py + CodeRabbit follow-ups \(PR\#7\) [\#10](https://github.com/JarbasHiveMind/hivescope/pull/10) ([JarbasAl](https://github.com/JarbasAl))

## [0.2.1a1](https://github.com/JarbasHiveMind/hivescope/tree/0.2.1a1) (2026-06-04)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.2.0a2...0.2.1a1)

**Merged pull requests:**

- Release 0.2.1a1 [\#9](https://github.com/JarbasHiveMind/hivescope/pull/9) ([github-actions[bot]](https://github.com/apps/github-actions))
- fix: per-client ACL \(allowed\_types\) now resolves in the harness [\#7](https://github.com/JarbasHiveMind/hivescope/pull/7) ([JarbasAl](https://github.com/JarbasAl))

## [0.2.0a2](https://github.com/JarbasHiveMind/hivescope/tree/0.2.0a2) (2026-06-04)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.2.0a1...0.2.0a2)

**Merged pull requests:**

- Release 0.2.0a2 [\#8](https://github.com/JarbasHiveMind/hivescope/pull/8) ([github-actions[bot]](https://github.com/apps/github-actions))

## [0.2.0a1](https://github.com/JarbasHiveMind/hivescope/tree/0.2.0a1) (2026-06-04)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/0.1.0a2...0.2.0a1)

**Merged pull requests:**

- Release 0.2.0a1 [\#6](https://github.com/JarbasHiveMind/hivescope/pull/6) ([github-actions[bot]](https://github.com/apps/github-actions))
- feat: full protocol-matrix coverage — 14 HiveMessageType helpers + tests [\#5](https://github.com/JarbasHiveMind/hivescope/pull/5) ([JarbasAl](https://github.com/JarbasAl))

## [0.1.0a2](https://github.com/JarbasHiveMind/hivescope/tree/0.1.0a2) (2026-05-13)

[Full Changelog](https://github.com/JarbasHiveMind/hivescope/compare/e212e8727f6cadccfc1711d294cacc70975f6efe...0.1.0a2)



\* *This Changelog was automatically generated by [github_changelog_generator](https://github.com/github-changelog-generator/github-changelog-generator)*
