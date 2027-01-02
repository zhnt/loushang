# Harness Current Owner Map

Status: current architecture reference.

[Cross-product assessment and dependency evidence](cross-product-assessment.md) · [Independent review](cross-product-assessment-review.md)

This document is the concise, authoritative map of the implemented
`loushang.harness` ownership boundaries. It records **who owns each mechanism
today and what remains Product-owned**, not how individual convergence slices
were delivered. Historical migration steps and per-slice accounting belong to
the convergence ledgers, not to this map.

## Scope

Harness is the cross-Product execution substrate. It owns reusable mechanisms,
contracts, lifecycle shapes, and explicitly overridable platform defaults. A
Product owns domain language, prompts, policy choices, presentation semantics,
and the conversion from user intent or Method output into Product operations.

Harness does not import Product packages or higher-level Product runtimes. In
particular, Harness must not depend on `loushang.coding`,
`loushang.harnesswork`, `loushang.work`, `loushang.method`, `loushang.channel`,
`loushang.harnesstui`, or Product UI packages.

## Implemented Owners

| Owner | Owns | Does not own |
| --- | --- | --- |
| `coding.arch`, `coding.lsp` | [Optional programming adapters](programming-adapters-detail.md) for local graph inspection and generation-bound semantic tools | Product selection, exact grants, server ownership or independent state |
| `runtime` | cancellation, retry/scheduling primitives, owner-scoped exact registration lifecycle, runtime-profile declarations, admission, resolution, binding, refresh, disposal | live registry conflict policy, Product capability selection policy, or provider behavior |
| `config` | layered/scoped configuration mechanics and optional Agent settings types, patch commands, schema codec, and manager lifecycle | Product-only fields, paths, activation effects, credentials, or presentation |
| `session` | optional Agent-session profile, Product-neutral assembly, turn/lifecycle coordination, command and maintenance bindings, [registered tool observation before command publication](hosted-tools-design.md), Session facade and inspection | [Coding Session plugin and Skill summary](product-adapters-design.md), Product prompt content, domain operations, UI state, Work persistence |
| `multiagent` / `session.subagent` | existing agent tree, run handles and input routing; shared Agent child Session creation, round adaptation and retryable cleanup | Product runtime configuration, roles, tool selection, workspace implementation or persistent child policy |
| `conversation` | Product-neutral conversation identity, records, repository/catalog and replay contracts | Agent/AI message schema or Product-specific payload meaning |
| `transcript` | optional Agent/AI transcript profile, codecs, file/session lifecycle, context rebuild, compaction/retry/navigation mechanisms, hidden reconstructable Model Input facts, and Resume record/plan proofs | Product compaction prompts, semantic summary policy, Product store selection, or provider transport outcomes |
| `context` | context items, packing, deterministic budget/accounting records, summary evaluation foundations | Product salience policy or model-specific estimation decisions |
| `tools` / `approval` / `policy` / `sandbox` | tool authoring and hosted execution mechanics, action policy evaluation, approval lifecycle, effects, execution-scope process-start authorization, Plugin Resume parent coordination, and optional containment binding | Product risk defaults, executable/catalog admission, Product approval wording, arbitrary Product commands |
| `resources` / `extensions` / `capabilities` | resource discovery and precedence, package materialization mechanics, staged Extension/resource generations with exact live-registration retirement, capability composition, and coarse Capability graph contracts, planning, transactional Mount binding, live state, and read-only projection | Product-owned built-in content, trust decisions, activation policy, or Product-specific Provider behavior |
| `host` / `cli` / `events` / `presentation` | Product-neutral host lifecycle, RPC/JSON projection, runtime event contracts and reusable presentation | AppService tenancy, Channel protocol, Product grammar or final UI composition |
| `worker` | attempt state/CAS/epoch authority; five-stream value/replay and read/fence mechanisms; Supervisor, C5, opt-in, start-gate and receipt storage; intent-owned preparation and Rooted owner publication/retirement; physical payload validation and named repair profiles under caller custody | Product selection/approval or GC authority, native process custody, automatic history repair/retirement |
| `journal` | byte codecs, physical append/read/publication, rooted file bindings, retained-writer borrow/close custody, bounded private text reads, and shared path-based cache byte publication under caller custody | Worker semantic closure, Product policy or process settlement |
| `diagnostics` / `continuity` / `workspace` | shared diagnostic records/export, continuity provider composition, one-shot execution, and bounded session-owned process primitives | Product-specific recovery UX, business audit retention, protocol/server selection, Product artifact semantics |

### Resource discovery and binding

The Loader owns root-scoped discovery and snapshot refresh. The package
catalog reads installed records and validates bindings through
`PackageCatalogReader`. In the [binding path](resource-binding-design.md),
`PluginBindingRegistry` checks published packages and computes proposed
heads and history. `PackageMaterializer` owns those records, lockfile refresh,
locked merge, publication and rollback. Exact revision reads use the current
validated history map after each refresh. A stored binding alone grants no
execution authority.

### PackageProduct and Plugin Management Boundary

The [11E1 inventory](package-product-inventory.md) records the baseline.
The [implementation](../../../../src/loushang/harness/package_product/) follows
the [accepted design](package-product-design.md) and [component detail](package-product-detail.md).
[11E2–5 verification](package-product-verification.md) covers the five former runtime cycles.
The [ownership detail](package-product-ownership.md) and [11E6–9 verification](package-product-ownership-verification.md)
track the remaining type dependencies, compatibility exports and native release paths.

| Component | Responsibility |
| --- | --- |
| `sources` | Compare approved source and Wheel identities, validate captured manifests and read inert Worker candidates. |
| `migration` | Read legacy inventories, verify first-cutover evidence and replay accepted installations under existing locks. |
| `application` | Bind bootstrap, admission, management state, revision selection, preview and session ownership. |
| `execution` | Own runtime contracts, binding, disposal, local Wheel factories and source publication through the bound lifecycle. |
| `private_data` | Bind installation custody, backup topology and platform-specific confirmation, archive, deletion, expiry and restore operations. |
| `worker` | Prepare and issue receipts, check selected Worker evidence and settle retained attempts through POSIX and Windows bindings. |
| `recovery` | Observe rollback, lease and cleanup evidence and route pinned and staging adoption through existing owners. |
| `gc` | Hold offline guards, execute root collection and project guarded status. |
| `release_trust` | Bind Product release trust and signed policy evidence. |

The root keeps legacy import and pickle paths, layout and enablement bindings, and
the native approval, release and retirement files named by tooling and backend material checks.
Coding binds receipt preparation once at session composition. Installation lineage borrows a read-only deletion history.
The mutation journal keeps write authority.

PackageProduct is the Harness-side owner for Package-level orchestration over
Worker and Resource primitives: POSIX payload quiescence/GC/root scopes,
planning, materialization, binding, recovery, receipt freshness, and candidate
proof. [Plugin Management](plugin/management-consolidation.md) owns Desired State, Operation, and Instance ledgers;
`resources/packages/plugin_lifecycle` owns physical materialization, epoch
cutover, and platform-native file/ACL adapters.

Coding retains its public nominal facades, exact Product admission, query/Base
policy, diagnostic/error Profiles, and thin construction bindings. Where a
historical pickle or wire path must remain stable, `_coding_*.py` compatibility
anchors preserve the published type identity (via `_restore_identity`) without
introducing a second runtime authority or importing `loushang.coding`.

## Accepted Capability Graph Target (Mount Runtime Implemented)

The accepted [Capability Dependency And Mount Lifecycle](capability-dependency-and-mount-lifecycle.md)
decision adds a coarse capability graph alongside the owner table above:

| Responsibility | Current implementation |
| --- | --- |
| plan dependencies, closure, order, and validation | `RuntimeCapabilityGraphPlanner` (`loushang.harness.capabilities`), a pure planner |
| bind final nodes transactionally and reuse unchanged binding signatures | `RuntimeCapabilityGraphBinder`, staging Provider values and owner-scoped registrations, publishing successful generations atomically, and reverse-retiring replaced nodes |
| own live Mounted Capability state, generations, and scope leases | `RuntimeCapabilityGraphRuntime`, owning one Product/runtime graph and issuing generation-scoped Consumer facet leases (not global mutable state) |
| project read-only graph snapshots, explanations, and impact paths | `RuntimeCapabilityGraphProjector`, exposing committed `MountGraphSnapshot`, registration inventory, explanations, and dependency/impact paths without live values |

`harness.workspace`, `harness.resources`, and `harness.session` (contract v4)
are production-mounted with `harness.model_input` in the single Session-owned
graph. Coding-owned capabilities such as `coding.lsp` and `coding.arch` plug in
through Product-admitted Profiles rather than becoming top-level graph nodes.

Key invariants:

- Consumers receive only declared facets (e.g., authorized filesystem or
  process-launch ports), never the graph Runtime, raw process host, approval
  gateway, or sandbox backend.
- One root-owned Resource candidate is constructed before Extension discovery,
  finalized with admitted Profile facts, and transferred once to the Session
  Graph; late candidate factories or peer binding paths are forbidden.
- The combined Session Provider transfers already-bound candidates (side-question
  selection and transcript Store/Profile/Compaction binding); generation-scoped
  Consumers route live calls after publication.
- Mount Graph snapshots and registration inventory remain separate authorities
  and clocks; snapshots reference the Runtime Profile fingerprint without
  changing persisted Session headers.
- Extension reload uses a narrower generation clock (`ExtensionRunner` staging
  declarations and owner-scoped bindings, then reverse-retiring the replaced
  generation); historical model-visible Tool schemas stay owned by committed
  Model Input facts.
- The initial live Binder supports direct dependency facets; `stable_reference`
  edges fail closed until a separate stable-indirection and refresh transaction
  is accepted.

The generated [Harness Capability Catalog](capability-catalog.md) is the
source-backed coverage projection.

## Dependency Direction

```text
Product composition root
        -> Harness public contracts and optional profiles
        -> Agent / AI public contracts where an optional profile requires them

AppService / Product host
        -> Product narrow ports
        -> Harness Session or Work adapter

Harness -/-> Product, HarnessWork/Work, Method, Channel, Harnesstui, or Product UI
```

`session` is an assembly owner and therefore has high fan-out. High fan-out is
acceptable at that composition boundary; cycles, Product imports, and lower
layers importing the Session public barrel are not.

## Session Assembly Shape

Standard Agent-session composition has three explicit phases:

1. **Foundation**: diagnostics, tools, resources, navigation, and bash.
2. **Maintenance**: compaction and retry mechanisms with Product policy inputs.
3. **Product bindings**: model, identity, command, extension, maintenance, and
   inspection bindings.

`SessionCompositionPorts` stores phase inputs as cohesive records;
`SessionComposition` stores phase results and retains flat, read-only
compatibility properties for existing consumers. Session's Product assembly
owns the complete receipt package merge into an inert plan, declaration
finalization, and exact owner completion using original Seed/selection values,
Host, and owner grouping. No generic startup engine, second coordinator, or
registry is introduced merely to forward callbacks.

[Session assembly](assembly-design.md) consumes shared construction options
and reads the original Catalog handoff through a narrow protocol.
The private _product_composition package owns contribution admission,
provider binding, data compilation, plan completion and workspace preparation.
Coding selects the Worker query implementations at its existing wiring point.
The bound controller captures a consumer from the current Session on demand.
See the [dependency and compatibility checks](assembly-verification.md).

[Session startup](startup-design.md) retains one SessionStartupCustody in
bootstrap_construction. It coordinates admission, Catalog preparation,
handoff and rollback. Inside the private [_startup package](../../../../src/loushang/harness/session/_startup/),
workspace selects the admitted route, tools prepares the root registry,
managed prepares the original plugin lease and roots tracks partial progress.
Inputs and publication records carry the same typed authorities.
Coding chooses its [storage operations](../../../../src/loushang/harness/session/plugin_lifecycle/_coding_startup.py)
through the existing lifecycle adapter. Only the interactive path attempts
legacy admission recovery. A pending result suppresses tools in this runtime
while preserving the recorded choice.
See the [startup verification](startup-verification.md).

Session startup also configures Skill discovery on the existing Resource
Loader: selecting the deepest current Host root containing the Session cwd for
attached workspaces, suppressing project discovery inside private roots, and
rejecting a cwd outside both root sets.

[Runtime and recovery](lifecycle-design.md) share read-only history comparison,
first-input validation and immutable effect inputs in `session._resume.admission`.
The continuation owns writer negotiation, preparation and publication.
The original Session retains the refresh and cleanup obligations.
`session_graph_lifecycle` defines the retirement error shared by initial
publication and refresh. `session_runtime_inspection` projects registrations
for both inspection and Session callbacks, including pending retirements.
Installed Continuity binding and Coding's concrete layout share paths and
directory preparation through `plugin_lifecycle._continuity_layout`.

[Standard packs and the committed history view](session-consolidation-design.md)
use separate consumer contracts. Coding supplies the workspace Tool and standard
Command declarations. Session validates them against the admitted contributions
and binds the original, distinct generation families. HarnessTUI calls
`session.resume_view` to project committed records. The original Transcript
checks the proof and selected branch inside its synchronous operation scope.
The screen owns query observation and recovery presentation.

### AgentProductSession as the composition root

`harness.session.agent_product.AgentProductSession` is a **Product-neutral
session composition root**, not a general-purpose runtime. It deliberately
owns the high-fan-out assembly of Capability graph, Resource Catalog,
Extension lifecycle, Worker preparation, compaction hooks, and disposal, and
its wide constructor is the explicit admission point for those inputs. Its
size reflects composition breadth, not a second runtime: capability
construction sites are architecture-pinned to this class by CLA0/RCP0, and
internal coordination stays delegated to the named collaborators above.

## Public API And Loading

`loushang.harness` is the narrow base entrypoint. Optional, larger profiles such
as `loushang.harness.session` and `loushang.harness.transcript` preserve their
published symbols through lazy facades: importing a profile does not import or
construct all implementation runtimes, while accessing a symbol loads its owner
module and caches the result.

Compatibility facades remain stable while internal pipelines are split into
one-way leaf modules:

- **Resource loader**: facade → package policy + snapshot pipeline → discovery
  leaves (context, built-in, temporary, filesystem) → descriptor parsing;
  external/project/user source coordination stays in `_loader_discovery`, and
  resolution never imports discovery leaves or the public facade.
- **Runtime profile**: facade → types + admission + resolution + binding +
  standard slots; leaf modules never import profile resolution or the facade.
- **Agent settings**: manager → typed settings patch + schema codec, with no
  direct dependency on field-level serializer helpers.
- **Workspace image payload**: workspace read tool and Host prompt input share
  `harness.tools.workspace.image_payload` (MIME, dimensions, base64, inline
  limits, resize preparation); consumer-specific omission and presentation
  stay with each caller.
- **Tool execution**: tool definition owner → execution bindings; the execution
  host consumes a private structural definition port rather than importing
  `harness.tools.core`.

## Opt-in Product Transcript Continuation

The private `harness.transcript._resume_continuation` profile owns the local
first-input stage/commit/unknown/publication fence and guarded history-update
program on the same Product Session instance, reusing the original
lifecycle/Artifact-aware committer and authoritative lookup. It introduces no
second Writer, ledger, controller, or execution authorization.

`harness.transcript._resume_records` decodes common V1/V2 binding fields, proves
legacy record/payload association, projects the selected legacy epoch, and
builds first-input records. `harness.resume_effects` validates and encodes
owner obligations. Coding supplies version/namespace rules, nominal
constructors, digests, intent matching, and runtime-ready publication.
Historical success never grants current execution or retry authority.

### Opt-in Live Session Continuation

The private `harness.session._resume_continuation` profile is selected by
Coding's existing AgentSession and inherits the original AgentProductSession.
It owns the fixed candidate/input/publication/once-dispatch program on the same
instance, reusing the original Graph, Prompt, Request Evidence, and Writer
admission without creating a parallel live-session controller.

## Worker and Plugin Runtime Boundaries

### Ordinary Worker Preparation And Windows Attempt Custody

The internal `harness.session._worker_provider` integration drives native
preparation in the same Task and owns the returned Graph/Prepared handoff,
facet visibility, commit, and release-once integration. Worker owns the
attempt/preparation state machine and native release proofs; PackageProduct
coordinates Product quiescence, staged retry, persisted-history rechecks, and
recovery evidence over Worker's ReceiptIO and history-name rules; Coding keeps
selection/currentness, bound-request admission, and thin nominal entries.

Selected Worker symbol queries run through the declared read-only facet with
an explicit authority ceiling; registration follows the ordinary Session
lifetime, and losing or retiring the Session invalidates outstanding proxies.

### Plugin Approval, Selection, and Lifecycle

- Approval owns the ordered Plugin Resume parent coordination over the two
  native Plugin journals (checking enrollments, retryable enrollment, and
  sealing exact membership); no second parent registry or cross-journal
  transaction exists.
- Selection preflight and Product admission remain distinct from Package
  installation and Session use; Session receipts pin the selected composition
  set, Package revision fingerprints, and Catalog generation.
- Managed Capability Plugin startup owns partial-acquisition rollback: if
  acquisition fails midway, staged registrations unwind in reverse order
  without leaving live facets.

## Architecture Gates

`make check-harness` is the integration gate. The architecture tests enforce:

- an acyclic internal Harness dependency graph and no Harness imports of
  Product/HarnessWork/Work/Method/Channel/TUI packages;
- no Session-module import from the Session public barrel;
- one-way Harness, Work, and Channel dependencies;
- explicit Agent/AI import allowlists for optional profiles;
- one-way resource loader, context/built-in/temporary/filesystem discovery,
  descriptor parsing, package policy, runtime profile, and Agent settings
  internals with exact manager-to-codec/patch allowlists;
- one-way tool-definition-to-execution dependencies;
- one shared workspace image-payload owner consumed by Host prompt input and
  the read tool;
- Product-neutral Harnesstui and shared runtime owners;
- canonical coarse Capability IDs and Mount terminology in architecture
  documents, without representing Product, Plugin, Package, or Extension
  identities as graph nodes; and
- the capability-runtime convergence inventory, exact existence of implemented
  graph owners, no-second-runtime rule, and narrow graph API parameters.

New boundaries must update this map when they change current ownership. A
migration ledger alone is not sufficient evidence of the resulting boundary.

## Product-Owned Exclusions

The following remain Product-owned unless a separate accepted boundary record
demonstrates multiple real Product implementations:

- prompts, model defaults, domain vocabulary, and policy defaults;
- user-intent parsing and Product operation resolution;
- Method-to-Work preparation and Product Work execution;
- Product event vocabulary and final UI projection;
- Product storage roots, retention policy, and artifact meaning;
- cloud tenancy, billing policy, credentials, and AppService authorization.

## Document Authority

When documents disagree, use this order:

1. current source and architecture gates;
2. this current owner map;
3. accepted boundary documents linked from the Harness README, including the
   Capability dependency and Mount lifecycle decision;
4. proposed architecture documents;
5. migration plans, ledgers, slice status, and historical inventories.

Completed migration records are retained in their respective convergence
ledgers for traceability, but must not be read as current ownership
specifications.
