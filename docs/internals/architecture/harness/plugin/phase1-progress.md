# Plugin SDK independence delivery evidence

- Authority: descriptive evidence for the [Phase 1 goal](phase1-goal.md)
- Source baseline: `5d249b08a` (Product source identical to `d908ba786`)
- Initial Phase 1 implementation verified locally on Linux on 2026-12-24.
- For the current package layout see the [component design](phase1-artifacts-authoring-design.md)
  and [2026-12-25 verification](#artifact-and-authoring-implementation-verification).
  Earlier measurements and import paths describe the revisions tested at each step.

## 1A observations before moving symbols

With repository Python 3.11, run `PYTHONPATH=src python scripts/arch/plugin_sdk_snapshot.py`
using the project environment. Two fresh processes produced identical
[observations](evidence/phase1-v2-sdk.json). The file contains root and
PLC8 exports, call shapes and type aliases, per-file imported symbols,
artifact hashes and CLI validate results. Importing the root alone loaded
218 Harness modules in this environment. The count is diagnostic only.
There were 36 direct Harness import statements across 12 Plugin files.
The script writes only to a temporary directory. Compare symbol identity
within each interpreter as well as call shapes across revisions. Internal
module names in type alias repr may change when canonical values move.

Local managed non-live baseline on Linux with the workspace disk runtime:
`tests/harness/plugin_authoring`, `tests/harness/capabilities/test_component_host.py`,
`tests/harness/capabilities/test_graph_binding.py`, `tests/harness/worker/test_protocol.py`,
`tests/harness/resources/plugins/test_selection_records_v2.py`,
`tests/architecture/test_plugin_lifecycle_plc8_contract.py` and
`tests/architecture/test_plugin_sdk_purity.py`: 220 passed, 3 skipped, 1 failed.
The pre-existing PLC8 managed action source assertion expects two assignments
in agent_product.py. One now resides in session_graph_lifecycle.py. Keep this
visible separately from ABI checks. The three purity skips provide no evidence
of independence. Selection record tests cover stored format only. Full
workspace replay, rollback, and CLI coverage remain pending.

### Supplemental 1A fixtures before extraction

Freeze the unchanged V2 source at `5d249b08a`. The updated snapshot
records the ordered root and PLC8 lists, command long options for all ten
subcommands and exception examples for absent facets, empty IDs and
foreign members. Two fresh executions matched byte for byte.

- `tests/coding/test_plugin_lifecycle.py` cases
  `test_first_party_default_resumes_its_own_crash_interrupted_install`
  and `test_product_package_selection_crosses_session_save_directories`
  passed (2/2). Preserve the exact installed coding.base revision on
  recovery, two transitions through installed_disabled to installed_enabled,
  and consistent selection across session save directories.
- Freeze `tests/coding/test_workspace_storage_compatibility.py` with
  legacy settings and v4 package inputs. Expect read tool availability,
  identical tools on two reopens, preserved transcript prefix, disabled
  Arch selection and no epoch conversion. Preserve composition choice
  and legacy resume results in `tests/coding/test_plugin_p3_composition_choice.py`
  and LSP activation and retirement in
  `tests/coding/lsp/test_plugin_bootstrap_vertical_slice.py`.
- Reuse the same fixtures for 1G. A V2 baseline alone cannot establish
  cross-version compatibility or rollback.

## Runtime design review R1

Three independent GPT-6.3 Astra high reviewers inspected `c2083eb5a`.
Each used a separate context and read the Product contracts and source.
The first revision was blocked.

| Reviewer | Finding | R2 disposition for recheck |
| --- | --- | --- |
| ownership1 | Product approval and selection were conflated with planning. Cleanup lacked handoff. | Separate issuers, Resolver and Planner. Specify ownership before and after create returns. |
| coupling1 | Generic collector erased usable owner identity. Declaration dependencies were implicit. | Preserve a single owner type and method-level lease type. Map temporary and target imports and the host port. |
| compat1 | Incomplete pre-move fixtures and cancellation boundaries. | Supplement 1A, specify publication and activation separately and retain original release diagnostics. |

## 1B design acceptance

Three independent rechecks of `87051b415139b118a14696ad496c83c25b3734c5`
on 2026-12-24 closed all R1 findings. Method revision was clean local
master `0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e`.

- ownership1 confirmed Product issuance, Resolver selection and Planner
  validation, and the transfer of release responsibility at create return.
- coupling1 confirmed the shared owner value and lease-preserving method
  contract, dependency directions and author bridge. Corrected the table
  wording to match the registration contract already specified in R2.
- compat1 confirmed the split cancellation windows, prepared activation
  retry, supplemental fixtures and validation criteria. Preserve the
  closed-scope error before type validation during implementation.

Codex accepts the [runtime design](phase1-runtime-design.md) for 1B under
the delegated Plugin SDK and Harness implementation task. This decision
covers the runtime extraction only. The other stages retain separate
design and delivery obligations.

Before extraction, the combined non-live workspace storage, composition choice, LSP bootstrap vertical slice and capability runtime convergence PR0 run passed all 60 cases in 327.94 seconds.

## 1B extraction observations

- Fresh Python 3.11 processes in PLC8-first, runtime-first, host-first
  and author-first order preserved all six symbol identities, owner and
  requirement identities. A meta path import blocker denied Harness on
  both runtime-first paths. Root Harness load count fell from 218 to 0.
  The host direct-import policy accepted a named PLC8 import and rejected
  the runtime leaf, star and plain module imports without distribution
  grants. A foreign lease was rejected with TypeError on an open scope
  and RuntimeError after commit. RegistrationScope.add retains all checks
  and now preserves the input type, avoiding duplicate validation.
- Snapshot differences were limited to one removed import statement (six
  names), root count and defining modules in factory and disposer alias
  representations. CLI options, export order, errors, package and wheel
  hashes matched. Full SDK independence still requires removing legacy
  authoring and tool dependencies. The generated subsystem graph therefore
  shows edges in both directions during extraction.
- Non-live Linux regression using the 1A core set plus registration,
  capability runtime PR0 and architecture documentation tests passed
  260 cases with one known whole-SDK purity skip. The PLC8 source check
  now counts the original two consumer assignments across their actual
  modules. Import inventories reflect shared leaves and future annotations.
  No new PR route. Ruff passed and mypy reported no issues for 11 affected
  source files. Cross-version rollback remains a 1G obligation.

## 1C review and acceptance

The same three independent reviewers used separate contexts. At `85d707504`
ownership1 confirmed the responsibilities and clarified the actions.json
marker. coupling1 and compat1 blocked on the unresolved return annotation
and the missing link between the host builder and its sealed element type.
All three independently rechecked `7c043386164786f98d9204fe2f4a45e2b33463c5`.
Ownership confirmed that policy stays with the host. Coupling confirmed the
specialized port and single canonical declaration. Compatibility confirmed
the offline type and sealed identity checks. No open design blockers.
Codex accepts the [1C design](phase1-declaration-design.md) for SDK and
Harness implementation on 2026-12-24 under the same delegated scope and
method revision as 1B. Other stages remain separate.

### Declaration verification

At `b85838b57` the remaining direct Harness import count was 16. The
offline decorator annotation resolved to the shared declaration and
specialized port under a Harness import blocker. A mypy assert_type probe
confirmed the host result tuple. Mypy passed 34 implementation files.
Only internal type repr and dependency observations changed in the 1A
comparison. Initial combined regression had 386 passes, one skip and six
failures. Three reflected moved declaration sources. The unchanged baseline
independently reproduced the other three (91 passes): the type-only Worker
consumer in session/_product_composition/worker.py and Session planning in
session_graph_lifecycle.py had not followed the earlier Session extraction.
Update the existing location inventories and retain the same planning count.

## 1D.1 review and acceptance

Independent review of `b85838b57` by ownership1, coupling1 and compat1
confirmed host trust ownership and blocked on pure manifest rule placement
and ambiguous execution of sample entrypoints. All three rechecked
`0dc66bede9005eba3befa3c2a8ccd33182370829` independently and closed the
findings. Protocol owns engine and metadata rules. The approved conformance
path executes module top level only and never calls the resolved symbol.
Codex accepts the [offline package design](phase1-offline-package-design.md)
for 1D.1 under the same delegated scope and method on 2026-12-24.

1D.1 implementation a33916b1b passed mypy (44 files), unchanged 1C
snapshot observations except imports, and old/new/old mixed Skill and
provider exchange including denial and separate module/symbol markers.
439 tests passed, the purity test still skipped pending Wheel removal.
Two inventory failures traced to the same moved PluginManifestParser
definition. Track its new source and rerun with 1D.2.

## 1D.2 review and acceptance

On 2026-12-24 all three independently accepted the [Wheel design](phase1-wheel-design.md)
at 88742989dcc0c82e93fa927f341c06035faef469 under the same method.
Against wheel.py:442–510,519–628 ownership1 confirmed custody stays with
Harness, coupling1 confirmed shared format checks, compat1 confirmed failure
and cleanup ownership. No blockers. Apply their suggestions in implementation
and verification by keeping the host bytes entry guard, returning metadata
paths with content, and checking rejection retention on cleanup failure.
Codex accepts 1D.2 under the delegated scope.

## 1E–1G review and acceptance

On 2026-12-24 ownership1 blocked 9d5b83492 on configuration injection and
post-publication rollback. coupling1 and compat1 accepted with the same
configuration clarification. All three independently accepted
ec29898d4c5f1aa4c17d7b8691b850d42a794847 after checking graph_binding.py
139–165,273–298, component_host.py 644–648, session_graph_lifecycle.py
431–488 and the original Coding definitions against the alias in
sdk/declaration.py. Both blockers closed. The [integration design](phase1-integration-design.md)
supersedes the 1B and 1C spelling change for frozen callers. Codex accepts
the integration and replay plan under the same method and delegation.

## Local implementation checks

Product source at 31ccf0520, existing source inventory and generated package
graph at 3076462dd. Linux, Python 3.11, baseline 5d249b08a. These manual
checks are separate from CI. Use the project interpreter, the managed test
wrapper and non-live selection. For the replay files put the checkout's
absolute src followed by the checkout root on PYTHONPATH. Set
PLUGIN_BASELINE_SRC to the baseline checkout's absolute src for distribution
replay. Each child verifies its import location.

### 1D and SDK isolation

- [Isolation probe](../../../../../scripts/arch/plugin_sdk_isolation.py)
  at 5d737e2a3 passed 55 fresh interpreters with Harness denied. It exercised
  the root map, CLI help and validation, PLC8, every leaf and compatibility
  module, recursively resolved public annotations and type aliases and
  rejected injected absolute, relative, aliased and dynamic dependencies,
  a bad facade map and a nested host type. Stdlib control accepted.
  The generated graph has no outgoing Plugin package edge. Only the host
  imports these contracts from outside the SDK. No direct Harness imports remain.
- Repeated the [snapshot](../../../../../scripts/arch/plugin_sdk_snapshot.py).
  Ordered exports, signatures, CLI options for ten commands, invalid inputs,
  diagnostics, exit status and artifact hashes match the 1A fixture. Root
  Harness load count 218 → 0. Repr changed for the defining modules of
  resource, PluginDefinitionFunction and the PLC8 factory and disposer
  aliases. Host aliases retain identity in either import order.
- Existing managed regression on the 1C set plus safe files, manifests,
  strict JSON, skill actions, Wheel verification, worker native format and
  SDK purity yielded 475 passes and one source-location mismatch. The same
  archive read still occurs once in _verify_archive_content. Moved its
  expected path to offline/wheels/inspection.py. Reran the failed assertion
  successfully in a 44-pass selection. No skips in the 476 core cases.
  Coverage includes duplicate JSON, invalid engine/version combinations,
  confined writes, size limits, conformance permission, RECORD mutations,
  tag mismatch, expansion and clock budgets, receipt and tree custody.
  Separate injections confirmed the legacy bytes entry rejects SDK-only
  limits and quarantine cleanup debt retains the original code and stage.
- Worker protocol cases passed canonical round-trip, bounded length before
  body read, duplicate and noncanonical frame refusal, and cancelled-write
  transport closure. No framing or launch policy change.

### 1E and public providers

- [Manual host replay](../../../../../scripts/arch/plugin_sdk_replay.py)
  at 5d737e2a3 passed all seven cases. Both SHA-pinned V2 guide sources
  and the fresh Definition and async provider ran with empty distribution
  locks through real authorization, bind, echo use and release. The fresh
  disposer received the original object once. Two dependency views gave
  distinct read values, denied write and undeclared access and omitted a
  missing optional dependency. Missing required facets failed planning.
  Retained registration failed after commit.
- Foreign factory results and factory exceptions left no published graph,
  retained committed package locks and never called typed disposal. A
  synthetic COMMITTED transition failure left release with graph cleanup
  after abort, with a single dispose marker. The public reserved operation
  refused an unknown reservation before callbacks and validated inputs
  before description, then sealed the exact expected wire payload.
- Core and focused graph, registration, Python symbol and grant suites
  exercised wrong facets, pending disposal and STARTED failure, stale
  generation, reverse disposal, pre-publication rollback, post-publication
  cancellation, terminal and retryable cleanup, polluted imports, separate
  activation checks and exact-source grants. Authoring cases included
  foreign equal tuples, incomplete or duplicate reservations, forged
  provenance and post-freeze writes.

### 1F and 1G distribution replay

The [workspace fixtures](../../../../../scripts/arch/plugin_sdk_workspace.py)
ran in separate interpreters with verified import roots. The old and restored
distribution was 5d249b08a and the new Product source was 31ccf0520.

- test_round_trip passed. On one persisted workspace the old version wrote
  disabled Arch settings and a user message. The new and restored versions
  loaded that file, preserved the transcript prefix and user message,
  settings bytes, parsed v4 lock and available tools including read. Each
  version produced an identical Skill Wheel and checked the other version's
  artifact. This fixture exercised ordinary workspace compatibility.
- test_sealed_builtins at 838ef16bd passed. Creating independent installations
  initially produced different fingerprints. Matching only the workspace
  path left one discrepancy across nine declarations. Arch includes a
  per-installation, per-Session private directory in the effective inputs.
  The final fixture reopens the original installed workspace **and** persisted
  Session in both subsequent interpreters. All nine full declaration values
  and fingerprints matched across old → new → restored. The original batch
  validator ran before observation. Coding base compiled through documents
  and LSP and Arch supplied live tool owners. Each Session was disposed.
  The checked-in builtin directories are byte-identical to the baseline.
- Linux x86-64 reproducible Worker recipe with no replacement, inert Windows
  AMD64 recipe and the three SDK purity cases passed (5/5). Windows native
  execution was outside this Linux verification. No new PR checks or broader
  triggers. Ruff passed the changed Product modules and manual scripts.
  Mypy with silent followed imports passed the 66-module final extraction
  selection and four manual scripts.

### Local implementation acceptance

The 60 baseline workspace, composition, LSP and convergence cases plus
five Product lifecycle cases passed (65/65). The five cover interrupted
first-party installation, selection across Session save directories,
one shared base/LSP/Arch lease, Arch resume with private cache and
on-demand LSP startup. The architecture documentation suite passed
10/10, including generated dependencies. Author smoke passed seven
cases, including real data selection and model input. One Windows-only
Worker admission smoke skipped on Linux. It provides no native Windows
evidence. An additional broad Product run was interrupted after 66 passes
and one deselection. Its unrelated management, native and GC cases were
not run to completion. Counts across selections overlap.

The local Phase 1 criteria are satisfied for SDK independence, V2 and PLC8
compatibility, Linux Product use and reversal. There was no change to
native Worker execution, distribution format, workspace format or PR gates.
No deployment or merge is implied. If rollout later finds a discrepancy,
restore the previous distribution as one unit or revert 31ccf0520,
a33916b1b, b85838b57 and 8fc07f0e2 in that order with their paired source
inventories and generated facts. Keep settings, installed selections,
private data and transcripts. The same-state distribution replay above
verified the restoration route without deleting user data.

## Offline CLI package review

On 2026-12-25 the user accepted option A on source f5048b645. Three
independent reviews covered the same proposal, SHA-256
`4cf1d85fc2b9dc9deae676b6a587b35140f4a5143c6c70bc230cb1578262ade8`,
under the same component method as Phase 1. All passed without blockers.

- ownership1 traced CLI composition and Wheel callbacks to commands.py
  and cli.py. Move both into [offline.cli](phase1-wheel-design.md).
- coupling1 verified the reverse imports to package, manifest and input
  capture. Keep them and move the composition layer. Import wheel_commands
  directly from commands and follow the four existing source inventories.
- compat1 confirmed the console entry point and the four Harness imports.
  Only __main__ uses the branch-local offline.commands module in the
  repository. External use of that internal path is unknown.

The pre-implementation model removed both package cycles while preserving
the SDK snapshot. No callback or wire protocol change is required.

## Offline CLI implementation verification

Source `bded80528`, compared with `f5048b645` on Linux and Python 3.11.

The offline import graph has 23 modules, 33 explicit internal edges and a
valid topological order. Both the offline and full Plugin package graphs
also sort without cycles. The workspace package metrics script reported
these direct-file counts and degrees within offline only.

| Package | Python lines | Incoming | Outgoing |
| --- | ---: | ---: | ---: |
| offline | 2068 | 3 | 0 |
| offline.cli | 472 | 0 | 3 |
| offline.coding | 381 | 1 | 2 |
| offline.wheels | 1719 | 2 | 1 |

The SDK snapshot matched byte for byte. The root CLI and all ten command
help outputs and exit statuses matched. Importing the four shared objects
through Harness preserved identity without importing command assembly.
Resolving their public annotations exposed a Python 3.11 argparse stub-only
generic. A type-checking alias preserves the generic and resolves to the
concrete argparse class at runtime. All 56 isolated modules and negative
controls passed, as did Ruff and mypy (57 files). The 38 non-live tests
covered SDK authoring, explicit conformance, purity, four existing source
inventories and both offline Worker recipes. No PR gate changed.

## Artifact and authoring component acceptance

On 2026-12-25 the user selected direct evolution to C on f32ee14ff. The
[component design](phase1-artifacts-authoring-design.md) follows the same
method revision as 1D. Three independent reviewers checked 27e13dfcb.
coupling1 confirmed the nominal spec boundary and compat1 confirmed V2
aliases and rollback. ownership1 blocked on report callbacks during static
inspection and scaffold command generation in the resource codec.

All three independently reviewed 2b35808f4713ed9850432654d2fbce96e2727b7f.
ownership1 closed both findings after moving report and scaffold workflows
to authoring. coupling1 confirmed the inward dependencies and named helper
boundary. compat1 confirmed filename, capture and callback ordering and
distinguished standalone validation from the separate build report.
All passed. Codex accepts this revision for implementation. The new mapping
supersedes offline module locations in earlier 1D records.

## Artifact and authoring implementation verification

On 2026-12-25 implementation `eab3a566e` replaced the unpublished offline
package in one move. Revert that commit as a unit to restore the previous
paths and inventories. No workspace migration is required.

- The package metrics scan of 8,963 Plugin lines sorted topologically both
  at depth one and across all 11 package nodes including the root. Within
  Plugin, artifacts (3,386 lines) has two incoming neighbors and depends
  only on protocol. Authoring (1,355 lines) has one incoming neighbor and
  depends on artifacts, protocol and sdk.
- The manual isolation script passed for 62 modules and negative controls.
  Both import orders preserved 56 alias identities in ten Harness modules.
  The SDK snapshot matched f32ee14ff byte for byte. Separate comparisons
  matched CLI help, Skill, Prompt and Theme scaffolds, a Skill Wheel and
  validation reports after normalizing temporary directories.
- 270 focused non-live cases passed across authoring, file and manifest
  handling, host Wheels, worker recipes, architecture inventories and
  manual SDK replay. Both workspace replay cases passed against 5d249b08a,
  covering upgrade and rollback and sealed builtin declarations. Ruff
  passed and mypy reported no issues in 74 files.
- The extra probes remain manual. Existing source inventories follow the
  moved implementations. No new PR gate was introduced.
