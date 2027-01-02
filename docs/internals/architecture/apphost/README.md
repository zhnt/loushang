# Loushang AppHost Architecture

[11J2f · 跨入口能力验收](../harnesstui/hosted-entry-acceptance.md) · [三视角评审](../harnesstui/hosted-entry-acceptance-review.md) · [实测与边界](../harnesstui/hosted-entry-acceptance-verification.md)

[11J2e · 托管会话 Goal 与可选能力](../harnesstui/hosted-goal.md) · [三视角复审](../harnesstui/hosted-goal-review.md) · [验证记录](../harnesstui/hosted-goal-verification.md)

[11J2d · 工具进展、审批与用户提问](../harnesstui/hosted-tool-interactions.md) · [评审记录](../harnesstui/hosted-tool-interactions-review.md) · [实现验证](../harnesstui/hosted-tool-interactions-verification.md)

[11J2b · ARD-049 单控制端的 Hosted 能力复用](../decisions/accepted/ARD-049-hosted-client-parity.md) · [公共合同盘点](../harnesstui/hosted-contract-inventory.md) · [独立评审](../harnesstui/hosted-parity-review.md) · [验证范围](../harnesstui/hosted-parity-verification.md)

[11J2a · lmux 首条消息与空界面](../coding/lmux-first-use.md) · [独立评审](../coding/lmux-first-use-review.md)

[11I8 · ARD-048 本机双确认控制移交](../decisions/accepted/ARD-048-control-handoff.md) · [详细设计](../appservice/control-handoff-design.md) · [三视角接受](../appservice/control-handoff-review.md) · [跨端验收](../appservice/control-handoff-verification.md)

[11I6 · GUI 与 lmux 服务端活动观察](../coding/service-client-adoption.md) · [独立评审](../coding/service-client-review.md) · [本地验证](../coding/service-client-verification.md)。

[11I5 · 服务端可选模式及组件设计](../appservice/service-observation-design.md) · [独立评审](../appservice/service-observation-detail-review.md) · 原 app 与 stop 模式继续有效。

[11I4 · ARD-046 服务端授权与只读观察](../decisions/accepted/ARD-046-service-observation.md) · [三视角评审](../appservice/service-observation-review.md) · [11I5 本地验证](../appservice/service-observation-verification.md)，[11I6 客户端验证](../coding/service-client-verification.md)。

[11I3 · ARD-045 双向显式配对](../decisions/accepted/ARD-045-local-client-pairing.md) · [详细设计](../coding/local-client-pairing.md) · [独立评审](../coding/local-client-pairing-review.md)

[11I2 · ARD-043 私有进程观察](../decisions/accepted/ARD-043-local-mux-observation.md) · [详细设计](../appserver/mux-observation-design.md) · [三视角评审](../appserver/mux-observation-review.md)

[ARD-041 · Session plugin activation](../decisions/accepted/ARD-041-session-plugin-activation.md) · [Review](../harness/plugin-activation-review.md)

[ARD-040 · Product Composition Selection](../decisions/accepted/ARD-040-product-composition-selection.md) · [Components](../harness/product-selection-design.md) · [Review](../harness/product-selection-review.md)

[ARD-039 · Harness consumer contracts](../decisions/accepted/ARD-039-harness-consumer-contracts.md) · [Review](../harness/consumer-review.md)

[ARD-038 · Harness responsibilities and cross-Product execution](../decisions/accepted/ARD-038-harness-overall-architecture.md) · [Review](../harness/overall-review.md)

[Architecture](../README.md) ·
[ARD-003](../decisions/ARD-003-apphost-top-level-placement.md) ·
[A0 Contract Model](contract-model-a0.md) ·
[G8 Product/Worker Join](product-worker-join-g8.md) ·
[G9 V1 Closure](hosted-product-v1-closure-g9.md) ·
[G9.3 Current Owner Decision](current-worker-owner-decision-g9.md) ·
[G9 Promotion Record](hosted-product-g9-promotion-record.md) ·
[G10 Installed Explicit Canary](installed-explicit-canary-g10.md) ·
[G11 Hosted Application](../appserver/hosted-application-g11.md) ·
[G12 Foreground Hosted Application](foreground-hosted-application-g12.md) ·
[G13 Durable Hosted Continuity](durable-hosted-application-continuity-g13.md) ·
[G14 Foreground Stdio](../appserver/foreground-stdio-hosted-app-g14.md) ·
[G15 Foreground Hosted TUI Design](foreground-hosted-tui-g15.md) ·
[G17 Explicit Hosted Session Workflow](hosted-session-workflow-g17.md) ·
[lmux Managed Contract M0](lmux-contract-m0.md) ·
[ARD-004 A/A Stability Gate vs Interactive Metric Scale (accepted)](decisions/accepted/ARD-004-aa-stability-gate-vs-interactive-metric-scale.md) ·
[Hosted Product Runtime V1 Plan](../drafts/hosted-product-runtime-v1-plan.md)

## Status

- Scope: `apphost`
- Parent: `loushang`
- Authority: normative — accepted AppHost scope boundary
- Design status: accepted
- Implementation status: partial — Hosted Product Runtime G0--G10, G12
  foreground application, G13 durable continuity and G14 foreground connection
  settlement are implemented; G16 has an optional local deployment owner and
  installed Product client/server route delivered on Linux/macOS/Windows;
  G17 implements A0.5 with an explicit foreground Product entry and accepted
  three-platform native/isolated-wheel evidence; delivery is tracked by
  [G17 promotion PR #577](https://github.com/zhnt/loushang/pull/577);
  lmux M0--M4 completed formal acceptance within the limited Linux managed
  profile on 2026-09-22 ([§97](lmux-contract-m0.md))
- Activation status: default-dark; the exact installed G10 canary selects
  Hosting. G12/G13 have explicit library construction and the separate G14
  `loushang-hosted` command; G16 has the separate installed `loushang-mux`
  local route, G17 adds explicit `loushang-hosted-tui`, and the optional
  installed `lmux` preview provides the Linux managed background route.
  Ordinary CLI/TUI/SDK defaults are unchanged
- Owner: Loushang AppHost architecture

## Accepted Resume Contract

[Hosted management and recovery](../gui-session-capabilities.md#恢复与审批决策) specifies explicit first-command admission and recovery observations.

AppHost retains one canonical Product binding and its final close owner. Resume readiness is an internal Product state within that binding.

The project owner accepted the cross-scope #696 boundaries on 2026-10-12:
[ARD-004](../decisions/accepted/ARD-004-resume-history-and-current-authority.md),
[ARD-005](../decisions/accepted/ARD-005-resume-continuation-commit.md), and
[ARD-006](../decisions/accepted/ARD-006-hosted-resume-readiness-and-admission.md).
The [Delta ledger](../current-target-gap-ledger.md) records remaining work;
acceptance does not establish writable release or performance readiness.

## Scope

AppHost is the Product-neutral process-local composition root for admitted
Products. It gives the logical Platform Host one physical owner without making
Harness, Hosting, AppServer, AppService, or a concrete Product own the others.

AppHost is a sibling Architecture Scope and initially remains in the main
`loushang` distribution. A separate distribution requires independent demand
and a later packaging decision.

## Current

The accepted [lmux M0 contract](lmux-contract-m0.md) adds an optional Linux
managed-deployment profile and shared-client/view boundaries. Pure identity,
handoff-state, stop-evidence and layout values, a Linux private-file owner,
SQLite name reservations, clean-instance lifecycle coordination, managed
discovery/connection coordination, cross-process canonical Session writer
admission and the installed `lmux` preview entry are delivered and accepted
in the limited Linux local managed profile (M0--M4, see
[§97](lmux-contract-m0.md)). Native service control (systemd/linger),
cross-machine access, GUI integration and default-route activation remain
outside this profile. This does not change the existing foreground or
explicit G16 lifecycle.

### Hosted Session resource tools

The optional `apphost.integrations.resource_tools` adapter binds
`HostedResourceAccess` to the standard Harness tool definitions for new and
resumed Sessions. Harness enforces the execution profile and live Workspace
checks on each operation. Coding selects when to expose resource tools and
supplies its approval policy. Host reference enumeration uses scoped
Workspace operations.

### Hosted Session user choice

The AppHost Session integration owns `ask_user` registration, the guard on
Tool-call arguments, and recovery of an unanswered choice from the active
transcript branch. Coding controls where the Tool is exposed and supplies
the result tag used by its existing transcripts.

### Managed workspace deletion

Clients explicitly confirm session deletion with `delete-workspace-with-history`.
AppService holds workspace admission while removing the selected workspace's
members through Mux continuity and settling their Sessions. Coding removes
transcripts through its existing maintenance owner, covering both the logical
store and any historical stores associated with that workspace. AppHost
removes the registration after cleanup. Transcript maintenance takes its
deletion authority exclusively from AppHost-owned session stores. The
original `delete-workspace` request keeps its existing admission rules.

Codex accepted this boundary on 2026-11-20 for the
`feature/gui-workspace-delete-feedback` candidate based on `18ccbaea3`.
The review covered the confirmation contract, Mux continuity, transcript
ownership and registry publication. Linux evidence includes a Chromium
deletion through the Rust Web bridge and a real local AppServer, transcript
and project-file checks after restart, and retry after interrupted cleanup.

A0.1 supplies immutable standard-library contracts and exact validation for:

- Product and profile descriptors;
- path-free Session identity envelopes and candidate references;
- Product factory, candidate validator, importer, runtime/profile binding, and
  subject-bound admission source/lease contracts;
- the injected Session identity/catalog port;
- immutable catalog input generations; and
- bounded failures and observations.

A0.2 adds:

- an atomic owner over immutable admitted generations, with one exact
  catalog-owned pin per Product/profile and an independent exact pin per route;
- compare-and-swap generation replacement and retirement fencing that never
  retargets an already returned route;
- explicit create, resume, and Product-owned migration routing through the
  injected Session identity owner; and
- one AppHost-owned optional Harness integration that projects only explicitly
  bound existing discovery sources and delegates canonical creation to an
  injected owner.

The router returns the public minimal `PreparedProductRouteV1` surface,
containing only immutable descriptor/generation/binding facts and close
ownership. It exposes neither a factory nor an opened Product capability. The
Catalog's Product-pin acquisition remains a private Router friend seam, so a
caller cannot bypass routing.

A0.3 adds:

- `AppHostRuntimeV1`, the sole process-local owner of a canonical live Product
  Runtime per `(product_id, continuity_id, session_id)`;
- private pre-runtime Router seams that derive or recover the complete binding
  key before current-generation admission when the identity already exists;
- a full-generation runtime bundle pin retaining the selected Product
  validator/factory and every supported profile factory for the binding's
  lifetime;
- single-flight construction, independent profile attachment leases, exact
  Session fencing, stale-detach safety, cancellation compensation, retryable
  dependency-ordered cleanup, and bounded monotonic shutdown phases; and
- callback-domain re-entry rejection before an owner wait can deadlock.

A0.4 adds one optional `apphost.hosted` binder. A hosted profile factory maps
the runtime's non-owning Product view into the contract-only
`AppServerProductPortsV1` bundle owned by `loushang.appserver.ports`. The binder
checks exact Session identity and returns an owned hosted attachment, but never
invokes Session/Work/projection/interaction ports or constructs AppService,
protocol, listener, connection, or transport state.

The private optional [Session control bridge](session-control-bridge-convergence.md)
keeps the former Product adapter's wire conversion in AppHost integration.
It directly reuses Harness Session operations and model selection, while each
original Product facade retains its actual class, binding and observation hooks.
It creates no Session, input queue, listener or journal. AppService retains scope
authorization; the separate discovery/canonical Harness adapter remains dark.
This internal relocation does not add a default route or core-facade export.

The private [foreground Product ownership adapter](foreground-product-ownership-convergence.md)
adopts returned Sessions, validates the original binding contract, and retains
unpublished cleanup debt. Its Session owner is also the scoped runtime and
reuses the existing non-owning Product view. Coding keeps its public factory,
Product identity and Session/catalog selection; delivered Session ownership
continues to transfer to the original AppHost runtime.

G14's separate optional `apphost.foreground.HostedForegroundRuntimeV1` adopts
an already recovered G13 application and injected byte IO. It serves one
connection, treats EOF as terminal, and settles connection work before invoking
G13 application close. Failed or timed-out cleanup retains its owner for retry;
the G13 lease cannot be released ahead of unfinished connection work. This edge
does not enter the core facade, choose paths/Product factories, or own process
launch/exit. The separate Coding `loushang-hosted` command composes this edge;
[G14 final evidence](../appserver/foreground-stdio-hosted-app-g14.md#final-acceptance-evidence)
records real Product validation on Linux, macOS and Windows.

The [accepted G15 design](foreground-hosted-tui-g15.md) specifies A0.5 launch
ownership and a Harnesstui hosted shell. G17 now implements its optional launcher,
explicit Product entry and cwd/home Session picker; entry re-review passed and
native acceptance remains pending. G16 separately delivers the shared terminal
shell under detachable connection ownership; G14 EOF remains terminal.

The [accepted G16 design](../appserver/detachable-local-workspace-g16.md)
supplies that separate local deployment boundary. The optional
`apphost.local.HostedLocalRuntimeV1` now binds a ready recovered application to
AppServer's authenticated local listener. Public application methods select
scoped authority before any legacy client is borrowed, create owned client
scopes and fence admission synchronously. The local edge adopts its private
record directory and application, waits for the stop reply attempt, then
settles connections/directory before G13 releases its lease. All stop phases
share one monotonic budget; timed-out tasks remain owned, and a new budget
requires an explicit completed-attempt retry. Client EOF does not stop the
application. The installed `loushang-mux` Product route and interactive shell
now compose this edge with native three-platform delivery evidence. It does not
activate Hosting service control or change the foreground owner above.

Existing Product-specific bootstrap/CLI/TUI paths remain authoritative and do
not import the G9 composition. The one installed explicit factory may
instantiate the catalog, runtime, selected profiles, and G8 Product
registration only after an exact typed Hosting activation request.

The implemented [G8 Product/Worker Join](product-worker-join-g8.md) is the first
concrete Product composition without changing AppHost core. The Coding-owned
outer adapter implements the existing Product factory/runtime ports and retains
all Worker authority inside Coding/Harness. Its explicit registration helper is
uncomposed and grants no activation authority by itself.

The accepted [G9 V1 Closure](hosted-product-v1-closure-g9.md) separates installed
composition, explicit activation, omitted-owner policy, Current deletion
decision, and main promotion. G9.1--G9.2 implement the explicit composition and
rollback/crash drill; the accepted G9.3 decision retains Current after a
source-backed entrypoint and eight-condition deletion audit. No Current source
or route changes, and omission remains Current. The
[G9 promotion record](hosted-product-g9-promotion-record.md) closes G9.4 on the
exact reviewed lane head and records capability availability on `main` without
activation.

The implemented [G10 Installed Explicit Canary](installed-explicit-canary-g10.md)
provides the first installed, exact-command path through the G9 composition and
a real short-lived Hosting child. It remains a canary rather than a normal
Coding session route. Its Product-owned durable enable/rollback control,
bounded report, lazy CLI edge, source-backed inventory, and separate
Linux/Windows evidence are retained by the AppHost quality gate.

The implemented sibling
[G11 Hosted Application](../appserver/hosted-application-g11.md) adds an
explicit in-process AppService and Harnesstui Hosted Mux Profile. It does not
compose through AppHost, select Hosting, or change this scope's runtime. The
A0.4 binder still consumes only AppServer's structural `ports.py`; AppServer's
new protocol/client contract and AppService remain sibling-owned.

The implemented
[G12 Foreground Hosted Application](foreground-hosted-application-g12.md)
defines the first explicit optional composition of AppHost, AppService and a
Coding-owned foreground Session resolver. It is a process-local library only:
no transport, Hosting owner, installed route or default change is claimed.

The implemented
[G13 Durable Hosted Continuity](durable-hosted-application-continuity-g13.md)
target adds an optional application-record lease around the same composition.
It keeps desired MuxSpace/Session coordination in AppService, always re-admits
the current AppHost generation, and leaves Product/Harness as Session recovery
truth. `apphost.continuity` owns the lease-last lifecycle and Coding supplies
the current-generation canonical recovery edge. It grants no transport or
process owner and installs no entrypoint itself; G14 selects it through its
explicit Product command, and G16 selects it through `loushang-mux`.

G16's optional local deployment is now composed with real Coding through the
shared Product bootstrap and installed `coding.cli.mux` command. AppHost
owns application settlement after Product startup handoff; its public read-only
`accepting` fact prevents a startup delivery from announcing ready after stop.
The [G16 final delivery record](../appserver/detachable-local-workspace-g16.md#final-delivery-acceptance)
records three-platform native/isolated-wheel acceptance and main promotion.
G17.0 tracks the subsequent Hosting handle-isolation test regression separately;
it neither activates A0.5 nor changes application ownership.

The [G17 incremental workflow](hosted-session-workflow-g17.md) has passed its
independent three-perspective design review for bounded Session discovery, the
shared shell picker, A0.5 foreground launch ownership and installed three-platform
acceptance. Discovery values/codec, profiles, Product reads, AppService views and
the shared picker are implemented. The optional launch owner is composed into
the explicit foreground client; entry and implementation re-reviews passed.
On `49952155`, [AppService CI](https://github.com/zhnt/loushang/actions/runs/34245326853)
passed all 15 jobs: all eight installed workflow families on each of Linux,
macOS and Windows with zero skips; four Darwin native workflows; six Darwin
public-API primitives, including owned-group settlement; five Windows native
cases; all six G16 native/wheel jobs; and all three platform quality jobs.
The default editable suite does not activate the dedicated wheel-only selector.
Historical failures and their corrections remain in the incremental workflow
record. Main-integrated `1cd08a57` subsequently passed all 66 final jobs in
[unified CI](https://github.com/zhnt/loushang/actions/runs/34247900896), including
fresh three-platform eight-family acceptance. The [acceptance record](hosted-session-workflow-g17-acceptance-record.md)
separates immutable implementation evidence from the live promotion state in
[PR #577](https://github.com/zhnt/loushang/pull/577) and local-refresh tracking
in [#572](https://github.com/zhnt/loushang/issues/572).
The activation status above is unchanged.

## Target

The accepted target adds, by separately reviewed slices:

1. an immutable admitted Product/profile catalog and explicit router;
2. request-bound, revision-pinned Session candidate routing and explicit
   Product-owned compatibility import;
3. one canonical live Product Runtime binding per Session identity;
4. orthogonal embedded delivery-profile composition; and
5. optional hosted and serialized-launch adapters.

A203 places complete shared client connection configuration in the existing
optional `client_preferences` owner, reusing the original Harness Config atomic
writer. The preference SQLite table and connection JSON/serialization lock keep
their separate existing protocols. Code retains request/platform policy and
public reexports; this adds no core facade or runtime construction. See the
[accepted connection-state design](../harness/key-designs/client-connection-state-convergence.md).

A205 adds complete same-object managed command run/close/probe/native retirement
within the optional integration family. Existing managed owners retain actual IO;
Code keeps qualification, selection, presentation and UI/Runner bindings. No new
core facade, command instance or Task engine is introduced. See the
[managed lifetime design](../harness/key-designs/managed-command-lifecycle-convergence.md).

## Owns

- AppHost Product/profile contract vocabulary;
- immutable admitted catalog projection and explicit Product routing;
- canonical process-local Product Runtime binding identity and lifetime;
- deployment-profile selection and binding;
- process-level admission fencing and ordered Product Runtime release; and
- optional outward hosted/launcher adapters when separately accepted.

## Does Not Own

- Product kernels, Product policy, prompts, tools, resources, or presentation;
- Harness Runtime Profile, Capability, Plugin, Session, Transcript, Blob, Work,
  Policy, Approval, or Sandbox implementations;
- cwd, home, `$LOUSHANG_HOME`, Session store, or filesystem discovery;
- AppServer listener, transport, connection, authentication, or framing;
- AppService membership, subscription, presenter, or aggregate semantics;
- Hosting process, endpoint, containment, or service-instance mechanisms;
- UI rendering, clipboard/image capture, logs, traces, or artifact storage; or
- implicit Product selection or same-attempt owner fallback.

## Dependency Boundary

```text
Product package integration -> AppHost contracts
AppHost core -> Python standard library

Coding G8 integration -> AppHost public facade + Coding/Harness Worker values

AppHost catalog/router -> AppHost contracts + injected Product ports
A0.3 embedded profile -> AppHost contracts + injected Product/profile ports
A0.4 hosted binder -> AppHost contracts + AppServer structural port bundle
future launcher -> AppHost serialized values + Hosting contracts

AppHost optional Harness integration -> public Harness owner + AppHost contracts
Hosting / AppServer / AppService -/-> AppHost
AppHost core -/-> Harness / Hosting / AppServer / AppService / concrete Product
AppHost optional application -> AppService + AppServer client contract
```

Optional edges may not be introduced through the core facade merely for
convenience. Concrete Product imports occur only in trusted outer composition,
after Product/OEM admission, never through a derived module name.

## Core Invariants

1. Every route carries an explicit `product_id`; AppHost never guesses or
   silently falls back.
2. A Session Identity Envelope is routing input, not authority. The selected
   Product validates the finally claimed candidate and continuity before
   factory effect. New Sessions begin from an explicit Product request and the
   canonical Session owner mints and atomically establishes their identity.
3. AppHost receives path-free candidate references. Discovery owners choose
   cwd/user-global scopes and retain exact source revisions.
4. Create and resume have different first linearization points. Resume derives
   its complete binding key from the envelope before registry lookup. Create
   first looks up an existing idempotency record. If absent, it pins the
   explicit current Product and performs create-if-absent; then it branches on
   the newly known key. An existing compatible binding closes any provisional
   current pin and joins only its retained generation; a fenced binding fails;
   only an absent binding may validate/build using the current compatible pin.
5. Catalog generations are immutable. Replacement fences new pins while old
   Session bindings retain their exact admission/content generation.
6. Product identity and delivery profile are orthogonal.
7. Exactly one live binding owns a Product Runtime for one
   `(product_id, continuity_id, session_id)` key; profile/mux attachments are
   leases over a non-owning profile view, not runtime owners.
8. Python factories and live handles never cross a process boundary.
9. Cleanup evidence is owner-specific: Product detach, AppServer drain,
   Hosting process exit, and durable Session persistence cannot synthesize one
   another.
10. A0.1 performs validation only. A0.2 may invoke only admission, Session
    candidate, Product validator, importer, and cleanup ports; it never invokes
    a Product factory or profile factory. Only A0.3's private runtime path may
    invoke them.
11. The optional Harness integration receives exact source bindings from outer
    composition.
    It never derives a path from cwd/home scope, treats a candidate token as a
    path, or creates a second Session index.
12. The Coding-owned G8 adapter joins PLC9C5 Product/native Worker activation
    to AppHost without moving Worker policy into AppHost; the route remains
    default-dark.
13. The optional Harness integration seals at most 8 MiB from one no-follow
    descriptor. It accepts only an unchanged pre/post full stat snapshot and
    claimed reads use immutable bytes rather than the descriptor or path.
14. Failed unpublished Router cleanup remains Router-owned and retryable;
    `settle_pending_cleanup` and Router close join it without exposing owners.
15. The optional Harness integration independently fences its own calls and
    adopts every raw canonical candidate before projection validation. Rejected
    returns remain adapter-owned until `settle_pending_cleanup` or adapter close
    joins their successful settlement; the Router need never observe the raw
    return.
16. A POSIX descriptor owner relinquishes its descriptor number before calling
    `close(2)`. A post-effect or otherwise ambiguous close error is recorded as
    cleanup evidence, but that integer is never retried because the kernel may
    already have released and reused it.
17. Canonical delegation is default-dark and bounded to eight concurrent
    provider calls. Before starting another call, the adapter drains prior
    unpublished cleanup debt; unresolved debt rejects the call before the
    provider runs. Together, the fence and limit bound retained malformed raw
    owners without weakening adopt-before-validation.
18. An existing live key validates and attaches only through its retained
    generation bundle. Catalog replacement cannot redirect it to a new
    validator, runtime factory, or profile factory.
19. Runtime close precedes release of its Product/profile generation bundle.
    An unresolved dependent closer fences every prerequisite owner; retry
    resumes at the exact debt rather than synthesizing release.
20. A0.4 carries AppServer-owned typed structural ports but does not call them.
    Port behavior, logical detach, protocol, listener, and transport ownership
    remain outside AppHost.
21. Main promotion, explicit route activation, omitted-owner change, and
    Current-owner deletion are separate decisions. None is inferred from
    another, and a valid G9 retention decision may keep Current.
22. G10 may activate only through the exact installed canary command. Its
    ephemeral identity cannot read or write user Sessions, and a successful
    canary cannot authorize normal-session migration or Current deletion.
23. G12 hosted create carries optional requested continuity and discovery
    scope in the existing create-if-absent request. Router checks both against
    the canonical projection before a Product factory effect; callers that omit
    the fields retain the A0 create contract.
24. The optional G12 application owner fences and closes AppService before
    AppHost Runtime shutdown, then settles Product-factory construction debt.
    It is absent from the core facade and grants no transport or process owner.

## Delivery Sequence

| Slice | Delivery | State |
| --- | --- | --- |
| A0.0 | accepted placement, scope, component boundary, glossary, and parent architecture gates | accepted |
| A0.1 | standard-library Contract Model and immutable catalog-input validation | implemented, uncomposed |
| A0.2 | catalog/router, exact admission-pin verification, idempotent Session create/candidate adapter, and explicit importer over fakes | implemented, uncomposed |
| A0.3 | canonical live-binding registry, scoped runtime lifecycle, and embedded profile | implemented, uncomposed |
| A0.4 | optional hosted binder over the contract-only AppServer structural port bundle | implemented, uncomposed |
| A0.5 | optional serialized launcher | composed by G17; integrated acceptance on `1cd08a57`; promotion tracked by PR #577 |
| G8.0 | cross-scope Product/Worker join boundary and executable guards | accepted |
| G8.1 | Coding Product registration/factory, exact receipt join, and frozen profile projection | implemented, uncomposed |
| G8.2 | concrete Coding canary normal-close lifecycle and Product compatibility | implemented, uncomposed |
| G8.3 | multi-profile/Session, cancellation, retry, shutdown, and retained evidence gates | implemented, uncomposed |
| G9.0 | production-composition, operational-drill, Current-deletion, and main-promotion closure contract | accepted; no source or activation change |
| G9.1 | sole Product-owned installed composition with explicit opt-in | implemented, default-dark |
| G9.2 | rollback/crash drill and retained Linux/Windows evidence | implemented; Windows retained by CI |
| G9.3 | entrypoint inventory and Current-owner RETAIN/DELETE decision | implemented; `RETAIN` accepted |
| G9.4 | architecture reconciliation and lane-to-main promotion | implemented; promoted default-dark |
| G10.0 | installed explicit canary boundary, durable control, evidence, and threat model | accepted |
| G10.1--G10.4 | Product control journal, native canary, lazy CLI route, retained cross-platform evidence, and promotion | implemented, explicit and default-dark |
| G12.0 | optional foreground hosted-application boundary, owner order, threat model and design review | accepted |
| G12.1--G12.4 | AppHost application owner, Coding foreground resolver, explicit vertical canary and promotion evidence | implemented; explicit library only |
| G13.0 | durable coordination record, one-writer lease, atomic recovery, retirement boundary and design review | accepted |
| G13.1--G13.2 | continuity store and AppService transactions/recovery | implemented |
| G13.3--G13.4 | AppHost/Product composition, Harnesstui restart evidence and closure | implemented; explicit library only |

## Evidence

- `tests/apphost/test_contracts.py` proves exact value and catalog validation;
- `tests/architecture/test_apphost_a0_contract.py` proves package shape,
  standard-library-only imports, parent adoption, and absence of runtime or
  optional dependency edges;
- `tests/architecture/test_apphost_a02_architecture.py` proves lookup-first
  create, no factory effect, the one-way optional Harness integration, and absence of
  production consumers;
- `tests/apphost/test_catalog.py`, `tests/apphost/test_router.py`, and
  `tests/apphost/test_harness_session_integration.py` prove the A0.2
  admission, replacement, candidate, scope, migration, race, and rollback
  matrix;
- `tests/apphost/test_runtime.py` proves single-flight multi-attach, retained
  generation validation/profile binding, cancellation, construction rollback,
  stale detach, dependency-ordered close, shutdown deadline/retry, re-entry,
  and hosted identity mapping;
- `tests/architecture/test_apphost_a03_a04_architecture.py` proves that the
  runtime stays in the standard-library-only core, the hosted edge remains
  wiring-only, and the A0.4 structural ports remain contract-only after G11.
  A80's optional canonical Transcript catalog consumes reviewed protocol and
  discovery values on the same original Product catalog instance; this adds no
  hosted binder, service, transport or default entrypoint. See the
  [accepted custody design](../harness/key-designs/canonical-transcript-catalog-custody-convergence.md);
  A202 extends that same optional owner with complete workspace collection
  routing and retirement. Existing WorkspaceRegistry and child Transcript owners
  retain native IO; Code keeps the actual catalog class, old-store/Windows
  construction, candidate-open policy and thin workspace response adapter.
  There is no additional AppHost, registry, Session owner or core-facade edge.
- `tests/coding/test_apphost_product.py` and
  `tests/architecture/test_hosted_product_runtime_g8_join.py` prove the exact
  G8 receipt, recovery, ownership, multi-profile/Session, fault, cleanup, and
  dependency matrix;
- `hosted-product-g8-evidence-manifest.json` pins the zero-skip G8 case set;
  PLC9C5 separately retains Linux and Windows native/Product evidence;
- `tests/coding/test_apphost_composition.py`,
  `tests/architecture/test_hosted_product_runtime_g9_closure.py`, the
  source-backed `hosted-product-g9-entrypoint-inventory.json`, and
  `hosted-product-g9-evidence-manifest.json` prove the G9.1--G9.2 explicit
  composition, default-dark source facts, rollback/crash matrix, exact
  dependency edge, and separate Linux/Windows report identities;
- `current-worker-owner-decision-g9.md` and
  `hosted-product-g9-promotion-record.md` prove the G9.3 `RETAIN` decision and
  G9.4 exact-head default-dark promotion independently;
- `tests/coding/test_apphost_canary*.py`, `tests/coding/test_cli_apphost.py`,
  `tests/architecture/test_hosted_product_g10_explicit_canary.py`, and
  `hosted-product-g10-evidence-manifest.json` prove exact lazy dispatch,
  durable selection, ephemeral Session identity, native Hosting ownership,
  bounded reporting, rollback, cancellation cleanup, and inventory v3 on
  Linux and Windows;
- `tests/apphost/test_application.py`,
  `tests/coding/test_hosted_application.py`, and
  `tests/architecture/test_foreground_hosted_application_g12.py` prove the G12
  optional Product-neutral lifecycle owner, canonical Coding create/resume,
  exact lease/binding cleanup, vertical AppClient/Harnesstui path, inventory
  v5 and unchanged installed routes;
- `make check-apphost` runs the focused lint, typecheck, and contract suite;
- `make check-architecture-docs` validates parent documentation integrity.

Passing these gates proves A0.4 mechanics, the default-dark G8--G9 concrete
Product composition, the explicitly selected short-lived G10 canary, and the
explicit foreground in-process G12 library. It grants no default Product,
normal-session Hosting route, AppServer transport, launcher, omitted-owner
change, or Current deletion.

## Command execution target

[ARD-022](../decisions/accepted/ARD-022-command-execution-lifetime.md) · [Delivery goal](../harness/command-execution-goal.md)

Compose hosted bindings and settle application shutdown. Design accepted. See [implementation evidence and gaps](../harness/command-execution-progress.md).
