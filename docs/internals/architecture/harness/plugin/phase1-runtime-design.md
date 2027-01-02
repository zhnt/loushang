# Phase 1 runtime and host boundary design

- Authority: component design under [ARD-023](../../decisions/accepted/ARD-023-plugin-sdk-independence.md)
- Design status: accepted for 1B ([review record](phase1-progress.md#1b-design-acceptance))
- Implementation status: implemented locally for 1B
- Scope: 1B and its integration with 1C and 1E. Only 1B is scheduled for
  extraction in this revision. The remaining author and offline modules
  retain their [baseline](phase1-progress.md) behavior until their own cuts.

## External tasks and ownership

An author names dependencies and constructs a typed bundle. A host verifies
a declaration and controls publication. Product supplies the selection plan,
configuration and distinct Definition and Activation approval issuers. The author needs value
constructors and exact dependency views even when the host is absent. No
author needs graph planning, a registry, approval or process control to
construct a value. Code admitted in process remains trusted. Python privacy
is no containment boundary.

| Caller and function | Component and owned invariant | Outside this component |
| --- | --- | --- |
| Author imports a stable symbol | Root facade keeps explicit exports, provider_runtime keeps the PLC8 six | No activation or permission checks |
| Planner and author specify a dependency | runtime.requirements owns CapabilityContractRange, CapabilityRequirement and binding mode with their existing normalization | Scope, refresh policy, definition, plan and metadata codecs stay in Harness |
| Provider constructs live facets | runtime.bundle owns named facet and bundle values and duplicate rejection | Visibility and publication stay in graph runtime |
| Factory receives inputs | runtime.provider owns dependency binding, context, factory and disposer aliases. It uses the runtime.registration collector contract | Harness owns concrete leases, registration scope and lifecycle |
| Definition describes intent | SDK facade submits typed intents to the same host-issued builder | Harness Authoring verifies Product approval and owns reservation checks and final sealing |
| Host instantiates a provider | Binder selects typed inputs and owns registration commits. Component Host verifies imports and activation and owns pending values until handoff | No new Plugin container or service lookup |

Keep requirement and bundle values distinct because one describes selection
and the other carries live objects. Keep context and callable aliases
together because they change together. Share one set of nominal classes.
A second set of structurally equivalent DTOs would fail host checks and
require translating ownership on disposal. Keep planning and lease management
in the host, even though those modules currently share files with values.

## Dependencies and declaration bridge

The following extraction sequence is historical. See the [component model](component-model.md) for effective contracts. Calls through an injected contract do not reverse
the source dependency.

```
1B  Harness contracts, registration, provider_binding → plugin.runtime leaves
    provider_runtime → runtime.provider → runtime.bundle, runtime.requirements, runtime.registration
    legacy authoring → Harness Builder, metadata, declarations (temporary)
    legacy tools → Harness parsers and wheel helpers (temporary)
1C  Harness Builder → sdk.declaration port, sdk intent values
    public author facade → sdk.declaration port, sdk intents → runtime.requirements
    Coding Definition → public facade
1D  Harness resources, SDK intents and offline tools → protocol codecs
1E  Session → Binder and prepared Component Host binding → runtime.provider
```

Keep existing private bridge calls during 1B. For 1C the facade calls a
host-issued nominal builder implementing a narrow SDK port. Read
effective_configuration(contribution_id) as a mapping, submit immutable
CapabilityProviderSpec or ResourceItemSpec, and build once, returning the
host tuple unchanged. The port is generic in the sealed element type.
The Harness builder adapter converts each intent to its existing checked
payload and alone calls add_capability_provider or add_resource_item.
> Superseded for the two built-in callers by [1F](phase1-integration-design.md).

Move the two Coding callers to a public reserved-provider operation with
configuration validation followed by description via a read-only metadata
Protocol. Keep the private spelling only as a forwarding compatibility
alias inside SDK. The adapter obtains reservation facts from Harness.
No admission or authority claims come from metadata. The standalone 1C
review must verify this mapping before any change to declarations.

## Packages and call contracts

- `plugin/__init__.py` keeps the same ordered `__all__`, static typing
  exports, attribute discovery and named imports. Load author exports by
  explicit name on first access, cache only successful resolutions and
  reject unknown names with AttributeError. No computed user-supplied
  import path. This breaks the parent initialization cycle when Harness
  imports a leaf. Deferred legacy imports still count as migration debt.
- `plugin/runtime/__init__.py` contains no eager host imports. Expose the
  six values through `plugin/provider_runtime.py` using the same objects as
  `harness.capabilities.provider_binding`. Runtime modules only import the
  standard library and each other. Dependency direction is provider to
  bundle and requirements. Keep pure value checks in a private runtime
  module. Keep host-specific validators with their existing policy owner.
  Harness imports only named public contracts. Existing public imports
  stay valid, including the capabilities package re-exports. Internal type
  repr may reflect the new defining module. Retain old module attributes
  for old references. No persisted module path or schema version changes.
- `CapabilityDependencyBinding.require(facet_id)` checks the requirement
  before reading its bundle. Retain the existing private backing field,
  constructor and nominal checks. `context.dependency(id)` rejects missing
  IDs. Carry the selected generation, product and runtime IDs, validated
  dependency tuple and binding inputs unchanged. Keep dataclass equality,
  repr suppression, field order and exceptions.
- `runtime.registration` owns only the frozen RegistrationOwner identity
  (owner_kind, owner_id, runtime_id, generation and unchanged checks), its
  kind alias, the lease view and the nominal abstract collector. Harness
  registration imports that same owner type under the existing names.
  Keep RegistrationLease, its state machine and RegistrationScope in Harness.
  The owner is a diagnostic value with no powers. LeaseView is a Protocol
  requiring a read-only owner of that exact type. The nominal abstract
  CapabilityRegistrationCollector exposes owner: RegistrationOwner and
  add(lease: L) -> L with method type variable L bounded by LeaseView.
  The concrete Harness subclass checks isinstance(lease, RegistrationLease)
  and delegates to scope.add for owner, state and uniqueness checks, then
  returns the original lease. Structural similarity never suffices for
  admission. Keep context.registrations annotated CapabilityRegistrationCollector
  and check the nominal base at construction. The existing expression
  ctx.registrations.add(RegistrationLease(owner=ctx.registrations.owner,
  identity=identity, dispose=unregister)) retains the concrete return and
  owner types without a cast. The Binder alone creates the real collector
  for its scope. A user-constructed context or subclass has no injection
  path. No scope or registration operations join the six-name allowlist.
- `CapabilityProviderFactory(context)` returns the original bundle or an
  awaitable of it. The disposer consumes that same instance and returns
  None or an awaitable of None. No registry lookup, wrapping or conversion.
  PLC8 direct-import permission stays limited to the existing six explicit
  names. No new runtime prefix. Definition prefixes and separate distribution
  grants retain their current checks.

## Interaction and failure paths

1. A data document enters the inert parser without a Python factory.
   For approved code the evaluator supplies its reservation-backed builder.
   The author facade obtains effective configuration by contribution ID
   and submits provider or resource intents. The host validates the exact
   reservation and seals once. The evaluator accepts only the original
   sealed tuple. Rejection or missing approval prevents activation.
   No builder or IR change is needed to move requirement classes.
2. Product supplies the selection plan. The Resolver resolves the admitted
   closure. The graph planner validates selected inputs, rejects ambiguity
   and orders them. Missing optional targets stay absent. Product may deny
   activation after approving a Definition. Component Host verifies evidence
   and consumes activation through lifecycle admission. Binder creates a
   generation-specific scope and binds only planned requirements. Cancel
   only unstarted import leases. Quarantine failed imports and retain
   committed locks after factory failure.
3. Before create returns, Component Host holds the original typed result
   pending facet validation and STARTED transition. Foreign values receive
   no typed disposal. Wrong facets trigger pending disposal. Failed disposal
   or STARTED failure leaves the pending value with the prepared component.
   On successful return ownership transfers to Binder's staged node.
   The prepared component then has no pending bundle to dispose.
4. Before publication, failure or cancellation rolls back staged scopes,
   retires visibility and releases staged nodes in reverse order. Keep the
   previous generation. Graph runtime retains incomplete cleanup. During
   publication Binder commits scopes and visibility and swaps the snapshot
   and generation without awaiting. Cancellation during old graph retirement
   joins cleanup, records committed with diagnostics and propagates. The
   Binder does not undo the published generation.
5. Session separately commits prepared activation after successful bind.
   On failure Session calls abort_uncommitted in reverse order and retains
   failed prepared items for retry. Abort handles pending values and
   activation state only. A handed-off value is released by graph cleanup,
   including during Session graph teardown. Graph cleanup disposes scope
   before provider release. It retries provider exceptions or cancellation
   until success, then never releases twice. RegistrationLease alone uses
   retryable and terminal failure states. Preserve terminal diagnostics
   without repeating terminal callbacks.

## Verification and reversal

Check runtime-first, host-first and author-first imports in fresh processes.
Deny Harness imports for the root alone, runtime and PLC8. Compare both
public surfaces, CLI diagnostics and artifacts against 1A. Verify identity
at legacy paths and reject invalid dependencies, collectors, bundles and
out-of-view reads. Exercise existing graph, registration, component-host,
authoring and import-boundary suites. Update exact dependency inventories
only for edges replaced by this extraction, preserving their scope.
Verify owner and lease type preservation, object identity, release counts,
graph generation and diagnostics across both cancellation windows, failed
STARTED and activation commit. Exercise the original PLC8 sample and a fresh
named-import provider with no extra distribution grant. Deny direct runtime
leaf imports without a grant. No new PR routes. The entire SDK purity goal remains open during migration.
Revert facade and host imports with runtime definitions as one unit if
parity fails. No user state is written by this extraction.
