# ARD-024 — Selection and lifetime of a workflow provider

- Authority: normative target decision
- Design status: accepted
- Implementation status: implemented for the [two-package pilot](../../harness/plugin/phase2-goal.md#2e-and-2f-pilot)
- Owner: Loushang architecture with Harness, Plugin SDK and Coding
- Basis: [Phase 2 scenarios](../../harness/plugin/phase2-goal.md), method e3eee9793c5eb572191bbf88a777b464b7eeb649

## Decision question

Can an operator run the same prompt workflow against a separately packaged,
trusted implementation by changing only Product selection? The proof must
exercise actual admission, binding and release. The existing OEM test already
answers the narrower question of direct adapter injection.

Preserve [V2 fixed responsibilities](../../harness/plugin/architecture.md#fixed-control-plane),
[SDK independence](../accepted/ARD-023-plugin-sdk-independence.md),
[workspace compatibility](../accepted/ARD-008-workspace-upgrade-compatibility.md)
and [command custody](../accepted/ARD-022-command-execution-lifetime.md).
Priority order is authority and existing behavior, deterministic resource
cleanup, then ease of adding another implementation.

## Alternatives

| Alternative | Startup and ownership | Switching and cost |
| --- | --- | --- |
| Keep direct injection only | Existing fake and Session behavior stays intact. A Product provides an adapter directly. | Cheapest for OEM code. Cannot demonstrate selection of an admitted package through the CLI. |
| Add a component to the Session bundle | Reuses a generation but forces the Session owner to understand external scenario drivers. A workflow runner is a client of the Session, including a path with no Session. | Couples the Session contract and its consumers to test tooling. Separate package activation still needs approval and cleanup. |
| Optional Coding provider mounted in the graph for a CLI consumer | Uses one existing Session graph only for opted-in workflows. Built-ins keep their startup paths. | Independent selection, activation, diagnostics and disposal at the cost of one Product definition and a tool-free composition path. |

## Workflow provider boundary

Select the third option. Apply the [node criteria](../../harness/capability-dependency-and-mount-lifecycle.md#node-granularity)
to the provider generation. Its package approval, version, failed activation
and retirement are independent of the Session implementation. Changing it
must leave the Session, Workspace and Resources providers intact. No owner of
those bundles should decide which test driver is trusted. Add one optional
Product capability `coding.workflow` alongside LSP and Arch. Keep the Harness
node budget unchanged. The [scenario engine](../../harness/e2etesting-runtime-boundary.md)
retains its Product-neutral adapter Protocol. Coding owns the pilot
Definition. The domain-level Definition suggested in V3 section 2.2 remains
an unaccepted alternative. An individual adapter or scenario has no graph node.

The common rule across domains is to locate the consumer, the authority and
the lifetime before selecting an extension mechanism. Preserve a single
registration and publication path. No new registry, container, universal
loader, hook or Plugin service locator.

| Responsibility | Sole owner | Constraint |
| --- | --- | --- |
| Scenario semantics, step validation and result formatting | Harness E2E and CLI | The runner consumes the existing minimal WorkflowAdapter. Harness imports no Coding implementation. |
| Definition and effective choice | Coding composition | Define contract version 1, session scope, final phase, sealed refresh and one required factory facet. Resolve exactly one complete admitted provider for an explicit request through ProductCapabilityProviderResolver. |
| Declaration and activation | SDK for intent, Product for separate exact approvals, Harness for checking and consuming them | Preserve verified package identity, reserved builder result, trust snapshot, approval use and PLC8 imports. No ambient discovery or direct module path in workflow data. |
| Publication and graph lifetime | Existing Component Host, Binder and Session | Host retains pending values until handoff. Binder owns graph publication and registrations. Session commits activation or aborts pending preparations and coordinates rollback. |
| Per-file lifetime | Workflow invocation | Borrow the selected factory from one committed generation. Close each owned adapter independently. Never dispose the enclosing Session from the adapter. |

This extends the Coding mount list only for explicit workflow runs.
[Variation semantics](../../harness/capability-variation-and-replacement-boundary.md)
are exclusive. Product selection is fixed for a matrix. No per-file reselection
or live refresh. Version compatibility and the exact factory facet are checked
before construction. Implementation versions cannot substitute for contract
versions. The Product consumer captures the selected generation through the
existing consumer boundary. Reject stale use, including during teardown.

## Execution scenarios

1. Preserve the existing all-fake path without a Runtime, graph or plugin
   imports caused by selection. Omitted backend retains Session preparation
   and current model policy. Mixed built-in matrices preserve file order,
   reports, exit codes and command runner policy. Other unknown backends fail.
2. Reserve a single explicit workflow backend `plugin` for the new path.
   It requests the Product-selected implementation. It cannot name or enable
   a package. Require a separate opt-in for this workflow invocation and an
   exact current Product selection. Reject missing, conflicting, incompatible
   or unapproved selections before provider execution. Never fall back to a
   built-in on refusal. Ordinary startup and old workspaces need no plugin.
3. Before activating the optional provider, validate the full requested
   matrix against one captured set of parsed workflows. Use those same values
   for dispatch. A changed file or directory cannot switch a pre-runtime
   probe into provider execution. Pure built-in requests preserve current
   behavior, including rejection if a later read requests a plugin without
   the captured and authorized plan. For plugin files reject duplicate
   fields, unknown keys, mixed actions and unsupported expectations at the
   input boundary before permissive parsing can drop them. Apply the same
   rule to JSON and YAML. Keep the built-in grammar compatible. Carry the
   invocation-owned plan from pre-runtime dispatch through Product startup
   to the CLI consumer, without persistence. Missing or stale plans fail
   closed. Preserve existing recovery checks before workflow dispatch.
4. Only the new backend requires a new consumer binding. Coding assembles
   it through the existing admission, planner and graph path when needed.
   The closed LSP/Arch recipe requires a Tool pack. Keep that requirement
   intact for those providers and factor the common preparation separately
   from tool registration. The workflow provider has no Tool pack, declared
   dependencies or requested authorities. Require an in-process provider,
   exact facet set, a disposer and an empty authority ceiling. It receives the standard provider
   context with bounded configuration and no Session object. The factory
   serves one fresh adapter per requested workflow. No model preparation
   for plugin prompts. Built-in fake files in a mixed matrix remain local.
   Keep the [Session closure](../../../../../src/loushang/harness/session/capability_composition_inputs.py)
   consistent by adding the requested root to both mandatory consumer roots
   and external provider roots. Pin the exact host consumer requirement
   in Session inputs before graph preparation. Preserve existing selections,
   requirements and prebound providers. After commit, use
   [host consumer capture](../../../../../src/loushang/harness/session/session_runtime_inspection.py)
   and recheck the lease before use. Never derive authority from a cached
   Python object. Coding validates the factory and returned adapter before
   their respective uses. Facet name checks alone cannot validate callability.
5. Initially admit ordinary, non-held prompt steps with text expectations
   only on the plugin path. Reject unsupported actions, event or queue checks,
   command and filesystem assertions before invoking the adapter. Use a
   consumer-owned wrapper exposing only prompt submission and lifecycle
   control. Never probe arbitrary extra plugin methods to infer permission.
   Keep legacy direct adapters compatible. New behavior uses narrow Protocols,
   versioned data at serialized boundaries and the existing nominal bundle.
   Keep provider code independent of Harness imports.
6. A prompt timeout requests cancellation and yields failure. Caller
   cancellation remains cancellation through cleanup, with CLI interruption
   status 130 on successful cleanup. Settle owned work and release each
   acquired adapter exactly once on success, error, rejection after acquisition
   or cancellation. Preserve primary failures alongside cleanup failures.
   Stop further files if cleanup is unresolved. Close subscriptions and
   settle held tasks belonging to the prior file before reuse of a Session.
   Release borrowed generation access before graph disposal. The provider
   bundle has one retirement owner at a time and one successful release.
   Before handoff the host retains pending typed values. After handoff
   the Binder and graph runtime retain cleanup responsibility. Fence use
   before disposal and retain failed retirement for retry by that owner.
   A disposer may therefore run more than once. Successful release is
   terminal. Preserve the [existing failure path](../../harness/plugin/phase1-runtime-design.md#interaction-and-failure-paths)
   for uncommitted and invalid values. Never publish a failed construction.

In-process providers are trusted Python. An empty authority request and a
narrow interface do not isolate code. Do not send raw prompts, responses or
credentials to new logs or external destinations. Exact command execution
authority stays with the existing Product and Session paths.

## Remaining domains

| Candidate | Decision now | Evidence needed to reopen |
| --- | --- | --- |
| Diagnostics sinks | Retain [local export](../../harness/diagnostics-export-boundary.md). No new destination, canonical writer or activation. | A separate use case with authorized redacted projection, bounded queues, failure isolation, retention and revocation tests. |
| Sandbox backends | Keep enforcement and managed process custody with the [sandbox runtime](../../harness/sandbox-runtime-boundary.md). No extension authority from structural compatibility. | Independent native containment and failure evidence for each platform, including denial and cleanup, before considering an additional trusted backend. |

This scopes the [Phase 2 proposal](../../harness/plugin/future-architecture-v3.md#phase-2-high-value-capabilities).
The original three-domain completion criteria remain unfulfilled. No remote
Worker, general third-party installation, new public SDK export, persistent
selector format or PR gate is authorized.

## Verification, reversal and reconsideration

Detailed design must specify Product opt-in and consumer capture, typed
factory and close contracts, approved inputs, failure precedence, timeout
and cleanup limits, and placement of the tool-free composition path. Require
its own three reviews before implementation.

- Run a fixed plugin workflow twice against two separate trusted fixture
  packages producing distinguishable text. Switch only Product selection
  between invocations. Prove exact package and generation, one open and close
  per file, one successful bundle retirement per generation, and no host edits for the
  second provider. An injected fake or an unmounted class is insufficient.
- Reject mismatched versions, extra facets, stale approvals, drift between
  probe and use, unsupported steps and inactive choices. Instrument import,
  factory, prompt, release and publication so refusal is checked at the
  relevant stage. Check cleanup on malformed factory returns, timeout,
  cancellation, unsubscribe failure and graph retirement. Inject transient
  disposal failure, check immediate denial of use, retained pending work
  and successful retry as in the [Component Host tests](../../../../../tests/harness/capabilities/test_component_host.py).
  Reject a prompt combined with abort or hidden event checks before plugin
  import, provider construction or prompt submission. Verify the same
  refusal for a missing plan or an invalid workflow definition. A changed
  file after capture has no effect on the authorized in-memory plan.
- Re-run built-in and mixed cases, OEM adapter, CLI JSON/text, V2/PLC8
  identities, import isolation and same-workspace reversal. Disable the
  opt-in, quiesce active invocations and restore the previous distribution.
  Retain settings, grants, selections and history. Old tools reject the new
  backend. They must still run old workflows.

Reconsider if provider choice requires changing ordinary Session semantics,
if an adapter must receive general execution authority, or if independent
binding adds no benefit over direct injection. Stop before widening privileges
or changing the compatibility contract.

## Inventory scope

The [shared Coding inventory](../../harness/shared-capability-boundaries.md#code-enabled-products-and-the-coding-product)
and [mount list](../../harness/capability-dependency-and-mount-lifecycle.md#node-granularity)
continue to govern ordinary Coding composition, including built-in-only
workflows. The pilot makes one bounded exception to their previous
exhaustiveness. Only an explicitly authorized plugin workflow invocation
can add `coding.workflow` to that invocation's target closure. Neither
installation, configuration alone, a workflow file nor a resumed Session
can add it to ordinary startup. It cannot become a general Capability
constant or a default production mount through this decision. Broader
rollout requires another reviewed inventory decision.

Verify the ordinary two-ID budget independently of the pilot. Exercise
both selection paths from the same workspace and prove the pilot root
is absent on the next ordinary start. Do not add a PR condition.

## Review and acceptance

Codex accepts the workflow pilot in revision
`a1cd1e0fb00a0867b2bc889f498e7d344484a606` on 2026-12-25 under delegated
Loushang architecture responsibility for Coding, Harness and Plugin. The
[review record](../../harness/plugin/phase2-goal.md#2c-independent-review)
closes the retirement ambiguity. This accepts the architecture only.
Runtime support, package approval and rollout are separate decisions.

On 2026-12-25 Codex also accepts the inventory clarification at
`32d023ea9de55f061b7a1c05ad0ad430a183bcba` in the same delegated scope.
The [inventory review](../../harness/plugin/phase2-goal.md#inventory-scope-review)
preserves the ordinary budget and records the pilot verification obligation.
