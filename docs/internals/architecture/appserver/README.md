# Loushang AppServer Architecture

[11J2f · 跨入口能力验收](../harnesstui/hosted-entry-acceptance.md) · [三视角评审](../harnesstui/hosted-entry-acceptance-review.md) · [实测与边界](../harnesstui/hosted-entry-acceptance-verification.md)

[11J2e · 托管会话 Goal 与可选能力](../harnesstui/hosted-goal.md) · [三视角复审](../harnesstui/hosted-goal-review.md) · [验证记录](../harnesstui/hosted-goal-verification.md)

[11J2d · 工具进展、审批与用户提问](../harnesstui/hosted-tool-interactions.md) · [评审记录](../harnesstui/hosted-tool-interactions-review.md) · [实现验证](../harnesstui/hosted-tool-interactions-verification.md)

[11J2c · 托管终端的有界事件读取](../harnesstui/lmux-event-delivery.md) · [技术评审](../harnesstui/lmux-event-delivery-review.md)

[11J2b · ARD-049 单控制端的 Hosted 能力复用](../decisions/accepted/ARD-049-hosted-client-parity.md) · [公共合同盘点](../harnesstui/hosted-contract-inventory.md) · [独立评审](../harnesstui/hosted-parity-review.md) · [验证范围](../harnesstui/hosted-parity-verification.md)

[11I8 · ARD-048 本机双确认控制移交](../decisions/accepted/ARD-048-control-handoff.md) · [详细设计](../appservice/control-handoff-design.md) · [三视角接受](../appservice/control-handoff-review.md) · [跨端验收](../appservice/control-handoff-verification.md)

[11I7 · ARD-047 本机 WebUI 独立接入](../decisions/accepted/ARD-047-web-activity.md) · [详细设计](../appservice/web-activity-design.md) · [三视角接受](../appservice/web-activity-review.md) · [本机验证](../appservice/web-activity-verification.md)

[11I6 · GUI 与 lmux 服务端活动观察](../coding/service-client-adoption.md) · [独立评审](../coding/service-client-review.md) · [本地验证](../coding/service-client-verification.md)。

[11I5 · 服务端可选模式及组件设计](../appservice/service-observation-design.md) · [独立评审](../appservice/service-observation-detail-review.md) · 原 app 与 stop 模式继续有效。

[11I4 · ARD-046 服务端授权与只读观察](../decisions/accepted/ARD-046-service-observation.md) · [三视角评审](../appservice/service-observation-review.md) · [11I5 本地验证](../appservice/service-observation-verification.md)，[11I6 客户端验证](../coding/service-client-verification.md)。

[11I3 · ARD-045 双向显式配对](../decisions/accepted/ARD-045-local-client-pairing.md) · [详细设计](../coding/local-client-pairing.md) · [独立评审](../coding/local-client-pairing-review.md)

[11I2 · ARD-043 私有进程观察](../decisions/accepted/ARD-043-local-mux-observation.md) · [详细设计](../appserver/mux-observation-design.md) · [三视角评审](mux-observation-review.md) · [实现与验证](mux-observation-verification.md)

[11I · ARD-042 进程内多客户端观察](../decisions/accepted/ARD-042-mux-observation.md) · [详细设计](../appservice/mux-observation-design.md) · [独立评审](../appservice/mux-observation-review.md)

[ARD-040 · Product Composition Selection](../decisions/accepted/ARD-040-product-composition-selection.md) · [Components](../harness/product-selection-design.md) · [Review](../harness/product-selection-review.md)

[ARD-038 · Harness responsibilities and cross-Product execution](../decisions/accepted/ARD-038-harness-overall-architecture.md) · [Review](../harness/overall-review.md)

## First-message model selection (2026-11-17)

Codex, acting as the implementation agent, accepts the AppServer, AppService,
Coding and GUI boundary for the first-message model selection change based on
`5c4f38d55`. The managed connection's read-only `workspace/models` operation
returns the existing `sessionModels` value for a registered Workspace path or
for the global configuration used by a fresh temporary Workspace. The request
holds no Mux or Session authority. AppService delegates the lookup and Coding
resolves the model from its own settings and catalog.

The GUI keeps the choice with the unsent draft. On submission it binds to the
confirmed Session, confirms or applies the choice through the existing Session
controls, and then submits. The GUI regressions exercise a rejected model
selection and a retry against the same Session. A local Chromium and managed
AppHost run checks the project/global defaults, absence of a temporary Workspace
before send, and the selected model ID in the first streaming HTTP request.

## GUI integration review (2026-11-11)

Codex, acting as the implementation agent for PR #885, reviewed the GUI
integration at `1a8c7b840` and accepts the following bounded architecture updates.
The Coding adapter remains the owner of model validation and serialized model
selection. Its 12 additional lines reject unconfirmed models and persistence
failures, bringing the reviewed adapter budget to 510 lines without moving code
out of the measured group. The Web gateway uses AppServer local connection and
record APIs to probe an externally managed Host and releases the probe in
`finally`. It does not acquire Host lifecycle ownership. The architecture
consumer list now includes this explicit gateway dependency. Focused model,
gateway, hosted-application and architecture regressions validate these seams.

[Architecture](../README.md) ·
[AppHost](../apphost/README.md) ·
[G11 In-Process Hosted Application](hosted-application-g11.md) ·
[G14 Foreground Stdio](foreground-stdio-hosted-app-g14.md) ·
[G16 Detachable Local Workspace Design](detachable-local-workspace-g16.md) ·
[G12 Foreground Hosted Application](../apphost/foreground-hosted-application-g12.md) ·
[AppService Hosted Boundary](../drafts/appservice-embedded-tui-hosted-boundary-plan.md)

## Status

- Scope: `appserver`
- Parent: `loushang`
- Authority: normative — A0.4 ports, G11 client contract and explicit G14/G16 connection edges
- Design status: accepted
- Implementation status: implemented — G14 and G16 are delivered on Linux/macOS/Windows, including G16 native connections, real Coding composition and isolated-wheel interactive attach; see the delivery record and subsequent G17.0 baseline regression below
- Activation status: explicit library, `loushang-hosted` foreground command or `loushang-mux` local route; no default-route change
- Owner: Loushang AppServer architecture

Accepted amendment: [ARD-020](../decisions/accepted/ARD-020-hosted-goal-budget-and-observation.md)
and the [Coding budget/observation design](../coding/key-designs/hosted-goal-budget-observation.md)
define an optional application-local progress capability using existing Goal
value types. R1 was accepted on 2026-11-02; the local implementation is recorded
with the Coding design. This does not activate a remote wire contract.

The implemented
[G11 In-Process Hosted Application](hosted-application-g11.md) adds a strict
protocol kernel and transport-neutral `AppServicePortV1` contract here, plus a separate
Product-neutral `loushang.appservice` semantic package.  It adds no AppServer
runtime or external entrypoint.

G14 adds a separately imported connection runtime, bounded framing and stdio
AppClient. It accepts an injected service port and already-owned IO, never
constructs an AppService, and has no process launch or listener authority.
The Product-owned `loushang-hosted` entrypoint composes this explicit route;
it remains separate from the existing default CLI/TUI entrypoints.

G16 adds an explicit local connection library with native private records,
mutual authentication and injected scope ownership. Its sole native-IO adapter
can bind literal loopback or read an explicitly selected endpoint; no automatic
startup, discovery, Product construction or process signaling is granted.
The [G16 final delivery record](detachable-local-workspace-g16.md#final-delivery-acceptance)
records native fault and isolated-wheel terminal acceptance on all three platforms
and promotion to main. G17.0 separately tracks the subsequent Hosting test
regression; historical G16 checkpoints are not rewritten as current status.

G12's optional AppHost application edge consumes the service port for its
in-process view. AppServer neither constructs nor imports that composition.

The [optional execution delivery](../appservice/execution-service-delivery.md)
adds a separate `execution` package for closed values, codecs and client
recovery, plus explicitly selected local execution profiles. The hello binds
the AppService instance and states its retention guarantee. AppService owns
submission registration and cleanup; this transport still owns only request
delivery and borrowed scoped capabilities. Existing v1 frames and default
profiles are unchanged. Native GUI acceptance follows the documented handoff.

## Service Port Names And Legacy Compatibility

Canonical source names adopted in the R2 implementation on 2026-11-09:

| Legacy public type | Canonical import name | Kind |
| --- | --- | --- |
| `AppClientV1` | `AppServicePortV1` | Shared 17-method service Protocol |
| `SessionDiscoveryClientV1` | `SessionDiscoveryPortV1` | Optional discovery Protocol |
| `ExecutionClientV1` | `ExecutionPortV1` | Optional execution Protocol |
| `ResumeInputLookupClientV1` | `ResumeInputLookupPortV1` | Optional Resume lookup Protocol |
| `ManagedMuxCreationClientV1` | `ManagedMuxCreationPortV1` | Optional creation Protocol |
| `ManagedMuxCloseClientV1` | `ManagedMuxClosePortV1` | Optional close/result-read Protocol |
| `appservice.client_scope.AppClientScopeV1` | `appservice.client_scope.ScopedAppServicePortV1` | Concrete application-created authority facade |

Each canonical name is an assignment to the original type object in its
existing module. Old imports, runtime names, Protocol members and exact-type
checks remain compatible. The shared Protocol has no controller or lifecycle
state; the scoped facade implements it while retaining original controller
membership and delivery fencing. AppService still owns semantic operations;
AppServer still owns these Protocol declarations. No scope is split.

The serving connection stores `_service_port`; typed dispatch and foreground
composition name their operation target `service_port`. Public `client=`
parameters, `.client` getters, capability getters and `open_client_scope()`
retain their spellings. Genuine caller facades and remote proxies keep Client
names. The separate `AppServerProductPortsV1` bundle is unchanged.

This delivery improves source vocabulary and serving-path readability. Runtime
reflection and existing exception text can still show legacy Client names.
It changes no method shape, wire value, protocol version, default route,
authentication or accepted-work lifetime. Frozen delivery records retain old
terminology. See the [R2 plan and delivery evidence](../drafts/appclient-contract-rename-plan.md).

## Optional Session Reasoning

Internal acceptance by the implementation agent (Codex), 2026-11-09.
Reviewed the `feature/gui-settings-reasoning` change based on `58a937909`
across HarnessGUI, AppServer, AppService and Coding. Coding projects the
current and available levels from its existing Session control. AppService
retains the attached-member and current-model checks. The GUI requests one
of the returned levels and displays the confirmed value.

The execution hello remains byte-compatible by default. An authenticated
execution client can echo the canonical hello with `sessionThinking: true`
and wait for an identical acknowledgement before attaching. Only that
connection can receive the optional `thinking` model metadata and send
`thinkingLevel` on model selection. An older Host closes the augmented
exchange. HarnessGUI retries the original exchange within the same startup
budget before acquiring attachment authority. The original exchange keeps
the two-field model result and model-only selection behavior.

The reviewed decision keeps level resolution in Coding and uses the
existing model selection authority, with an explicit opt-in to protect
strict legacy decoders. Evidence includes the
[connection](../../../../tests/appserver/test_execution_connection.py),
[protocol](../../../../tests/appserver/test_protocol.py) and
[hosted session](../../../../tests/coding/test_hosted_session.py) regressions
and a Linux native build against an isolated managed AppHost with a
deterministic model transport.

Reviewability budget reconciliation by the implementation agent (Codex),
2026-11-09, against the integrated GUI revision `39efc0910`. The G11 check
accounts for 63 net lines in AppServer protocol values, exports and codecs,
five in AppService's existing model selection authority, and 28 in the Coding
adapter. The counted files and remaining headroom stay the same. The
[G11 architecture test](../../../../tests/architecture/test_hosted_application_g11.py)
continues to check those boundaries.

## Automatic GUI Session Titles

Internal acceptance by the implementation agent (Codex), 2026-11-09.
Reviewed `feature/gui-session-title` based on `6ec51010b` across Coding's
Hosted Session and the existing Model Input boundary. GUI-created sessions
use the `gui-new-` and `gui-default-` continuity prefixes. After a successful
execution settles, an unnamed session can schedule a background title request
using a bounded excerpt of the original first user message. The request uses
the selected model and the existing prepared-request barrier, with an
eight-second budget and no tools.

Both requests write Model Input evidence to the same transcript. The
implementation starts title preparation after the primary execution settles
and lets the primary execution publish its outcome immediately. Follow-up
execution and model selection wait for any in-flight title request so their
transcript writes remain ordered. The Hosted Session cancels and joins the
title task on close. The existing metadata writer persists the title and
signals snapshot readers through a status event without adding a transcript row.

An empty session displays `New Session`. Once the first user message is
recorded, live and restored snapshots display a single-line preview of up to
48 characters until the generated title is stored. If title generation fails,
the preview remains visible and the next successful execution can try again
with the original first message. The
[hosted-session regression](../../../../tests/coding/test_hosted_session.py)
exercises the prepared-request barrier with a deterministic transport and
covers the primary outcome, background title publication and history restoration.

## Accepted Resume Contract

AppServer retains client framing and transport. Product readiness projections preserve old Ack completion timing and negotiate supported continuation behavior.

The project owner accepted the cross-scope #696 boundaries on 2026-10-12:
[ARD-004](../decisions/accepted/ARD-004-resume-history-and-current-authority.md),
[ARD-005](../decisions/accepted/ARD-005-resume-continuation-commit.md), and
[ARD-006](../decisions/accepted/ARD-006-hosted-resume-readiness-and-admission.md).
The [Delta ledger](../current-target-gap-ledger.md) records remaining work;
acceptance does not establish writable release or performance readiness.

## Purpose

The contract-only structural Product port bundle remains the A0.4 stable
sibling-owned type at the AppHost hosted composition edge. Its `ports.py`
module owns only `AppServerSessionIdentityV1` and generic
`AppServerProductPortsV1[Session, Work, Projection, Interaction]` values.
G11's sibling `protocol` package and `client.py` add client-safe vocabulary,
without making AppServer an application service or server runtime.

The bundle is immutable and lifecycle-free. Generic parameters preserve the
exact structural ports selected by optional outer AppHost composition; AppHost
neither defines nor invokes their semantic methods. The bundle contains no generic
command dictionary, `Any` payload, Product Runtime handle, close authority,
path, credential, listener, or transport object.

## Boundary

```text
AppService -> loushang.appserver.protocol
apphost.application -> loushang.appserver.client
apphost.hosted -> loushang.appserver.ports + AppHost attachment contracts
Product hosted profile -> Product public API + loushang.appserver.ports
Harnesstui Hosted Profile -> loushang.appserver.client + protocol
appserver.connection -> appserver.client + protocol + message ports
appserver.remote_client -> protocol + message ports
appserver.local -> native IO + record/auth + injected scope/stop ports

loushang.appserver -/-> AppService / AppHost / Harness / Hosting / Product / UI
AppHost core -/-> loushang.appserver
```

Only `apphost.hosted` imports `ports.py` from AppHost. G11's exact hosted
Session input port is AppService-owned because it expresses service semantics,
not AppHost wiring. G11 adds the sibling
protocol and client abstractions without changing that binder. AppService owns
concrete semantic coordination and its in-process client implementation. The
G14 connection edge now accepts foreground stdio lifecycle and framing.
G16's optional local edge now composes authentication and connection-scoped
authority. Product constructs the real Coding deployment without reverse imports;
the installed interactive terminal borrows only the service port. The delivery record
links the accepted platform evidence. The G14 foreground contract is unchanged.

## Invariants

1. Session identity is copied as bounded Product, continuity, and Session
   identifiers and is not an admission or authorization claim.
2. Session and projection ports are required; Work and interaction ports are
   explicitly optional.
3. The bundle owns no close method. Its AppHost profile attachment owns the
   adapter lifetime.
4. AppServer never imports AppHost. The optional AppHost binder is the outward
   composition edge.
5. G11 protocol values and strict codecs contain no request dispatch, listener,
   authentication, framing, transport, AppService, daemon, or Hosting behavior.

## Evidence

- `tests/apphost/test_runtime.py` validates frozen values, exact identity
  mapping, rejection cleanup, and hosted attachment ownership.
- `tests/architecture/test_apphost_a03_a04_architecture.py` enforces the
  one-way optional dependency and contract-only A0.4 port shape.
- `tests/appserver/test_protocol.py` validates strict G11 codecs and values.
- `app-protocol-v1.schema.json` freezes the public version and operation
  vocabulary; the reference codec owns operation-specific closed payloads.
- `tests/architecture/test_hosted_application_g11.py` rejects reverse service,
  Product, UI and process dependencies; only the exact G16 local adapter may
  construct native connections.
- `tests/architecture/test_foreground_hosted_application_g12.py` retains the
  optional outward consumer and unchanged installed-entrypoint boundary.
- `make check-apphost` retains A0.4/G12 coverage; `make check-appservice` owns
  the G11 semantics and G12 composition evidence.
- G14 connection tests cover bounded dispatch, reserved interrupt capacity,
  caller cancellation, EOF and invalid frames. A native subprocess fixture
  covers byte IO. Native real Product/Harnesstui tests now cover the installed
  command and G13 restart recovery. The [G14 final evidence](foreground-stdio-hosted-app-g14.md#final-acceptance-evidence)
  records 211 passing cases on each native platform and the full-delta
  three-view review; the linked PR records integration status.
- G16 native loopback tests combine the real AppService with synthetic Product
  ports to exercise accepted work, fresh attachments and approval invalidation.
  These do not count as installed Product/TUI or restart-recovery evidence.
- The separate [G16 evidence manifest](detachable-local-workspace-g16-evidence-manifest.json)
  requires exact zero-skip native fault and isolated-wheel terminal reports for
  Linux, macOS and Windows. Platform, installation and terminal backend are
  verified properties, not conclusions inferred from report names. Gate
  implementation is distinct from the observed platform results recorded in
  the [final delivery record](detachable-local-workspace-g16.md#final-delivery-acceptance).

## Command execution target

[ARD-022](../decisions/accepted/ARD-022-command-execution-lifetime.md) · [Delivery goal](../harness/command-execution-goal.md)

Negotiate capabilities and encode bounded values. Design accepted. See [implementation evidence and gaps](../harness/command-execution-progress.md).
