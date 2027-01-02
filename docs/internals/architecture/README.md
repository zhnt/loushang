# Internal Architecture

[11J2f · 跨入口能力验收](harnesstui/hosted-entry-acceptance.md) · [三视角评审](harnesstui/hosted-entry-acceptance-review.md) · [实测与边界](harnesstui/hosted-entry-acceptance-verification.md)

[11J2e · 托管会话 Goal 与可选能力](harnesstui/hosted-goal.md) · [三视角复审](harnesstui/hosted-goal-review.md) · [验证记录](harnesstui/hosted-goal-verification.md)

[11J2d · 工具进展、审批与用户提问](harnesstui/hosted-tool-interactions.md) · [评审记录](harnesstui/hosted-tool-interactions-review.md) · [实现验证](harnesstui/hosted-tool-interactions-verification.md)

[11J2c · 托管终端的有界事件读取](harnesstui/lmux-event-delivery.md) · [技术评审](harnesstui/lmux-event-delivery-review.md)

[11J2b · ARD-049 单控制端的 Hosted 能力复用](decisions/accepted/ARD-049-hosted-client-parity.md) · [公共合同盘点](harnesstui/hosted-contract-inventory.md) · [独立评审](harnesstui/hosted-parity-review.md) · [验证范围](harnesstui/hosted-parity-verification.md)

[11J1 · Harness 跨产品复审与依赖度量](harness/cross-product-assessment.md) · [独立评审与技术接受](harness/cross-product-assessment-review.md)

[11I8 · ARD-048 本机双确认控制移交](decisions/accepted/ARD-048-control-handoff.md) · [详细设计](appservice/control-handoff-design.md) · [三视角接受](appservice/control-handoff-review.md) · [跨端验收](appservice/control-handoff-verification.md)

[11I7 · ARD-047 本机 WebUI 独立接入](decisions/accepted/ARD-047-web-activity.md) · [详细设计](appservice/web-activity-design.md) · [三视角接受](appservice/web-activity-review.md) · [本机验证](appservice/web-activity-verification.md)

[11I6 · GUI 与 lmux 服务端活动观察](coding/service-client-adoption.md) · [独立评审](coding/service-client-review.md) · [本地验证](coding/service-client-verification.md)。

[11I5 · 服务端可选模式及组件设计](appservice/service-observation-design.md) · [独立评审](appservice/service-observation-detail-review.md) · 原 app 与 stop 模式继续有效。

[11I4 · ARD-046 服务端授权与只读观察](decisions/accepted/ARD-046-service-observation.md) · [三视角评审](appservice/service-observation-review.md) · [11I5 本地验证](appservice/service-observation-verification.md)，[11I6 客户端验证](coding/service-client-verification.md)。

[11I3 · ARD-045 双向显式配对](decisions/accepted/ARD-045-local-client-pairing.md) · [详细设计](coding/local-client-pairing.md) · [独立评审](coding/local-client-pairing-review.md)

[11I2 · ARD-043 私有进程观察](decisions/accepted/ARD-043-local-mux-observation.md) · [详细设计](appserver/mux-observation-design.md) · [三视角评审](appserver/mux-observation-review.md)

[11I · ARD-042 进程内多客户端观察](decisions/accepted/ARD-042-mux-observation.md) · [详细设计](appservice/mux-observation-design.md) · [独立评审](appservice/mux-observation-review.md)

[11H1 · 托管长任务整体规划](harness/hosted-execution-overview-r2.md) · [复审与技术接受](hosted-execution-review.md)

[ARD-041 · Session plugin activation](decisions/accepted/ARD-041-session-plugin-activation.md) · [Review](harness/plugin-activation-review.md)

[ARD-040 · Product Composition Selection](decisions/accepted/ARD-040-product-composition-selection.md) · [Components](harness/product-selection-design.md) · [Review](harness/product-selection-review.md)

[Internals](../README.md)

## Status

- Authority: normative — architecture catalog and reading-order policy
- Design status: accepted
- Implementation status: implemented
- Owner: Loushang architecture

This directory contains normative architecture, descriptive Current
architecture, generated facts, proposed designs, validation, references, and
history. Their authority is intentionally different.

Loushang's architecture governance rules are recorded in the
[Architecture Governance Profile](governance-profile.md).

For a design change, follow [Design Review And Evolution](governance-profile.md#design-review-and-evolution).
Use the scope index to find the effective component contract, surviving clauses
and acceptance evidence. Read delivery records for migration history and
verification. Check observed behavior against source and tests.

## Command execution across local and hosted sessions

[ARD-022](decisions/accepted/ARD-022-command-execution-lifetime.md) · [Delivery goal](harness/command-execution-goal.md) · [Design review](command-execution-review.md) · [Implementation review and validation](harness/command-execution-progress.md)

## Harness overall architecture

[ARD-038](decisions/accepted/ARD-038-harness-overall-architecture.md) · [Baseline and independent goals](harness/overall-roadmap.md) · [Review](harness/overall-review.md)

## Start Here

For a whole-system architecture reading:

1. [Architecture Overview (AOD)](architecture-overview.md)
2. [Cross-Layer Architecture Principles](loushang-architecture-principles.md)
3. [Architecture Governance Profile](governance-profile.md)
4. [Subsystems And Architecture Scopes](subsystem.md)
5. [Current Observed Package Dependencies](generated/current-package-dependencies.md)
6. [Current-To-Target Gap Ledger](current-target-gap-ledger.md)
7. the relevant scope README and its accepted decisions

For a current implementation question:

1. source and executable tests;
2. generated Current facts;
3. current owner maps, especially
   [Harness Current Owner Map](harness/current-owner-map.md);
4. accepted boundaries and ARDs;
5. proposed designs, plans, ledgers, reports, references, and history.

For a design question:

1. strategy and requirements;
2. the AOD and architecture principles;
3. parent-scope placement and boundary;
4. scope requirements, specification and final component model;
5. accepted key designs and ARDs;
6. proposed and validation material.

## Truth Planes

Cross-scope #824 first slice: [hosted Method execution and Work queries](coding/key-designs/hosted-method-work.md).
Loushang architecture coordinates the AppHost, AppService, Coding, Method and
HarnessWork boundaries; Coding owns the integration key design. The user accepted
R2 and authorized this application-local slice on 2026-11-01 after three-view
review. Existing ordinary, remote and resume contracts remain unchanged.

| Plane | Role | Normal location |
| --- | --- | --- |
| Facts | Objective repository state produced by source, tests, or generators | `generated/`, source, tests |
| Current | Evidence-linked interpretation of implemented ownership and runtime shape | owner maps and scope README Current sections |
| Target | Accepted normative architecture | AOD, principles, requirements, specifications, component models, accepted ARDs |
| Delta | Explicit Current-to-Target difference | scope gap ledgers and concise README summaries |
| History | Superseded decisions and completed migration material | `history/`, ledgers, reports |

Do not treat Target as implemented, Current as automatically desirable, or
History as a current ownership source. When Current and Target differ, record a
Delta rather than blending the two in one unlabeled diagram.

Drafts, proposals and undecided extensions are candidate directions. Keep them
separate from accepted Target and do not count their absence as implementation
debt. The [Target acceptance rule](governance-profile.md#target-acceptance-in-loushang)
define acceptance evidence and ledger promotion.

## Architecture Scope Tree

The top-level scopes are:

- [AI](ai/README.md)
- [Agent](agent/README.md)
- [Channel](channel/README.md)
- [Coding](coding/README.md)
- [PPT](ppt/README.md)
- [Harness](harness/README.md)
- [Harness TUI](harnesstui/README.md)
- [HarnessWork](harnesswork/README.md)
- [Method](method/README.md)
- [TUI](tui/README.md)
- [Work compatibility/integration](work/README.md)
- [Ontology](ontology/README.md)
- [Hosting](hosting/README.md)
- [AppHost](apphost/README.md)
- [AppServer](appserver/README.md)
- [AppService](appservice/README.md)
- Foundation, represented in the AOD and subsystem map because it is a small
  product-neutral base rather than a large independent architecture package

Cross-scope Architecture Decisions are recorded in the
[Cross-Scope Architecture Decisions](decisions/README.md) catalog, which owns
consequential choices that span two or more top-level scopes. A decision owned
by exactly one scope stays in that scope's own `decisions/` or ARD files.

Established nested Architecture Scopes include:

- [Coding LSP](coding/lsp/README.md), a Coding-owned Product Capability;
- [Coding Arch](coding/arch/README.md), a Coding-owned architecture-analysis
  Product Capability;
- [Harness Multi-Agent](harness/multiagent/README.md), a Harness-owned technical
  capability.

The [Harness Plugin Architecture](harness/plugin/README.md) is the active
nested-scope catalog for a proposed canonical V2 target plus implemented
incremental contracts. Its presence in the scope tree does not advance that
target to accepted status.

The accepted [AppHost Top-Level Placement](decisions/ARD-003-apphost-top-level-placement.md)
gives the existing cross-Product Platform Host role one physical owner.
AppHost G8 contains A0.4 catalog/routing, canonical live bindings, embedded
profile lifecycle, the optional hosted binder over AppServer-owned
contract-only structural ports, and one Coding-owned exact-receipt Product
integration. It remains default-dark and does not move Product semantics,
AppService, server runtime, or Hosting mechanics into AppHost. The accepted
[G9 closure](apphost/hosted-product-v1-closure-g9.md) makes installed
composition, activation, omitted-owner policy, Current deletion, and main
promotion independent decisions. G9.1--G9.2 implement the sole explicit Coding
composition and rollback/crash drill; G9.3 accepts a source-backed `RETAIN`
decision without changing the Current route. G9.4 independently promotes the
capability to `main` while preserving default-dark activation.
The implemented
[G10 explicit canary](apphost/installed-explicit-canary-g10.md) adds one exact,
default-dark installed Coding command that traverses the G9 composition into a
short-lived native Hosting child. Product-owned durable control, bounded
reports, and separate Linux/Windows evidence leave normal CLI/TUI/SDK
ownership, the G9.3 `RETAIN` decision, AppServer/AppService, and named mux
unchanged.
The implemented
[G11 in-process hosted application](appserver/hosted-application-g11.md)
is the first named-mux extraction trigger.  It keeps AppServer protocol,
AppService semantics, Product adapters, and Harnesstui presentation in separate
owners and explicitly excludes listeners, IPC, daemon control, default-route
changes, and Current deletion.
The implemented
[G12 foreground hosted application](apphost/foreground-hosted-application-g12.md)
adds the first explicit AppHost-owned lifecycle composition over AppService and
a Coding-owned foreground Session resolver. It remains an uninstalled
process-local library; AppServer transport, IPC, Hosting, daemon continuity and
default-route decisions remain absent.
The implemented
[G13 durable hosted continuity](apphost/durable-hosted-application-continuity-g13.md)
defines a one-writer durable AppService coordination record and canonical
Session rehydration around that same explicit library edge. It persists no
Product generation or live execution and still grants no listener, daemon or
installed activation.

The implemented [G14 foreground stdio profile](appserver/foreground-stdio-hosted-app-g14.md)
adds AppServer-owned bounded connections and a transport AppClient over
injected byte IO. Its optional AppHost edge orders application settlement;
its explicit installed Product command composes canonical Sessions. This does not
change embedded defaults, grant a listener/daemon, or move G13 recovery into
the transport. Real Product interaction, shutdown and fresh-process recovery
are verified on Linux, macOS and Windows; the G14 record links the exact
native evidence and integration PR.

The [accepted G15 foreground Hosted TUI design](apphost/foreground-hosted-tui-g15.md)
defines the optional A0.5 launcher and explicit client presentation boundary.
Its launcher and global Session-discovery picker remain design-only. G16
delivers the shared terminal shell under a separate detachable connection
lifetime, without activating G15 foreground process ownership.

The implemented G16 local workspace supplies authenticated local connections,
application-owned work that can outlive a client, and the installed
`loushang-mux` Product route. Its
[final delivery record](appserver/detachable-local-workspace-g16.md#final-delivery-acceptance)
records native and isolated-wheel acceptance on Linux/macOS/Windows and main
promotion, separately from the post-merge Hosting regression tracked by G17.0.
Embedded defaults and G14's foreground EOF behavior remain unchanged.

A nested scope is not automatically a top-level subsystem. The parent owns its
placement, composition policy, and sibling relationships; the child owns its
black-box contract and internal component model.

## Scope Documentation Rule

Each scope expands only its direct children. The AOD does not describe LSP
Client internals, Coding does not duplicate Harness internals, and nested scopes
represent their parent and neighboring scopes as black boxes.

Complex scopes may use glossary, local principles, requirements, system
context, boundary, specification, component model, interaction, dependency,
traceability, interfaces, key designs, decisions, generated facts, validation,
reference, and history. Glossary and principles inherit from the parent; local
files contain only domain-specific additions. Smaller scopes should combine
these concerns rather than create empty files.
Follow the [Loushang Architecture Governance Profile](governance-profile.md)
when establishing or normalizing a scope entrypoint.

## Current Facts And Architecture Gates

[Current Observed Package Dependencies](generated/current-package-dependencies.md)
is generated from Python source. It is an observed physical import graph, not a
normative dependency policy or semantic runtime sequence.

Architecture tests under `tests/architecture/` enforce intended, required, and
forbidden dependency direction. Generated facts and normative gates complement
each other:

- facts reveal what exists;
- gates decide what is allowed;
- current owner maps explain ownership;
- target designs describe accepted evolution.

Run `make check-architecture-docs` to verify the generated package graph,
canonical document status metadata, repository-relative links, and retired-mode
drift guards.

## Current And Target Examples

- [Harness Current Owner Map](harness/current-owner-map.md) is the descriptive
  owner-map pattern.
- [Harness Capability Dependency And Mount Lifecycle](harness/capability-dependency-and-mount-lifecycle.md)
  is an accepted Target whose graph owners are implemented while accepted
  Capability IDs may still differ from production-mounted coverage.
- [TUI Traceability Matrix](tui/native-terminal-core/traceability-matrix.md)
  demonstrates requirements-to-design-to-test traceability.
- [Coding LSP](coding/lsp/README.md) demonstrates a nested Product Capability
  architecture package.
- [Hosting H0 Contract Model](hosting/contract-model-h0.md) demonstrates an
  accepted top-level mechanism scope entering implementation through a pure
  contract slice before resource-owner migration.
- [AppHost A0 Contract Model](apphost/contract-model-a0.md) demonstrates a
  cross-Product composition scope entering implementation through immutable,
  standard-library-only values and required ports before routing or activation.

## Draft, Validation, Reference, And History

- [Architecture Drafts](drafts/README.md) contain unresolved proposals and are
  not accepted requirements. New identified ARDs follow their owning scope's
  `decisions/draft/` or `decisions/proposed/` lifecycle; general exploration and
  delivery plans retain their own locations.
- `validation/` records architecture conclusions drawn from tests, comparisons,
  or spikes.
- `reference/` records external or comparative material and is never Loushang
  architecture authority.
- `history/` preserves superseded designs and terminology for traceability.
  Decision records using state directories retain superseded rationale in
  `decisions/superseded/` without a duplicate history copy.

Historical terminology and old paths may remain in non-live material. Do not
rewrite history merely to match current package names, but make its historical
status unmistakable and keep it out of the current reading path.

## Change Governance

A change that crosses an Architecture Scope boundary must update the affected
child and its nearest common parent. New sibling dependencies require both
child contracts, the parent dependency graph, and an executable architecture
gate. Top-level ownership changes also require the AOD, subsystem map, and an
ARD or accepted boundary decision.

Completed migration records remain traceability evidence but must not be used
as the resulting architecture specification.
