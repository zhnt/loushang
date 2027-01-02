# Loushang Coding Architecture

[11J2f · 跨入口能力验收](../harnesstui/hosted-entry-acceptance.md) · [三视角评审](../harnesstui/hosted-entry-acceptance-review.md) · [实测与边界](../harnesstui/hosted-entry-acceptance-verification.md)

[11J2e · 托管会话 Goal 与可选能力](../harnesstui/hosted-goal.md) · [三视角复审](../harnesstui/hosted-goal-review.md) · [验证记录](../harnesstui/hosted-goal-verification.md)

[11J2d · 工具进展、审批与用户提问](../harnesstui/hosted-tool-interactions.md) · [评审记录](../harnesstui/hosted-tool-interactions-review.md) · [实现验证](../harnesstui/hosted-tool-interactions-verification.md)

[11J2b · ARD-049 单控制端的 Hosted 能力复用](../decisions/accepted/ARD-049-hosted-client-parity.md) · [公共合同盘点](../harnesstui/hosted-contract-inventory.md) · [独立评审](../harnesstui/hosted-parity-review.md) · [验证范围](../harnesstui/hosted-parity-verification.md)

[11J2a · lmux 首条消息与空界面](../coding/lmux-first-use.md) · [独立评审](../coding/lmux-first-use-review.md)

[11I8 · ARD-048 本机双确认控制移交](../decisions/accepted/ARD-048-control-handoff.md) · [详细设计](../appservice/control-handoff-design.md) · [三视角接受](../appservice/control-handoff-review.md) · [跨端验收](../appservice/control-handoff-verification.md)

[11I6 · GUI 与 lmux 服务端活动观察](../coding/service-client-adoption.md) · [独立评审](../coding/service-client-review.md) · [本地验证](service-client-verification.md)。

[11I4 · ARD-046 服务端授权与只读观察](../decisions/accepted/ARD-046-service-observation.md) · [三视角评审](../appservice/service-observation-review.md) · [11I5 本地验证](../appservice/service-observation-verification.md)，[11I6 客户端验证](service-client-verification.md)。

[11I3 · ARD-045 双向显式配对](../decisions/accepted/ARD-045-local-client-pairing.md) · [详细设计](../coding/local-client-pairing.md) · [独立评审](../coding/local-client-pairing-review.md) · [本地验证](../coding/local-client-pairing-verification.md)

[ARD-041 · Session plugin activation](../decisions/accepted/ARD-041-session-plugin-activation.md) · [Review](../harness/plugin-activation-review.md)

[ARD-040 · Product Composition Selection](../decisions/accepted/ARD-040-product-composition-selection.md) · [Components](../harness/product-selection-design.md) · [Review](../harness/product-selection-review.md)

[ARD-039 · Harness consumer contracts](../decisions/accepted/ARD-039-harness-consumer-contracts.md) · [Review](../harness/consumer-review.md)

[ARD-038 · Harness responsibilities and cross-Product execution](../decisions/accepted/ARD-038-harness-overall-architecture.md) · [Review](../harness/overall-review.md)

[Independent programming capability selection](../decisions/accepted/ARD-036-programming-selection.md) · [Acceptance](../harness/plugin/programming-selection-review.md)
[Programming capability verification](../harness/programming-verification.md) · [Results](../harness/programming-verification-review.md)
[7A programming capability inventory](../harness/programming-inventory.md)
[7D and 7E detail](../harness/programming-adapters-detail.md) · [Review](../harness/programming-adapters-review.md)
[7B detail](../harness/programming-selection-detail.md) · [Review](../harness/programming-selection-detail-review.md)

[Team Plugin environments and release tools](../decisions/accepted/ARD-033-plugin-team-adoption.md)

[Plugin developer verification](../decisions/accepted/ARD-031-plugin-developer-verification.md)

[Local Plugin diagnostics](../decisions/accepted/ARD-030-plugin-diagnostics.md)

[Plugin selection and browser](../decisions/accepted/ARD-029-plugin-session-awareness.md)

[Local Session reload](../decisions/accepted/ARD-028-local-session-reload.md)

[Local Plugin management](../decisions/accepted/ARD-027-plugin-management-center.md)

## Status

- Scope: `coding`
- Parent: Loushang
- Authority: normative — Product boundary with evidence-linked Current summary
- Design status: accepted
- Implementation status: implemented
- Owner: Coding Product

## Accepted Resume Contract

[ARD-026](../decisions/accepted/ARD-026-optional-revision-isolation.md) governs optional provider loss on ordinary interactive admission.

For legacy Plugin recovery on ordinary open and direct restore, see
[ARD-025](../decisions/accepted/ARD-025-plugin-upgrade-admission.md) and
[review and delivery](../harness/plugin/lifecycle-upgrade.md).

Coding owns historical intent, Product compatibility, current execution admission, and same-ID continuation. Binding and resource evidence use the original Transcript commit owner.

The project owner accepted the cross-scope #696 boundaries on 2026-10-12:
[ARD-004](../decisions/accepted/ARD-004-resume-history-and-current-authority.md),
[ARD-005](../decisions/accepted/ARD-005-resume-continuation-commit.md), and
[ARD-006](../decisions/accepted/ARD-006-hosted-resume-readiness-and-admission.md).
The [Delta ledger](../current-target-gap-ledger.md) records remaining work;
acceptance does not establish writable release or performance readiness.

## Scope

Implemented and offline-verified local SDK integration (same-Session slice):
[Goal execution context and Work source recording](../goal-method-work/session-execution-recording.md).
It reuses the existing Session, Work and Multiagent boundaries; its first slice
only connects the local Coding Goal to shared recording and Transcript sources.
It does not enable child execution or change normal CLI/TUI defaults.

The [shared child Session composition](../harness/multiagent/child-session-composition.md)
moves child creation, round adaptation and cleanup into Harness. Coding keeps
roles, model/tool selection, sandbox configuration and its current non-persistent
child policy; the existing Coding factory entrypoint delegates to that mechanism.

Coding is the installed Loushang Product composition root. It turns Harness,
Agent, AI, Method, HarnessWork, Channel, HarnessTUI and TUI contracts into a
coding-specific CLI, SDK and terminal experience.

Coding owns Product semantics and final composition. It does not own a second
copy of reusable Harness mechanisms, the Agent loop, provider protocols, Work
truth, or terminal primitives.

## Current

The internal [package component migration](reports/package-component-migration.md)
records the complete 187-file mapping, preserved import/pickle identities,
compatibility costs and PR #913 delivery evidence. It reorganizes Coding
internally; Harness extraction remains a separate decision after internal convergence.

The [Plugin Manager component migration](reports/plugin-manager-component-migration.md)
records the next fourteen-file batch, its state/lifecycle owner and current
validation status. It was delivered through PR #914. The subsequent
[root component convergence](reports/root-component-convergence.md) moves the
remaining 97 root implementations into focused Coding components, with two
management bindings assigned to transport-neutral owners. The root retains four
Python entries (399 lines) and seven type declarations (137 lines). The report
records complete local checks, compatibility retention and native-platform limits.

The current console entrypoints resolve to Coding CLI/UI implementations; see
the generated
[Current Package Dependencies](../generated/current-package-dependencies.md).

Screen-first native-terminal startup delegates loading input/render ownership
to HarnessTUI on every platform. Coding prepares the Product on main and waits
for joined input handoff before binding its UI. TUI supplies native reader
adapters; see [ARD-009](../decisions/accepted/ARD-009-unified-loading-input-and-terminal-adapters.md)
for behavior and outstanding native platform validation.

Coding currently owns:

- coding prompts, domain vocabulary and Product defaults;
- Product tool and command selection, policy choices and compatibility
  projection;
- model preference/persistence policy over shared AI/Harness mechanisms;
- CLI/SDK composition and final plain/TUI/RPC Product bindings;
- Coding-specific Method/Work/Channel adapters;
- Coding-owned LSP and architecture-analysis capabilities;
- final Coding presentation, surfaces and terminal binding.

Reusable Session, Host/RPC mechanics, tools, resources, extensions, policy,
approval, sandbox, events and conversation mechanisms are Harness-owned.
Product-neutral conversation/TUI composition is HarnessTUI-owned.

The explicit hosted-application library edge uses AppHost for Product admission
and application lifetime, AppService for mux coordination, and AppServer for
the client contract. G14 adds a real Coding canonical Session catalog and
AgentSession/approval projection. Session identities remain in the existing
transcript header; Harness still owns transcript storage and runtime binding.
The [G14 foreground stdio design](../appserver/foreground-stdio-hosted-app-g14.md)
tracks the explicit installed `loushang-hosted` command, verified native
Linux/macOS/Windows behavior and integration status. Existing
Coding CLI/TUI defaults are unchanged; these optional edges do not become
mandatory UI dependencies.

## Workflow pilot

Coding implements [ARD-024](../decisions/accepted/ARD-024-workflow-provider-boundary.md)
for two shipped examples. Save this as `case.json` in the workspace.

```json
{"backend":"plugin","steps":[{"prompt":"hello","expect":{"assistant_contains_any":["hello","HELLO"]}}]}
```

```sh
loushang --workflow-provider=echo --prompt-steps case.json --mode json
loushang --workflow-provider=upper --prompt-steps case.json --mode json
```

The first command returns `hello` and the second returns `HELLO`. The leading
option authorizes the named trusted package for one run, including its
declaration and activation. Both execute in process with host privileges.
Only the path and optional trailing `--mode json` are accepted after the
selector and `--prompt-steps`. The path may be an ordered workflow directory.
Use only ordinary prompts and [text expectations](../harness/plugin/workflow-provider-design.md#invocation-and-input)
in plugin files. Only omitted-backend files need a usable Session model.
The selector is never saved. Omit it to return to built-in workflows.

## Target

Accepted #824 first slice: [hosted Method execution and Work queries](key-designs/hosted-method-work.md).
Accepted #824 second slice: [hosted Goal minimum loop](key-designs/hosted-goal-loop.md),
with [three-view review](key-designs/hosted-goal-loop-review.md); the user accepted
R2 on 2026-11-02. Implementation reuses the canonical Session and Goal/Work authorities.
See the [Goal delivery evidence](../../plans/2026-11-02-hosted-goal-loop.md).
The user accepted Method R2 after three-view review on 2026-11-01. That implementation
connects one authorized application-local SDK entry to the original AppHost
Session and HarnessWork execution; see the [delivery evidence](../../plans/2026-11-01-hosted-method-work.md).

Coding remains a thin but real Product, not an empty facade. It retains domain
policy, Product resources and final composition while shared mechanisms move
behind stable owner contracts.

Accepted target directions include explicit Product Capability composition,
bounded `coding.lsp` and `coding.arch` scopes, Product-owned Method-to-Work
preparation, and evidence-linked architecture/runtime diagnostics. Harness now
owns the implemented Capability Planner/Binder/Runtime/Projector substrate;
`coding.lsp.default` and `coding.arch.default` now share one Product Plugin
composition and one Session graph. Arch remains independently mountable when
LSP is disabled.

## Hosted interactive Goal first use

[11H4](../harness/hosted-goal-lifecycle-design.md) covers explicit Goal creation
on a persistent live Coding Session with pending tools. The [local evidence](../harness/hosted-goal-lifecycle-verification.md)
distinguishes that client port from GUI availability and lmux commands.

## Hosted Repository Goal Slice

The [hosted repository Goal design](key-designs/hosted-repository-goal.md) specifies
reusing the existing bounded repository task, Method, verification and trusted
review through the application-local hosted Goal entry. Its R2.1
[three-view technical review](key-designs/hosted-repository-goal-review.md)
closed its findings; the user accepted R2.1 on 2026-11-02. The local slice is implemented and
[verified offline](key-designs/hosted-repository-goal-implementation.md): 35 new
checks and 126 compatibility checks passed. The pre-existing G16 line-budget
failure was closed after responsibility review; its architecture/scope regression
passed 35 checks. Earlier broad runs remain partial. Calculator and local
repository contracts remain effective.

The accepted [hosted Goal budget and observation design](key-designs/hosted-goal-budget-observation.md)
and [ARD-020](../decisions/accepted/ARD-020-hosted-goal-budget-and-observation.md)
address effective model budgets and an optional lightweight progress view.
The user accepted R1 on 2026-11-02. [Local implementation and validation](key-designs/hosted-goal-budget-observation-implementation.md)
retain full query/wait and completion validation; no online trial is implied.

## Direct Architecture Children

| Child scope | Placement | Current | Target / gap |
| --- | --- | --- | --- |
| [Coding LSP](lsp/README.md) | Coding-owned Product Capability | active implementation slices and tests exist | complete the accepted/proposed lifecycle, passive diagnostics and traceability without moving protocol semantics to Harness |
| [Coding Arch](arch/README.md) | Coding-owned Product Capability | deterministic import graph, cache, providers, CLI and tool pack exist | finish requirements/component/traceability governance and keep LSP consumption optional |

These children are not top-level Loushang subsystems. Coding owns their
placement, activation policy and sibling dependency graph; each child owns its
black-box contract and internal component model.

## Parent-Child And Sibling Rules

- `coding.lsp` and `coding.arch` may depend on narrow Harness workspace,
  process-hosting, tool-composition and lifecycle contracts selected by Coding.
- Harness does not import either Coding capability.
- `coding.arch` remains usable without LSP.
- The optional semantic dependency is consumer-owned by Arch and injected as
  the typed `coding.lsp(semantic)` facet; neither child discovers a peer
  runtime or owns the other's lifecycle.
- Any new sibling dependency requires this parent graph, both child boundaries,
  and an architecture test to change together.

## Current Product Composition

```mermaid
flowchart TD
    USER["CLI / SDK / TUI user"]
    CODING["Coding Product composition"]
    LSP["coding.lsp"]
    ARCH["coding.arch"]
    HARNESS["Harness Session / Host"]
    HTUI["HarnessTUI"]
    TUI["TUI"]
    HWORK["HarnessWork"]
    METHOD["Method"]
    CHANNEL["Channel"]

    USER --> CODING
    CODING -->|selects and binds| LSP
    CODING -->|selects and binds| ARCH
    CODING -->|runs through| HARNESS
    CODING -->|conversation presentation| HTUI
    HTUI -->|terminal substrate| TUI
    CODING -->|optional durable work| HWORK
    CODING -->|optional structured plans| METHOD
    CODING -->|selected boundary adapter| CHANNEL
```

This is a composition view, not a Python import graph.

## Core Invariants

1. Coding does not implement a second Agent loop.
2. Product defaults and domain policy do not leak into Harness.
3. Shared mechanisms have one canonical owner; Coding keeps adapters and
   compatibility projections only where Product meaning exists.
4. LSP and Arch are optional Coding capabilities, not mandatory Agent/AI
   dependencies.
5. Lightweight Session turns do not require Method, Work or Channel.
6. Durable Work facts do not collapse into Session transcript or model todo
   state.
7. Final Product UI remains separate from terminal primitives and
   Product-neutral HarnessTUI interaction.

## Architecture Documents

Read in this order:

1. this Product overview;
2. [Coding System Context](loushang-coding-system-context.md);
3. [Coding Product Boundaries](ARD-001-coding-product-boundaries.md), noting its
   superseded ownership sections;
4. [Harness Current Owner Map](../harness/current-owner-map.md) for shared
   mechanism ownership;
5. the relevant nested scope README;
6. feature specifications, accepted ARDs and executable tests.

Older candidate component inventories and pre-Harness component maps are
historical design inputs when their status points to the Harness owner map.
They are not a second Current Coding topology.

## Low-Token Closeout Slice

The [low-token Goal closeout design](key-designs/goal-low-token-closeout.md)
was accepted by the user on 2026-11-01: a trusted host requests existing full verification without another
model planning call, followed by the original independent review. The bounded
validation target is zero new model calls and at most two Work executions.
It does not reinterpret the prior paused run as completed.
The [three-view design review](key-designs/goal-low-token-closeout-review.md)
closed its design findings. The local implementation passed the repository Goal
regression and a real frozen-candidate closeout: 21 contract and 318 regression
checks, independent approval, then completed/current cold read, with zero new
model calls and two Work executions. The prior paused Goal remains unchanged.

## Current-To-Target Gaps

The [repository Goal review-feedback design](key-designs/goal-review-feedback.md)
is an accepted local SDK slice (user confirmation, 2026-10-28), with focused offline
implementation checks passing. Coding interprets trusted
review findings through existing Goal-linked Work and Blob evidence; it does not
add a shared execution loop or establish generic repository Goal availability.

- `coding.lsp` and `coding.arch` are production-mounted live Graph nodes when
  their selected composition and mount policy enable them;
- LSP has an initial evidence matrix, while external-mutation and broader
  passive-delivery behavior remain partial and its architecture remains proposed;
- Coding Arch has a checked-in Provider Plugin, typed Tool consumer, private
  source-backed index and optional LSP semantic edge; another language
  analyzer remains demand-gated;
- several older Coding documents still require incremental classification as
  superseded or historical;
- Coding is still the only installed Product validating the shared substrate.

## Command execution target

[ARD-022](../decisions/accepted/ARD-022-command-execution-lifetime.md) · [Delivery goal](../harness/command-execution-goal.md)

Select workspace and execution policy within existing admission. Design accepted. See [implementation evidence and gaps](../harness/command-execution-progress.md).
