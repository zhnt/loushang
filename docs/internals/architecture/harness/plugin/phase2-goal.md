# Plugin Phase 2 — Capability Extension Architecture

- Authority: delivery plan for architectural work
- Design status: not-applicable
- Implementation status: [workflow pilot implemented](#2e-and-2f-pilot)
- Owner: Plugin, Harness and Coding

## Purpose and limits

Determine whether an independently supplied workflow implementation can be
selected through Product policy without editing the runner, starting a Session
for a fake scenario, or expanding execution authority. Compare this problem
with diagnostic delivery and process isolation. Preserve the [SDK contract](../../decisions/accepted/ARD-023-plugin-sdk-independence.md)
and [V2 control plane](architecture.md#fixed-control-plane).

| Step | Exit evidence |
| --- | --- |
| 2A | Promote only reviewed Phase 1 through [PR 1102](https://github.com/zhnt/loushang/pull/1102), check the resulting tree, synchronize main and record the baseline. |
| 2B | Trace each use case to its consumer, variation point, failure owner and existing regression. Distinguish direct injection from plugin admission. |
| 2C | Compare viable options and decide the cross-scope boundary. Record the exact accepted scope, exclusions, implementation gaps, reversal and independent reviews. |

Use [project governance](../../governance-profile.md#design-review-and-evolution)
for every design and semantic revision. Steps 2A through 2C covered architecture. The separate implementation goal
starts at [2D](#2d-component-review). It excludes new package permissions
and CI changes.

## 2A and 2B evidence

The reviewed lane commit is 6526701ad. Against main d908ba786, the local
merge simulation produced the exact lane tree 89e406fbce5b232d54dee0b7aa694106c938184b.
All observations below refer to this tree. The [Phase 1 checks](../../plugin-consolidation.md#g4-delivery-checks)
cover SDK compatibility and reversal.

### Workflow execution

- [CLI dispatch](../../../../../src/loushang/harness/cli/e2etesting.py) probes
  the files before startup. An all-fake matrix bypasses runtime creation.
  The runner resolves files again and constructs one adapter per file. Mixed
  runs can share one Session. Missing backend uses the prepared Session.
  Unknown values fail. A name in a file carries no code approval.
- [WorkflowAdapter](../../../../../src/loushang/harness/e2etesting/protocols.py)
  requires only asynchronous prompt submission. The [OEM test](../../../../../tests/harness/e2etesting/test_adapter_contract.py)
  already proves structural substitution. [The runner](../../../../../src/loushang/harness/e2etesting/runner.py)
  also probes for held prompts, wait, steering, abort and observations.
  Missing optional operations behave differently. A prompt-only adapter
  can receive an ordinary prompt when a requested hold has no handler.
- AgentSessionWorkflowAdapter stores an unsubscribe callback and can start
  a held task. The CLI disposes the runtime or Session after the matrix.
  There is no explicit per-file unsubscribe in this path. Test isolation
  between files before claiming that adapter teardown is complete.
- [Coding composition](../../../../../src/loushang/coding/composition/capability_specs.py)
  lists LSP and Arch with tool packs. [Coding CLI](../../../../../src/loushang/coding/cli/application.py)
  supplies model preparation and command policy. Neither existing adapter
  demonstrates plugin admission or independent provider selection.

### Diagnostics

[DiagnosticsService](../../../../../src/loushang/harness/diagnostics/service.py)
owns local deduplication and bounded records. [Export](../diagnostics-export-boundary.md)
has a separate redacted archive and publication contract. An additional
destination introduces questions about allowed data, destination approval,
bounded buffering and failure isolation. A successful local archive test
cannot demonstrate permission to transmit data.

### Sandbox

[Sandbox binding](../../../../../src/loushang/harness/sandbox/binding.py)
binds the execution backend. The [registry](../../../../../src/loushang/harness/sandbox/registry.py)
checks managed provenance beyond structural conformance. The [sandbox owner](../sandbox-runtime-boundary.md)
keeps containment and process policy. A second implementation needs
platform-specific containment evidence and independent authorization review.

### Focused evidence

On Linux, 107 non-live cases passed using the managed wrapper over
[Harness E2E](../../../../../tests/harness/e2etesting/),
[Coding commands](../../../../../tests/coding/test_workflow_command.py),
[scenario fixtures](../../../../../tests/coding/test_workflow_scenarios.py),
diagnostic [export](../../../../../tests/harness/diagnostics/test_export.py)
and [service](../../../../../tests/harness/diagnostics/test_service.py),
sandbox [registry](../../../../../tests/harness/sandbox/test_registry.py)
and [binding](../../../../../tests/harness/sandbox/test_binding.py).
This establishes existing behavior only. There is no new provider, remote
delivery, native backend or platform proof in these runs.

## 2C independent review

Three reviewers independently assessed ba2a1a4ae and then the complete
revision a1cd1e0fb00a0867b2bc889f498e7d344484a606 against 6526701ad.

| Reviewer | Initial finding | Recheck |
| --- | --- | --- |
| p2ownership | Passed the separate Product lifetime and Harness scenario boundary. Distinguish the original V3 option from the pilot. | Passed. Coding owns the definition, Harness retains workflow execution, and the invocation carries its plan through startup. |
| p2contracts | The consumer and provider roots must agree. Pin the consumer before Session publication and preserve cleanup retry. | Passed. The revision covers both roots, the exact facet lease, and the tool-free path with LSP and Arch unchanged. |
| p2compat | Blocked a possible one-attempt limit on retirement. The permissive loader can drop incompatible fields. | Closed. Failed retirement is fenced and retryable. Strict plugin input validation precedes lossy conversion. Built-ins retain their grammar. |

The [accepted decision](../../decisions/accepted/ARD-024-workflow-provider-boundary.md#review-and-acceptance)
records the delegated acceptance separately. An additional 62 non-live
baseline tests passed for Session composition inputs, inspection, Component
Host and graph binding, including transient disposer failure. These are
existing mechanisms. New provider switching, strict parsing and per-file
cleanup remain proof obligations for the next goal.

## Inventory scope review

A follow-up inventory check found an existing two-ID Coding target in the
shared boundary. All three reviewers independently rechecked the full
revision 32d023ea9de55f061b7a1c05ad0ad430a183bcba against 6526701ad.

- p2ownership confirmed the ordinary and built-in cases keep their owners.
- p2contracts confirmed that the ordinary Coding list and the Harness budget
  remain unchanged. Only the opted-in invocation adds a provider root.
- p2compat checked the existing [inventory tests](../../../../../tests/architecture/test_import_boundaries.py)
  and confirmed they cannot prove runtime isolation. The implementation
  must exercise the [same-workspace check](../../decisions/accepted/ARD-024-workflow-provider-boundary.md#inventory-scope).

All passed with no open blockers. No test or gate changed.

## Delivery evidence

On 2026-12-25 [PR 1102](https://github.com/zhnt/loushang/pull/1102)
merged Phase 1 into main at 3ac3b88fea7319f47474cf9f42d4a75c793182ad.
The resulting tree matches the simulated tree above. The local main branch
fast-forwarded to the same commit. The final PR rollup had 36 successes
and seven skips after hosted macOS queue cancellations were retried.
The PR excludes the Phase 2 proposal and acceptance records.

The local Phase 2 branch passed 24 further non-live checks covering
the existing capability ID budgets, architecture documentation and
capability runtime convergence. Together with the 107 and 62 baseline
cases these verify existing contracts. Implementation and verification
of the new path remain outside 2A–2C.

## 2D component review

On 2026-12-25 three separate reviewers checked the
[component design](workflow-provider-design.md) at
`fdcebc47f1851462c2456eeefa0239e43e4149ae` against ARD-024 and the
implementation, using method e3eee9793c5eb572191bbf88a777b464b7eeb649.

| Reviewer | Finding | Disposition |
| --- | --- | --- |
| d2owner · responsibility | Pass. Session graph lifecycle currently supplies one Host for both calls. CLI also has outer disposal. | Pin both calls to one Host for the extra request only. Verify single successful retirement and storage lifetime. |
| d2edges · cohesion and dependencies | Pass. Resolver creates new entries. Session checks identity. Some frozen scenarios contain mappings. | Rebind requests to exact returned entries and retain private sole custody of the parsed plan. |
| d2compat · compatibility and recovery | Pass. Permissive parsing, held task completion, timeout suppression and cleanup errors need explicit coverage. | Check before conversion, retain settlement, reject adapter reuse without a second close, preserve failed results and verify retry and reversal. |

No blocking findings or semantic revision. Codex accepts this revision on
2026-12-25 for delegated Coding, Harness and Plugin architecture scope.
Implementation evidence follows separately. This excludes any wider rollout.

## 2E and 2F pilot

The [Coding CLI](../../coding/README.md#workflow-pilot) now packages two
trusted, independent implementations. [Policy](../../../../../src/loushang/coding/workflow/policy.py)
pins the normalized published content digests. Approval windows are one hour
from the ordinary composition evaluation, with separate invocation-local
declaration and activation journals. [Composition](../../../../../src/loushang/coding/workflow/composition.py)
preserves the ordinary roots, tools and bindings. The
[consumer](../../../../../src/loushang/coding/workflow/consumer.py) checks
activation and its generation before use and after prompt completion.

The [manual replay](../../../../../scripts/arch/plugin_workflow_replay.py)
ran on Linux through the managed non-live wrapper with
`PLUGIN_BASELINE_SRC` set to the source directory of 6526701ad. All 26
cases passed. It verifies distinct package digests, activation uses and
responses for the same matrix. Two plugin files surround a fake file.
Rewriting the last file after capture leaves its input intact. Each adapter
opens and closes once. A transient disposal failure retries with the same
owner and the lease becomes unusable. The existing Component Host tests
also cover retained values before publication.

The replay checks rejection of duplicate and unsupported fields, missing
or conflicting choices, changed pins, incompatible facets and versions,
expired evidence, malformed returns and stale use. It exercises timeout,
caller cancellation, simultaneous failure and close errors, held prompt
settlement and unsubscribe failure. The old checkout rejects plugin files
and runs fake files before and after the pilot on the same workspace.
A new ordinary startup omits the additional root and preserves settings.

### Architecture follow-up

The two selections require no runner change. They demonstrate independent
activation and retirement with a single graph. Direct adapter injection
remains sufficient for OEM tests that do not need package approval. The
extra Product path is justified here by explicit consent and generation
ownership. This closes the scoped ARD-024 gap. Approval covers only the
two shipped packages. Prompts use cooperative cancellation. A blocking
in-process provider can still block the invocation. No live service,
external diagnostic transport, sandbox extension, remote Worker or new
PR check was exercised or added.

Local verification for implementation `aed0ee433` also included 334
workflow, Session, host, graph, diagnostics, sandbox and import-boundary
checks and five Coding CLI checks. The SDK and architecture run initially
passed 294 cases and reported two documentation failures. The closed gap
was removed from the active ledger and the existing source-backed catalog
was refreshed with the invocation-only mount. Both cases and both ordinary
inventory checks passed on recheck. The check logic and routes are unchanged.
All 62 SDK modules passed isolation with negative controls. Ruff, targeted
mypy, the documentation checks and the package dependency check passed.
The wheel contained the manifest and both source files for each example.
