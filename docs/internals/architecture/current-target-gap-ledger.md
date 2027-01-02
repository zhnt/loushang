# Loushang Current-To-Target Gap Ledger

## Status

- Authority: descriptive — derived Delta summary
- Design status: accepted
- Implementation status: not-applicable
- Owner: Loushang architecture; detailed gaps remain scope-owned

## Scope

This ledger records cross-system architecture differences and candidate
directions that need top-level visibility. Detailed feature gaps remain in the
owning scope. Apply the method's
[Target acceptance rule](governance-profile.md#target-acceptance-in-loushang):
only the first table records implementation differences from accepted Target.
The ledger's own status does not accept a row, and design acceptance does not
set a delivery date or authorize activation.

## Accepted Target Deltas

Each row identifies an accepted contract and its acceptance evidence. Optional
or conditional boundaries remain bounded by that contract; a later extension
needs its own acceptance. Current summaries link to scope evidence rather than
claiming acceptance from implementation alone.

| Area | Acceptance | Classification | Current | Accepted Target | Acceptance evidence / owner |
| --- | --- | --- | --- | --- | --- |
| Harness composition and consumer boundaries | accepted | partial | [11B](harness/consumer-verification.md) reduced private import records from 95 to 75. [11C](harness/session-consolidation-verification.md) reduced them to 72 with standard pack declarations and a committed history view. [11C1](harness/assembly-verification.md) removed the Session assembly back references. [11C2](harness/startup-verification.md) separated startup from Coding lifecycle policy. [11C3](harness/lifecycle-verification.md) removed the remaining Session runtime cycles in recovery, graph lifecycle, inspection and installed Continuity. Type-only back references remain. [11D](harness/resource-binding-verification.md) separated binding rules from lockfile writes and removed the runtime cycle. Windows directory handling and verified Wheel transfer still have internal cycles. [11F](harness/hosted-tools-verification.md) makes registered tools visible before first execution in Hosted Coding. Tool mutation still needs the published pack. [11G](harness/product-adapters-verification.md) reports held plugins and effective Skills. Hosted creates coding-standard sessions without Arch. Workspace management stays local. | Narrow consumer operations and verify equivalent supported operations under matching conditions. | [ARD-038](decisions/accepted/ARD-038-harness-overall-architecture.md), [ARD-039](decisions/accepted/ARD-039-harness-consumer-contracts.md) / Harness, Products and application owners |
| PackageProduct | accepted | partial | [11E2–5](harness/package-product-verification.md) removed five runtime cycles. [11E6–9](harness/package-product-ownership-verification.md) moved application, execution, migration, private data and Worker responsibilities behind stable imports. | Keep compatibility anchors and exact receipts. Verify native Windows and track remaining type dependencies before further moves. | [11E1](harness/package-product-design.md) · [Detailed design and acceptance](harness/package-product-detail-review.md) / Harness PackageProduct |
| Harness programming adapters | accepted | partial | [Phase 7 delivery](harness/programming-verification-review.md) covers independent Arch and LSP adapters. [PPT](ppt/verification.md) uses editing and checking in a Product prototype. Independent Arch and LSP clients remain local fixtures. | Retain isolation for additional Product bindings. | [ARD-036](decisions/accepted/ARD-036-programming-selection.md), Harness and Coding |
| Capability rollout | accepted | partial | Planner, transactional Binder, live Runtime and read-only Projector are implemented; the [Capability boundary](harness/capability-dependency-and-mount-lifecycle.md) records production-mounted bundles and remaining Process-scoped continuity rollout | complete accepted owner-scoped bundle rollout within declared facets and dependency contracts; broader refresh mechanisms are a separate candidate below | [Accepted Capability direction](architecture-overview.md#accepted-target-architecture) and [Capability contracts](harness/capability-dependency-and-mount-lifecycle.md) / Harness |
| Durable Work | accepted | partial | HarnessWork owns the Work lifecycle/event/query/replay kernel; compatibility remains under `loushang.work` | complete the accepted observable WorkHandle and persisted typed-result boundaries; crash recovery still requires a separate decision | [HarnessWork accepted boundary](harnesswork/README.md) / HarnessWork |
| Work recording and Transcript sharing | accepted | partial | Opt-in v1 recording/confirmed reads and incremental Session-to-Transcript source handoffs implemented; real Coding SDK records verified in a fresh process; existing Transcript/Blob ownership retained | shared HarnessWork defaults with optional Product policies; scoped reads, confirmation failure semantics and same-machine source reuse under R3.1; v1 full-fact and additive-source reader compatibility verified; stable source binding and batched fixed-record reads delivered; body reduction, complete audits and other Product cleanup/default migrations remain obligations | [ARD-019 acceptance](decisions/accepted/ARD-019-work-facts-and-transcript-sharing.md) and [HW-KD-003 scope delta](harnesswork/key-designs/fact-retention-replay.md#11-已接受-target-与-current-的差异) / HarnessWork, Harness and Product composition |
| Ontology source write-back | accepted | partial | ontology-owned Action planning, guarded Fact commit and authority routing are implemented | Product-hosted source mutation, acknowledgement and reconciliation without moving connector authority into Ontology | [Ontology ARD-012](ontology/ARD-012-authority-aware-action-planning-and-product-hosted-write-back.md) / Ontology and Product adapter owners |
| Explicit transfer | accepted | partial | [11I8](appservice/control-handoff-verification.md) covers a single Linux service, two authenticated connections, two confirmations and one publication point. | Keep control exclusive across transfer and recovery. Broader deployment is outside this decision. | [ARD-048](decisions/accepted/ARD-048-control-handoff.md), [Review](appservice/control-handoff-review.md) / application architecture and clients |
| Service-authorized Mux activity | accepted | partial | Local task branches cover [in-process views](appservice/mux-observation-verification.md), [private pipes](appserver/mux-observation-verification.md) and [peer pairing](coding/local-client-pairing-verification.md). [11I5](appservice/service-observation-verification.md) adds explicit local service grants with one independent receiver process. [11I6](coding/service-client-verification.md) covers independent desktop and terminal clients. [11I7](appservice/web-activity-verification.md) adds a one-document Linux foreground Web process. | Authorize each local receiver at the service, preserve one controller and revoke on generation loss. Retain the default launch and direct pairing profiles. | [ARD-046](decisions/accepted/ARD-046-service-observation.md), [Review](appservice/service-observation-review.md) / AppService, AppServer, AppHost and clients |
| AppHost | accepted | partial | A0.1--A0.4 and G8--G10 are implemented; G9.3 retains Current because all eight deletion conditions were unmet; G10 supplies the exact default-dark canary; the [AppHost scope](apphost/README.md) records later G14/G16 routes, A0.5/G17 is delivered with explicit `loushang-hosted-tui`, and lmux M0--M4 are accepted for the limited Linux managed profile | neither G16/G17 shell delivery nor the lmux preview authorizes a default-route change; native systemd/linger service control, cross-machine access and full Hosted Resume writable release remain open | [G17 acceptance record](apphost/hosted-session-workflow-g17-acceptance-record.md), [lmux M0--M4 closure](apphost/lmux-contract-m0.md) and [AppHost ARD-003](decisions/ARD-003-apphost-top-level-placement.md) / AppHost and Product composition owners |
| Architecture documentation | accepted | partial | recursive Scope governance, generated facts, selected canonical entrypoints and initial drift guards are implemented; decision records still use legacy paths, with local governance rules in place | consistent status/authority, Target acceptance and Current/Target/History separation across every governed canonical scope; adopt decision state directories per scope with matching indexes, links and consistency gates | [governance profile](governance-profile.md) / architecture method owner |
| Resume compatibility and continuation | accepted | partial | bounded read-only projections, pure Plan values, fixed-ID Transcript commits, and unresolved-intent guards exist; live admission, same-ID writable continuation, Hosted readiness, and background performance are incomplete | separate readable history from current authority; commit Binding and evidence with one user message; keep Hosted readiness inside one canonical Product binding and plan without authority effects | [ARD-004](decisions/accepted/ARD-004-resume-history-and-current-authority.md#review-and-acceptance-record), [ARD-005](decisions/accepted/ARD-005-resume-continuation-commit.md), and [ARD-006](decisions/accepted/ARD-006-hosted-resume-readiness-and-admission.md) / Loushang architecture, Coding, Harness, AppHost, AppService, AppServer, HarnessTUI |

## Candidate Directions

`not-accepted` applies to the specific direction in this table, not to an
already accepted prerequisite or implemented slice in the same scope. These
rows have no implementation-gap classification. Linked accepted documents
establish existing boundaries; only a subsequent owner decision can accept
the additional contract. This table neither rejects nor demotes those existing
accepted contracts.

| Area | Acceptance | Current context | Candidate direction / decision needed | Context / decision owner |
| --- | --- | --- | --- | --- |
| Capability refresh | not-accepted | the initial Binder fails closed for `stable_reference`; the accepted boundary constrains any future refresh | accept a concrete stable-indirection/refresh transaction before expanding the live Binder contract | [Harness Current Owner Map](harness/current-owner-map.md) and [Capability lifecycle constraints](harness/capability-dependency-and-mount-lifecycle.md#dependency-and-lifecycle-validation) / Harness |
| Work crash recovery | not-accepted | the accepted WorkHandle and typed-result boundaries do not supply a crash-resume checkpoint/fencing protocol | resolve the separate recovery ARD and its handler/checkpoint contract before treating crash resume as implementation debt | [HarnessWork open questions](harnesswork/README.md#open-questions) / HarnessWork |
| Channel | not-accepted | boundary values and narrow JSONL framing/correlation/delivery exist | establish demonstrated client requirements and accept any capability negotiation, general interaction or resume contract | [Channel boundary](channel/README.md) / Channel and consuming Product owners |
| Product validation | not-accepted | Coding is the only installed Product identity | decide whether and which second real Product should validate shared Harness/HarnessTUI abstractions | [AOD](architecture-overview.md) / Product and system architecture owners |
| Physical optionality | not-accepted | runtime packages share one Python distribution | accept installation profiles/extras or a distribution split only with public-contract and consumer evidence | [Hosting packaging boundary](decisions/ARD-002-hosting-top-level-placement.md) / packaging and system architecture owners |
| Hosting activation | not-accepted | H0--H6.5b mechanisms, the default-dark Harness adapter and PLC9C5 Product/native canaries are implemented with retained platform evidence | accept any activation beyond existing admitted routes while preserving mechanism/authority separation; default-dark operation is not itself an implementation gap | [Hosting ARD-002](decisions/ARD-002-hosting-top-level-placement.md) and [Hosting scope](hosting/README.md) / Hosting, Harness and Product owners |
| Additional Mux access | not-accepted | [ARD-046](decisions/accepted/ARD-046-service-observation.md) restricts observation to a local client and a live control generation. | Decide separately on remote observation, unattended access, observation after controller loss and concurrent writes. | [ARD-038](decisions/accepted/ARD-038-harness-overall-architecture.md), [AppService](appservice/README.md) / application architecture and clients |
| Hosted application extensions | not-accepted | G13 implements strict one-writer storage, atomic coordination recovery, lease-last lifecycle, current-generation cwd/user-home resume and fresh Harnesstui reattach; later accepted G14/G16 routes are recorded by AppServer and AppHost | accept any further daemon/service control, active-execution recovery, default activation or external surface beyond the already accepted contracts | [G11--G13 implemented designs](apphost/durable-hosted-application-continuity-g13.md), [AppServer](appserver/README.md) and [AppHost](apphost/README.md) / application architecture and Product owners |
| Coding LSP scope proposal | not-accepted | active query, lifecycle, diagnostics, Product binding and an evidence traceability matrix exist; individual accepted boundaries retain their authority | review the complete child-scope proposal and its remaining behavior before deriving gaps against newly accepted contracts | [LSP proposed architecture](coding/lsp/README.md) / Coding and LSP owners |
| Coding Arch scope proposal | not-accepted | the deterministic analyzer, cache, CLI and tool exist; individual accepted Capability contracts retain their authority | review the proposed child-scope requirements/component model; its status does not demote the separately accepted optional semantic-edge policy | [Arch proposed architecture](coding/arch/README.md) / Coding and Arch owners |

## Update Rule

- A scope updates its own detailed gap when implementation or accepted Target
  changes, and its candidate entry when a pending design decision changes.
- This ledger changes only when the delta affects the whole system, Product
  placement, cross-scope ownership, packaging, or architecture governance.
- Closing a gap requires executable evidence for implementation and an update
  to generated Current facts where applicable.
- Promote a candidate only after linking acceptance of its specific contract;
  compare that contract with Current before adding an accepted delta row. If
  it is already implemented, no implementation-gap row is needed.
- Rejection or deferral moves the candidate out of the active reading path;
  it does not close an implementation gap. Superseding an accepted contract
  requires replacement acceptance evidence and a fresh Current comparison.
