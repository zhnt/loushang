# Phase 1 runtime and host boundary design

- Authority: proposed component design under [ARD-023](../../decisions/accepted/ARD-023-plugin-sdk-independence.md)
- Design status: proposed
- Implementation status: not-implemented
- Scope: 1B and its integration with 1C and 1E. Only 1B is scheduled for
  extraction in this revision. The remaining author and offline modules
  retain their [baseline](phase1-progress.md) behavior until their own cuts.

## External tasks and ownership

An author names dependencies and constructs a typed bundle. A host verifies
a declaration, selects providers and controls whether their results become
visible. A Product supplies approved configuration. The author needs value
constructors and exact dependency views even when the host is absent. No
author needs graph planning, a registry, approval or process control to
construct a value. Code admitted in process remains trusted. Python privacy
is no containment boundary.

| Caller and function | Component and owned invariant | Outside this component |
| --- | --- | --- |
| Author imports a stable symbol | Root facade keeps explicit exports, provider_runtime keeps the PLC8 six | No activation or permission checks |
| Planner and author specify a dependency | runtime.requirements owns CapabilityContractRange, CapabilityRequirement and binding mode with their existing normalization | Scope, refresh policy, definition, plan and metadata codecs stay in Harness |
| Provider constructs live facets | runtime.bundle owns named facet and bundle values and duplicate rejection | Visibility and publication stay in graph runtime |
| Factory receives inputs | runtime.provider owns dependency binding, context, factory and disposer aliases, and the narrow collector contract | Harness owns concrete leases, registration scope and lifecycle |
| Definition describes intent | SDK facade submits typed intents to the same host-issued builder | Harness Authoring owns reservation checks, execution approval and final sealing |
| Host instantiates a provider | Binder selects typed inputs and owns registration commits. Component Host verifies imports and activation and retains failed cleanup | No new Plugin container or service lookup |

Keep requirement and bundle values distinct because one describes selection
and the other carries live objects. Keep context and callable aliases
together because they change together. Share one set of nominal classes.
A second set of structurally equivalent DTOs would fail host checks and
require translating ownership on disposal. Keep planning and lease management
in the host, even though those modules currently share files with values.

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
- Use a nominal abstract collector contract with read-only owner and
  add(lease) returning the accepted lease. Use narrow Protocols for
  ownership facts and lease behavior, preserving the host adapter's
  concrete owner and lease types via generic specialization. Keep the
  concrete CapabilityRegistrationCollector(scope) under its old Harness
  path. Retain nominal constructor validation, reject structural impostors.
  The Binder constructs the real collector from a RegistrationScope.
  Constructing a subclass or a context outside the Binder cannot insert
  it into a host-created graph. The scope still checks lease class,
  owner, state and duplicate identity. The factory receives no raw scope.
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
2. The planner selects compatible providers. Missing optional targets stay
   absent. Reject unsatisfied mandatory requirements before construction.
   The Binder creates one scope for this owner and generation, binds only
   selected requirements and calls the current host path. The Component
   Host checks current authority and exact imports. Cancel an unstarted
   import lease, quarantine a failed load and keep committed dependency
   locks even when the subsequent factory fails.
3. The factory requests individual facets and returns its bundle. Host
   checks nominal identity and the effective facet set. A foreign result
   fails without typed disposal. A typed result with wrong facets stays
   owned for disposal. Commit registrations and publish only via the
   existing Binder transaction. On rejection or cancellation leave no
   partially published graph and unwind owned resources.
4. On retirement fence further use, release dependents before dependencies
   and keep the same bundle through pending cleanup. Retry only retryable
   failures. Do not repeat successful or terminal releases. Existing
   failures retain their diagnostics. No new IPC or internal wire format.

## Verification and reversal

Check runtime-first, host-first and author-first imports in fresh processes.
Deny Harness imports for the root alone, runtime and PLC8. Compare both
public surfaces, CLI diagnostics and artifacts against 1A. Verify identity
at legacy paths and reject invalid dependencies, collectors, bundles and
out-of-view reads. Exercise existing graph, registration, component-host,
authoring and import-boundary suites. Update exact dependency inventories
only for edges replaced by this extraction, preserving their scope.
No new PR routes. The entire SDK purity goal remains open during migration.
Revert facade and host imports with runtime definitions as one unit if
parity fails. No user state is written by this extraction.
