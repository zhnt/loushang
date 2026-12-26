# Team distribution review and delivery

- Authority: 6A review and delivery evidence
- Design status: not-applicable
- Implementation status: implemented
- Method: e3eee9793c5eb572191bbf88a777b464b7eeb649

Three independent isolated reviews passed [architecture, components and
detail](team-design.md) at f752b2c45911ca58fd20d53322f32c3aabb5c078.

- team_owner traced the request through _plugin_center to stable catalog
  capture. Ensure DNS cleanup cannot extend user waits and publish offline.
- team_edges checked SDK dependency direction, callable ports and single
  versus plural facts. Test exact round trips and read counts.
- team_compat checked ARD-008, 032 and source replay. Document same-name
  restrictions and test offline rollback, stale custody and changed indexes.

Codex rechecked the thread boundary, canonical filename, inspection fields
and source matching rule. Accept all verification recommendations.
No blockers or design revisions. Accepted by Codex as delegated Harness,
Coding and Plugin maintainer on 2026-12-26 before implementation.

## Current implementation and verification

The [team command](../../../../../src/loushang/harness/cli/_discovery/team/__init__.py)
uses the shared comparison and the same pinned Product callable. Its type
lives in discovery contracts to avoid a typing import back to the dispatcher.
The discovery graph including deferred and typing imports has no cycles.
The [operator guide](plugin-authoring-guide.md) and
[support matrix](plugin-support-matrix.md) record the hosting procedure,
credential boundary and explicit limits.

Nine opt-in [team](../../../../../tests/coding/probe_team.py) and local
distribution cases passed on Linux. A loopback TLS service with test CA
verified anonymous and bearer access, one index and management comparison
per query, one index plus one artifact per submission, held and fresh
compound commands, and rollback after endpoint removal. Also verified
single release round trip, index-last publication, metadata and body
replacement, stale pin, denial, no redirect, transfer limits, truncation,
DNS and response stalls, offline failure and stale staging. The operator
controls server deployment and access policy. No public publishing,
publisher identity, transparency or automatic refresh in this stage.
