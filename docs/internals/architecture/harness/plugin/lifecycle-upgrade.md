# Plugin lifecycle and upgrade compatibility

- Authority: delivery evidence for Coding, Harness and Plugin
- Design status: not-applicable
- Implementation status: implemented for ARD-025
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

## G3 and G4

The implementation changes five existing modules. Plugin management
owns the locked read scope and projection in ledger.py (b619fc1b7).
Session owns routing, reobservation and lease release. Journal lookup
handles the generic seal and conditional guard (84014dbc0 and 5f8f8d77c).
There is no new root module, extension surface or dependency on Coding.
The existing CLI entry, Product selection and continuation eligibility
are unchanged. No persisted format, workflow, test route or gate changed.

### Linux owner replay

The [manual owner probe](../../../../../scripts/arch/plugin_admission_replay.py)
counts successful checkpoint calls separately from preparation requests.
The eight-cycle fixture gives these results through lease close.

| First request | Desired replays | Desired commits | Instance pages |
| --- | ---: | ---: | ---: |
| All private admission indexes absent | 1 | 1 | 1 |
| Missing management seal, touched management journal, or replaced journal with restored mtime | 1 | 0 | 0 |
| Incomplete instance import | 1 | 0 | 1 |
| Changed Desired source | 1 | 1 | 0 |
| Changed migration, security or reservation control | 0 | 0 | 0 |
| Current source missing alias, origin or both markers on demand | 1 | 1 | 0 |
| Fully prepared | 0 | 0 | 0 |

Two subsequent opens did no tracked work in each case. Healthy automatic
observation with older controls and no migration opened one read-only
database. Tied or newer controls can require additional exact observations.
A completed competing repair skipped construction. A held lock, missing
instance during recheck, corrupt Desired or intervening fence withheld
selection. After deletion of a prior migration primary, isolated, combined
and late faults preserved database bytes and did not regenerate a lost seal.
Nested scopes, inherited contexts, a separate thread, strict capture, source
changes, writes and partial-tail repair exercised the reuse boundary.

### CLI and rollback

The [offline CLI replay](../../../../../scripts/arch/plugin_upgrade_cli.py)
uses separate processes and the Coding CLI application with terminal streams.
Only the TUI runner and legacy route choice are injected. The runner inspects
the actual agent tool list and executes a local read. The old build at
9061c2706 creates the workspace and persists a message. With disposable
projections removed before each cold operation, direct ID restore, file
restore and a new conversation expose the same 14 tools. Each performs one management
replay, one Desired replay and commit and one instance page before the
runner. Tool preparation, read and close add none. Warm equals-form restore,
warm new conversation and return to the old build perform zero tracked
work. Restore checks the original conversation ID and message. No live model,
network, visual rendering or platform timing claim is involved.

The agent received `bash`, `close_agent`, `edit`, `find`, `get_agent_result`,
`grep`, `interrupt_agent`, `list_agents`, `ls`, `read`, `send_message`,
`spawn_agent`, `wait_agent` and `write`. The plugin startup notice field
was empty on all eight launches. Only `read` was executed. The isolated
test deliberately selects the retained legacy factory path. This does
not establish global notice deduplication on failure or safe independent
operation when shared authority cannot be verified.

A separate empty workspace under each build initializes revisions 0, 1
and 2 once each. Both perform 11 Desired read calls and three management
reads across bootstrap mutations. These are not the unchanged pre-fence
recovery workload. Keep this separate when comparing future changes.

### Reproduction and remaining limits

Use the managed non-live pytest wrapper with the worktree source, repository
and tests/coding on PYTHONPATH. Pass the two manual probe files explicitly.
Set PLUGIN_BASELINE_SRC to the previous checkout's src for the CLI replay.
Keep each invocation's existing private runtime namespace. The owner probe
exercises Linux private indexes. Reverting code needs no data deletion.

The full primary prefix can still require validation when no independent
proof survives. A clock rollback or a change after observation may cause
the authoritative reader to refuse startup. The work does not independently
authorize a subset of plugins after loss of shared proof or establish a
latency bound on other platforms. Keep those broader questions in #1051
and #1049 open. There is no remaining implementation delta for ARD-025.

### Validation record

Local Linux checks used the managed non-live wrapper and disk-backed
runtime. Counts below are per selection and overlap.

- 225 Plugin management, lifecycle and workspace compatibility cases.
- 62 admission and current-restore cases during implementation, then
  55 final admission cases including the 26 manual owner cases.
- 41 security, lease close, retirement, GC and projection cases.
- 55 import and journal cost cases, including a million unrelated receipt
  rows, management append and replacement between pages.
- One CLI replay covering the eight separate processes above.
- Ruff on changed Python, mypy on the five source modules, nine document
  invariants and the current package dependency graph check.

The first expanded paging run had nine failures also reproduced on
9061c2706. After extraction in 93be98f79 the existing manual probes
intercepted wrappers that the import loop no longer called. Redirecting
the probes to PluginInstanceIndexProjection restored interleaving,
revocation, replacement and per-page read measurements. The existing
expectations and PR routes are unchanged.
