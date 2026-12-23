# Loushang Plugin Architecture V3 — Future Target

## Status And Authority

- Authority: candidate target architecture
- Design status: proposed, not accepted
- Implementation status: not-implemented
- Parent: [architecture.md](./architecture.md) (V2 accepted baseline)
- Owner: Loushang architecture

## Scope

This document records the candidate V3 target for Loushang Plugin composition,
authoring, execution, management, and cross-Product use. It does not supersede
the accepted V2 architecture; it proposes an evolutionary path from the V2
implementation state to a more decoupled, capability-oriented plugin system.

V2 remains the authoritative current architecture. V3 becomes authoritative
only after independent review and owner acceptance under the project
architecture method.

## V2 To V3 Delta

| Area | V2 Current | V3 Target |
| --- | --- | --- |
| SDK Independence | `loushang.plugin` imports `harness.*` (36 references) | Zero `harness.*` imports in `loushang.plugin` |
| Runtime ABI | `harness.capabilities.provider_binding` (406 lines) | `loushang.plugin.runtime` (pure Protocol, ~100 lines) |
| Loading | Scattered across `harness.resources.loader`, `harness.resources.packages`, `harness.plugin_management`, `harness.plugin_authoring` | Unified `loushang.plugin.loader` with declarative manifest |
| IoC / DI | Direct construction, harness creates `CapabilityProviderContext` | `PluginContainer` Protocol, harness injects implementation |
| Hook System | Implicit in `harness.extensions` | Explicit declarative hooks with priority ordering |
| Extension Points | Ad-hoc, discovered by convention | Typed extension points with registration contracts |
| Capability Definition | Hard-coded in `harness.capabilities` | Plugins can define new capabilities |
| Plugin Relations | Not supported | `extends` / `replaces` / `conflicts` / `optional` |
| Session Access | Full `harness.session` surface | Restricted `PluginSessionView` |
| Compaction | Not extensible | `session.on_compact` hook |
| Log Handling | Fixed JSONL sinks | `log.on_record` hook with filtering |

## Core Principles

| Principle | Application |
| --- | --- |
| Dependency Inversion | Plugins depend on `loushang.plugin.*` abstractions; harness implements and injects |
| Stable ABI | `loushang.plugin.runtime` is frozen and versioned |
| Pure Data SDK | `loushang.plugin.sdk` contains only dataclasses and Protocols, no business logic |
| Declarative Assembly | `plugin.json` declares contributions, not loading mechanics |
| Explicit Lifecycle | Plugins declare requirements; harness manages lifecycle by contract |
| Zero Penetration | `loushang.plugin` does not import `harness.*` |
| Least Authority | `PluginSessionView` exposes only read-only transcript, workspace, and config |

## Phase 0: Defensive Baseline

**Goal**: Lock current state to prevent regression during V3 migration.

### Deliverables

- `tests/architecture/test_harness_internal_boundaries.py`
  - Enumerate all 31 harness subpackages and 174 current dependency edges
  - Assert no new edges are added without explicit whitelist update
  - Assert no cycles are introduced

- `tests/architecture/test_plugin_sdk_purity.py`
  - Assert `loushang.plugin` and its submodules import zero `harness.*` modules
  - Assert `loushang.plugin.runtime` imports only stdlib and `loushang.foundation`

### Acceptance Criteria

- Both test files pass on current `main`
- CI blocks any PR that introduces a new `harness.*` import in `loushang.plugin`

## Phase 1: SDK Independence

**Goal**: `loushang.plugin` becomes self-contained; plugins no longer transitively load harness internals.

### Step 1: Create `loushang/plugin/runtime/`

Pure ABI Protocol definitions, zero harness imports:

```
loushang/plugin/runtime/
├── __init__.py           # Public exports
├── context.py            # PluginContext, PluginBundle, PluginFacet
├── container.py          # PluginContainer Protocol (IoC)
├── lifecycle.py          # PluginLifecycle Protocol
├── session_view.py       # PluginSessionView Protocol
└── factory.py            # PluginFactory, PluginDisposer TypeAliases
```

Key types:

```python
@dataclass(frozen=True)
class PluginContext:
    product_id: str
    runtime_id: str
    generation: int
    registrations: PluginRegistrationCollector  # Protocol
    dependencies: tuple[PluginDependency, ...] = ()
    binding_inputs: Mapping[str, object] = field(default_factory=dict)

class PluginContainer(Protocol):
    def resolve(self, dependency: PluginDependency) -> PluginBundle: ...
    def register(self, facet: PluginFacet) -> RegistrationLease: ...
    def session_view(self) -> PluginSessionView: ...
    def config(self) -> Mapping[str, object]: ...

class PluginSessionView(Protocol):
    def transcript(self) -> TranscriptReader: ...
    def workspace(self) -> WorkspaceReader: ...
    def emit_event(self, event: PluginEvent) -> None: ...
    # agent, tools, mutation: explicitly absent
```

### Step 2: Create `loushang/plugin/sdk/`

Declaration and authoring layer, pure data:

```
loushang/plugin/sdk/
├── __init__.py
├── builder.py            # PluginDefinitionBuilder (moved from harness.plugin_authoring)
├── ir.py                 # PluginDeclaration IR (moved from harness.resources.plugins)
├── validation.py         # Pure data validation
└── contribution.py       # Contribution type definitions
```

### Step 3: Create `loushang/plugin/protocol/`

Communication and manifest layer:

```
loushang/plugin/protocol/
├── __init__.py
├── manifest.py           # plugin.json parsing and validation
├── jsonl.py              # JSONL frame codec for out-of-process plugins
└── declarations.py       # Declaration document IR
```

### Step 4: Create Harness Adapter

Harness implements the ABI; plugins remain unaware:

```
harness/capabilities/
└── _abi_adapter.py       # CapabilityProviderContext ↔ PluginContext mapping
```

### Step 5: Migrate Existing Plugins

- `coding_arch_default` / `coding_lsp_default`: switch to `loushang.plugin.runtime`
- `coding_base`: pure data plugin, no change needed

### Acceptance Criteria

- `python -c "import loushang.plugin.runtime"` loads zero `harness.*` modules (verified by `sys.modules` inspection)
- Existing plugins continue to work through the adapter layer
- `test_plugin_sdk_purity.py` passes

## Phase 2: High-Value Capabilities

**Goal**: Extract platform-specific and scenario-specific implementations into plugins.

### 2.1 Sandbox Backend Capability

Current: `harness.sandbox.backends` hard-codes Linux bubblewrap.

Target: `sandbox.backend` capability with plugin-provided backends.

```json
{
  "contributions": [{
    "id": "sandbox-macos-seatbelt",
    "kind": "capability_provider",
    "capability": "sandbox.backend",
    "configuration": { "os_families": ["macos"] }
  }]
}
```

Candidate backends:
- `sandbox.linux.bubblewrap` (existing)
- `sandbox.macos.seatbelt` (new)
- `sandbox.windows.lpac` (new)
- `sandbox.container.docker` (new)

### 2.2 E2E Testing Adapter Capability

Current: `harness.e2etesting` has `FakeWorkflowAdapter` and `AgentSessionWorkflowAdapter` hard-coded.

Target: `e2etesting.adapter` capability.

Candidate adapters:
- `e2etesting.fake` (existing)
- `e2etesting.session` (existing)
- `e2etesting.recording` (new: record and replay)
- `e2etesting.remote` (new: execute on remote runner)

### 2.3 Diagnostics Sink Capability

Current: `harness.diagnostics.export` has fixed export targets.

Target: `diagnostics.sink` capability for pluggable export.

Candidate sinks:
- `diagnostics.sink.local` (existing)
- `diagnostics.sink.s3` (new)
- `diagnostics.sink.webhook` (new)

### Acceptance Criteria

- Each capability has at least two independent implementations
- Switching implementations requires only plugin selection, not code change
- Architecture tests verify capability contract stability

## Phase 3: Hook System

**Goal**: Declarative, prioritized hooks for cross-cutting concerns.

### Hook Declaration

```json
{
  "contributions": [{
    "id": "audit-hook",
    "kind": "hook",
    "event": "tool.on_before",
    "handler": "hooks.py:audit",
    "priority": 100,
    "filter": { "tools": ["bash", "write"] }
  }]
}
```

### Hook Points (V3 Initial Set)

| Hook Point | Trigger | Use Case |
| --- | --- | --- |
| `plugin.on_load` | Plugin loaded | Initialize state |
| `plugin.on_activate` | Plugin activated | Register capabilities |
| `plugin.on_deactivate` | Plugin deactivated | Cleanup |
| `session.on_create` | Session created | Inject context |
| `session.on_compact` | Context compaction | Preserve critical info |
| `tool.on_before` | Before tool execution | Permission check, audit |
| `tool.on_after` | After tool execution | Result processing |
| `agent.on_turn` | Agent turn start | Inject system prompt |
| `agent.on_response` | After model response | Post-process |
| `log.on_record` | Log record written | External SIEM |

### Execution Model

- Hooks of the same event are called in priority order (lower number = earlier)
- Hooks may be async; harness awaits sequentially
- A hook may veto an action (e.g., `tool.on_before` returning deny)
- Hook failures are logged and optionally propagated

### Acceptance Criteria

- All listed hook points are implemented and tested
- Hook priority ordering is deterministic
- Hook veto mechanism works for `tool.on_before`

## Phase 4: Harness Subpackage Reorganization

**Goal**: Reduce the two largest harness subpackages and clarify boundaries.

### 4.1 `resources` Three-Way Split

Current: `harness/resources/` (88,704 LOC, fan-in 17).

Target:

| New Package | Content | Source |
| --- | --- | --- |
| `harness/resource_loader/` | Discovery, loading, catalog | `resources/` root modules |
| `harness/plugin_declarations/` | Plugin declaration protocol | `resources/plugins/` |
| `harness/package_runtime/` | Materialization, installation | `resources/packages/` |

### 4.2 `session` Facade Split

Current: `harness/session/` (62,204 LOC, fan-out 34).

Target:

| New Package | Content |
| --- | --- |
| `harness/session_core/` | Session state, transcript binding |
| `harness/session_assembly/` | Plugin/capability composition |
| `harness/session_presenter/` | Presentation, UI adapter |

### 4.3 `resource_catalog` Dissolution

Current: `harness/resource_catalog/` (6,021 LOC, responsibility unclear).

Target:
- `components.py` + `bootstrap_projection.py` → `harness/capabilities/`
- `session_bootstrap.py` → `harness/session/`
- `generation.py` + `joint_generation.py` + `shadow.py` → `harness/resources/`

### Acceptance Criteria

- No subpackage exceeds 50,000 LOC
- No subpackage has fan-out greater than 20
- `tests/architecture/test_harness_internal_boundaries.py` is updated and passes

## Cross-Phase Concerns

### Versioning

- `PLUGIN_RUNTIME_ABI_VERSION` in `loushang/plugin/runtime/__init__.py`
- `PLUGIN_MANIFEST_VERSION` in `loushang/plugin/protocol/manifest.py`
- Version bump rules: additive = minor, breaking = major

### Migration Path

- Phase 0: No behavior change, only tests
- Phase 1: Adapter layer preserves V2 behavior; plugins migrate incrementally
- Phase 2: New capabilities are additive; existing code unchanged
- Phase 3: Hooks are additive; existing extensions unchanged
- Phase 4: Internal reorganization; public API preserved

### Risk Register

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| Phase 1 breaks existing plugins | Medium | High | Adapter layer + staged migration + CI purity test |
| Capability extraction introduces cycles | Medium | Medium | Phase 0 boundary tests block new edges |
| Hook performance degradation | Low | Medium | Async parallel hooks where safe; benchmark in CI |
| Session split breaks composition | Medium | High | Split behind existing facade; integration tests |

## Acceptance And Change Rules

- Each Phase requires independent architecture review before implementation
- Each Phase must be implementable and verifiable without completing later Phases
- Public API breakage requires a major version bump and migration guide
- The V2 architecture remains in force until V3 Phase 1 is accepted

## Reference Conclusions

- V2 accepted baseline: [architecture.md](./architecture.md)
- Terminology: [loushang-product.md](../../../glossary/loushang-product.md)
- Current gap ledger: [current-target-gap-ledger.md](../../current-target-gap-ledger.md)
- Import graph tool: `scripts/arch/analyze_import_graph.py`
