# Loushang Architecture Overview (AOD)

## Status

- Authority: normative — whole-system overview with evidence-linked Current summary
- Design status: accepted
- Implementation status: partial
- Owner: Loushang architecture

## Scope

This Architecture Overview Document describes the top-level Loushang technical
architecture. Product strategy, mission, and positioning live in
[Loushang Strategy](../strategy/strategy.md). Detailed subsystem and component
designs live in their own Architecture Scopes.

Loushang's architecture governance is recorded in the
[Architecture Governance Profile](governance-profile.md).

## Architecture In One Sentence

Loushang is a modular-monolith runtime platform for complex AI work: models
reason, Agent owns the model-tool loop, Harness governs execution, Method
defines work contracts, HarnessWork records authoritative fulfillment facts,
Products compose those capabilities into user experiences, and AppHost owns
explicit cross-Product routing and scoped Product Runtime lifetime.

## Truth And Authority Model

Loushang separates five planes:

| Plane | Meaning |
| --- | --- |
| Conversation / Transcript | interaction history and model-facing records |
| Runtime Event | execution facts emitted by Agent/Harness runtimes |
| Work Event | authoritative business fulfillment facts |
| Ontology Fact | versioned semantic facts and rebuildable projections |
| Architecture Fact | observed source, dependency, entrypoint and contract-test facts |

These planes may project into one another through explicit adapters, but one is
not a universal substitute for the others.

For architecture documentation, Facts, Current, Target, Delta, and History are
also kept distinct. The generated
[Current Package Dependency Graph](generated/current-package-dependencies.md)
is authoritative for observed static imports; architecture tests are
authoritative for allowed and forbidden direction.

## Current Architecture

### Product and runtime chain

The only installed user-facing console entrypoints currently compose the Coding
Product. Their exact targets are listed in the generated Current facts.

The primary Coding execution chain is:

```text
CLI / TUI / SDK host
  -> loushang.coding Product composition
       -> loushang.harness Session / Host / prepared run
            -> loushang.agent loop
                 -> loushang.ai provider and streaming adapters
            -> tools / policy / approval / sandbox / runtime events
       -> loushang.harnesstui -> loushang.tui
       -> loushang.harnesswork for durable Work lifecycle where selected
       -> loushang.method for method resources and plans where selected
       -> loushang.channel for selected boundary protocols
```

Harness calls the one Agent loop through the narrow prepared-run boundary; it
does not own a second loop. Products own final policy choices, prompts,
presentation, domain language, and composition.

### Current top-level scope ownership

| Scope | Current ownership |
| --- | --- |
| `loushang.foundation` | strict JSON and product-neutral observability foundations |
| `loushang.ai` | models, providers, request/response and streaming/tool-call compatibility |
| `loushang.agent` | the model-tool loop, Agent messages, tool calls and Agent events |
| `loushang.harness` | reusable Session, Host, tools, policy, approval, sandbox, resources, extensions, runtime, presentation and continuity mechanisms |
| `loushang.harnesstui` | Product-neutral Harness conversation interaction and TUI composition |
| `loushang.tui` | terminal rendering, input, layout, surfaces and playback substrate |
| `loushang.method` | method resources, compilation, fixed plans and projections |
| `loushang.harnesswork` | durable Work lifecycle, authoritative terminal state, event log, query and replay |
| `loushang.work` | migration-period compatibility/integration namespace over HarnessWork |
| `loushang.channel` | Work/runtime-view boundary values and narrow JSONL framing/delivery adapters |
| `loushang.coding` | Coding Product semantics, LSP/Arch capabilities, prompts, product tools, CLI and final UI composition |
| `loushang.ppt` | [PPT Product](ppt/README.md) owns outline editing, layout, editable presentations and explicit requests for Coding suggestions |
| `loushang.ontology` | versioned semantic schema, immutable facts/provenance, projections and typed queries |
| `loushang.hosting` | H0--H6.4 Product-neutral process, endpoint, child-session, and private managed-preparation mechanisms with Linux/Windows evidence; Harness consumption remains default-dark |
| `loushang.apphost` | Product catalog/router, canonical live-binding runtime, and embedded, foreground hosted, and explicit managed application lifecycles |
| `loushang.appserver` | A0.4 structural Product ports, the G11 strict protocol and transport-neutral client contract, and explicitly composed G14 foreground stdio and G16 authenticated loopback connections |
| `loushang.appservice` | G11 Product-neutral named-mux, hosted Session, attachment and in-process AppClient semantics; G12 composes it only from the optional AppHost application edge |

`loushang.resource` has been retired; its compatibility surface over Harness
resource ownership is removed. Empty retired directories are not architecture
scopes.

### Current semantic scope map

The following diagram shows interpreted ownership and the main runtime path. It
is not the exact physical import graph.

```mermaid
flowchart TD
    CODING["Coding Product"]
    PPT["PPT Product"]
    HARNESS["Harness"]
    AGENT["Agent"]
    AI["AI"]
    HTUI["HarnessTUI"]
    TUI["TUI"]
    HWORK["HarnessWork"]
    WORK["Work compatibility"]
    METHOD["Method"]
    CHANNEL["Channel"]
    ONTOLOGY["Ontology"]
    HOSTING["Hosting H0-H6.4\ndefault-dark local mechanism"]
    APPHOST["AppHost\nforeground and managed application composition"]
    APPSERVER["AppServer G11/G14/G16\nprotocol + client contract\n+ explicit connection edges"]
    APPSERVICE["AppService G11\nin-process hosted semantics"]
    FOUNDATION["Foundation"]

    CODING -->|composes| HARNESS
    PPT -. optional workspace leases .-> HARNESS
    PPT -. explicit hosted request .-> APPSERVER
    HARNESS -->|prepared run| AGENT
    AGENT -->|model calls| AI
    CODING -->|conversation UI composition| HTUI
    HTUI -->|terminal primitives| TUI
    CODING -->|optional durable work binding| HWORK
    WORK -->|compatibility namespace| HWORK
    CODING -->|optional plans and resources| METHOD
    CODING -->|selected boundary adapters| CHANNEL
    CHANNEL -->|work/runtime contracts| HWORK
    ONTOLOGY -->|strict values| FOUNDATION
    HARNESS -->|explicit default-dark Worker adapter| HOSTING
    CODING -->|default-dark Product integration| APPHOST
    APPHOST -.->|structural ports and explicit connections| APPSERVER
    APPHOST -->|explicit hosted application composition| APPSERVICE
    CODING -->|explicit hosted Session adapter| APPSERVICE
    APPSERVICE -->|typed contract| APPSERVER
    HTUI -.->|explicit Hosted Mux AppClient| APPSERVER
```

Hosting has one private Harness Worker consumer seam, but Current remains the
default and no installed Product/native Worker profile activates it. AppHost
G8 has a Coding-owned Product integration over the exact Worker receipt. The
G10 canary composes that integration explicitly.
G11 separately implements AppServer's strict protocol/client contract,
Product-neutral in-process AppService semantics, one Coding hosted adapter,
and an explicit Harnesstui Hosted Mux Profile. G12 explicitly composes those
semantics through an optional AppHost application owner and a Coding-owned
foreground Session resolver. No installed default route selects that profile.

AppServer supplies bounded framing over caller-owned foreground stdio (G14)
and authenticated loopback connections with a private connection-record
directory (G16). These modules are inert on import. AppHost owns application
composition and lifecycle. Coding exposes G14 through `loushang-hosted`, G16
through `loushang-mux`, and the G17 foreground client through
`loushang-hosted-tui`. The separate `lmux` command uses AppHost's managed
deployment. `lmux new` can start or reuse a service, and `lmux attach` never
implicitly restarts one. The default `loushang` and `loushang-tui` routes do
not start an AppServer listener.

Direct and transitive Python imports differ from this semantic view. Consult
the generated Current graph before making a physical dependency claim.

### Nested Architecture Scopes

Current established nested scopes include:

- `coding.lsp`: Coding-owned semantic code-intelligence Product Capability;
- `coding.arch`: Coding-owned deterministic repository architecture-analysis
  Product Capability;
- `harness.multiagent`: Harness-owned technical child-agent execution and
  coordination capability.

They own internal architecture without becoming top-level subsystems. Their
placement and sibling dependencies are governed by their parent scope.

## Accepted Target Architecture

The implemented G13 hosted-continuity slice adds an optional
one-writer AppService coordination record under an admitted exact root. A fresh
AppHost application recovers only desired MuxSpace/member identities and
reopens canonical Product Sessions under the current generation. G14/G16 add
separately accepted connection and deployment contracts, tracked by
[AppServer](appserver/README.md) and [AppHost](apphost/README.md). Their acceptance
does not extend to broader Hosting service control, active-execution recovery
or default activation. Those extensions require their own accepted contracts.

Accepted Target directions include:

- [ARD-038](decisions/accepted/ARD-038-harness-overall-architecture.md) keeps Harness composition optional and locates execution authority across local and hosted paths. Exclusive Mux control remains in force.
- [ARD-046](decisions/accepted/ARD-046-service-observation.md) accepts an optional local service path for read-only activity tied to the original controller generation. [Review](appservice/service-observation-review.md) covers the overall design only. Browser access and control transfer remain open.
- [ARD-036](decisions/accepted/ARD-036-programming-selection.md) allows a Harness Session with no programming adapters or an independent selection of them.
- [ARD-037](decisions/accepted/ARD-037-ppt-product.md) defines PPT with optional workspace operations and explicit Coding delegation.

- [ARD-023](decisions/accepted/ARD-023-plugin-sdk-independence.md) separates offline Plugin authoring from Harness. The [Phase 1 delivery record](harness/plugin/phase1-progress.md) covers V2 contracts, host-owned activation and workspace rollback.

- Resume separates readable historical facts from current execution authority;
  [ARD-004](decisions/accepted/ARD-004-resume-history-and-current-authority.md),
  [ARD-005](decisions/accepted/ARD-005-resume-continuation-commit.md), and
  [ARD-006](decisions/accepted/ARD-006-hosted-resume-readiness-and-admission.md)
  accept same-ID continuation, one-message Binding/evidence commit, and Hosted
  readiness inside one Product binding. Live admission, recovery, and background
  performance remain incomplete in the [Delta ledger](current-target-gap-ledger.md);
- Product-to-Harness-to-Agent-to-AI remains the one-way execution spine;
- Harness mechanisms remain Product-neutral and Products retain domain policy
  and final composition;
- Method defines required work structure while HarnessWork owns actual Work
  fulfillment facts and terminal outcomes;
- Capability dependencies, binding, Mount lifecycle and graph projection use
  the implemented Harness Planner/Binder/Runtime/Projector owners without
  creating a global mutable service locator; Product Capability rollout and
  refresh semantics remain explicitly bounded;
- Channel grows only from demonstrated boundary-protocol needs and does not
  become a mandatory bus for every Session interaction;
- Ontology evolves through versioned facts, immutable projections and typed
  queries without becoming a universal facade over Product or Work state;
- Hosting owns Product-neutral local process, inherited peer endpoint, and
  atomic child-session mechanisms while Harness retains Policy, Approval,
  Sandbox, Worker protocol, and domain publication authority;
- AppHost owns admitted cross-Product catalog/routing, canonical scoped Product
  Runtime bindings, and deployment-profile selection while its core remains
  independent of concrete Products, AppServer, Hosting, and UI frameworks;
- AppServer owns the client-safe contract while AppService independently owns
  hosted Session/MuxSpace coordination over injected Product ports; neither
  owns Product policy, AppHost lifecycle, Hosting, or presentation state;
- AI, Agent, TUI and other reusable scopes preserve narrow public contracts and
  independent evolution.

An accepted Target is not an implementation claim. The
[Harness Current Owner Map](harness/current-owner-map.md) records both the
implemented Mount runtime and the remaining Capability rollout boundaries.

Unresolved proposals under `drafts/`, including broader future-V3.1 material,
remain candidate directions until the governing owner accepts the specific
contract through a decision or canonical scope document. The AOD's own
accepted status does not accept those candidates. Follow the
[Target acceptance rule](governance-profile.md#target-acceptance-in-loushang).

## Major Current-To-Target Deltas

These gaps compare Current with accepted contracts. The linked ledger records
acceptance evidence and owners; candidate extensions are kept separately.

| Target | Current delta |
| --- | --- |
| Harness composition and consumer boundaries | [Baseline](harness/overall-roadmap.md) identifies assembly back-references and consumer reliance on private operations. Installed tool journeys still need evidence. |
| accepted owner-scoped Capability bundle rollout | Planner, Binder, Runtime, Projector and selected production bundles are implemented; the Capability boundary records remaining Process-scoped continuity rollout; broader refresh is a candidate extension |
| accepted observable WorkHandle and persisted typed-result boundaries | HarnessWork has an implemented kernel; these accepted boundaries remain partial, while crash-resume design requires a separate decision |
| Ontology ARD-012 source-backed write-back and reconciliation | ontology-owned Action planning and Fact commits are implemented; Product-hosted source mutation remains unimplemented |
| AppHost A0.5/G15 foreground launcher | G8 joins A0.4 catalog/runtime mechanics to one Coding-owned exact-receipt Product adapter; G9.1--G9.2 implement the explicit composition and drill; G9.3 accepts a source-backed `RETAIN` decision; G9.4 promotes the capability default-dark; G10 implements one exact installed short-lived canary without changing normal Current routes; later G14/G16 routes do not implement the accepted G15 launcher |
| architecture governance coverage | generated facts and selected documentation gates exist; adoption across canonical scopes remains incremental |

Detailed gaps belong to the owning scope rather than expanding this AOD.
Cross-system deltas are indexed in the
[Current-To-Target Gap Ledger](current-target-gap-ledger.md#accepted-target-deltas).

## Candidate Directions

The ledger separately records
[candidate directions](current-target-gap-ledger.md#candidate-directions),
including a second Product, physical installation optionality, broader Channel
protocols, crash recovery, graph refresh and activation beyond accepted routes.
It also tracks the complete LSP/Arch scope proposals without demoting their
already accepted individual contracts. Broader persistent-approval,
remote/mixed-placement agent and managed-runtime proposals likewise need
acceptance of their specific scope contracts before becoming Target deltas.
Candidate absence is not implementation debt; rejection or deferral does not
close an implementation gap.

## Architecture Evaluation Lens

Loushang intentionally keeps mutable cognitive scaffolding out of the stable
runtime substrate. A model may internalize planning, reflection, todo reminders
or verification heuristics; it does not eliminate permissions, side-effect
control, evidence, persistence, coordination, recovery, or Work truth.

Key distinctions are:

| Stable distinction | Architectural value |
| --- | --- |
| AI versus Agent | provider/model change does not redefine the loop contract |
| Agent versus Harness | loop semantics remain small while execution governance evolves above them |
| Method versus Work | required contract is separate from actual fulfillment facts |
| Policy versus Approval versus Enforcement | decisions, user grants and side-effect control remain auditable |
| TUI versus HarnessTUI versus Product UI | terminal mechanics, conversation interaction and Product semantics evolve independently |
| final screen versus terminal playback | intermediate frames, cursor, resize, scrollback and operation budgets become executable contracts |
| semantic facts versus operational state | Ontology projections do not silently become Session or Work authority |

See [Architecture Principles](loushang-architecture-principles.md) for the
normative cross-layer rules.

## Architecture Documentation

- [Architecture Catalog And Reading Order](README.md)
- [Loushang Architecture Governance Profile](governance-profile.md)
- [Architecture Principles](loushang-architecture-principles.md)
- [Subsystems And Architecture Scopes](subsystem.md)
- [Subsystem Diagram](subsystem-diagram.md)
- [Generated Current Package Dependencies](generated/current-package-dependencies.md)
- [Current-To-Target Gap Ledger](current-target-gap-ledger.md)

Each top-level and sufficiently complex nested scope owns its detailed
requirements, boundary, component, interaction, dependency, decision,
traceability, validation and history material.
