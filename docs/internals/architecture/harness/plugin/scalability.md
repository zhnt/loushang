# Plugin admission and lifecycle scalability

- Authority: delivery and verification record for Harness Plugin and Coding
- Design status: not-applicable
- Implementation status: implemented
- Method: e3eee9793c5eb572191bbf88a777b464b7eeb649

## Phase 3A baseline

Use [the manual scalability probe](../../../../../scripts/arch/plugin_scalability.py)
via the managed non-live wrapper outside PR routes. At 68d704bb9, lose only
the instance seal in a pre-fence Linux workspace, then automatically prepare,
acquire a local lease and close. Cap each import page at one record to expose
the cost of pagination independently of machine timing. Each disable and
enable pair is followed by acquisition of the new revision. Each fixture
also contains an initial cycle.

| Disable and enable pairs | Additional closed sessions | Import pages | Historical selection lookups | Warm pages and lookups |
| --- | ---: | ---: | ---: | ---: |
| 0 | 4 | 11 | 32 | 0 |
| 0 | 32 | 67 | 200 | 0 |
| 4 | 32 | 83 | 824 | 0 |

The continuous import already keeps the Desired capture and control state
across matching pages. Each page still validates every prior activation
and direct host against Desired, and traverses direct hosts again during
cleanup. This compounds cost as both histories grow. These are in-memory
validation calls, distinct from journal reads or index rebuilds.
The [earlier CLI replay](lifecycle-upgrade.md#cli-and-rollback) separates
first tool and close and remains a regression obligation.

## 3A architecture acceptance

Independent reviews at dec4b1ac52fd7366db32c32a3486a999766822f2 passed.
Responsibility (scale_resp) required separate cleanup cost evidence and
detaching speculative state before mutation. Cohesion and dependencies
(scale_edges) required the locked loop as well as import across locks and
retention of concrete writer checks. Compatibility (scale_compat) required
separate failure injections for commit and seal, old reader and revocation
checks. Codex accepts [the refinement](admission-scaling.md) as delegated
Harness Plugin maintainer. The pending delta is repeated activation,
direct host and cleanup work on continuous import.

## 3A detailed acceptance

Independent reviews at 46e8aa097d52d098a99d58c7bbd1dc362a54a913 passed.
Responsibility (scale_resp) checked first-page validation on both paths.
Dependencies (scale_edges) confirmed a two-property read-only Protocol
and no reverse ledger import. Compatibility (scale_compat) traced six
event kinds and required cross-page, commit, seal and old reader tests.
No blockers remained. Codex accepts [the page design](instance-page-design.md)
as delegated Harness Plugin maintainer.

## Phase 3B baseline

A disposable CLI workspace enabled the optional Coding LSP provider at
startup. With the pre-fence route selected and its published LSP revision
directory removed, startup failed before tool publication with a revision
replay error. Restoring the package in place is preferable to recopying
mutable checkout content. The required base revision and its admission
evidence are distinct from this missing artifact. This is a provider-local
fault, unlike loss of a shared revocation proof.

## 3B architecture acceptance

Three independent reviews at fe5e4f5718ea46dcc25e37909b079d3d412a4ec3
passed. Responsibility (scale_resp) assigned missing artifact classification
to Resources, with admission under management locks. Dependencies
(scale_edges) required exact binding ID checks and an ID-only signal.
Compatibility (scale_compat) required isolating only actual missing roots,
rechecking selection, activation and both revocation channels, retaining
cleanup and refusing uncertain evidence. Carry these checks into detail.
Codex accepts [ARD-026](../../decisions/accepted/ARD-026-optional-revision-isolation.md)
as delegated Coding and Harness maintainer including Resources.

## Phase 3A implementation

At a221fb8f9 the three fixtures imported the same 11, 67 and 83 pages.
Historical selection lookups fell from 32, 200 and 824 to 12, 68 and 88
respectively. Continued pages performed no full family sweeps. Warm opens
imported zero pages. Six manual cases passed, including retries after SQL
commit and seal failures. The [process upgrade probe](../../../../../scripts/arch/plugin_upgrade_cli.py)
also passed with the prior reader finishing a partial current page sequence,
restoring the same transcript and executing read. No store migration.

## 3B component acceptance

Independent reviews of 38347a56a69b70971e4739821d22eed4bef025a1 passed.
Responsibility (scale_resp) required retaining failed cleanup custody.
Dependencies (scale_edges) confirmed the narrow verification Protocol.
Compatibility (scale_compat) required rejecting stale indexed evidence
without opportunistic replay and distinguishing descendant failures.
No outstanding blockers. Codex accepts [the design](optional-revision-design.md)
as delegated Coding and Harness maintainer.

## Phase 3B implementation

The two-process-version CLI fixture with LSP mounted passed installation,
new and direct ID launches without its digest directory, restoration and
rollback. The new and restored sessions ran read with 14 and 16 tools
respectively. Exactly one ID-only diagnostic per omission, no startup
notice, no historical import or Desired checkpoint at warm start, first
use or close. Removing the base revision still rejected startup. The
manual scalability and replay probes plus Resource revision tests passed
66 cases including stale evidence, both revocation routes, reservation,
changed selection, binding mismatch, child loss and failed empty-group
cleanup with retry. The ordinary pre-fence Linux CLI route was selected
explicitly in a disposable home. No live provider or Product rollout.

## Phase 3C baseline

The manual CLI fixture attributed Desired replay calls to the migration
coordinator's captures, management validation, command preconditions,
commit and instance admission. A fresh base at 68d704bb9 made 11 calls to
the Desired loader. Base plus eager LSP made 21, including five at revision
zero (empty source), four committing commands, and two ordinary reads
between each pair of install and enable validation and commit that could
reuse an existing capture. Desired checkpoint revisions were 0 through 4
exactly once. Repeated loader calls and duplicate checkpoint writes are
separate measurements.

## Phase 3C acceptance

The architecture and component design each received independent reviews
of 63eca8639816a4f56cdeed2d9627fafb8404d7bc. All passed.

- [Architecture](migration-cost.md). Responsibility (scale_resp) verified
  the assembly boundary. Dependencies (scale_edges) verified unchanged
  interfaces and maintenance isolation. Compatibility (scale_compat)
  confirmed the cost estimate describes Desired events scanned, excluding
  sorting, concurrent growth and the independent management and runtime work.
- [Component](migration-read-design.md). Responsibility checked the
  installed continuity caller, dependencies checked all three migration
  sites and the existing Protocol, compatibility checked independent writes,
  scope teardown and repair invalidation. Exercise retry, current receipts,
  cold and warm starts, rollback and exact maintenance probes.

No outstanding blockers. Codex accepts each as delegated Harness Plugin
maintainer. No change to the shared authority or delivery gates.

## Phase 3C implementation and reproduction

Managed assembly now scopes the existing Desired reader to one migration
on the interactive projection route. The interruption probe passed on
both interactive and ordinary paths. After install, a refused enable
left the disabled selection intact, cleared inherited read state, and
retried with exactly one install and one enable transition.

Local non-live verification uses the existing managed test entry point.
Run the scalability and admission replay modules under scripts/arch with
tests/coding on the import path. Run plugin_upgrade_cli.py with
PLUGIN_BASELINE_SRC pointing to the previous checkout's src at 663e71894.
It counts calls through close and checks checkpoint order and the number
of independently committed mutations. For retirement and GC use the
existing tests/coding/probe_session_lifecycle_cost.py cases for offline
retirement, retry, large unrelated histories, Session GC and reservation
races. See the delivery PR for final run results. No CI route additions.
