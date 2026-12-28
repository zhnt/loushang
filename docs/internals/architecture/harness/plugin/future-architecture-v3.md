# Loushang Plugin Architecture V3 — Future Target

## Status And Authority

- Authority: candidate target architecture
- Design status: proposed overall. [ARD-023](../../decisions/accepted/ARD-023-plugin-sdk-independence.md) accepts Phase 1 only.
- Implementation status: partial, [Phase 1 delivery](phase1-progress.md)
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

These proposals require separate decisions. Phase 1 adopts none of them.

### Revision 1: Restricted IoC Container (deferred)

Phase 1 retains the V2 explicit dependency view. A future proposal must
justify any broader access, identify the exact granting owner and establish
enforceable expiry, filtering and failure semantics before adding a container,
session access or registration operations.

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
| Runtime ABI | `harness.capabilities.provider_binding` (406 lines) | `loushang.plugin.runtime` (shared nominal ABI) | Evolution | K8s Handle |
| Loading | Scattered across 4 subpackages | Unified `loushang.plugin.loader` | Evolution | — |
| IoC / DI | Direct construction | Restricted `PluginContainer` (declared-only) | **Revision 1** | K8s Handle |
| Hook System | Implicit in `harness.extensions` | 4-level hooks (guard/pre/wrap/observe) | **Revision 2** | dsh waterfall, CC |
| Extension Points | Ad-hoc, discovered by convention | 3-layer taxonomy (product/domain/sdk) | Evolution | dsh seams |
| Tool Exposure | All tools DIRECT | `ToolExposure` 3-level (direct/deferred/code_mode) | New | Codex |
| Capability Summary | No standard projection | `PluginCapabilitySummary` in system prompt | New | Codex |
| Capability Definition | Hard-coded in `harness.capabilities` | Domain capabilities pluggable | **Revision 4** | — |
| Plugin Relations | Not supported | `extends` / `replaces` / `conflicts` / `optional` | New | — |
| Session Access | No ambient session access | Restricted `PluginSessionView` | Evolution | — |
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
| Pure Data SDK | `loushang.plugin.sdk` owns author intents and the builder facade | VS Code contributes, IntelliJ beanClass |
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

Detailed analysis: external reference research (not in product tree)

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
│  │   └─ Binder and Component Host adapters    │    │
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
│  ├─ runtime/  → stdlib                        │
│  ├─ sdk/      → runtime, protocol, foundation   │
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
| **Host may depend on SDK** | `harness.*` may use shared runtime, SDK and protocol leaves |
| **Product depends on host + SDK** | `coding` MAY import `harness` and `plugin.sdk` |
| **No same-layer dependency** | `harnesstui` does NOT depend on `harness` (peer) |

### V2 to V3 Dependency Reversal

| | V2 Current | V3 Target |
| --- | --- | --- |
| `plugin → harness` | ✅ 36 import statements | ❌ Forbidden |
| `harness → plugin` | ❌ None | ✅ Allowed |
| `plugin` location | Top-level facade over Harness | Independent top-level package |
| Plugin author learning cost | High (must understand harness) | Low (learn SDK only) |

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

## Phase 0: Defensive Baseline

Record the exact import edges at the reviewed source revision (module, imported
symbol and target), including relative imports and re-exports. At
`d908ba786` there are 36 direct Harness import statements in 12 Plugin files.
Review new edges and cycles separately from removals. A count alone can hide
a substitution. Shrink the inventory as each owner moves. Preserve existing
architecture checks, including PLC8 and the unified Plugin boundary.
`PRE_SDK_PRIVATE_PLUGIN_SYMBOLS` concerns public exports and cannot authorize
an import. Record all skips as missing evidence. The current
`test_plugin_sdk_purity.py` skips existing violations and absent runtime files.

Use local characterization and comparison for this proposal. No new required
check, expanded PR gate or change to CI is authorized by this design.

## Phase 1: SDK Independence

**Accepted target under ARD-023.** Reverse the source dependency while retaining
the V2 public API, trusted execution boundaries and on-disk formats. The single
distribution can still contain both packages. Independence means the whole
`loushang.plugin` tree loads and its offline tools work without Harness.
It does not grant a plugin permission to import arbitrary SDK modules in a
restricted realm. [V2](architecture.md), [PLC8](plugin-lifecycle-plc8-contract.md)
and [workspace upgrade compatibility](../../decisions/accepted/ARD-008-workspace-upgrade-compatibility.md)
govern all unchanged contracts. This section takes precedence over future
illustrations elsewhere in V3 for Phase 1.

Defer Revision 1, session access, new registration operations, new loader and
wire protocols, hooks and dynamic retirement. No new authority follows from
a manifest declaration. No new runtime ABI major is introduced.

### 1A. Capture the compatibility baseline

Before moving symbols, record root exports, signatures, exceptions, CLI options,
exit codes, diagnostics, package bytes and fingerprints for supported fixtures.
Include existing installed packages, plugin choices and session restore.
Freeze the six PLC8 names and the exact host import policy. Use the same
fixtures for both revisions. A change to an observable contract requires
resolution before cutover.

### 1B. Share the existing nominal ABI

Move the definitions behind the six exports of `loushang.plugin.provider_runtime`
to a standard-library-only `plugin.runtime` leaf. Keep the existing public
module, names, constructors and signatures. Harness re-exports the **same**
objects from its old paths. The leaf owns the immutable requirement values
and structural interfaces for host operations. Keep concrete scope management,
binding and Product selection in Harness. Move transitive pure value types
with their validators once, with compatibility aliases at prior paths.
Express the existing collector surface (owner and add) via a narrow interface
using host-neutral owner and lease contracts. Keep the concrete collector,
lease checks and scope state in Harness. Preserve rejection of invalid context
inputs through a shared nominal collector base and host issuance checks.
A user-constructed context confers no host authority.

The Component Host continues to expose exactly `CapabilityBundleValue`,
`CapabilityDependencyBinding`, `CapabilityFacetBinding`,
`CapabilityProviderContext`, `CapabilityProviderDisposer` and
`CapabilityProviderFactory` through **only** the PLC8 module. Keep the explicit named
`from` import rule. Reject wildcard and plain dotted imports. This limits
the supported API for trusted in-process code and provides no isolation. Both old and
newly authored providers use that path. No package prefix, direct runtime
import grant, version guessing or fallback. Keep one module identity across
host and realm. A lookalike class must still fail the host type check.

This exact allowlist governs Provider Host API imports. Definition evaluation
retains its separate prefix policy, which can expose new Plugin leaves.
Keep these leaves free of host authority. Preserve independent distribution
origin checks for granted dependencies. Verify all three paths separately
in 1G, including denial of an ungranted Provider runtime import.

### 1C. Adapt declarations before activation

Keep `loushang.plugin` as the author entry point. `plugin.sdk` owns immutable
author intents and the public builder facade. The host evaluator retains
execution approval and creates one reservation-bound builder per evaluation.
Implement a narrow SDK-defined builder interface on that host builder,
including effective configuration lookup, submission of typed intents and
one final build. Preserve the decorator's nominal builder check via a shared
base. Only the evaluator's own instance can supply an accepted result.

1. The decorated function receives the facade. It must return None. The
   facade submits intents against the exact reserved contribution IDs.
   Preserve the private reserved-provider bridge for LSP and Arch, including
   configuration validation before description. Translate their existing
   provider metadata at the host boundary. Never expose a registry to authors.
2. Harness Authoring validates source, kind, configuration, authority and
   completeness against the reservation, then compiles through its existing
   builder. Only that builder seals the canonical declaration tuple. The
   decorator returns it unchanged. The evaluator checks object identity.
   Reject duplicates, omissions, forged origins, foreign equal tuples and
   post-freeze writes. Discard failed evaluations before publication.
3. Document contributions enter through the inert decoder and the same
   owner checks. No Definition or factory runs for data-only contributions.
   A valid declaration grants no activation permission.

### 1D. Assign every offline dependency

Move each shared implementation once and route the prior host entry point
to it in the same change. Keep imports acyclic. Runtime uses only itself
and the standard library. Protocol uses standard library and pure Foundation
utilities. SDK can depend on both. The root facade and offline tools sit
above these leaves. Importing a submodule executes the root first, so the
root must avoid pulling in host code or recursively importing an unfinished
facade. Use direct leaf imports internally.

| Existing Plugin files | Target and responsibility |
| --- | --- |
| `__init__`, `_authoring`, `provider_runtime` | Root compatibility exports, SDK intent and skill-action values, shared runtime types and host bridges in 1B–1C |
| `_package`, `_validation`, `_writer`, `_conformance` | Protocol owns strict JSON, locators, symbol references, manifest and engine checks, canonical declaration values and document codecs. SDK owns offline packaging and diagnostics. Share bounded file capture and safe writes below both callers. |
| `_coding_data_scaffold`, `_coding_data_skill_wheel`, `_coding_data_wheel_validation` | Offline tools share resource and theme validation, archive limits, wheel layout and deterministic packaging with the host through pure helpers. |
| `_coding_local_worker_wheel`, `__main__` | Move native format checks, candidate construction and author CLI helpers to offline tools. No Worker launch or installation authority. |

The resource owner keeps the sole descriptor resolution path. Use the same
parser over captured bytes for offline diagnostics and host resolution.
Only the host establishes trusted roots, source identity, admission and live
descriptors. An offline success cannot replace host capture or validation.
Preserve bounded reads, path confinement, duplicate-key rejection and existing
diagnostic precedence. Validation and inspection never execute author code.
Keep explicit developer conformance behind its existing approval and exact
entrypoint checks. Author code invoked there is outside the SDK import promise.

Keep manifest and engine versions unchanged. Preserve index/IR/document
profiles 2/2/1 and local Worker 3/3/2 with their current eligibility rules.
Reject unknown combinations before execution. SDK intents are transient
inputs. There is one canonical declaration IR and no parallel schema.

### 1E. Bind and release through Harness

The runtime adapter is the Binder and Component Host construction boundary.
Build the shared context from the selected provider, effective inputs and
current owner generation. Pass only admitted dependencies sliced to the
requested facets. Keep `dependency(id).require(facet)` checks. Missing optional
dependencies remain absent. Reject missing required facets before calling
the factory. Supply no container, session, raw scope or generic registration.
Retain existing binding inputs and the scoped collector. The Binder alone
commits or rolls back registrations. A retained reference cannot publish
after the scope closes. Generation checks apply at host operations. Arbitrary
Python objects already handed out cannot be forcibly revoked.

Await factory results when necessary. Require the shared nominal bundle and
exact effective facet set before publication. Keep the original bundle for
the paired sync or async disposer, including a valid bundle with wrong
facets. Never pass a foreign value to a typed disposer. On error or
cancellation roll back pending registrations. Cancel only unstarted import
leases. Loader failure marks the realm polluted. Locks committed before
factory invocation survive factory failure. Retire dependents first, retain
cleanup ownership for retryable failures and preserve terminal diagnostics.
Never repeat a successful or terminal release. Do not publish partial graphs.

### 1F. Exercise both production paths

Keep `coding.base` on its document path. Trace `coding.lsp.default` and
`coding.arch.default` through approved Definition, reservation, factory,
use and disposal. Preserve their existing Product dependency grants without
extending them. Separately load a frozen V2 provider and a newly authored
provider through the exact public module without same-distribution grants.
A built-in success alone cannot establish public compatibility.

### 1G. Exit evidence and rollback

Each row requires an executed local result with revision and fixture IDs.
Skipped checks, missing modules and a green aggregate alone are insufficient.
These are proposed implementation checks, separate from design review.

| Owner | Required observations |
| --- | --- |
| SDK | Fresh processes deny every Harness import and check loaded modules for root, PLC8, runtime, SDK, protocol, offline CLI and wheel paths. Scan the full tree for absolute, relative, aliased and dynamic dependencies. Resolve public parameters, fields, returns, nested generics and type aliases. Include injected violations and valid stdlib imports. Zero remaining exemptions. |
| Authoring | Compare sealed results for the three built-ins. Exercise the 1C rejection cases, denied execution and independent activation denial. Verify inert validation with a code execution sentinel. |
| Capabilities | Both unprivileged fixtures load and release. Exercise sync/async, two dependencies, missing optional and required inputs, undeclared access, read without write, stale generation, late registration, wrong types/facets, cancellation, rollback, import pollution, committed lock retention and retryable versus terminal cleanup with object identity and release counts. |
| Resources and packages | Cross-read old and new artifacts with both versions. Compare bytes, fingerprints and diagnostics. Reject malformed JSON, unsupported versions, path escape and oversized inputs. Exercise CLI validation, explicit conformance approval and denial, wheel and scaffold outputs. |
| Worker and Product | Replay existing length-prefixed frames, malformed and noncanonical frames and cancellation. Reopen an existing workspace with settings, plugin selections and session history intact. Verify tools remain usable. |

Sequence each extraction with its compatibility aliases and characterization
checks. Until 1G, record remaining imports explicitly. If parity fails, halt
the rollout and revert the affected extraction and its host wiring together
in reverse dependency order. Restore the prior distribution using unchanged
artifacts and workspace state. No cache purge, state reset or new format is
part of this migration.

---

## Phase 2: High-Value Capabilities

See the [scenario baseline](phase2-goal.md) and [ARD-024](../../decisions/accepted/ARD-024-workflow-provider-boundary.md).
Only the Coding workflow pilot is accepted. Its Product definition governs
the pilot. The Harness definition in section 2.2 and broader criteria below
remain proposals.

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
| Phase 1 | Dependency reversal only | Required, [local 1G evidence](phase1-progress.md) |
| Phase 2 | New capabilities are additive | ✅ Full |
| Phase 3 | Hooks are additive, observation-only | ✅ Full |
| Phase 4 | Internal reorganization, public API preserved | ✅ Full |

### Worker Topology Relationship

Harness Worker owns supervision and framing. Keep the four-byte big-endian
length prefix and bounded canonical UTF-8 JSON body. Any future JSONL proposal requires a
separate transport decision, negotiation, limits and compatibility fixtures.

### Risk Register

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| Phase 1 breaks existing plugins | Medium | High | Staged migration and 1G evidence |
| Capability extraction introduces cycles | Medium | Medium | Phase 0 import comparison |
| Hook performance degradation | Low | Medium | Async parallel hooks + timeout + benchmark in CI |
| Session split breaks composition | Medium | High | Split behind existing facade + integration tests |
| V2 test whitelist conflicts | High | Medium | Review each affected boundary before moving it |

---

## Acceptance And Change Rules

- Each Phase requires independent architecture review before implementation
- Each Phase must be implementable and verifiable without completing later Phases
- Public API breakage requires a major version bump and migration guide
- V2 remains authoritative except for individually accepted replacements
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

Detailed analysis: external reference research (not in product tree)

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
