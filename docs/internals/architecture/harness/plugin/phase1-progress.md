# Plugin SDK independence delivery evidence

- Authority: descriptive evidence for the [Phase 1 goal](phase1-goal.md)
- Source baseline: `5d249b08a` (Product source identical to `d908ba786`)
- Status: in progress, 2026-12-24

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
