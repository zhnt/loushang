# Cross-Scope Architecture Decisions

## Status

- Authority: normative — cross-scope decision catalog and placement policy
- Design status: accepted
- Implementation status: partial — existing catalog is implemented; state-directory migration remains pending
- Owner: Loushang architecture

## Purpose

This directory owns Architecture Record Documents whose decisions span two or
more top-level Architecture Scopes. It provides one stable entrypoint for their
ownership, status and reading order. Its current records are accepted decisions
at legacy root paths; new records use the state directories defined below.

An accepted decision in this directory is normative for the boundary it owns.
Its implementation status and supporting evidence remain determined by the
individual record, current source and executable tests.

## Placement Rule

- A decision crossing two or more top-level Architecture Scopes belongs here.
- A decision owned by exactly one scope belongs in that scope's architecture
  package under `decisions/<design-status>/` for new records.
- An identified ARD starts in `draft/` or `proposed/` here when this is its
  common parent. General exploration and delivery plans may remain under
  [`drafts/`](../drafts/README.md); they do not acquire decision authority there.
- Moving a decision does not change its authority by itself; the record's
  status and adoption links establish that authority.

## Naming And Lifecycle

Decision files use:

```text
ARD-NNN-short-decision-name.md
```

Numbering is local to this directory. Once published, an ARD number is not
reused across any state directory. Each record keeps its ID and filename during
state changes. Unselected options remain in the ARD's options/comparison, even
when the accepted choice is to keep Current.

Normal decision states are:

```text
draft -> proposed -> accepted -> superseded
```

`accepted -> superseded` requires an accepted replacement. Reconsideration
creates a new draft/proposal while the old decision remains effective. Review
records are separate from design status. `rejected` is optional for retained
whole-record rejections, not for unselected options.

New records use `draft/`, `proposed/`, `accepted/` and `superseded/` directories,
created only when occupied. Migrate existing records with `git mv` as part of
the scope's documented adoption: update document status, this index, incoming
references and relative links inside the moved record together. Directory,
document and index disagreement is a defect to repair, not a source of inferred
acceptance. Follow the [local decision adoption policy](../governance-profile.md#architecture-decision-adoption).

## Decisions

The following accepted records retain their canonical legacy root paths until
state-directory migration. Their decision status is unchanged. Add future
draft/proposed and superseded groups only when they contain records.

| Record | Status | Boundary | Decision summary |
| --- | --- | --- | --- |
| [ARD-001: Agent Loop Ownership And Extension Shape](ARD-001-agent-loop-ownership-and-extension-shape.md) | Accepted | Agent, Harness and Product adapters | Agent owns the fixed loop skeleton; Harness and Products extend it through explicit injected ports rather than replacing the loop. |
| [ARD-002: Hosting Top-Level Placement And Scope](ARD-002-hosting-top-level-placement.md) | Accepted | Hosting, Harness and trusted host composition | Hosting owns Product-neutral local process, inherited peer endpoint, and atomic child-session mechanisms; caller scopes retain admission, security, protocol, and domain authority. |
| [ARD-003: AppHost Top-Level Placement And Contract Boundary](ARD-003-apphost-top-level-placement.md) | Accepted | AppHost, Product packages, Harness, and optional hosted/launcher siblings | AppHost owns explicit cross-Product routing and scoped Product Runtime bindings; core remains independent of concrete Products, AppServer, Hosting, and UI frameworks. |

### Accepted In State Directories

| Record | Status | Boundary | Decision summary |
| --- | --- | --- | --- |
| [ARD-004: Separate Resume History From Current Execution Authority](accepted/ARD-004-resume-history-and-current-authority.md) | Accepted | Coding, Harness, AppHost, AppService, HarnessTUI | Decode readable history independently of current environment snapshots; admit new execution only under current authority and a separate activation contract. |
| [ARD-005: Commit Resume Binding With The First User Message](accepted/ARD-005-resume-continuation-commit.md) | Accepted | Coding and Harness transcript/session | Co-commit bounded RuntimeBinding and resource evidence with one `agent.message`; reconcile fixed input identity and define reader versus writer rollback boundaries. |
| [ARD-006: Keep Hosted Resume Readiness Inside One Product Binding](accepted/ARD-006-hosted-resume-readiness-and-admission.md) | Accepted | Coding, AppHost, AppService, AppServer, HarnessTUI | Keep preparing inside AppHost's one live Product binding; preserve Ack timing and use durable input lookup for hosted retry. |

| [ARD-007: Correlate Resume Effects In Their Original Journals](accepted/ARD-007-resume-native-effect-correlation.md) | Accepted | Coding, Harness Approval and native Worker owners | Co-register parent context in original native journals; require frozen participation, fenced sealed enumeration, original-owner reconciliation and versioned writer boundaries before writable Resume. |
| [ARD-008: Preserve Workspace Compatibility Across Upgrades](accepted/ARD-008-workspace-upgrade-compatibility.md) | Accepted | Product startup, Plugin storage and Session recovery | Retain compatible storage owners for existing workspaces; future storage changes preserve ordinary startup and data without user resets. |
| [ARD-009: Unified Loading Input And Terminal Adapters](accepted/ARD-009-unified-loading-input-and-terminal-adapters.md) | Accepted | Coding, HarnessTUI and TUI | Share loading ownership and adapt transferable native input; native macOS/Windows validation pending. |
| [ARD-019: Work Facts And Transcript Sharing](accepted/ARD-019-work-facts-and-transcript-sharing.md) | Accepted | HarnessWork, Harness Session/Transcript, Product composition and Goal consumption | HarnessWork supplies default recording and reading mechanisms; Product configures policies and resources. R3.1 semantics accepted 2026-10-29; opt-in full-fact recording/confirmation slice implemented locally; source-binding and migration obligations retained. |
| [ARD-020: Hosted Goal Budget And Observation](accepted/ARD-020-hosted-goal-budget-and-observation.md) | Accepted | Coding, AppService/AppServer, HarnessWork | Product configures effective budgets; original owners enforce them; optional progress preserves full query/wait and completion validation. |
| [ARD-021: Bounded Skill Discovery And Safe Selection](accepted/ARD-021-bounded-skill-discovery.md) | Accepted | Harness Resource owner and Coding | Six-level bounded discovery, explicit roots, partial-safe first startup and complete refresh through versioned readers. |
| [ARD-023: Plugin SDK independence](accepted/ARD-023-plugin-sdk-independence.md) | Accepted | Plugin SDK, Harness and Coding | Phase 1 only. Preserve V2 behavior during dependency reversal. |
| [ARD-022: Command execution lifetime](accepted/ARD-022-command-execution-lifetime.md) | Accepted | Harness, Agent, Coding, HarnessTUI, AppService, AppServer, AppHost and Hosting | Session commands can outlive a wait. Execution ownership, input isolation and bounded observation apply to both bindings. |
| [ARD-024: Workflow provider boundary](accepted/ARD-024-workflow-provider-boundary.md) | Accepted | Coding, Harness and Plugin | Opt-in, sealed workflow provider for prompt-only scenarios. Two trusted examples implemented. |
| [ARD-025: Plugin upgrade admission](accepted/ARD-025-plugin-upgrade-admission.md) | Accepted | Harness and Coding | Reuse validated Desired reads during one legacy recovery. [Evidence](../harness/plugin/lifecycle-upgrade.md) |
| [ARD-026: Optional revision isolation](accepted/ARD-026-optional-revision-isolation.md) | Accepted | Coding, Harness Session, Resources and Plugin management | Preserve verified peers on loss of an optional published artifact. [Review](../harness/plugin/scalability.md) |
| [ARD-027: Local Plugin management](accepted/ARD-027-plugin-management-center.md) | Accepted | Coding, HarnessTUI and Harness | Local queries and explicit fenced data Wheel changes. [Review](../harness/plugin/management-center-evidence.md) |
| [ARD-028: Explicit local Session reload](accepted/ARD-028-local-session-reload.md) | Accepted | Coding, HarnessTUI, Harness Session and runtime | Reopen the current saved conversation using the active selection. [Review](../harness/session-reload-evidence.md) |
| [ARD-029: Plugin selection and local browser](accepted/ARD-029-plugin-session-awareness.md) | Accepted | Coding, Harness and HarnessTUI | Compare workspace and Session packages and prepare local commands. [Review](../harness/plugin/session-awareness-evidence.md) |
| [ARD-030: Local Plugin diagnostics](accepted/ARD-030-plugin-diagnostics.md) | Accepted | Coding, Harness and Plugin | Explain held declarations and inspect candidate Wheels. [Review](../harness/plugin/diagnostics-evidence.md) |
| [ARD-031: Plugin developer verification](accepted/ARD-031-plugin-developer-verification.md) | Accepted | Plugin, Coding and Harness | Check a single project in a disposable Product. [Review](../harness/plugin/developer-check-evidence.md) |
| [ARD-032: Plugin distribution](accepted/ARD-032-plugin-distribution.md) | Accepted | Plugin, Harness and Coding | Explicit distribution and recovery. [Review](../harness/plugin/distribution-evidence.md) |
| [ARD-033: Plugin team adoption](accepted/ARD-033-plugin-team-adoption.md) | Accepted | Plugin, Harness and Coding | Project environments, author tooling and the local center. [Review](../harness/plugin/adoption-evidence.md) |
| [ARD-036: Programming capability selection](accepted/ARD-036-programming-selection.md) | Accepted | Harness, Coding and Plugin | Independent selection including none. [Review](../harness/plugin/programming-selection-review.md) |
| [ARD-037: PPT Product](accepted/ARD-037-ppt-product.md) | Accepted | PPT, Harness, AppHost and Coding | Optional programming and explicit delegation. [Review](../ppt/review.md) |
| [ARD-038: Harness overall architecture](accepted/ARD-038-harness-overall-architecture.md) | Accepted | Harness, Products, AppHost, AppService, AppServer and clients | Responsibility, dependency and execution boundaries. [Review](../harness/overall-review.md) |
| [ARD-039: Harness consumer contracts](accepted/ARD-039-harness-consumer-contracts.md) | Accepted | Harness, AppHost, Coding, HarnessTUI and HarnessWork | Scoped operations and tool contributions. [Review](../harness/consumer-review.md) |
| [ARD-040 Product Composition Selection](accepted/ARD-040-product-composition-selection.md) | Accepted | Coding, AppServer, AppService, AppHost, Harness, HarnessTUI and GUI | [Review](../harness/product-selection-review.md) |
| [ARD-041 Session plugin activation](accepted/ARD-041-session-plugin-activation.md) | Accepted | Coding, Harness, AppHost, HarnessTUI and GUI | [Review](../harness/plugin-activation-review.md) |
| [ARD-042 Mux observation](accepted/ARD-042-mux-observation.md) | Accepted | AppService, AppServer, AppHost and clients | [Review](../appservice/mux-observation-review.md) |
| [ARD-043 Private process observation](accepted/ARD-043-local-mux-observation.md) | Accepted | AppServer, AppService and trusted composition | [Review](../appserver/mux-observation-review.md) |
| [ARD-045 Local client pairing](accepted/ARD-045-local-client-pairing.md) | Accepted | Coding, HarnessTUI, AppServer and HarnessGUI | [Review](../coding/local-client-pairing-review.md) |
| [ARD-046 Service-authorized Mux observation](accepted/ARD-046-service-observation.md) | Accepted | AppService, AppServer, AppHost, GUI, Coding and HarnessTUI | [Review](../appservice/service-observation-review.md) · [Local implementation](../coding/service-client-verification.md) |
| [ARD-047 Foreground Web access](accepted/ARD-047-web-activity.md) | Accepted | Web, AppClient, AppServer | [Review](../appservice/web-activity-review.md) |
| [ARD-048 Explicit control handoff](accepted/ARD-048-control-handoff.md) | Accepted | AppService, AppServer, AppHost, Coding, AppClient, GUI | [Review](../appservice/control-handoff-review.md) |
| [ARD-049 Hosted client parity](accepted/ARD-049-hosted-client-parity.md) | Accepted | HarnessTUI, GUI, Coding, AppHost, AppServer, AppService | [Review](../harnesstui/hosted-parity-review.md) · [Contract inventory](../harnesstui/hosted-contract-inventory.md) |

### Superseded

[ARD-044](superseded/ARD-044-gui-lmux-observation.md) was replaced by [ARD-045](accepted/ARD-045-local-client-pairing.md). [Initial review](../coding/gui-lmux-observation-review.md).

[ARD-035](superseded/ARD-035-harness-coding.md) was replaced in full by [ARD-036](accepted/ARD-036-programming-selection.md).

[ARD-034](superseded/ARD-034-harnesscoding.md) was replaced in full by [ARD-035](superseded/ARD-035-harness-coding.md).

### Draft

| Record | Status | Boundary | Decision question |
| --- | --- | --- | --- |
| [ARD-011: Stage The Immutable Prefix Of A Tool Continuation](draft/ARD-011-stage-tool-continuation-prefix.md) | Draft | Agent, AI, Harness and Coding | Can a proven append-only prefix move historical request and Model Input work into the tool interval while retaining the final durability barrier? |

## Reading And Change Rule

For a cross-scope change:

1. read the affected top-level scope documents;
2. read the relevant ARDs in this catalog;
3. verify Current behavior against source and tests;
4. record Current-to-Target differences explicitly;
5. update every directly affected scope and their nearest common parent when
   adopting a new boundary decision;
6. add or update executable architecture gates for enforceable dependency or
   ownership rules.

This catalog is not a substitute for the
[Loushang Architecture Governance Profile](../governance-profile.md).
