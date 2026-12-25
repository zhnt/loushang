# Plugin lifecycle and upgrade compatibility

- Authority: delivery evidence for Coding, Harness and Plugin
- Design status: not-applicable
- Implementation status: in progress
- Method: e3eee9793c5eb572191bbf88a777b464b7eeb649

## G0 observations

[Issue 1051](https://github.com/zhnt/loushang/issues/1051) and
[issue 1049](https://github.com/zhnt/loushang/issues/1049) overlap on first
use of a pre-fence workspace. Commit 599656b74 separated maintenance and
indexed interactive paths. Commit cc2efe3ce introduced automatic recovery.
Preserve existing private checkpoints, verified growth, per-page controls,
indexed activation, local ownership and release checks. The package store
after the Product fence has a different authority and recovery path.

The [manual replay](../../../../../scripts/arch/plugin_admission_replay.py)
exercises the Linux pre-fence owner path on the a581cc512 Product tree with
eight acquisition and release cycles. The measurement covers preflight,
conditional recovery, lifecycle construction, installation origin lookup,
local acquisition and close. It does not measure UI latency.

| First request | Desired history replays | Desired checkpoint writes | Instance pages staged |
| --- | ---: | ---: | ---: |
| No private admission directory | 4 | 2 | 1 |
| Only management seal missing | 2 | 1 | 0 |
| One partial instance page | 2 | 1 | 1 |
| Prepared without installation origins | 1 | 1 | 0 |

The next two requests did none of these operations. A separate control
kept the sealed management database but changed its journal timestamp.
The initial seal-only probe passed and locked acquisition then raised
AdmissionCheckpointChanged. This reproduces a concrete stale-input path.
It does not establish the original reporter's exact cause.

The Desired ledger builds selection and aliases on one request, then
replays the same source to add origins. Management validation and instance
source capture each need exact Desired transitions too. A call to prepare
is not itself a rebuild. Count history reads, staged pages and committed
projection writes separately. The instance journal is shared by plugins.
Missing all proof for that journal cannot certify absence of a revocation
by inspecting selected rows alone.

## G1 acceptance

Three independent read-only reviews of b72fcc054af4c7aeba99c2f9831fde6dd51b05c3
found no blocker. Responsibility (upgrade_owner) required scope before
construction, fence recheck and separation of continuation identity.
Cohesion and dependencies (upgrade_edges) required exact ledger and gate,
separate strict reads, both revision markers and no proxy at instance import.
Compatibility and recovery (upgrade_compat) required source replacement,
lease release, real CLI restore and late-change refusal checks. Carry those
checks into detailed design and execution. Codex as delegated Harness and
Coding maintainer accepts [ARD-025](../../decisions/accepted/ARD-025-plugin-upgrade-admission.md)
for this pre-fence path. This adds a reuse constraint within ARD-008 and
does not displace continuation, Product migration or GC contracts.

## G2 acceptance

Independent reviews of 730a783701d52b80b1eb52cc89ec42a661228e41
found no design blocker. Responsibility (upgrade_owner) traced management
recovery inside assembly and required rearming guards after the inner scope.
Dependencies (upgrade_edges) verified the seven-property Protocol and
ledger ownership, requiring isolation of nested, inherited and threaded
reads. Compatibility (upgrade_compat) confirmed the direct restore route
and required tests for missing instance during repair, fence races, strict
reads, old revision markers and previous reader rollback. These are execution
checks. Codex as delegated Harness and Coding maintainer accepts the
[component design](upgrade-admission-design.md) within ARD-025.

## G2 observation revisions

The initial implementation opened two SQLite databases during automatic
observation on a healthy workspace with no migration journal. The standalone
probe still opened one. Independent review of 06802d4aaef6c6f24c3ff712b7e1ecc23afdc3eb
accepted the narrow seal shortcut for that absence. Responsibility
(upgrade_owner) raised a combined-fault check. Dependencies (upgrade_edges)
and compatibility (upgrade_compat) blocked acceptance because earlier
projection loss could cause unguarded automatic repair to replace deleted
migration evidence with an empty history. No implementation of that draft.

All three independently reviewed 47269bf6c4a3e09c97b06dbf72713368a2a8e536.
Responsibility confirmed the exact maintenance report covers early exits.
Dependencies confirmed Session selects a canonical path with a generic
Journal guard. Compatibility verified that single-source migration has no
dependency-only bypass. All closed the blocker, requiring deletion, late
loss, empty binding and scope expiry checks. Codex as delegated Harness and
Coding maintainer accepts revision 3 within unchanged ARD-025.
