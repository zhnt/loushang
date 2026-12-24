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

## V2 Environment vs V3 Environment

V2 principles were formulated under these constraints:

| Dimension | V2 Environment (2025) | V3 Environment (Current) |
| --- | --- | --- |
| Plugin count | 3 first-party plugins | 3 first-party, growth expected |
| Plugin types | Single capability provider | Sandbox backend, diagnostics sink, e2etesting adapter needed |
| Product count | 1 (coding) | 5+ planned (coding/ppt/research/design/cowork) |
| Harness scale | Moderate | session 62k LOC, resources 89k LOC |
| Third-party plugins | Theoretical, none actual | Marketplace demand emerging |
| Extension needs | Simple tool/resource contribution | Hooks for compaction/audit/log, extensions for renderer/exporter |
| Execution topology | In-process only | `local_worker` for untrusted, in-process for trusted |

V3 principles are formulated because the environment has changed: multi-product
deployment, diverse plugin types, and enterprise integration requirements demand
more flexibility than V2's strict fixed-control-plane model allows.

## Explicit Revisions to V2

The following V2 principles are **revised**, not merely extended. Each revision
is justified by the environment change above.

### Revision 1: Restricted IoC Container (was: no ambient context)

| | V2 Principle | V3 Revision |
| --- | --- | --- |
| **V2** | "It must not add an ambient `PluginContext`, mutable service bag, direct registry access, or a special built-in bypass." | Absolute prohibition on plugin-accessible context. |
| **V3** | `PluginContainer` provides **restricted, declared-only** dependency access. | Plugins may access only capabilities declared in `plugin.json`. No arbitrary resolution. No runtime mutation. |

**Justification**: V2's absolute prohibition assumed simple, statically-declared
dependencies. V3's multi-product environment requires dynamic capability
binding (e.g., a sandbox backend plugin needs `workspace.exec` at runtime, not
just at declaration time). The container is **not** a service locator — it is
a **construction-time injection point** with a whitelist.

```python
class PluginContainer(Protocol):
    """Restricted IoC container. Not a service locator."""
    
    # Only capabilities declared in plugin.json are accessible
    def dependency(self, capability_id: str) -> PluginBundle: ...
    
    # Configuration is read-only, provided at construction
    def config(self) -> Mapping[str, object]: ...
    
    # Session view is restricted, no mutation
    def session_view(self) -> PluginSessionView: ...
    
    # Registration is limited to declared contribution types
    def register(self, contribution: PluginContribution) -> RegistrationLease: ...
```

**Boundary**: `PluginContainer` is passed to `PluginFactory` at construction
time. It is **not** stored or accessible after construction. It does **not**
provide access to: agent loop, tool registry, approval system, or mutable
session state.

---

### Revision 2: Observation Hooks (was: no lifecycle interception)

| | V2 Principle | V3 Revision |
| --- | --- | --- |
| **V2** | "Plugins may contribute typed Tools, Resources, Capability Providers, and presentation or protocol adapters **around the loop**; they do not replace its state machine." | Absolute prohibition on plugin intervention in agent/tool/session lifecycle. |
| **V3** | Plugins may **observe** lifecycle events and provide **advisory** input. They may **not** veto, replace, or mutate the canonical state machine. | Observation is allowed; control is not. |

**Justification**: V2's prohibition assumed plugins were purely functional
extensions. V3's enterprise environment requires audit, compliance, and
integration hooks. The key distinction is **observation vs. control**.

| Hook Point | V3 Semantics | V2 Compatibility |
| --- | --- | --- |
| `tool.on_observe` | Observe tool execution, provide advisory | ✅ New, no conflict |
| `tool.on_before` | ~~Veto tool execution~~ ❌ Removed | V2: Approval owns decisions |
| `agent.on_turn_start` | Observe turn start, declare context contribution | ✅ Around the loop |
| `agent.on_response` | Observe response, provide annotation | ✅ Around the loop |
| `session.on_compact` | Advise compaction strategy, preserve critical info | ✅ Continuity owner delegates |
| `log.on_record` | Receive read-only copy of log record | ✅ Canonical log unaffected |

**Key rule**: Hooks **never** block, veto, or mutate the canonical path.
They observe and advise. The exact owner retains all decision authority.

---

### Revision 3: Read-Only Log Sink (was: fixed audit path)

| | V2 Principle | V3 Revision |
| --- | --- | --- |
| **V2** | "Canonical audit ... remain fixed." | Absolute prohibition on external audit integration. |
| **V3** | Canonical audit log is **immutable and fixed**. External sinks receive a **read-only, filtered copy**. | Canonical path unchanged; integration via copy. |

**Justification**: V2's prohibition assumed no external integration. V3's
enterprise environment requires SIEM/SOC integration. The solution is a
**copy, not a tap**.

```
Canonical log (local, immutable, append-only)
  ↓
Read-only copy (filtered by domain, level)
  ↓
Plugin sink (external SIEM, may fail without affecting canonical)
```

---

### Revision 4: Capability Provider for Existing Domains (was: capability definition is fixed)

| | V2 Principle | V3 Revision |
| --- | --- | --- |
| **V2** | "Capability Graph planning, binding, and projection" is not replaceable by plugins. | Capability definitions are harness-owned. |
| **V3** | Plugins may provide implementations for **harness-defined** capabilities. Plugins may **not** define new capabilities in the fixed control plane. | Unchanged for fixed plane; extended for domain plane. |

**Justification**: V2 correctly reserved the capability graph authority.
V3 extends this by allowing plugins to provide implementations for
domain-owned capabilities (e.g., `sandbox.backend`, `diagnostics.sink`).
The capability **definition** remains harness-owned; only the
**implementation** is pluggable.

---

## V2 To V3 Delta (Revised)

| Area | V2 Current | V3 Target | V2 Relationship | Reference |
| --- | --- | --- | --- | --- |
| SDK Independence | `loushang.plugin` imports `harness.*` | Zero `harness.*` imports | Evolution | — |
| Runtime ABI | `harness.capabilities.provider_binding` (406 lines) | `loushang.plugin.runtime` (pure Protocol) | Evolution | K8s Handle |
| Loading | Scattered across 4 subpackages | Unified `loushang.plugin.loader` | Evolution | — |
| IoC / DI | Direct construction | Restricted `PluginContainer` (declared-only) | **Revision 1** | K8s Handle |
| Hook System | Implicit in `harness.extensions` | 4-level hooks (guard/pre/wrap/observe) | **Revision 2** | dsh waterfall, CC |
| Extension Points | Ad-hoc, discovered by convention | 3-layer taxonomy (product/domain/sdk) | Evolution | dsh seams |
| Tool Exposure | All tools DIRECT | `ToolExposure` 3-level (direct/deferred/code_mode) | New | Codex |
| Capability Summary | No standard projection | `PluginCapabilitySummary` in system prompt | New | Codex |
| Capability Definition | Hard-coded in `harness.capabilities` | Domain capabilities pluggable | **Revision 4** | — |
| Plugin Relations | Not supported | `extends` / `replaces` / `conflicts` / `optional` | New | — |
| Session Access | Full `harness.session` surface | Restricted `PluginSessionView` | Evolution | — |
| Compaction | Not extensible | `session.on_compact` advisory hook | **Revision 2** | — |
| Log Handling | Fixed JSONL sinks | Read-only external sink | **Revision 3** | CC pattern |
| Static ≠ Activation | Not explicit | data_only → no code loading | New | VS Code |
| Reversible Registration | Not explicit | Unwind on deactivate | New | dsh effects |
| MultiPoint Expansion | Not supported | One declaration → multiple owners | New | K8s |
| Compile-Time Assertion | Not supported | SDK static capability assertion | New | K8s |
| Protocol Versioning | Single version | Multi-major coexistence | New | Terraform |
| Dynamic Retirement | Not supported | Static constraint checklist | New | IntelliJ |
| Worker Reattach | Not supported | Recover live Worker on host restart | New | go-plugin |

## Core Principles

| Principle | Application | Reference |
| --- | --- | --- |
| Dependency Inversion | Plugins depend on `loushang.plugin.*` abstractions; harness implements and injects | K8s Handle, dsh seam |
| Stable ABI | `loushang.plugin.runtime` is frozen and versioned | Terraform major.minor |
| Pure Data SDK | `loushang.plugin.sdk` contains only dataclasses and Protocols, no business logic | VS Code contributes, IntelliJ beanClass |
| Declarative Assembly | `plugin.json` declares contributions, not loading mechanics | Codex manifest, CC plugin.json |
| Explicit Lifecycle | Plugins declare requirements; harness manages lifecycle by contract | go-plugin handshake |
| Zero Penetration | `loushang.plugin` does not import `harness.*` | — |
| Least Authority | `PluginSessionView` exposes only read-only transcript, workspace, and config | K8s Handle, dsh guard() |
| Observation Not Control | Hooks observe and advise; they never veto or mutate canonical state | dsh waterfall vs guard |
| Static Contribution ≠ Activation | data_only contributions do not trigger code loading | VS Code activationEvents |
| Reversible Registration | Plugin unload unwinds all registrations cleanly | dsh effects, IntelliJ dynamic unload |
| MultiPoint Expansion | One contribution declaration auto-expands to multiple owners | K8s MultiPoint |
| Compile-Time Assertion | SDK provides static assertion for capability implementation | K8s `var _ Plugin = (*T)(nil)` |

## Reference Plugin Systems

Eight production plugin systems were analyzed for V3 design. Key findings:

| System | Core Pattern | What We Adopt | What We Avoid |
| --- | --- | --- | --- |
| **Codex** | Manifest-first resource declaration | `ToolExposure` 3-level, `PluginCapabilitySummary`, authority-bound locators | No runtime callback, V8 sandbox complexity |
| **Claude Code** | In-process callback hooks + Marketplace | Hook JSON protocol (`hookSpecificOutput`), scoped install | AppState reachability, 5000-line hook file |
| **DeepSeek Harness** | Cordis "everything is a plugin" | 4-level hook semantics (guard/pre/wrap/observe), capability seam 3-role | Concept density, complex failure recovery |
| **go-plugin** | Process isolation + RPC handshake | Reattach for Worker recovery, dual-layer versioning | Magic-cookie security, stdout discovery |
| **Terraform** | Schema-first Provider | Multi-major coexistence, 3-party readable errors | Handshake-as-authorization |
| **VS Code** | Declarative contributes + activationEvents | Static ≠ Activation, Disposable pattern | Extension Host ≠ security |
| **Kubernetes** | Narrow interfaces + MultiPoint | Compile-time assertion, MultiPoint expansion, Handle injection | — |
| **IntelliJ** | EP declaration + dynamic unload | Dynamic retirement constraints, unload diagnostics | ClassLoader complexity |

Detailed analysis: `/Users/zhnt/lsspace/ontology/research/plugin-systems/`

## Dependency Architecture

### Layer Hierarchy

```
┌───────────────────────────────────────────────────────────────────────────┐
│  Layer 4: Product Layer                        │
│  coding, ppt, research, design, cowork           │
│  Deps: foundation, plugin.sdk, plugin.runtime,   │
│        harness                                   │
├─────────────────────────────────────────────────────────────────────────────────┐
│  Layer 3: Host Layer                            │
│                                                 │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │ harness                                     │    │
│  │   ├─ session → plugin.runtime             │    │
│  │   ├─ extensions → plugin.runtime          │    │
│  │   ├─ resources → plugin.protocol          │    │
│  │   ├─ capabilities → plugin.runtime       │    │
│  │   └─ _abi_adapter (implements Protocol)    │    │
│  │                                             │    │
│  │   Internal: session → extensions →        │    │
│  │             resources → capabilities        │    │
│  │             (no cycles)                      │    │
│  └───────────────────────────────────────────────────────────────────────────┘    │
│                                                 │
│  harnesstui, apphost, tui                      │
│  Deps: foundation, plugin.runtime               │
│  (optional PluginContainer implementation)       │
├─────────────────────────────────────────────────────────────────────────────────┐
│  Layer 2: Plugin SDK Layer                     │
│  loushang.plugin                               │
│  ├─ runtime/  → (zero deps)                   │
│  ├─ sdk/      → foundation                  │
│  └─ protocol/ → foundation                  │
├────────────────────────────────────────────────────────────────────────────────────────┐
│  Layer 1: Infrastructure Layer                 │
│  loushang.foundation                           │
│  (zero deps: types, errors, logging)           │
└──────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

### Dependency Rules

| Rule | Description |
| --- | --- |
| **No reverse dependency** | `plugin.*` must NOT import `harness.*` |
| **Host may depend on SDK** | `harness.*` MAY import `plugin.runtime` |
| **Product depends on host + SDK** | `coding` MAY import `harness` and `plugin.sdk` |
| **No same-layer dependency** | `harnesstui` does NOT depend on `harness` (peer) |

### V2 to V3 Dependency Reversal

| | V2 Current | V3 Target |
| --- | --- | --- |
| `plugin → harness` | ✅ 36 imports | ❌ Forbidden |
| `harness → plugin` | ❌ None | ✅ Allowed |
| `plugin` location | `harness/resources/plugins/` subpackage | Independent top-level package |
| Plugin author learning cost | High (must understand harness) | Low (learn SDK only) |

### Verification

Phase 0 tests enforce these rules:

```python
# test_plugin_sdk_purity.py
def test_plugin_has_no_harness_imports():
    for f in plugin_src.rglob("*.py"):
        assert "harness" not in extract_imports(f)

# test_harness_internal_boundaries.py
def test_harness_can_depend_on_plugin():
    # Whitelist: harness.capabilities, harness.resources, etc.
    assert "plugin.runtime" in harness_capabilities_imports
```

## Extension Point Taxonomy

Extension points are organized in three layers:

| Layer | Definition Owner | Implementation | Examples |
| --- | --- | --- | --- |
| **Product** | Product owner | Product plugins | `coding.lsp`, `coding.arch`, `tui.surface`, `apphost.host` |
| **Domain** | Harness owner | Any plugin | `sandbox.backend`, `diagnostics.sink`, `e2etesting.adapter`, `workspace.exec`, `model.adapter` |
| **SDK** | Loushang core | — | Protocol definitions in `loushang.plugin.runtime` |

**Separation rules**:
- Product extension points are host-specific; plugins check `context.host_id` before use
- Domain extension points are host-agnostic; any host implementing the capability can serve them
- SDK extension points are host-independent; they define the Protocol surface

**Extension Point Addition Process**:

| Step | Action | Criteria |
| --- | --- | --- |
| 1 | Harness owner proposes need | Clear use case, not product-specific |
| 2 | Architecture review | ≥2 implementation candidates expected |
| 3 | Define `CapabilityContract` | Versioned, typed facets |
| 4 | Ship in minor V3.x release | Backward compatible |

**Existing mechanisms that are NOT extension points**:

| Mechanism | Purpose | When to Use |
| --- | --- | --- |
| `models.json` | Declarative model/endpoint registration | Standard APIs (OpenAI, Anthropic, etc.) |
| `model.adapter` extension point | Custom adapter logic | Non-standard APIs, custom auth, request/response transformation |

**Rule**: Use `models.json` for standard integrations; use `model.adapter` only when runtime logic is required.

**Resource Contribution Model**:

| Resource Type | Contribution Kind | Execution Model | Owner |
| --- | --- | --- | --- |
| skill | `resource_item` | `data_only` | `resources.skill` |
| prompt | `resource_item` | `data_only` | `resources.prompt` |
| method | `resource_item` | `data_only` | `resources.method` (new in V3) |
| tool_pack | `tool_pack` | `data_only` | `tools.workspace` |
| command_pack | `command_pack` | `data_only` | `commands.session` |
| capability_provider | `capability_provider` | `in_process` / `local_worker` | Domain-specific |

**Sharing mechanism**:
```python
# Domain capability — any host can provide
class SandboxBackend(Protocol):
    async def spawn(self, cmd: list[str]) -> Process: ...

# Host implements PluginContainer
def dependency(self, capability_id: str) -> PluginBundle:
    if capability_id == "sandbox.backend":
        return self._sandbox_backend  # harness, apphost, or other
```

## Phase 0: Defensive Baseline

**Goal**: Lock current state to prevent regression during V3 migration.

### Deliverables

- `tests/architecture/test_harness_internal_boundaries.py`
  - Generate baseline from `scripts/arch/analyze_import_graph.py`
  - Assert no new dependency edges without explicit whitelist update
  - Assert no cycles are introduced

- `tests/architecture/test_plugin_sdk_purity.py`
  - Assert `loushang.plugin` and its submodules import zero `harness.*` modules
  - Assert `loushang.plugin.runtime` imports only stdlib and `loushang.foundation`

- **Update existing `test_unified_plugin_architecture.py`**
  - Current `ALLOWED`/`PRE_SDK_PRIVATE_PLUGIN_SYMBOLS` lists accept
    `loushang.plugin → harness.*` imports. Phase 0 must add these to a
    deprecation list, not silently break them.

### Acceptance Criteria

- Baseline test passes on current `main`
- CI blocks any PR that introduces a new `harness.*` import in `loushang.plugin`
- Existing V2 compatibility ledger is updated to record the deprecation

---

## Phase 1: SDK Independence

**Goal**: `loushang.plugin` becomes self-contained.

### Step 1: Create `loushang/plugin/runtime/`

Pure ABI Protocol definitions, zero harness imports:

```
loushang/plugin/runtime/
├── __init__.py           # Public exports, PLUGIN_RUNTIME_ABI_VERSION
├── context.py            # PluginContext, PluginBundle, PluginFacet
├── container.py          # PluginContainer Protocol (restricted IoC)
├── lifecycle.py          # PluginLifecycle Protocol
├── session_view.py       # PluginSessionView Protocol
└── factory.py            # PluginFactory, PluginDisposer TypeAliases
```

### Step 2: Create `loushang/plugin/sdk/`

Declaration and authoring layer, pure data:

```
loushang/plugin/sdk/
├── __init__.py
├── builder.py            # PluginDefinitionBuilder
├── ir.py                 # PluginDeclaration IR
├── validation.py         # Pure data validation
└── contribution.py       # Contribution type definitions
```

### Step 3: Create `loushang/plugin/protocol/`

Communication and manifest layer:

```
loushang/plugin/protocol/
├── __init__.py
├── manifest.py           # plugin.json parsing
├── jsonl.py              # JSONL frame codec
└── declarations.py       # Declaration document IR
```

### Step 4: Create Harness Adapter

```
harness/capabilities/
└── _abi_adapter.py       # CapabilityProviderContext ↔ PluginContext mapping
```

**Note**: The adapter implementation will import harness runtime types
(`RegistrationScope`, etc.). This is expected and correct — the adapter is
harness-internal, not plugin-visible.

### Step 5: Migrate Existing Plugins

All plugins currently import through `loushang.plugin` which is a thin facade
over harness. Every plugin requires migration:

| Plugin | Migration Cost | Notes |
| --- | --- | --- |
| `coding_base` | Low | Data-only, no executable code |
| `coding_lsp_default` | Medium | Capability provider, imports `harness.capabilities` |
| `coding_arch_default` | Medium | Capability provider, imports `harness.capabilities` |

### Acceptance Criteria

- `python -c "import loushang.plugin.runtime"` loads zero `harness.*` modules
- All three existing plugins work through the adapter
- Multi-dependency resolution tested with at least 2 capabilities
- `test_plugin_sdk_purity.py` passes
- Static check: no harness concrete class in `loushang.plugin.runtime` public API return types

---

## Phase 2: High-Value Capabilities

**Goal**: Extract platform-specific implementations into plugins.

### 2.1 Sandbox Backend Capability

**Definition owner**: `harness.sandbox` (existing)

| Backend | Platform | Containment | Status |
| --- | --- | --- | --- |
| `sandbox.linux.bubblewrap` | Linux | bubblewrap | Existing |
| `sandbox.macos.seatbelt` | macOS | Seatbelt | New, requires security evidence |
| `sandbox.windows.lpac` | Windows | LPAC | New, requires security evidence |

**Security gate**: Each OS backend requires independent containment proof
before admission. This is **not** a simple plugin extraction.

### 2.2 E2E Testing Adapter Capability

**Definition owner**: `harness.e2etesting`

| Adapter | Purpose | Containment |
| --- | --- | --- |
| `e2etesting.fake` | Deterministic test responses | In-process |
| `e2etesting.session` | Real agent session | In-process |
| `e2etesting.recording` | Record/replay | In-process |
| `e2etesting.remote` | Remote runner | Worker |

### 2.3 Diagnostics Sink Capability

**Definition owner**: `harness.diagnostics`

| Sink | Target | Failure Impact |
| --- | --- | --- |
| `diagnostics.sink.local` | Local file | None |
| `diagnostics.sink.s3` | AWS S3 | Retry, alert |
| `diagnostics.sink.webhook` | HTTP endpoint | Retry, alert |

### Acceptance Criteria

- Each capability has at least two implementations
- Switching implementations requires only plugin selection
- Security evidence gate for sandbox backends
- No code change in harness to add a new backend/sink/adapter

---

## Phase 3: Two-Level Hook System

**Goal**: Simple, non-blocking hooks with clear semantics.

### Design Decision

**We evaluated and rejected** DeepSeek Harness's four-level hook model (guard/
pre-execute/execute-wrap/result-observe) in favor of a simpler two-level system.

**Rationale**:
- loushang's Approval system already covers pre-execute modification scenarios
- Execute-wrap telemetry can be achieved with observe hooks
- Fewer levels = simpler mental model for plugin authors
- 80% of use cases need only observe; guard is rare

### Two Levels

1. **Guard** (`*.on_guard`) — Monotonic veto. Rare, security-critical. Sequential execution.
2. **Observe** (`*.on_observe`) — Advisory observation, no mutation. Parallel execution.

**Key rule**: Guard is the only veto point. Observe never blocks or mutates.

### Hook Points

| Hook Point | Level | Owner | Semantics |
| --- | --- | --- | --- |
| `plugin.on_load` | — | `harness.plugin` | Initialize plugin state |
| `plugin.on_activate` | — | `harness.plugin` | Register contributions |
| `plugin.on_deactivate` | — | `harness.plugin` | Cleanup, unwind registrations |
| `session.on_create` | Observe | `harness.session` | Observe session creation |
| `session.on_compact` | Observe | `harness.continuity` | Advise compaction strategy |
| `tool.on_guard` | Guard | `harness.policy` | Monotonic veto (rare) |
| `tool.on_observe` | Observe | `harness.tools` | Observe tool execution |
| `agent.on_turn_start` | Observe | `loushang.agent` | Contribute context |
| `agent.on_response` | Observe | `loushang.agent` | Annotate response |
| `log.on_record` | Observe | `harness.journal` | Receive read-only copy |

### Hook Output Protocol

Simplified from Claude Code's `hookSpecificOutput`:

```json
{
  "decision": "continue | skip",
  "reason": "human-readable explanation",
  "output": {
    "event": "tool.on_observe",
    "systemMessage": "optional context for model"
  }
}
```

- `decision: "skip"` is advisory only; the exact owner may ignore it
- No `abort` decision (that is Guard's role)
- No `updatedInput` (use Approval for input modification)

### Execution Model

- Observe hooks run in parallel (asyncio.gather)
- Guard hooks run sequentially, first veto wins
- All hooks must complete within timeout (default 5s)
- Hook failure is logged, does not affect canonical path
- Hook results are advisory; exact owner retains decision authority

### Acceptance Criteria

- All listed hook points implemented and tested
- Guard tested for monotonic veto semantics
- Hook timeout enforced
- Hook failure does not affect canonical path
- Architecture test: no hook in fixed control plane except `tool.on_guard`

---

## Phase 4: Harness Subpackage Reorganization

**Goal**: Reduce coupling, clarify boundaries.

### Relationship to Existing Plans

Phase 4 coordinates with, not replaces, these existing documents:

| Existing Document | Relationship |
| --- | --- |
| `plugin-lifecycle-plc9*.md` | PLC9 is the delivery sequence; Phase 4 follows it |
| `resource-catalog-rcp*.md` | RCP5 defines catalog ownership; Phase 4 aligns with it |
| `continuity-*-contract.md` | Continuity contracts define session behavior; Phase 4 respects them |
| `materialization-*.md` | Materialization contracts define package handling; Phase 4 follows them |

### 4.1 `resources` Three-Way Split

| New Package | Content | Source | Owner |
| --- | --- | --- | --- |
| `harness/resource_loader/` | Discovery, loading, catalog | `resources/` root | Harness |
| `harness/plugin_declarations/` | Plugin declaration protocol | `resources/plugins/` | Harness |
| `harness/package_runtime/` | Materialization, installation | `resources/packages/` | Harness |

**Metrics** (not LOC):

| Metric | Current | Target |
| --- | --- | --- |
| Max fan-out | 34 (session) | < 20 |
| Max fan-in | 17 (resources) | < 15 |
| Cycles | 0 | 0 |

### 4.2 `session` Facade Split

| New Package | Content |
| --- | --- |
| `harness/session_core/` | Session state, transcript binding |
| `harness/session_assembly/` | Plugin/capability composition |
| `harness/session_presenter/` | Presentation, UI adapter |

**Note**: This split follows the existing `session_owner_retirement_handoff.md`
plan, not replaces it.

### 4.3 `resource_catalog` Dissolution

| Module | Destination | Rationale |
| --- | --- | --- |
| `components.py` | `harness/capabilities/` | Capability component orchestration |
| `bootstrap_projection.py` | `harness/capabilities/` | Catalog projection |
| `session_bootstrap.py` | `harness/session/` | Session bootstrap bridge |
| `generation.py` + `joint_generation.py` + `shadow.py` | `harness/resources/` | Resource generation |
| `_loader_inputs.py` + `product_inputs.py` + `inputs.py` | `harness/resources/` | Resource inputs |

### Acceptance Criteria

- Dependency graph metrics improved (fan-out < 20, fan-in < 15)
- No cycles introduced
- All existing architecture tests pass with updated whitelist
- Public API preserved for external consumers

---

## Cross-Phase Concerns

### Versioning

- `PLUGIN_RUNTIME_ABI_VERSION` in `loushang/plugin/runtime/__init__.py`
- `PLUGIN_MANIFEST_VERSION` in `loushang/plugin/protocol/manifest.py`
- Version bump rules: additive = minor, breaking = major

### Migration Path

| Phase | Behavior Change | V2 Compatibility |
| --- | --- | --- |
| Phase 0 | No behavior change, only tests | ✅ Full |
| Phase 1 | Adapter layer preserves V2 behavior | ✅ Full |
| Phase 2 | New capabilities are additive | ✅ Full |
| Phase 3 | Hooks are additive, observation-only | ✅ Full |
| Phase 4 | Internal reorganization, public API preserved | ✅ Full |

### Worker Topology Relationship

`loushang/plugin/protocol/jsonl.py` provides JSONL framing for out-of-process
plugins. This is **complementary** to the existing Worker envelope:

| Mechanism | Purpose | Scope |
| --- | --- | --- |
| Worker envelope (`harness.worker`) | Process supervision, containment | Full process lifecycle |
| Plugin JSONL (`loushang.plugin.protocol`) | Message framing for plugin IPC | Communication only |

A plugin running in a Worker uses the Worker envelope for process management
and Plugin JSONL for message framing. They are not alternatives; they compose.

### Risk Register

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| Phase 1 breaks existing plugins | Medium | High | Adapter layer + staged migration + CI purity test |
| Capability extraction introduces cycles | Medium | Medium | Phase 0 boundary tests block new edges |
| Hook performance degradation | Low | Medium | Async parallel hooks + timeout + benchmark in CI |
| Session split breaks composition | Medium | High | Split behind existing facade + integration tests |
| V2 test whitelist conflicts | High | Medium | Phase 0 explicitly updates whitelist |

---

## Acceptance And Change Rules

- Each Phase requires independent architecture review before implementation
- Each Phase must be implementable and verifiable without completing later Phases
- Public API breakage requires a major version bump and migration guide
- The V2 architecture remains in force until V3 Phase 1 is accepted
- V3 revisions to V2 principles are **explicit** and must be independently justified

## Dynamic Retirement Constraints

Inspired by IntelliJ's dynamic unload, V3 defines a static constraint checklist
for plugins that may be enabled/disabled at runtime:

**Must satisfy all**:
- [ ] No owner-generation leaks (all registrations use idempotent handles)
- [ ] No cross-plugin direct references (only via capability contracts)
- [ ] No background threads without lifecycle hooks
- [ ] No file watchers without `watchPaths` declaration
- [ ] All EPs used are marked `dynamic="true"` in their declaration
- [ ] No mutable global state outside `PluginContext`

**Verification**: `loushang.plugin.sdk` provides `verify_dynamic_retirement()`
that checks these constraints at package validation time.

## Reference Conclusions

### Internal Documents

- V2 accepted baseline: [architecture.md](./architecture.md)
- Terminology: [loushang-product.md](../../../glossary/loushang-product.md)
- Current gap ledger: [current-target-gap-ledger.md](../../current-target-gap-ledger.md)
- Import graph tool: `scripts/arch/analyze_import_graph.py`
- Plugin lifecycle plan: [plugin-lifecycle-coding-pluginization-plan.md](./plugin-lifecycle-coding-pluginization-plan.md)

### External Reference Systems

Detailed analysis: `/Users/zhnt/lsspace/ontology/research/plugin-systems/`

| System | Key Document |
| --- | --- |
| Codex | `codex-analysis.md` |
| Claude Code | `claude-code-analysis.md` |
| DeepSeek Harness | `deepseek-harness-analysis.md` |
| HashiCorp/Terraform | `hashicorp-terraform-analysis.md` |
| Kubernetes/IntelliJ | `kubernetes-intellij-analysis.md` |

### Anti-Patterns to Avoid

| Anti-Pattern | Source | Why Avoided |
| --- | --- | --- |
| Handshake = Authorization | Terraform | loushang requires separate admission |
| Extension Host = Security | VS Code | loushang separates process from security |
| AppState reachability | Claude Code | loushang hooks have no host state access |
| 5000-line hook file | Claude Code | loushang uses per-owner hook modules |
| Magic-cookie security | go-plugin | loushang uses capability admission |
| Stdout discovery | go-plugin | loushang uses explicit registry |
| Concept density | DeepSeek Harness | loushang targets simpler mental model |
