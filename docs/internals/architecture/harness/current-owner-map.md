# Harness Current Owner Map

Status: current architecture reference.

This document is the short, authoritative map of the implemented
`loushang.harness` boundaries. Detailed boundary records explain individual
decisions; migration ledgers record how the code arrived here and are not a
second description of current ownership.

Session's existing Product assembly also owns the complete receipt package
merge into an inert plan, declaration finalization and exact owner completion.
It uses the original Seed/selection values, Host and owner grouping. Coding
retains product/trust/error policy, owner boundary decisions and its three typed
public entries. No generic startup engine, registry or authorization is added;
see [A36](key-designs/startup-session-assembly-convergence.md#14-a36catalog-package-plan-与-selection-的完整接缝).

Session startup configures Skill discovery on the existing Resource Loader.
For an attached workspace it selects the deepest current Host root that
contains the Session cwd, suppresses project discovery inside a private root,
and rejects a cwd outside both root sets. Coding binds the existing hosted
workspace and cwd accessor.

Resources' existing Windows epoch cutover owner also holds temporary private roots,
including the optional projection file, exact identities and nested cleanup.
Coding retains its prefix/filename/diagnostic policy and public context entry.
The writer reuses the existing Journal short-write loop. See [A115](key-designs/windows-cutover-temporary-custody-convergence.md).

The existing Agent Product Session runtime owns the planning slot's single waiter
reference, completed data cache and loop/cancel/close lifetime. Coding's subclass
keeps the original six fields in that same object and binds domain requests,
freshness policy and diagnostic prefix. Resource retains native jobs/capacity;
there is no second scheduler. See [A116](key-designs/session-planning-slot-custody-convergence.md).

The optional HarnessWork GoalStore integration owns the complete cold Goal/Work
source read and the original journal's close/retry custody. Work and Transcript
retain their original projections and source authority; the reader is borrowed.
Coding binds supported policies, namespace, lazy metadata/codec and actual public
view/error types. No live GoalController is constructed. See [A117](key-designs/goal-work-source-custody-convergence.md).

Worker's existing ReceiptHistory owns POSIX receipt persistence, including the locked
reuse-or-append transaction for a caller-admitted policy. Coding still decides
Product/Session/opt-in/native/discovery admission. All three latest-record scans
share the existing receipt value component; Windows keeps its distinct sequence,
capacity, native custody and byte format. See [A118](key-designs/worker-history-responsibility-convergence.md#a118收据持久事务与同义扫描收敛).

Resources' existing Windows private-tree IO owns bounded private-directory chain
creation from the nearest existing ancestor, including its ACLs and descriptor
cleanup. Coding binds the approval-state target, budget and diagnostics and keeps
platform/entry admission. This does not admit or repair a Product root; the
stronger fenced Product chain API remains separate. See [A120](key-designs/windows-approval-root-custody-convergence.md).

PackageProduct's existing Windows attempt driver owns complete live-stage
verification under the original ACL and borrowed Product root. It reuses Worker
marker/root/stream leaves and the existing stage-intent shape; Coding keeps
selection/currentness, bound-request admission and the thin verification entry.
No new evidence writer, runtime state or Code IO callback is introduced. See [A121](key-designs/worker-history-responsibility-convergence.md#a121完整windows-live-stage验证归原packageproduct).

PackageProduct's Windows driver also owns the complete persisted-history read
and ordered recheck under the caller's GC gate. It directly reuses the existing
ReceiptIO and history-name rules; Coding retains concrete value/semantic codecs,
entry admission and quiescence/GC acquisition. The result is read evidence,
without cutover or deletion authority. See [A122](key-designs/worker-history-responsibility-convergence.md#a122完整windows持久base读取与复读归原packageproduct).

For Windows pre-cutover preparation/checkpoints, PackageProduct now coordinates
the original quiescence/GC guards, exact staged retry and read-back over the existing
private ReceiptIO. Worker History owns their canonical record proofs; Coding keeps
Product admission and nominal wire facades. PackageProduct also owns source custody,
Desired capture, reference/checkpoint input assembly and persisted/cutover candidate
rechecks over original readers. Worker owns the shared six-stream reconstruction
and persisted/cutover proofs. PackageProduct now also owns GC settlement/offline
history capture, attempt reference/GC observations and full/partial/no-effect stage
read coordination, plus crash identity/spec rechecks and guarded orphan repair.
Its four fixed stage-retirement commands use the original record IO and
physical deletion owners through history proof, intent/replay/publication and
completed-history validation, with Code nominal Profile and Product admission.
PackageProduct also owns the six-base read/publication transaction, crash
Supervisor/native/C5 settlement, no-effect reservation settlement and pinned-stage
lease repair. Worker owns the read-only cleanup evidence join. Coding keeps trust
identities, Product admission and nominal records. Existing recovery also owns gated/orphan review, lease repair and Supervisor
settlement; StartGateHistory holds the original append/C5 initialization scope.
Coding retains nominal values, Product/type admission and late Journal binding.
The existing Windows lease owner now also holds the complete crash-recovery
command and its Supervisor/native/C5 programs. It reuses the original
retirement owner, journals and fact readers; Code supplies nominal/Profile
bindings rather than eight action callbacks. Remaining dispositions and the
majority-exit target of the [C07 bulk migration](c07-worker-bulk-migration.md)
are unfinished.

The same Package Product authority family owns opt-in replay/generation planning
for both platforms and the complete POSIX current/allow/revoke operations over
the original journal, selected candidate and installed-native reader. Windows
retains its original pinned-root and currentness scopes. Coding keeps actual
Product/trust construction, nominal values/errors, requiredness policy and public
entries. This moves the previously shared Code planner once; it does not claim
two duplicate planners were removed. No second journal or lifecycle owner exists.

Package Product's existing receipt/activation authority component also owns the
complete authority-free policy derivation: selected/runtime/opt-in correlation,
trust and binding proof, native candidate verification, Session locator correlation,
currentness recheck and exact policy/native closure fingerprints. Coding binds its
actual nominal input types, Product/trust identity, native profiles, Session scope
and fingerprint rules, and explicit enabled/owner/no-fallback constructor policy.
Both platform receipt authorities continue through the same public Coding entry.
No activation, native preparation or cleanup authority is added by this value.

The existing Session Worker Provider component owns the complete selected-Worker
input join, exact candidate/trust/admission/time proof, original compiler and
request construction, and immediate/deferred prepare closure. It reuses the
actual receipt owner's complete manifest reader and existing Query/Prepared
contracts. Coding retains the original nominal guard and query Consumer policy,
invoked after staleness validation and before compilation. Both pending Hosts and
the operator query use the same public entry. Existing select/compose/validate
and Provider cleanup programs remain their sole mechanisms; no second runtime
or callback lifecycle exists.

Worker payload method providers reuse the existing read-only PayloadPlan,
EmptyPayloadPlan, PayloadMember and PayloadReview fact contracts, with no second
copy of their field declarations. Concrete Code dataclasses retain fields/slots
and their original MRO. Canonical owner-byte and payload repair/marker encoders
are called directly by their existing owners; retired Code forwards and an unused
opt-in reader Protocol have exited. Active decoder, quota and fault seams remain.

The existing Transcript attached-discovery component also owns complete reader
construction, original state/codec initialization and attached-owner capture.
Coding binds its fixed nominal gate/Session types, error and live read limit over
the original public constructor. Package Product owns the shared selected-Session
file/header/workspace/catalog proof over the same borrowed owners; each platform
retains its original later runtime checks. Read-only port methods reuse actual
Session operations. No additional reader, record, lifecycle or repair permission
is introduced.

Config.store owns the complete bounded, stable, no-write JSON patch snapshot,
including POSIX/Windows file custody and strict decoding after cleanup. It directly
uses Resources' existing file consumer. Coding retains Source policy, original
path admission, diagnostic label and byte budget through its public thin reader.
Ordinary JsonConfigStore.load/save remain unchanged; lazy platform imports keep
Config's cold module closure unchanged. See [A123](key-designs/settings-snapshot-read-custody-convergence.md).

HarnessWork's existing planning integration owns one admitted model Work's whole
configuration lifetime on the original Work object: direct reservation, allowance,
Session configuration, delegate execution, idle wait, release and fencing. Coding
retains the phase/step/tool and diagnostic profile on its original class; existing
Session admission/configuration and call allowance remain the sole underlying
owners. Verification has a different finally contract and is unchanged. See [A126](key-designs/planning-work-configuration-custody-convergence.md).

AppHost's existing optional Session control integration owns the same Work
instance's Agent outcome observation, interrupt binding, concrete prompt or
published-input dispatch and Session/subscription retirement. It calls the
original Harness Session methods; Coding keeps the distinct run boundaries,
Resume admission/activation and title/cancellation policies. There is no new
Session, Task, Work manager or activation callback. The new direct Agent edge
is type-only inside this optional integration, not the standard-library core.
See [A127](key-designs/hosted-work-custody-convergence.md).

The original HarnessWork Session integration also contains the private retained
plan invocation program: submission Task, recording verification and same-run
cancellation/join. Coding keeps Method preparation, AppService outcome mapping,
step and Session cleanup. The same invocation holds the original state; no new
manager or lifecycle port family is introduced. See [A128](key-designs/method-plan-custody-convergence.md).

## Scope

Harness is the cross-Product execution substrate. It owns reusable mechanisms,
contracts, lifecycle shapes, and explicitly overridable platform defaults. A
Product owns domain language, prompts, policy choices, presentation semantics,
and the conversion from user intent or Method output into Product operations.

Harness does not import Product packages. In particular, Harness must not
depend on `loushang.coding`, `loushang.harnesswork`, `loushang.work`, `loushang.method`,
`loushang.channel`, `loushang.harnesstui`, or Product UI packages.

## Implemented Owners

| Owner | Owns | Does not own |
| --- | --- | --- |
| `runtime` | cancellation, retry/scheduling primitives, owner-scoped exact registration lifecycle, runtime-profile declarations, admission, resolution, binding, refresh, disposal | live registry conflict policy, Product capability selection policy, or provider behavior |
| `config` | layered/scoped configuration mechanics and optional Agent settings types, patch commands, schema codec, and manager lifecycle | Product-only fields, paths, activation effects, credentials, or presentation |
| `session` | optional Agent-session profile, Product-neutral assembly, turn/lifecycle coordination, command and maintenance bindings, Session facade and inspection | Product prompt content, domain operations, UI state, Work persistence |
| `multiagent` / `session.subagent` | existing agent tree, run handles and input routing; shared Agent child Session creation, round adaptation and retryable cleanup | Product runtime configuration, roles, tool selection, workspace implementation or persistent child policy |
| `conversation` | Product-neutral conversation identity, records, repository/catalog and replay contracts | Agent/AI message schema or Product-specific payload meaning |
| `transcript` | optional Agent/AI transcript profile, codecs, file/session lifecycle, context rebuild, compaction/retry/navigation mechanisms, and hidden reconstructable Model Input facts | Product compaction prompts, semantic summary policy, Product store selection, or provider transport outcomes |
| `context` | context items, packing, deterministic budget/accounting records, summary evaluation foundations | Product salience policy or model-specific estimation decisions |
| `tools` / `approval` / `policy` / `sandbox` | tool authoring and hosted execution mechanics, action policy evaluation, approval lifecycle, effects, execution-scope process-start authorization, and optional containment binding | Product risk defaults, executable/catalog admission, Product approval wording, arbitrary Product commands |
| `resources` / `extensions` / `capabilities` | resource discovery and precedence, package materialization mechanics, staged Extension/resource generations with exact live-registration retirement, capability composition, and coarse Capability graph contracts, planning, transactional Mount binding, live state, and read-only projection | Product-owned built-in content, trust decisions, activation policy, or Product-specific Provider behavior |
| `host` / `cli` / `events` / `presentation` | Product-neutral host lifecycle, RPC/JSON projection, runtime event contracts and reusable presentation | AppService tenancy, Channel protocol, Product grammar or final UI composition |
| `worker` | original attempt state/CAS/epoch authority; fixed five-stream value/replay and read/fence mechanisms; Supervisor, C5, opt-in, start-gate and receipt storage over their existing Journal profiles; intent-owned preparation and Rooted owner publication/retirement; fixed physical payload validation and four named repair profiles under caller custody | Product selection/approval or GC authority, native process custody, automatic history repair/retirement |
| `journal` | byte codecs, physical append/read/publication and rooted file bindings under caller custody | Worker semantic closure, Product policy or process settlement |
| `diagnostics` / `continuity` / `workspace` | shared diagnostic records/export, continuity provider composition, one-shot execution, and bounded session-owned process primitives | Product-specific recovery UX, business audit retention, protocol/server selection, Product artifact semantics |

The original Session multiagent integration also supplies exact-watermark Agent
Transcript replay and image hydration to the existing context factory. Its
HarnessWork integration owns the complete admitted Work-to-child-round
association, dispatch/creation tasks, cancellation settlement and cleanup retry.
Session owns the AI codec operations and strict pairing check for delegated
history. HarnessWork supplies the existing Goal evidence encoding and errors.
Session also exposes the original AI message and assistant-event codecs used
by the Work fact projection. HarnessWork retains that projection.
The original MultiAgent control/runtime remains the identity, round and resource
authority; no second runtime or registry is introduced. Coding keeps actual types,
Product factory/policy, frozen context/report fields and pure evidence codecs.
Blob put/readback and Work publish call their original owners directly. See the
[A81 delivery](key-designs/delegated-goal-session-convergence.md) for the exact
scope, original failure order, full cost and bounded verification.

Journal's optional `owned` module supports the original retained writer and
borrowed root IO through same-object exports and one forwarding borrow function.
Its supported profile retains fixed subsystem lock/hash hooks,
acquire/check/close and borrowed bind/cleanup, with IO cleanup before root release;
it adds no lease tracking, platform or authority. The optional HarnessWork
[Goal record backend](../harnesswork/key-designs/goal-record-store-convergence.md)
consumes this public seam and the original JSONL/codecs. Product still chooses
paths/labels, holds and closes the actual store; Coding's original GoalJournal
constructor and path function are thin bindings. Goal core has no IO import.

Journal also owns one stateless path-based cache byte publisher shared by Arch
and Transcript indexes. Callers retain encoding, quotas and their original
directory-sync policy; two scalar options preserve mode and cleanup differences.
See [A111](key-designs/cache-publication-convergence.md).

Journal's existing rooted IO module also owns bounded private UTF-8 text reads:
parent/file descriptor custody, private metadata/version checks, one binary read
and ordered cleanup reuse its original parent/version predicates. Coding retains
the acceptance limit, diagnostic/error binding, codecs and operator policy; its
three existing POSIX acceptance consumers still use one thin helper. This does
not add a store, repair authority or new admission requirement. See the
[A30 contract](key-designs/private-journal-parent-binding.md#cod-resp-goal-002-a30受限私有收据文本读取).


The bounded [Worker history convergence](key-designs/worker-history-responsibility-convergence.md)
has connected the Supervisor record/query/reopen/settlement path and the C5/opt-in/start-gate/receipt
history paths to these owners. Worker.payload now also owns the original physical
payload checks, named repair publication and precise remainder deletion. It reuses
Journal write loops and Resources file consumption; Product authorization and
Hosting process custody remain with their original owners.
PackageProduct now also owns the original POSIX payload quiescence/GC/root scopes
and complete planning/materialization/binding/recovery operations over those same
Worker programs. Its existing Product authority owner holds the POSIX start-gate
pipe, intent/bound Journal handoff, release and close sequence; Coding retains the
nominal class, Product admission and error Profile. No second gate runtime or
parallel payload recovery engine is introduced.
Registered/no-effect review predicates and the repair intent codec also use
the original Worker retention/payload owners; complete and registered repair
reuse the same plan field constructor while retaining their version/error order.
Coding retains the original reflective method entries and nominal record slots.
The original Product Worker receipt authority also owns Provider candidate proof:
serialized Base/receipt freshness, manifest/payload capture, exact candidate and
Provider correlation, inert envelope construction, and final receipt recheck.
It uses the same platform owners; Coding retains nominal admission and its
query/Base policy. The existing Session Worker integration now also owns
the full Host input correlation using its original QueryAuthority interface;
Code binds nominal admission, candidate/platform policy and error identity.
Capability authority and broader Session preparation remain in progress,
and this input proof provides no publication or facet authority.
Coding retains its public value facades, exact Product admission and a narrow
access adapter; the original Product/GC and Hosting authorities remain separate.
Other Worker profiles, Product evidence/preflight and broader cleanup coordination remain
in progress. The [execution record](coding-responsibility-convergence-progress.md)
separates responsibility migration from whole-system source reduction.
Worker history also owns caller-bound checkpoint read/publication, explicit
complete-append repair and tail rollback, plus the existing five-stream V1/V2
snapshot IO and byte-prefix verification. Coding retains the public value
facades and original Product/runtime/GC admission; strict reads and fences do
not gain automatic repair authority.

The original Worker C5 Coordinator also owns the complete Resume parent
observe/enroll/readback/seal and live-or-cleanup proof programs over its existing
state/CAS primitives. Coding retains its concrete input/effect-owner policy,
legacy public facades, same binding fields/lock and error projection. No new
state holder, native replay or stronger stopped-only rule is introduced; Core
has neutral defaults and Product configures only error construction. This is
responsibility migration with an explicit +49-line system cost, not deduplication;
see [A46](key-designs/worker-product-runtime-convergence.md#16-a46c5-resume-parent交接归原authority).

Worker history also owns the three fixed Windows opt-in, receipt and native
approval journal programs. Coding supplies pure value/error/limit profiles and
its original public thin facades. The original Resources WindowsJournalFileIO
retains file/ACL/marker custody; ordinary append binding registers its original
ACL and lock with the caller's standard ExitStack. There is no second store,
Product authorization or new generator boundary. This closes a prerequisite,
while the wider guarded fact-capture/publication path remains in progress;
see [A31](key-designs/windows-worker-semantic-convergence.md#13-a31三windows账本作为发布链必要依赖归位).

Worker.history also owns the complete pure Windows native crash transition and
witness-history predicate in its existing recovery facts module. Coding retains
its two policy modes, typed thin helper and original public value types. Normal
strict history and single-record journal validation remain distinct. This adds
no IO, native cleanup authority or new state; see
[A40](key-designs/windows-worker-semantic-convergence.md#17-a40恢复证明合同澄清与纯历史判据实际归位).

Worker.history owns reading, semantic proofs, canonical encoding and fingerprints
for the four existing Windows stage-review formats, using Resources' original
RecordSchema. Coding retains the original dataclasses/slots/fields, public errors,
fingerprint domains and dynamic quota Profile. Ordinary zero-slot method bases
preserve the nominal dataclass metadata. There is no new native authority or IO
in these value methods. See the current [C07 migration](c07-worker-bulk-migration.md)
and the earlier [A43 reader slice](key-designs/windows-worker-semantic-convergence.md#20-a43四类windows记录读取去重).

The existing canonical record reader also serves checkpoint, preparation,
cutover, launch-intent and stage-retirement values. Coding keeps each original
concrete class, fields and wire Profile; Resources supplies schema traversal,
and Worker owns the migrated preparation/checkpoint/cutover proofs and encoders.
Windows launch-intent proof/encoding and generic binding now belong to Worker
and PackageProduct. Coding retains the nominal record, Profile and true Product
admission; stage-retirement receipt proof and all four transactions are shared. Original errors, bounds and shapes remain compatible; the same reader's
15 existing families retain their default contracts. See [A45](key-designs/windows-worker-semantic-convergence.md#21-a45其余五类canonical记录复用既有reader).

The same Worker history owner now supplies complete Windows Supervisor and C5
journal custody over the existing state engine, activation replay/projection and
Resource file IO. Coding keeps exact Product admission and a three-operation
access adapter to the original guard, currentness and borrowed-root authorities.
Supervisor marker/history and C5 per-revision committed-head protocols remain
distinct; no repair, additional root ownership or second history is introduced.
See [A32](key-designs/windows-worker-semantic-convergence.md#14-a32supervisor-与-c5-的完整-windows-托管路径).

PackageProduct now also owns complete Windows pending planning, payload
materialization, live request binding and intent construction over the original
stage/Journal/receipt owners. The original weak request registry has one shared
owner. Worker payload values own the migrated debt proofs and both pending
validators, preserving platform type differences. Coding keeps Product admission,
nominal fields and dynamic limits; existing POSIX physical programs are unchanged.

Worker.payload also supplies Windows stage marker/read/direct checks and common
physical member retirement over the existing Resources native APIs and ACL.
Complete and partial proofs retain their distinct rules; Product root-intent IO,
GC/runtime approval and native process history remain with their original owners.
The private scope borrows descriptors and returns at the original intent boundary;
it adds no automatic retry, transaction log or new deletion authority.
The same Worker history owner serves six source-bound Windows semantic bases
via existing Resources RecordSchema and the original ledger folds. It now also
owns their pure reconstruction, retained replay and joint semantic checks in
`history/_windows_*` methods. Coding retains the concrete public value classes,
typed entry signatures, exact Prepared admission and fixed product/type/limit
bindings; it constructs the six original values in their original order. The
seven source checks, historical receipt policy, native decoder and distinct
observed/effect/launched meanings remain intact. There is no new source reader,
ledger or effect authority; see [KD010](key-designs/windows-worker-semantic-convergence.md).
Existing V2 and other envelope profiles retain their asymmetric capacity and
error behavior.
Worker history also owns the neutral Windows recovery-attempt value, pure exact
identity checks and fixed four-source projection. Its source traversal borrows
existing native IO, ACL and Resources consumption. Coding keeps the real public
value class and typed aliases, and the original two effectful Product root
lookups/ACL envelope and GC decision remain in their original lexical positions.
The 18-field asdict shape participates in semantic digests; future changes need
compatible versioning. Neither observations nor debt labels grant cleanup or
new launch authority.

The existing Session `product_composition_assembly` also implements the pure
relation between ordinary Session inputs and one already-admitted Worker.
It reuses the original compiler, Provider resolver and closure validator;
Coding supplies its Product identity, Consumer requirement and legacy error
profile through two thin public functions. Product/Worker admission, deferred
prepare, Graph visibility, C5 publication and platform cleanup keep their
original owners. See [KD-004 A17](key-designs/worker-history-responsibility-convergence.md#10-a17普通session与worker图关系归原session装配)
for the bounded contract; implementation evidence is tracked in the
[execution record](coding-responsibility-convergence-progress.md).

The same Session assembly now projects captured Product declarations into inert
owner candidates, reusing the existing canonical domain hash. Product trust,
owner choices and diagnostic policy remain in Coding; this adds no IO or
registration authority. See [A113](key-designs/product-selected-contribution-projection.md).

The bounded [child Session consolidation](multiagent/child-session-composition.md)
keeps Coding configuration in its Product adapter and uses the original Session
Host and queues. Failed child cleanup retains its handle and dependencies until
an explicit retry succeeds; parent release does not run ahead of the child.

The bounded [Session owner retirement handoff](plugin/session-owner-retirement-handoff.md)
uses a private Session integration function to report exact retired-family
evidence through the original management ledgers. Coding retains its evidence
source, fixed report policy and outer lock; Graph cleanup, family release and
fenced Product runtime disposal retain their original owners and retry state.

`runtime.await_owned_task` exposes the existing cancellation-safe owned-task
join used internally by Harness. Coding Continuity, AppHost Product and hosted
application cleanup now use that same function, without another task runtime.
The caller supplies an existing task and retains cleanup ordering, resource
ownership and retry state. Successful settlement returns its result, or
propagates the last caught caller cancellation; task failures and cancellation
retain the original join behavior. Worker joins with different failure
precedence and `journal.settled_io`'s independent native receipt remain separate.
The four focused [owned-task scenarios](../../../../tests/harness/runtime/test_owned_tasks.py)
cover result reuse and repeated caller cancellation with success, failure or
task cancellation; execution results belong to the implementation evidence.

Continuity's internal `_payload_staging` owns the complete private payload
write/pin/identity-checked-delete and cancellation settlement program. It uses
the original journal write-all loop and owned-task join with one pure diagnostic
label. Session's Continuity integration checks the source and byte budget,
normalizes the staging root and trusted fallback cwd, and hands the staged
payload to the original Session restore operation. The existing activation lease
settles the prepared operation. Coding supplies the byte limit and diagnostics.
Private DTO aliases preserve the Coding import entry, with definition/reflection
metadata moved.
The [bounded custody evidence](key-designs/continuity-payload-custody-convergence.md)
does not complete KD003 bytes import or eliminate the compatibility Path.

Continuity's original Callback activation lease owns the single-use consume,
abort-intent/Event coordination, shared abort Task, cancellation and retry
mechanism. The generation lease directly reuses it, retaining late inner
properties, strict async effects and original Gate admission/completion and
inventory policy. These remain two necessary lease phases, with one algorithm;
no additional manager, runtime component or Code callback is introduced.
See [A92](key-designs/activation-lease-lifecycle-convergence.md) for scope,
failure-order and release-time evidence.

Continuity's binding lifetime owns base composition reuse, reservation conflicts
and retention on the same runtime. Coding supplies the provider profile,
the composition type and the runtime binding attribute.

Installed Continuity startup rereads the configured selection immediately after
the compatibility writer reconciles while holding the existing startup
registration. Coding supplies the settings reader and Product compatibility policy.

Plugin Authoring owns the offline Wheel smoke command, the disposable workspace
from Wheel capture through verification, and the selected Skill or Prompt
proof against the original prepared model input. Coding supplies its Product
bootstrap, native Worker commands and Theme presentation proof.

Package Product owns the complete Windows backend candidate/material review,
installed Wheel custody/recheck and approval-current resource sequence. It uses
original Hosting verification, Resource Wheel/ReceiptIO and the actual approval
journal current port. Empty-slotted private methods construct the real Code
values at the original scope boundaries; no new runtime state or manager exists.
Coding retains Product admission/budgets, public DTOs/Reader/closure and independent
approval/revocation decisions. [A93](key-designs/windows-backend-release-custody-convergence.md)
records full costs, old pickle evidence and the separate pre-existing H5 mismatch.

The existing Windows backend owner also holds complete approve/revoke write
custody, including the original GC gate, root pin, journal change and both
currentness checks. It reads actual owner/review fields at their original guarded
points and calls the real public journal override. Coding keeps Wheel review,
review-ID approval and public owner identity; no journal or lifecycle manager is
added. [C07 transaction evidence](c07-worker-bulk-migration.md#windows-原生批准写事务归现有-backend-owner)
records costs and the remaining native-platform verification gap.

The existing source-bound wire owner provides the common seven-predicate source
identity prefix for five Windows semantic base streams. Each stream keeps its
original digest pattern, crypto and history validation; opt-in keeps its stricter
scope order. Intent and retirement callers directly use the original Harness
bound-request/root verifiers, so two obsolete private Code forwarders have exited.
[C07 reuse evidence](c07-worker-bulk-migration.md#源身份校验复用与退出的-windows-私有转发)
records the actual system net reduction and unchanged persisted value contracts.

The original Worker C5 component owns the Resume binding's generic constructor,
matching, locked owner binding and settlement-currentness methods on the same
Code object. Code keeps exact v2 intent/effect-owner membership and its original
errors. One private method base joins the MRO; the original four fields, instance
dictionary, lock and coordinator remain. [C07 binding evidence](c07-worker-bulk-migration.md#resume-结算绑定归原-c5-组件)
records real lock-race checks, unchanged public shape and the remaining costs.

The existing Product Worker authority owns complete Capability identity closure,
Product currentness and facet grant/decoder handoff on the same Code object.
Code keeps closed nominal admission and supplies the real facet-owner policy;
that original policy still grants each facet. The original five references and
Code pickle path remain; a typed generic method base joins the MRO without a
second authority container. [C07 authority evidence](c07-worker-bulk-migration.md#完整-product-capability-authority-归现有-owner)
records actual consumer checks, original/current behavior and the costs.

The existing Product authority also owns the complete locked Base selection and
Worker receipt recheck, plus fresh selected Worker/startup revision correlation.
It borrows the same compilation and receipt owner; both concrete platform runtime
getters retain their programs. Code keeps exact Base identity/scope admission,
query/Consumer decisions and platform wiring in their original order. The original
frozen Code binding keeps its fields, slots and pickle path over an empty-slot
method base. [C07 proof evidence](c07-worker-bulk-migration.md#base-当前性与完整启动版本关联归原-product-owner)
records complete-program equivalence, bounded runtime models and costs.

The same existing receipt authorities now hold complete selected-owner creation:
Session-file proof, original platform runtime/root association, bounded manifest
capture and opt-in/discovery/receipt-owner construction. Code keeps nominal
constructors and approved native-release selection. The two leaf names directly
bind these class methods; old global pickle lookup and parameter shape remain,
while internal callable reflection follows Harness. Five lazy nominal type getters
retain original lookup order; no operation state or new lifecycle owner is added.
[C07 creation evidence](c07-worker-bulk-migration.md#两平台完整回执创建归现有-authority)
records the distinct platform checks, bounded proofs and system growth.

Ten internal Code payload recovery names bind directly to methods of the same
existing Product custody instance. Their duplicate function layer has exited;
nominal admission, materialization and repair guards remain. No read route gains
write options. The stable root Coding SDK and data record contracts remain;
internal callable reflection follows the Harness method. [C07 direct reuse evidence](c07-worker-bulk-migration.md#载荷内部入口直接复用已有方法)
records the explicit metadata delta, historical global pickle lookups and actual
system net reduction; pre-existing payload mechanisms are not counted again.

Thirteen additional internal history/GC/crash names directly reuse existing
CheckpointHistory, RetainedHistoryReader, Prepared/Preview and pure history
operations. Code keeps every original name, module import binding and nominal
record. Three explicitly frozen signature entries retain their wrappers. This
removes duplicate dispatch only; prior shared mechanisms are not counted again.
[C07 history reuse evidence](c07-worker-bulk-migration.md#历史与恢复内部入口直接复用)
records the exact callable metadata/binding delta, old global pickle lookups,
consumer evidence and net system reduction.

The existing Product Worker opt-in and native-closure facts also own their
complete ordered value validators. Code retains its nominal dataclasses, slots,
wire codecs and Product platform/identity rules, bound once per validation;
there are no callbacks or extra validation objects. Before-call rule overrides
and live platform mapping are retained, while private module pattern rebinding
mid-validation is outside this boundary. [C07 fact validation evidence](c07-worker-bulk-migration.md#批准输入与原生闭合事实的完整校验归原-facts)
records original data/pickle behavior, failure order and explicit system cost.

The original WindowsWorkerCleanupEvidence also owns complete crash-evidence
construction from the original readonly Product review and exact receipt,
Supervisor/fingerprint/payload relation. Code retains the public factory and
OS/Product/nominal admission, normal/enrollment bindings and identity policy.
The same Code object, empty base slots and virtual setter failure points remain;
no new recovery/evidence owner or cleanup right is introduced.
[C07 crash factory evidence](c07-worker-bulk-migration.md#崩溃清理证据的完整历史工厂归原-evidence-owner)
records full source expansion, fault/partial-state retry checks and system cost.

The existing common Windows prepared-source base owns the public creation
entry for all six semantic base families. Code keeps its nominal records and
profiles; one inherited method retains virtual cls._from_prepared_history
dispatch, including Code subclass overrides. Constructor/data identity and
parameter shape remain, while method reflection follows the shared owner.
[C07 shared factory evidence](c07-worker-bulk-migration.md#六流-semantic-base-创建入口复用公共-owner)
records the exact six-method scope and original wire/pickle checks.

Worker history owns native-approval value/wire/history mechanics and the original
Rooted journal program. Linux and Windows reuse one pure replay/CAS/count/create
selector; their original append/byte/lock/custody rules remain separate. Coding
keeps public dataclass identities/signatures, Product admission and the original
GC/binding/currentness order. [Bounded native approval evidence](key-designs/native-approval-journal-convergence.md)
does not grant native use. The subsequent complete Linux H6 Product native release
custody now belongs to the existing Package Product component: review, install,
repair, source/receipt verification and current launch material. It directly reuses
the existing Posix Product owner, Worker verifier and approval owner.current;
Coding retains actual public DTO/Reader identities and pure profile/type/version
bindings. Install temporary cleanup and repair debt preservation remain separate.
[Bounded custody evidence](key-designs/linux-product-native-release-custody-convergence.md)
records real inert ZIP/FD observations; this grants no execution or replacement policy.

Plugin Management's private `_installation_root_windows` owns complete Windows
Installation root lineage: bind/inspect, restore intent/publication, original
deletion-history replay, generation fencing and receipt bytes/write-or-match.
It directly uses the existing native receipt IO, directory primitives and original
concrete deletion transaction; no Code IO callback or second authority is added.
Coding retains its actual Generation DTO, key/path/epoch/runtime admission and
thin consumer entries. The existing restore transaction keeps its hook positions.
[Bounded lineage evidence](key-designs/windows-installation-root-lineage-convergence.md)
does not establish native Windows ACL or whole-Goal completion.

The bounded [Product composition input preparation](plugin/composition-route-inputs.md)
keeps owner grouping, structural supplied-binding checks, ordering and selection
seed construction in the existing private Session assembly. Coding retains its
original candidate-projection call, exact owner policy, restricted defaults and
error adapter. The original admission/compiler, workspace selector and owner
lifetimes remain separate; input preparation issues no execution authorization.

The optional [hosted Session control bridge](../apphost/session-control-bridge-convergence.md)
uses these existing Session operations and model-selection owners. AppHost
integration owns the AppService wire conversion; Coding supplies Product identity,
projection types and semantics, resume-input translation and observation hooks.
The same actual Product adapter retains its binding and close task. This adds no
Session/Agent/queue owner or reverse Harness dependency on hosted protocols.

Transcript's existing discovery implementation also owns pinned source checks
and attached-owner/disk observation in its private `_attached_discovery` module.
It directly reuses Directory, the original stable read-only file loader and the
same record codec. Coding keeps concrete Product/Session checks, GC identity,
the actual facade constructor/state and diagnostic/read-limit binding. The
attached owner is viewed through three read methods, without a proxy or new
admission; full SourceReader store/branch rules are not imposed on this path.
See [KD004 §12](key-designs/worker-history-responsibility-convergence.md#12-a29worker发现与附着观察归原transcript).

The [foreground Product ownership adapter](../apphost/foreground-product-ownership-convergence.md)
also reuses the existing Harness owned-task join. AppHost integration retains
only unpublished Session cleanup debt and the original Product runtime handoff;
Coding supplies its Session factory/catalog and Product policy. The borrowed
profile view has no close authority; no new Session business owner is introduced.

The bounded [local Wheel Source catalog convergence](key-designs/local-wheel-source-catalog-convergence.md)
keeps shared POSIX source capture and catalog coordination inside Package Product.
It directly reuses the original Journal and Resources controlled Source IO;
Coding retains concrete records, codecs, admission and Product policy. Existing
namespaces, epochs and Windows behavior remain authoritative. This introduces no
second catalog store or installed-inventory authority.
The same Package Product Source owner now coordinates the complete fixed Legacy
publication, binding append/replay, strict reopen and policy extension program.
Coding retains its real public values, original constructor, Product approval
query and thin typed entries; Resources owns private Source verification and
reuses the existing bounded consumption. Ordinary Source and Legacy share read
scopes while retaining distinct grammar and error contracts. This is a measured
responsibility transfer with system cost, not a claim of net source reduction;
see [A34](key-designs/local-wheel-source-catalog-convergence.md#11-a34legacy-source-目录的完整操作归位).
The same Resources package lifecycle also owns exact Product Source publication
and inspection for the existing builtin and Windows Worker consumers (A25).
Coding supplies fixed content/policy, display text and the live budget; direct
target failure traces remain distinct from staged controlled Sources.
Package Product also owns the Windows Worker immutable-receipt Source catalog
coordination (A26), sharing stable source reads and Plugin policy merging with
the existing POSIX catalogs. Windows keeps its receipt protocol and never uses
the POSIX Journal backend; Coding retains concrete records and admission policy.

The bounded [Worker candidate operation convergence](key-designs/worker-candidate-operation-convergence.md)
(A27) keeps the opt-in selection fact join and four install/update lifecycle
transactions inside the same Package Product component. It reuses original
Desired/GC/committed facts, runtime factory and lifecycle cleanup. Coding retains
approval/revocation, native platform interpretation, CAS and CLI projection;
no additional admission, execution or persistence authority is introduced.

The existing Session Tool owner binding now also shares the complete reserved-pack
validation, single-bind admission and capture checks for actual Arch/LSP owners.
Coding retains nominal fields, typed Domain Consumers/factories and exact pack
facts; stage/commit/rollback/disposal keep using the unchanged original binder.
See [reserved Tool owners](key-designs/reserved-tool-owner-convergence.md) for
late mutable reads, consumed bind failures and nominal generation-family identity.

The bounded [Plugin enablement compatibility capture](key-designs/plugin-session-lifecycle-convergence.md#11-d3-实现接缝完整兼容捕获路径候选)
uses Plugin Management for the existing four-lock desired/migration capture,
Resources for the original directory observations and fixed Windows pin, and
Journal for the shared regular-text read. Coding retains its value/error policy
and Product projection. This capture creates no new Ledger, registry or execution authority.

The subsequent Plugin Session integration places process owner references,
claim/incarnation and the original owner-evidence append/replay in
`session/plugin_lifecycle/`, reusing Journal. Package Product owns the original
startup registration, process registry and inactivity observation; Resources
retains directory preparation. Coding retains its deployed values, paths,
identity/error policy and thin adapters. Family acquisition, exact-owner retirement coordination and the outer close
barrier now run through stateless Session mechanisms on the same original
facade fields. PM assembly owns GC sealing and the explicit settled direct-host
handoff/completion. Its fixed same-object [default bootstrap](key-designs/first-party-default-bootstrap-convergence.md)
also owns the retained public SDK's complete install/enable CAS retry and latest
own-install history proof. Coding retains the eight Product facts, nominal
lifecycle/fields and virtual hooks; current managed Base still uses migration.
Coding retains domain policy, values and projection;
KD-007's lifecycle cluster is implemented, while broader startup/bootstrap
convergence remains within the active Goal.
The first [startup assembly slice](key-designs/startup-session-assembly-convergence.md)
now places the single ephemeral owner-publication algorithm in Session's existing
Plugin integration. Original AgentProductSession hooks consume optional empty-by-default
bindings. Coding selects domain receipts and retains actual retirement qualifications;
its assembly delegates to the same ordered lease-set fanout. Persistent evidence,
Graph, registration and authorization remain with their original owners.
The same publication owner now captures complete prepared/live generation receipts
and the required Resource receipt, retaining original lazy reads and retry state.
It reuses the existing three-field receipt identity; the Ledger's four-field
canonicalization remains separate. Coding supplies Product keys/error text and
four pure data getters; its two operational capture bodies are removed. See
[A90](key-designs/startup-session-assembly-convergence.md#21-a90原publication直接捕获完整receipt).
Session also owns the original shared construction cleanup algorithm and the three
fixed Plugin composition cleanup lifecycles (failed preparation, untransferred
preparation and published assembly). They use the same adopted facade fields,
original Resources runtime and Session leases. Coding keeps domain labels,
selection and binding; its old cleanup exports are compatibility imports.

Resource Catalog also owns the bounded Loader-receipt to source-spec transfer
in its private `_loader_inputs` module. Initial bootstrap, refresh, Product
preview and local discovery reach it through the same public Coding adapter.
It uses the original native/package/embedded specs, verified handles and capture;
the original Adapter retains independent later admission/time checks and cleanup.
Coding keeps canonical source policy, trust/plan compilation, clock and error
projection. This adds no discovery, storage, Graph or fact authority. See
[KD009 §12](key-designs/startup-session-assembly-convergence.md#12-loader回执至catalog输入共同准备的完整交接)
for the complete transfer contract and the ten unchanged baseline test failures.

Approval also owns the original ordered Plugin Resume parent coordination in
its private `_plugin_resume_parents` implementation: checking both enrollments,
retryable enrollment and sealing exact membership. It directly reuses the two
native Plugin journals; no second parent registry, grant or cross-journal
transaction is introduced. Coding retains its actual parent DTO and intent
checks, journal path/writer-capability binding, diagnostic values and audited
LSP/Arch settlement policy. Original snapshot locking and tail repair remain.
See [KD009 §13](key-designs/startup-session-assembly-convergence.md#13-a28双plugin-resume-parent协作归原approval).



## Accepted Capability Graph Target (Mount Runtime Implemented)

The implemented owner table above remains authoritative for current code. The
accepted [Capability Dependency And Mount Lifecycle](capability-dependency-and-mount-lifecycle.md)
decision adds a coarser architecture. Its immutable Definition, Requirement,
Bundle Provider declaration, pure planner, transactional Binder, live per-graph
Runtime, and read-only Projector now exist. `harness.workspace` is a
Definition / Provider / Consumer slice: Consumers receive only declared
filesystem facets or the authorized process-launch port, never the graph
Runtime, raw process host, approval gateway, or sandbox backend.

`harness.resources`, `harness.session` contract version 4, and
`harness.workspace` are production-mounted with `harness.model_input` in the
single Session-owned graph. Model Input directly requires the Session transcript
trio; Session directly consumes Resources and optionally consumes Product-
admitted Workspace. Both generic and Coding plans have only Model Input as a
root; absent Workspace input produces no node.
The Resources Session/bootstrap/sealed Bundle maps the
private resource, prompt, skill, Tool-pack, and Command-pack Profile selections
through focused Consumers. Synchronous bootstrap constructs one root-owned
candidate; the Resource Provider transfers that same candidate to the Graph
instead of constructing a peer binding. Long-lived controllers route through
stable focused ports and generation-scoped Consumers after publication.
Resource content remains call data and changes only the scoped source
publication reference, not the Mount generation.

The combined `harness.session` Provider transfers two already-bound candidates:
the sealed `interaction.side_question` selection and the indivisible transcript
Store/Profile/Compaction lifecycle binding. It does not reconstruct either
Profile binding. Generation-scoped Consumers own live calls after publication;
Model Input and compaction route through a stable narrow port rather than a raw
Store or Profile binding. Shutdown joins active work, publishes the auxiliary
transcript index, and then releases the transcript binding with retryable
retirement semantics. A second focused Session Consumer routes resource,
skill, prompt, Tool-pack, and Command-pack calls through the declared Resources
dependency; the old direct Resources Consumer captures are no longer a
production path. Process-scoped continuity remains outside the Session Graph
and is exposed through the accepted, typed `StableContinuityReference` issued
by the one focused `ContinuityHub` owner.

CLA8 closes the legacy peer-authority path. Managed Product construction binds
one root-owned Resource candidate before Extension discovery, attaches final
admitted Profile facts to that same candidate, and transfers it once to the
Session Graph. The former late candidate factory and construction callback no
longer exist, and executable architecture gates forbid their return.

The Workspace Bundle receives only Product-admitted, root-bounded filesystem
operations and an already-authorized process launcher. Coding constructs one
workspace-scoped binding fingerprinted from the effective authority ceiling;
the combined Session Provider declares one optional aggregate dependency and
projects two narrow Tool/process facets. The Session captures typed Consumers
in the same Graph publication window. Long-lived callers retain lease-aware
proxies, so Session retirement invalidates previously obtained operations and
launchers even when the Workspace node itself is reusable. Raw
process hosts, policy and approval gateways, Sandbox state, and their cleanup
ownership stay outside the Bundle. LSP shares the same authorized launcher
through the typed Consumer path rather than binding a second launcher.

The generated [Harness Capability Catalog](capability-catalog.md) is the
source-backed coverage projection. A target Capability is not reported as
implemented there until its Definition, Provider, requirements, and Consumers
all exist and pass the architecture gate.

The initial top-level Harness Capability IDs are `harness.workspace`,
`harness.resources`, and `harness.session`; current Coding-owned examples are
`coding.lsp` and `coding.arch`. Runtime Profile slots remain finer internal
Binding Facets rather than additional top-level graph nodes.

| Accepted target responsibility | Current implementation status |
| --- | --- |
| plan dependencies, closure, order, and validation | `RuntimeCapabilityGraphPlanner` is implemented as a pure planner under `loushang.harness.capabilities` |
| bind final nodes transactionally and reuse unchanged binding signatures | `RuntimeCapabilityGraphBinder` stages Provider values and owner-scoped registrations, atomically publishes successful generations, reuses unchanged signatures, and reverse-retires replaced nodes |
| own live Mounted Capability state, generations, and scope leases | `RuntimeCapabilityGraphRuntime` owns one Product/runtime graph and issues narrow, generation-scoped Consumer facet leases; it is not global mutable state |
| project read-only graph snapshots, explanations, and impact paths | `RuntimeCapabilityGraphProjector` exposes the committed `MountGraphSnapshot`, separate registration inventory, explanations, dependency/dependent paths, and impact without live values |

Mount Graph and registration inventory remain separate authorities and clocks.
The Mount snapshot references the existing Runtime Profile fingerprint rather
than copying its selections or changing the persisted Session-header contract.
No global mutable registry, second graph projector, or effective-runtime
selection authority is introduced.

Extension reload has its own narrower generation clock. One stable
`ExtensionRunner` stages declaration/resource discovery and owner-scoped live
bindings, synchronously publishes the selected Extension composition with the
resource bundle, then reverse-retires the replaced generation. It reuses
`RegistrationLease` and `RegistrationScope`; it is not a second Capability
graph or runtime projector. Historical model-visible Tool schemas remain owned
by committed Model Input facts rather than the current Extension generation.
The runner freezes candidate declaration facts, while the Product/Session
composition root owns the accepted declaration baseline and injects the pure
admission preflight. Graph-owned input drift is restart-required before live
candidate effects; content-only reload remains source-local and does not
publish another Mount generation.

The initial live Binder supports direct dependency facets. A planned
`stable_reference` edge fails closed before Provider construction until a
separate stable-indirection and refresh transaction is implemented; the Binder
does not satisfy that declaration by leaking a concrete refreshable value.

## Dependency Direction

The intended direction is:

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

The standard Agent-session composition has three explicit phases:

1. Foundation: diagnostics, tools, resources, navigation, and bash.
2. Maintenance: compaction and retry mechanisms with Product policy inputs.
3. Product bindings: model, identity, command, extension, maintenance, and
   inspection bindings.

`SessionCompositionPorts` stores those phase inputs as cohesive records.
`SessionComposition` stores the corresponding phase results and retains flat,
read-only compatibility properties for existing consumers. No generic bridge
or second coordinator is introduced merely to forward callbacks.

## Public API And Loading

`loushang.harness` is the narrow base entrypoint. Optional, larger profiles such
as `loushang.harness.session` and `loushang.harness.transcript` preserve their
published symbols through lazy facades: importing a profile does not construct
or import all implementation runtimes, while accessing a symbol loads its owner
module and caches the result.

Compatibility facades remain stable while large implementation pipelines are
split internally. The implemented dependency direction is:

```text
resource loader facade -> package policy
resource loader facade -> snapshot pipeline
                            -> context discovery
                            -> built-in discovery -> descriptor parsing
                            -> temporary discovery -> filesystem discovery
                                                       -> descriptor parsing
                            -> other source coordinator
                                 -> filesystem discovery -> descriptor parsing
                                 -> package policy
                            -> resolution -> precedence policy

runtime profile facade -> types + admission + resolution + binding + standard slots
admission / resolution / binding / standard slots -> profile types

Agent settings manager -> typed settings patch + settings schema codec
typed settings patch -> settings schema codec field rules
settings schema codec / typed settings patch -> Agent settings types

workspace read tool + Host prompt input -> workspace image payload owner

tool definition owner -> execution bindings
session execution scope -> tool execution host -> structural definition port
```

Context-file ancestor traversal, configured filename precedence, descriptor
construction, and nearest-context selection belong to
`harness.resources._loader_discovery_context`. Package-root and filter
normalization, descriptor-selection patterns, root diagnostics, and per-root
resource accounting belong to `harness.resources._loader_package_policy`.
Source-neutral prompt/skill frontmatter projection, descriptor construction,
and skill metadata validation belong to
`harness.resources._loader_descriptor_parsing`; it performs no filesystem or
package-resource I/O.
Filesystem directory traversal and reads, recursive skill discovery and ignore
rules, extension entry lookup, and theme JSON validation belong to
`harness.resources._loader_discovery_filesystem`. External-package and
project/user source coordination remain in `_loader_discovery`; the coordinator
consumes filesystem discovery and package policy. Temporary runtime-path
resolution, single-file/directory dispatch, source metadata, and path diagnostics
belong to `harness.resources._loader_discovery_temporary`. Built-in package
traversal, logical package paths, resource reads, and built-in category
diagnostics belong to `harness.resources._loader_discovery_builtin`. The snapshot
pipeline calls the source coordinator, context discovery, built-in discovery,
and temporary discovery directly but does not depend directly on their leaf
policies. Context discovery, built-in discovery, temporary discovery,
filesystem discovery, descriptor parsing, and package policy do not depend on
discovery coordination, resolution, the pipeline, or the public loader facade.
Loader option normalization and system-prompt source resolution remain with the
public loader owner rather than discovery coordination. The loader projects its
normalized state into one immutable pipeline-owned discovery request. The
pipeline owns candidate-source aggregation, including the single expression of
temporary, built-in, external-package, user-global, and project-local candidate
order; discovery diagnostic order remains an explicit, separate contract.
Resolution never imports any discovery owner or package policy, live profile
binding never imports profile resolution, and internal leaf modules never
import their public facade. The tool execution host consumes a private
structural definition port; `harness.tools.execution` does not import the
`ToolDefinition` owner in `harness.tools.core`.
The Agent settings manager depends only on the explicit codec/patch ports
enforced by the architecture tests, not on field-level serializer helpers.
Image MIME validation, header dimensions, base64 encoding, inline limits, and
resize preparation belong to `harness.tools.workspace.image_payload`; neither
prompt input nor the read tool owns a second copy of those rules or the
inspect/resize/recompute sequence. Consumer-specific omission and presentation
policy remains with Host prompt input and the read tool.

## Opt-in Product Transcript Continuation

The private [Transcript continuation profile](../../../../src/loushang/harness/transcript/_resume_continuation.py)
owns the local first-input stage/commit/unknown/publication fence and guarded
history-update program. It runs on the same Product Session instance and calls
the original lifecycle/Artifact-aware committer and authoritative lookup. The
standard ProductTranscriptSession remains unchanged; no second Writer, ledger,
controller, pending lock or execution authorization is introduced.

Coding retains real public classes and wire/data records, namespace/version/
canonical hashes, Plan/source/owner/composition policy, logical-query decoding,
neutral-record classification and runtime-ready publication. The profile reads
borrowed logical identities and Product-classified history, not a default
Transcript extension schema. Historical success never grants current execution
or retry authority. Ten ephemeral defaults have a single profile definition;
private Manager annotations/MRO/method source changes are bounded compatibility
limits. See the [boundary](product-transcript-session-boundary.md#opt-in-resume-continuation-profile)
and [KD009 implementation](key-designs/startup-session-assembly-convergence.md#19-a58恢复首输入提交与发布边界的完整候选).

The existing [Transcript records owner](../../../../src/loushang/harness/transcript/_resume_records.py)
decodes the common V1/V2 binding fields, proves the legacy record and payload
association, projects the selected legacy epoch, and builds the first-input record.
Coding supplies version and namespace rules, nominal constructors, digests and
intent matching. The existing [Resume effect owner](../../../../src/loushang/harness/resume_effects.py)
validates and encodes owner obligations, while Coding retains the public frozen
value and decides which obligations to select. These readers and constructors
feed the existing Embedded and Hosted continuation paths under their original
admission and publication rules.

## Ordinary Worker Preparation And Windows Attempt Custody

The implemented internal [Session Worker integration](../../../../src/loushang/harness/session/_worker_provider.py)
now drives native preparation in the same Task and owns the returned
Graph/Prepared handoff, facet visibility, commit and release-once integration.
The original Graph remains the publication authority. The
[Worker preparation programs](../../../../src/loushang/harness/worker/_ordinary_prepare.py)
borrow the original Coordinator, Supervisor, Router, Hosting and resource
objects. Worker keeps a selected manifest opaque while passing it to its
original provisioning store; concrete Product selection and validation remain
with their upper owner, avoiding a Worker-to-Package-Product dependency. Native
acquisition cleans its own failed, unreturned attempt; Session
owns failure cleanup after the attempt is returned. POSIX and Windows retain
their distinct settlement and publication contracts, without another task,
execution engine or recovery state.

Selected POSIX payload materialization uses the original PayloadStorage through
[Worker payload preparation](../../../../src/loushang/harness/worker/payload/_selected_payload.py).
Windows physical stage work remains in the original
[stage IO owner](../../../../src/loushang/harness/worker/payload/_windows_stage_io.py),
including live root/ACL/handle lifetime at completion. No second file engine is
introduced. Product checks and selection remain at their original call points.

The existing [Package Product boundary](../../../../src/loushang/harness/package_product/_worker_windows_attempt.py)
now owns fixed Windows intent read/inventory/commit, complete provisioning
binding/intent validation/load/CAS and retained native-cleanup rechecks, plus
the outer cleanup-fact acquisition sequence under the original GC/currentness
scope. It uses the same original Resources receipt writer, Journal, C5 and
Hosting authorities. It adds no writer, journal, retained descriptor or fact
index. Provisioning uses the same payload recovery inventory, completed-retirement
proof and admission owner; Coding retains exact platform/type/active Product
admission, scope and layout bindings. Public record/Prepared dataclasses keep
their original nominal fields.

The same Package Product boundary also owns the fixed inner orphan/runtime
join, recovery-fact acquisition and retirement-root observation. Both payload
and native inventory readers reuse one GC/currentness/root-borrow program.
The original registry-before-GC lock order, normal-only final checks and
supplied empty native-fact semantics remain. Worker StageIO owns the complete
payload directory inventory using original Resources primitives; it observes
crash-retained identities without certifying child ACLs or clean state.
Coding retains exact admission, name/parser/error bindings and the original
public record construction and repair policy. Orphan native errors propagate;
the separate offline observation policy may report unknown. These reads grant
no new cleanup authority. Other offline/backup/recovery decision paths and the
rest of Coding remain convergence work; this does not make all callers thin.
The bounded implementation and limits are recorded in
[KD008 §22](key-designs/worker-product-runtime-convergence.md#22-a56联合方向接受实际接通与主线同步)
and [§23](key-designs/worker-product-runtime-convergence.md#23-a57完整windows查询取得与同构reader复用).

Package Product owns the complete read-only Windows stage capture under the
caller's existing Product GC scope, using the original Worker StageInspection:
ACL/root/stage/child descriptor lifetime, marker/tree/payload proof and final
identity checks. Coding keeps exact intent admission, public Review/Error and
domain decisions. The private ephemeral captured value belongs to Package
Product; no Worker-to-Product dependency or Code IO callback is added. Complete
and crash stage review, reserved review and settled-unlaunched recapture share
this operation. Partial review and partial retirement's fresh comparison use
Package Product's complete partial capture. Physical ACL/root/stage/child
lifetimes stay inside ordinary lexical with/try/finally regions in that owner.
Coding passes only pure public DTO construction: partial constructs before
child cleanup, while full/reserved construct after child cleanup and final
checks. Complete capture's factory is identity. Original multi-close exception
contexts and first-child-error descriptor debt are preserved; no generator,
manager or exposed resource-scope interface is introduced. Primitive inspection
errors and operation diagnostics remain separate with original read bounds.
See [A91](key-designs/windows-stage-capture-custody-convergence.md#a91完整partial-capture与原生关闭区域)
for the correction of A89's flat stack, costs and finite platform evidence.

## Architecture Gates

`make check-harness` is the integration gate. The architecture tests enforce:

- an acyclic internal Harness dependency graph;
- no Session-module import from the Session public barrel;
- one-way Harness, Work, and Channel dependencies;
- explicit Agent/AI import allowlists for optional profiles;
- one-way resource loader, context/built-in/temporary/filesystem discovery,
  descriptor parsing, package policy, runtime profile, and Agent settings
  internals with an exact manager-to-codec/patch import allowlist;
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

Completed migration records should be retained for traceability but must not be
read as current ownership specifications.


A48有界更新：原AppHost local的私有应用startup层承接原Code外层托管寿命，保原两层
custody与同一Code实例；Coding保Launch/constructor、产品根与attempt/managed政策。
原LocalStartup/phase/wait直接共用，无新owner/记录。Code−105/接收+201/系统+96，
G17迁前同故障与17项managed权限限制仍在，不外推全链或整个Goal。见[专项接受](../apphost/local-startup-convergence.md#a48完整外层应用寿命归原apphost2026-11-09)。


A49有界更新：固定snapshot批停及全部原清债程序归原AppHost managed stop；Code
StopAll保真实入口/构造/JSON呈现，同一self/entry/task，不新建执行框架或事实权威。
原单服务stop整体不改，确认/预算授予仍在Code；+20为接收成本而非净去重。19项原失败/
准入受限项仍未通过；G17本轮原条件两次过但历史超时根因未证。见[专项边界](../apphost/managed-stop-batch-convergence.md)。


## Opt-in Live Session Continuation

The private [live Session profile](../../../../src/loushang/harness/session/_resume_continuation.py)
is selected by Coding's existing AgentSession and inherits the original
AgentProductSession. It owns the fixed candidate/input/publication/once-dispatch
program on the same instance, reusing the original Graph, Prompt, Request Evidence,
Transcript and Host owners. It adds no controller, queue, Writer or persistent
recovery authority. Default AgentProductSession behavior stays unchanged.

Coding retains real candidate/publication dataclasses, current selection/receipt
and digest policy, Worker settlement, owner claims/receipts, Tool activation and
Product ready markers. Core borrows readonly logical views, never historical
execution permission. Eight local fields remain single-owned; their private keys
and method defining module change. Four existing test observations follow the
renamed dispatch flag with assertions preserved. See [KD009 A59](key-designs/startup-session-assembly-convergence.md#20-a59原session接管live恢复协调程序)
for the exact costs and current verification limits; installed code is not by
itself a completed whole-Goal acceptance.


## Selected Worker Attempt Lifecycle

The implemented private [Worker lifecycle program](../../../../src/loushang/harness/worker/_product_attempt_lifecycle.py)
owns the original selected-attempt start, failure reclaim, latch-first rollback,
recovery and normal close sequence. Coding's real Canary object inherits it,
keeping one state/operation lock and the original injected Coordinator,
Supervisor, Router, native, domain and cleanup authorities. No second activation
engine, journal, controller or resource owner is created.

Coding retains selection/binding admission, real Status/Error classes and own
fields, explicit public signatures and domain output policy. Ordinary Graph
handoff has different C5 publication and failure semantics; the programs borrow
the same existing owners without a generic phase dispatcher. Current integration
and bounded compatibility evidence are recorded in [KD008 A61](key-designs/worker-product-runtime-convergence.md#24-a61在已接受联合方向内接通完整canary生命周期).
Remaining binder/native-selected work and full Coding convergence are not completed.

## Selected Worker Single Query

The private [Session query program](../../../../src/loushang/harness/session/_worker_operator_query.py)
coordinates the original POSIX operator query from Product runtime activation
through final disposal. It uses the original Worker Supervisor, C5, Hosting,
selected-source IO and Session Graph. Graph preparation returns before the
separate C5 publication and original Consumer query; all original acquisition,
cleanup and exception boundaries remain in that single plain async program.
It adds no controller, authority, journal, cleanup task or phase dispatcher.

Coding retains existing Session/Product selection, public entry/error,
query contract and provider policy, query-only settings and thin semantic
adapters. Its ordinary and operator adapters share selected-source materialization
and native field projection while preserving their different native reads.
The exact integration cost and bounded evidence are in
[KD008 A63](key-designs/worker-product-runtime-convergence.md#26-a63完整单次查询接通原session);
controlled ports do not establish real native settlement or whole-Goal completion.

## Product Plugin approval coordination (A73)

The existing PluginDeclarationHost coordinates the explicit Product issuer and its
unchanged sole resolve/preflight/Coordinator path. The existing ComponentHost owns
journal construction, current authority/trust/policy readers and exact recorded
Activation evidence validation; the existing ProductPluginCompositionAssembly
owns candidate-order approval and binding into Session inputs. Approval signing
stays with the supplied Product issuer, persistence with the original Approval
journals, and later admission/consumption/Provider/Graph mechanisms stay unchanged.
Coding retains Product paths/Profile/error mapping/issuer and Resume admission.
[Bounded coordination evidence](key-designs/product-approval-closure-convergence.md)
records the fixed original observations, original consumers and execution limits.

## Retained Linux Worker payload recovery (A74)

The Worker payload component owns the complete complete/empty/unmarked debt
preview/review/inventory, intent/repair, read/reopen and retry coordination. It
uses the original PayloadStorage, RepairJournal and RootedSupervisor history
mechanisms directly. Product retains offline quiescence/currentness/GC admission;
Coding keeps actual public DTOs/type admission and the original root borrowing
scope. Core closes its stage FDs and never the borrowed root. The effectful
Supervisor factory still admits/constructs the original owner at each old point;
there is no Product scan/verify/delete callback. Registered recovery retains its
separate evidence contract. [Bounded recovery evidence](key-designs/worker-payload-recovery-convergence.md)
records the three different claim/settlement contracts and execution limits.

## Retained prepared-operation task custody (A75)

The original SessionLifecycleRuntime owns opt-in preparation/delivery Tasks,
retained native operations, original cleanup debts and loop binding, including
cancellation settlement, explicit abort and ordered drain/retry. Its existing
_prepare_candidate and PreparedSessionLifecycleOperation remain the sole
transition/candidate and consume/abort state owners. Coding retains domain
Resume admission/build/continuation and first-input policy, public DTO construction
and thin Root adapters; no second closed fact or manager is added. Ordinary
restore/import/dispose does not automatically enroll or drain this custody.
[Bounded custody evidence](key-designs/prepared-operation-task-custody-convergence.md)
records original task/operation/debt identities and distinct cancellation programs.

## Closed backup topology storage custody (A76)

The existing Package Product component owns the complete topology read/create/
reopen program shared by bootstrap, Arch writer verification and Worker backup
attestation. It directly reuses RootedFileIO, the original fenced epochs and the
actual WindowsPrivateReceiptIO. Coding supplies wire/history-fence/diagnostic
values and retains closed kinds, hash identity, Product/GC admission and actual
observation DTO. No new manager, store or Code IO callback is introduced.
[Bounded topology evidence](key-designs/backup-topology-custody-convergence.md)
records the platform asymmetries, original observations and complete cost.

## Complete Linux Worker history proof (A77)

Package Product owns retention review, gated offline reads, committed-V2 proof
and strict GC history revalidation. These remain distinct programs with their
original root/guard/reader ordering. Worker.history owns the pure joins and
Review projections; the existing journals, V2 reader, snapshot/checkpoint owners,
PayloadStorage/RepairJournal and native/topology custody remain sole mechanisms.
Coding keeps actual DTOs, original public getter signatures and Product policy/
admission with thin entries. There is no Code history/scan/verify callback or
second manager. [Bounded proof evidence](key-designs/linux-worker-history-proof-convergence.md)
records original bytes, failures, source origin, counters and execution limits.


## Complete Linux Worker recovery and cleanup evidence (A78)

Package Product owns registered lease/payload/C5 recovery and retries, ordinary
crash C5 settlement, cleanup evidence and POSIX C5 Store GC/epoch custody. Public
history locking also lives with A77's existing proof owner. Registry, Storage/
RepairJournal, journals and ProductWorkerActivationCoordinator remain the sole
lease, payload, history and C5 state engines. Code keeps real public DTOs and
Evidence/Store classes, static Product authority identities, codec/policy and
thin construction/compatibility entries. Ordinary evidence remains closed to
registered recovery; the specialized under-guard owner retains its exact review.
No Code scan/verify/repair/settle callback or second recovery transaction is added.
[Bounded recovery evidence](key-designs/linux-worker-recovery-convergence.md)
records independent durable steps, actual source/oracle evidence and limits.

## Product selected revision input custody (A79)

Package Product owns immutable selected snapshot handles, live currentness checks,
builtin/external validation, actual distribution evidence, package/binding/plugin
and resolution construction, and original current/prefix failure cleanup. Existing
ExactProductSourceFiles owns installed source-root resolution, member capture and
complete deterministic Wheel bytes; its prior native publication/inspection is
unchanged. Coding keeps actual Artifact/spec classes, Product policy/member lists,
metadata/Generator, module-file/relative location data, budgets, original public
signatures and thin adapters. Core performs every path resolve, read and ZIP
operation at the original point, without a Code IO callback or duplicate manager.
The original Plugin DTO/parser, resolver, currentness and later approval/Graph
owners remain sole mechanisms. [Bounded input evidence](key-designs/product-selected-revision-custody-convergence.md)
records source identities, exact bytes, cleanup asymmetries and full cost.

## Canonical transcript catalog custody (A80)

The existing AppHost/Harness optional integration owns canonical create/find/list/
open/display discovery, candidate claim/close and post-delivery session custody on
the actual Product catalog/candidate instances. It neither activates the dark
adapter nor adds a second catalog or registry. Transcript owns original physical
revision/header observations and Managed StoreAdmission probe/identity custody.
For workspaces without a Git baseline, Session inspection projects the selected
Transcript's recorded tool effects using Workspace's existing preview limits.
The original Factory/Writer, scanner, fingerprint and admission mechanisms remain
the sole resource owners. Coding keeps real classes/public signatures and pure
identity/metadata/compatibility/view policy with thin entries. Its existing narrow
history-currentness guard retains effects; history preview/navigation is unchanged.
[Bounded canonical evidence](key-designs/canonical-transcript-catalog-custody-convergence.md)
records distinct owned/legacy failures, true thread completion and complete cost.

## Failed completed-Session handoff (A98)

The original Session construction cleanup retains one completed, undelivered
Session. The original Transcript lifecycle pending entry settles that same
custody before discarding its dependent transcript; failed close remains retryable.
It calls the actual optional multiagent runtime and Session owners, with one
retained task using the existing join primitive. Coding binds the two post-result
failure boundaries and exposes the typed cleanup lookup. This adds no global
registry, persisted owner or general before-release hook framework. Earlier
constructor and scoped-model failure are separate obligations; see
[A98](key-designs/startup-session-assembly-convergence.md#22-a98完成构造后的session交付失败责任).

## Partial acquisition during managed Capability Plugin startup

Coding binds `CapabilityWorkspacePlanPolicy.prepare_managed` to the Session
custodian's managed Plugin startup. If resolution fails after acquiring
part of the requested group, Plugin Management reports the acquired runtime and
leases. Session now constructs the retry custodian and attaches it to the original
exception through `_PreparationFailureCleanup.retain_acquired`. Its dataclass
holds the released lease IDs and completion flags beside the cleanup operations.
Coding supplies the public custodian type, its typed runtime and lease fields,
and the product-specific exception attribute.

Before this change, a Coding callback constructed and attached the custodian
and the Coding subclass declared the retry state. On cancellation after two
leases are acquired, a failed lease release keeps the same custodian reachable
through the exception chain. Retry releases the outstanding lease before the
management, composition and private state directories. The observed release
sequence, cleanup note, public constructor signature and dataclass field order
match commit `8235dfe6b`. The change in `1696dc4b9` removes 22 net lines from
Coding, adds 17 to Harness and removes five from production overall.

## Selected resource bodies and data Wheel declarations

Fenced Session startup compiles selected resource bodies for the base package,
base plus external packages, external packages alone and base plus Capability
plugins. In `78ff9d14c`, Resource Catalog takes the bytes captured from the
selected Store snapshot, constructs the immutable record, checks its digest and
owns bounded lookup by admission fingerprint. Coding supplies its concrete
record class, byte limit and rejection policy. Its previous record-building
loop and lookup body have exited. Four Session cases passed before and after,
covering fenced catalog admission, disabled base, conflicting Skills and
persisted Prompt input. A separate record comparison matched the constructor,
pickle bytes, digest rejection and bounded lookup outcomes.

The author CLI and Package Product installation now read the inert data-only
resource declaration through `read_data_wheel_resource_declaration` in Plugin
Authoring. The typed declaration document owns reservation-field matching for
the install, author and historical inspection paths. Coding still selects
supported authoring kinds. Historical inspection retains its own decode errors.
The public author-to-target journey, install admission and legacy inspection
exercised eight cases before and after. All passed. Eleven author-validator
comparisons also matched the pre-change behavior.

From `96e2bef5b` to `f49896a8f`, Coding's directory lost 25 lines, Harness
gained 42 and the Coding authoring implementation in `loushang.plugin` lost
30. Production across all measured roots fell by 13 lines. These figures include
the concrete Coding record and lookup adapters. Validation ran on Linux.

## Workspace binding of prepared Capability plugins

Ordinary Arch and LSP startup and deferred LSP activation reach the same
Session workspace binding. At `1533399aa`, the Coding preparation bound Tool
owners and constructed the published assembly, copying the runtime, leases,
and management, composition and private-state cleanup callbacks. At
`af4c214ee`, Session's `_PreparedCapabilityComposition._publish_workspace`
binds those Tools through the existing Plugin assembly and hands the original
objects to the concrete assembly. Its caller `_bind_workspace_provider` marks
the transfer complete after the caller accepts the result. An exception up to
that point leaves cleanup with the preparation. Harness defines the state for
both lifetimes. Coding supplies its approval request, allowed Tool owners and
concrete result types.

Four Linux regression cases passed on both sides of the change. They exercised
Arch and LSP sharing a Session graph, native and portable revision reads with
LSP retirement, and graph rollback on the second Tool staging failure.
Five additional cases passed for deferred close, preparation cleanup retry
and the existing Plugin architecture checks. A controlled comparison also
matched successful delivery, activation cancellation, Tool binding failure
and a rejecting recipient. It checked resource identity, release order and
both final flags. The two Coding dataclasses retained their constructor
signatures, field metadata and order, concrete slots and pickle bytes on
the same representative inputs.

Coding lost 95 lines and Harness gained 89 across the two code commits.
Production fell by six lines. These counts include the Coding subclasses
and their product-specific field types. The 95 lines include declarations
for moved state as well as the handoff that left Coding.

## Configured Continuity startup and installed recovery

The CLI resume picker and native screen both call
`bind_coding_configured_continuity`. At `35bc7011d` this entry controlled
the initial selection, startup lease, installation handoff and failure status.
At `ffa1566db`, Session Plugin Lifecycle's `bind_configured_continuity`
runs those steps and calls its existing `bind_installed_continuity` directly.
A compatibility writer takes custody before reconciling and re-reading settings.
Without a writer, a failed lifecycle open rolls back the registration. After
the installation handoff, the installed lifecycle retains recovery responsibility.
Coding supplies admission rules, materialization and approval inputs, the
concrete generation binding and public error codes.

The Coding startup coordination body, private directory preparation loop and
both path projections left the product. The shared layout reuses the supplied
durable paths and original order of permission checks. The concrete Coding
layout record, status, exception, retry entry and private preparation alias
remain for callers. The existing fence assertion now follows the lifecycle
layout resolver to its production preparation module.

On Linux the 30 bootstrap tests passed before and after. The final focused run
passed all 34 cases, including two CLI resume cases, the fence assertion and a
cross-revision comparison. The comparison injected failure and cancellation at
selection read, writer reconciliation, lifecycle open and first recovery. It
compared the public failure, status, release sequence, binding signature and
the concrete layout's construction, field metadata, pickle and path projection.
The native screen call site was inspected. Native Windows and macOS execution
remains outstanding.

The repository's physical source counter measured Coding 57,917 → 57,785
(−132), Harness 420,118 → 420,325 (+207) and the four production roots
675,305 → 675,380 (+75). The Coding diff adds 83 lines and removes 215,
including adapters, factories and the three retained public types. The directory
delta includes transferred declarations and execution. The duplicate runtime
attribute lookup and approval filename literals were eliminated. There is
one durable layout and the installed lifecycle uses the existing journals.

Five additional CLI and screen tests passed at both `35bc7011d` and
`f260e5e7b`. The bare resume cancellation and interactive screen startup
tests use the real configured binder with controlled runtime and UI endpoints.
The other three exercise the caller's reference release, reentry after a cwd
change and the distinction between direct base and configured composition.

## Continuity publication and cleanup state

At `d3186d4ca`, the Harness lifetimes that publish and close the composition
declare its binding, generation, cleanup handles and completion flags. When a
Coding caller requests a generation, Harness creates the generation authority
and the concrete reservation before storing the reservation on the runtime.
The existing cleanup and retry procedures continue to use that same object.
The Coding dataclasses keep their concrete identities and constructor defaults.

On Linux, 42 targeted cases passed together, including configured startup and
restart, shutdown failure and retry, cancellation and the CLI and screen
callers. All 26 selected frozen composition/reservation observations passed.
One of the 26 failed on the pre-batch snapshot because the historical Coding
module no longer exposed the thrown cleanup error. Restoring the original
exception import also restored the old observation. Neither test expectations
nor the original exception type changed. For both records the before/after
comparison matched constructors, own annotations, dataclass field order,
representations, instance attributes and pickle bytes. Iteration over resolved
type hints on the private reservation now lists its class-level cleanup code
first. The resolved types and positional construction order match.

Relative to `ffa1566db`, Coding lost five physical lines, Harness gained six
and the four production roots gained one. The Coding cost includes the
nominal record declarations, retained annotation names and the restored error
lookup. Duplicate field declarations were removed from the product. Relative
to the fixed main `5d88cb405`, the branch measures 57,780 Coding directory
lines (−452), 420,331 Harness lines (+655) and 675,381 production lines
(+173). Native Windows/macOS and full P1–P4 verification remain outstanding.

## Fenced Capability preparation and external Resource delivery

At `836160c60`, Coding held the selected runtime while it compiled a plan,
requested Definition approval, prepared Providers, attached revision rechecks
and assembled the result. At `21e72ef2c`, the catalog bootstrap and the builtin
and Capability-only entries call Session's `prepare_fenced_agent_capabilities`.
The catalog takes the base, preparation and combined result from one capture.
Deferred LSP takes the Capability-only result. Session uses the existing
Package Product revision scope, plan compiler and recheck. Coding supplies the
selected plugin identities, configuration, authority policy, byte budgets and
concrete result types. The scope retains responsibility for closing the
runtime through the final result constructor, including failures after approval.

The old Coding capture and handoff body, standalone data compilation body and
base extension body exited. Session's `ProductDataResourcePolicy` delivers the
standalone and extended data results. The extended base and combined Capability
paths now share resource-body capture and reconstruction of the base record.
Empty extension still returns the same object.

On Linux, nine existing Session cases passed on each revision. The exercised
paths include shared Arch/LSP leases, failure before session handoff, disabled
and removed base, resumed Arch, standalone external Skill and conflicting
Resources. Forty-two controlled handoff traces and twenty data-resource traces
matched across the two revisions, including exceptions and cancellation,
cleanup order and changes to the revisions seen by a later recheck. The
existing composition entrypoint inventory passed. The checked public function
signatures and annotated record fields in the three Coding modules matched.

Coding lost 73 lines (35 inserted, 108 removed), Harness gained 171 and the four
production roots gained 98. The 35 inserted Coding lines include the nominal
result wiring and policy inputs. Harness growth includes the typed plan inputs,
return contracts and complete handoff. Only the shared base reconstruction
and resource capture are counted as consolidation of duplicate operations.

## Deterministic Wheel encoding for authoring, builtin and legacy sources

At `101fbb21a`, the public Skill, Prompt, Theme and local Worker author
recipes use the existing Package Wheel encoding algorithm extracted into
`resources/packages/_wheel_archive.py`. Installed builtin wheels and legacy
source recapture use the same function. Two product-side implementations of
RECORD generation and ZIP encoding exited. The author supplies its metadata,
compression and size limits. The archive counts RECORD in the tree limit
before writing any ZIP member. Legacy source recapture still reads executable
mode at the original member's turn. Author-side file publication keeps its
exclusive-create behavior.

Nine artifact comparisons matched the pre-change SHA-256, member order,
compression and mode, covering three data profiles, pinned and unpinned Worker,
builtin base and both builtin Capabilities, and legacy executable permissions.
Ten forced quota failures matched in exception type and text. Eight focused
author SDK cases passed before the change and eleven cases passed after,
including the Linux and Windows-format offline Worker recipes and the existing
author SDK authority firewall. These ran on Linux. The Windows-format case
does not exercise native Windows IO. The public build/write signatures match.

Relative to `21e72ef2c`, the two Coding-owned author modules in
`loushang.plugin` lost 34 lines (17 inserted, 51 removed). Harness gained 26
and all four production roots lost 8. The 17 product insertions bind the two
recipes to the encoder. Relative to fixed main `5d88cb405`, the Coding
directory is 57,707 (−525), the four external Coding author recipe/validation
modules are 795 (−64), Harness is 420,528 (+852) and the four production roots
total 675,471 (+263). The directory and four external modules give a measured
subtotal of 58,502. The full responsibility inventory and P1–P4 acceptance
remain open.

## Session registration from selected packs

Before `0578bb532`, Coding's `prepare_owner_bindings` prepared workspace
options, built base owners, assembled the command and tool bindings and
handed them to Session. At `fb97e849f`, `AgentSession` supplies the selected
Product base or legacy plugin assembly and the LSP and Arch slot types.
Harness Session's `prepare_catalog_owner_bindings` builds the options when
a base is present and calls the selected builder under the original clock
requirement. It uses `prepare_session_owner_bindings` for the registry and
generation order. The prepared binding attaches LSP and Arch slots followed
by the base slot, looking up the controller only when a slot needs it.
Stage, rollback, activation and retirement still use the existing generation
and registration authorities.

Six existing Linux cases passed before and after the change, including base
and LSP generations, Tool and Command staging failures and commit rollback.
An independent comparison of the original Coding function with the current
entry checked 224 combinations of route, enabled packs and catalog, plus 56
injections of exceptions and cancellation. The traces matched for generation
order, registry presence, controller lookups, slot attachment and the point
where a failure stopped subsequent work. The existing sole-publisher
architecture test failed before this batch because it still sought the peer
publisher rejection in Coding bootstrap. Its checks for that rejection and
registry construction now read the two existing Harness implementations. It
passed, as did the production Arch/LSP same-graph test.

Compared with `fb9f22aef`, Coding lost 31 lines (25 inserted and 56 removed),
Harness gained 60 and total production grew by 29. The Coding insertions include
the nominal base builder and slot selection. The Harness additions include
the typed input contracts. This transfers the assembly operation and
controller handoff without claiming the existing registration engine as a
new deletion.

## Resource declaration and Wheel body agreement

At `7dbd45ba8`, the offline author check, Package Product install and legacy
source inspection use `ResourceItemDeclarationPayload.require_data_wheel_body`
to match the schema, owner namespace, locator, media type and sole content
member. Each previously checked the same facts in its own branch. Authoring
still selects Skill and Prompt and decodes the body as UTF-8. Product
installation keeps its verified file reads, trust restrictions and Theme
parser. The historical reader checks exact archive layout, modes, schema
version and source-specific content before reporting the canonical name.

Nine author and installation cases passed on Linux before and after routing
them to the shared check. Four historical cases exercised Skill, Prompt,
Theme, and reopening an accepted Prompt after removal of the original source.
The original Resource Item architecture test passed. The current and
historical paths also matched 55 observations apiece,
including the stricter author Skill locator, binary Skill handling, legacy
trust class, incorrect schema, substituted content member and rejection
diagnostics.

Compared with `29f91cdd3`, the external Coding author validator lost 20 lines
(6 inserted, 26 removed). Across the two Harness files, production fell by 20
lines. The four production roots fell by 40. The original callers still own
their resource admission policy and failure translation.

The two operations together reduced Coding-attributed code by 51 and the four
production roots by 11. Relative to fixed main `5d88cb405`, the Coding
directory has 57,676 lines (−556), the four external Coding author modules
have 775 (−84), Harness has 420,568 (+892) and the four production roots
have 675,460 (+252). The measured Coding subtotal is 58,451. The full
responsibility inventory, native Windows/macOS and P1–P4 remain open.

## Cwd-bound service preparation for SDK and CLI startup

At `bfe427e5f`, the Coding SDK and the CLI's catalog-policy entry both ran
`_create_agent_session_services`. Its two service paths applied the Skill
discovery depth, assembled a resource bootstrap using the services' diagnostics,
and supplied loader configuration and catalog preview to Harness.
At `d3a9c65f7`, both entries call
`AgentProductConstructionBinding.prepare_standard_agent_session_services`.
This Session component creates or accepts the service set, configures discovery,
applies loader options, and builds the preview and extension runtime through the
existing service and resource bootstrap components. The same binding holds the
extension factory used by Session construction. Coding supplies the workspace
settings locations, loader type and catalog admission policy.

The same eight SDK cases passed before and after on Linux, including cwd
settings, resource discovery, extension flags and diagnostics, session creation
from prepared services and per-session cwd binding. Nine additional comparisons
at the public SDK entry covered conflicts with each of the five component
overrides, exception and interruption during loader setup, and successful
reuse after each failure. Existing services receive their Skill depth before
override rejection. Both new and supplied services configure depth before
loader options and skip catalog preview if option processing fails. All three
existing generic Harness service tests passed on both revisions. After the
switch, four CLI extension-flag cases and the original service import-boundary
check also passed. This batch changes local startup assembly. Native Windows
and macOS behavior and the P1–P4 business routes still require separate evidence.

Compared with `bfe427e5f`, Coding lost 43 lines (20 inserted, 63 removed),
Harness gained 72 (75 inserted, 3 removed), and the four production roots
grew by 29. The 20 Coding insertions bind Product inputs at the compatibility
entry. The removed code includes the cwd-service builder, both depth
configuration branches and the extension bootstrap and loader adapters.
Relative to fixed main `5d88cb405`, Coding has 57,633 directory lines (−599),
of which 6,435 are in composition. The four external Coding author modules
have 775 (−84), Harness has 420,640 (+964), and all four production roots
have 675,489 (+281). The measured Coding subtotal is 58,408. Remaining
responsibility attribution is open.

## Worker query Tool registration across the ordinary Session lifetime

On `305cc3e81`, the public Session constructor staged the query definition
on its tool controller, constructed the Product registration identity, and
stored its lease in Coding. Ordinary model preparation and Resume publication
called Coding again to activate the lease and make the reserved name visible.
At `04cb461e4`, those entry points use `AgentProductSession` for staging,
lease custody, activation, rollback and disposal. Its original retirement
sequence takes the lease directly. Coding supplies the admitted Worker
binding, the query definition, the reserved name and the Product ID. The
original registration controller and receipt generation are reused.
Worker selection, history, recovery and C5 settlement remain with their
existing owners. This batch counts only the registration operation.

124 existing Linux cases passed before and after, including the non-native
candidate route, CLI admission and the frozen Session retirement traces.
26 additional construction and activation traces matched the original
operation for absent inputs, receipt/definition/header reads, generation,
staging, activation, visibility, exceptions and cancellation. The original
publication probe also passed. Three observations with the real Workspace
registry, Session controller, Agent Tool view and a supplied receipt
generation verified staged rollback, active disposal, and retry after prompt
rebuild failed. All 14 existing controller tests passed. These exercise
registration inside the Session; an installed native Worker model turn and
the complete P1–P4 routes still need their own evidence.

Coding lost 28 lines (5 inserted, 33 removed), Harness Session gained 32,
and production grew by 4. The five Coding lines select the reserved name,
connect the existing construction rollback and submit the selected binding.
Two controlled probes now observe the same lease on Harness. The recorded
retirement fixture is intact.

## Author Wheel publication and Coding attribution inside the public Plugin SDK

The Skill, Prompt, Theme and local Worker author recipes now submit their
completed Wheel to `resources.packages._wheel_archive.write_new_wheel`.
The four exclusive creation and file-close sequences have one implementation.
The recipes retain their pre-write validation, byte and filename ownership.
The three Coding data build commands also share argument registration and
retain their original per-profile help, defaults, option order and handlers.

Forty Linux cases passed on the original and current author paths, including
byte-for-byte CLI help and parser refusals, deterministic writes, and two
authors racing for the same destination. Eight additional comparisons used
all four old and new SDK functions with an interrupted write. Each kept
the original exception, closed the file, retained the same partial bytes and
refused a subsequent overwrite. The existing public SDK architecture check
passed. Windows-format artifacts were exercised on Linux.

From `04cb461e4` through `4702b31a1`, the four external Coding recipe files
lost 11 lines, the Coding CLI lost 43, and Harness Packages gained 10. The
four production roots lost 44. The new writer adds no second artifact format
or persistent state. Across the registration and author batches together,
Coding lost 82, Harness gained 42 and total production lost 40.

The external-attribution audit now includes the **exclusively Coding portions**
of two mixed Plugin files. On `4702b31a1`, `plugin/__main__.py` contributes
307 physical lines across lines 14–23, 44–48, 54–115, 117–149, 177–326 and
348–394. They implement the author subcommands, source capture and their
specific imports. The nominal SDK imports and exported names in
`plugin/__init__.py` contribute 26 lines across lines 20–35, 56, 69–73 and
80–83. The same spans by responsibility contributed 350 and 26 on fixed
main. Whole shared modules are not charged to Coding.

| Measured source | Fixed main 5d88cb405 | Before these batches 305cc3e81 | Current 4702b31a1 |
| --- | ---: | ---: | ---: |
| Coding directory | 58,232 | 57,633 | 57,605 |
| Four external Coding recipe and validation files | 859 | 775 | 764 |
| Coding-only CLI and SDK spans | 376 | 376 | 333 |
| Measured Coding responsibility subtotal | 59,467 | 58,784 | 58,702 |
| Harness | 419,676 | 420,640 | 420,682 |
| Four production roots | 675,208 | 675,489 | 675,449 |

The 15,000-line target and P1–P4 acceptance remain open. Current measured
Coding exceeds the limit by 43,702 lines. Other mixed-file attribution
remains to be verified.

## Base Plugin selection from publication and the Product Store

At `abbd55fed`, both the checked-in source and managed replay entered
`_assemble_base_runtime` in Coding. The fenced Session entered
`compile_coding_base_product_selection` through bootstrap's catalog projection.
Coding built selected contribution IDs, bound the source and instance evidence,
constructed Session owner authorities, and joined the verified Store declarations
to admissions and captured bodies.

At `26368a5c6`, the first two routes pass the published package and binding
to Harness Session's `ProductBasePluginPolicy.compile_published`. The fenced
route supplies the source trust and instance revision verified by Package Product
to the same plan compiler. At `d0de5b6b0`, Session's `compile_store_resources`
also owns the sequence from a second declaration check through exact owner
admission to immutable body capture. This calls the existing Agent data
composition compiler and Resource Catalog capture operation. The original
Coding plan builder and owner-construction loop have exited. The per-candidate
forwarder is now a configuration of the existing Harness projector. Coding
retains platform and contribution choices, trust and revision policy, error
codes, and the nominal compilation returned to callers. Published handle
cleanup and managed lease replay still use their original owners.

On Linux, the eight existing source-package, native Store startup and native
Store Session cases passed immediately before and after the Store admission
handoff. The earlier ten-case comparison covered the published-plan change,
including managed replay and the ephemeral startup failure path. A separate
comparison against the pre-batch implementations used all sixteen combinations
of the Tool pack, Tool-claim Prompt, Skill and Command flags on each of the Linux
and Windows profiles. All 32 source-publication comparisons matched, including
owner snapshots, admission TTLs, bindings, tool names, closed handles and empty
selection refusal. The same 32 comparisons from the live local Store Session
matched on plan, complete composition, owners, resource provenance and bytes
or refusal. Six injected publication failures matched on cancellation or error,
close count, and precedence when close also failed. Windows profiles used a
Linux host. Native Windows/macOS and full P1–P4 remain open.

The two existing RCP2/RCP4 and PLC9 architecture test files reported 18 passes
and five failures on both fixed main and this branch. The five assertions also
failed on the pre-batch snapshot. They track Catalog imports, Session bootstrap
and Product input importers, the Plugin assembly importer inventory and legacy
enablement token sites. The pre-batch branch already had additional observed
paths compared with fixed main, including the Session cleanup type import and
Continuity's installed-plugin reader. These inventories remain open.

| Physical source lines | Fixed main 5d88cb405 | Before abbd55fed | Current d0de5b6b0 |
| --- | ---: | ---: | ---: |
| Coding directory | 58,232 | 57,605 | 57,515 |
| Previously identified Coding outside the directory | 1,235 | 1,097 | 1,097 |
| Measured Coding responsibility subtotal | 59,467 | 58,702 | 58,612 |
| Harness | 419,676 | 420,682 | 420,782 |
| Four production roots | 675,208 | 675,449 | 675,459 |

The publication and plan step removed 110 Coding lines and added 41 lines of
Product profile and adapter code. Harness gained 78 lines and production grew
by nine. The Store admission step removed 37 Coding lines and added 16 lines
of Product configuration and result adaptation. Harness gained 22 lines and
production grew by one. The resulting 90-line Coding decrease includes the
transfer of execution responsibility and the retired forwarding code. The
measured subtotal is still at least 43,612 lines above the limit.

## First-input intent and message records during Resume

At `7ed0fd618`, both the embedded runtime and Hosted Resume reached
`prepare_coding_resume_continuation` and the Harness Transcript Writer. While
holding the first-input lock, the Writer called back into Coding to construct
the selected version of the message record. Its history reader also returned
to Coding to verify V2 intent correspondence. The Worker comparison showed
that `prepare_coding_product_worker_ordinary_binding` already hands assembly to
Harness Session's `prepare_ordinary`, with platform receipt owners and policy
supplied by Coding.

At `1f1372ebd`, the Writer and history reader select the same Transcript
format for each intent version. Transcript prepares each first message,
checks resource metadata collisions, and checks the stored identity and payload
digest on reread. V2 also checks its exact intent and parent. Coding supplies
the nominal types, wire keys, digest domains and owner decoder. The original
V1/V2 intent construction and read callbacks, both first-message builders,
and the Coding-side V2 correspondence check have exited the Writer route.
The eight public prepare/validate entry points delegate to the same formats.
The existing first-input lock, journal commit and unknown-outcome reconciliation
continue to run in the original Writer.

A frozen pre-batch source archive and the candidate produced identical results
in 46 comparisons (13 successes and 33 refusals). Each implementation read
the other's intent and first-message JSONL bytes for both versions, projected
the recovered Binding and reproduced the exact original bytes. The eight public
signatures matched. The comparisons included caller mutation, reserved keys,
digest and parent changes, malformed payload and metadata together, cross-version
use, and subclasses. V1 observes the apparent type during admission and can
accept a subclass. V2 rejects a non-exact type before inspecting that value.

Six existing Linux suites passed 147 cases before the handoff, after both
message formats moved, and after intent dispatch moved. These exercise the
embedded first input, cancellation, permission revocation, partial writes,
lost acknowledgement, retry and selected history. Following the final exact-type
adjustment, 17 focused cases passed across intent validation and the Hosted
discovery, activation, lookup and recovery paths. Ruff and focused mypy passed.
Native Windows/macOS evidence and the full P1–P4 routes remain open.

| Physical source lines | Fixed main 5d88cb405 | Batch base 7ed0fd618 | Candidate 1f1372ebd |
| --- | ---: | ---: | ---: |
| Coding Resume component | 2,419 | 2,419 | 2,373 |
| Coding directory | 58,232 | 57,515 | 57,469 |
| Previously identified Coding outside the directory | 1,235 | 1,097 | 1,097 |
| Measured Coding responsibility subtotal | 59,467 | 58,612 | 58,566 |
| Harness | 419,676 | 420,782 | 420,867 |
| Four production roots | 675,208 | 675,459 | 675,498 |

The batch removed 111 lines from Coding and added 65 for format configuration,
delegation, signatures and import compatibility. Harness gained 85 net lines
and production grew by 39. The shared intent format replaces four separately
registered prepare/validate callbacks and keeps their type and wire tag together.
The 46-line net Coding reduction measures the change in responsibility. The
journal, lock and historical digest primitives already existed and contribute
no new deletion credit. Measured Coding responsibility exceeds the limit by
at least 43,566 lines.

## Workspace Plugin approval, assembly and registration owners

At `0fcd7540c`, ordinary and deferred Plugin startup reached Harness
Session's prepared workspace binder. After binding the host Provider it called
Coding's `_assemble_workspace`. Coding invoked activation approval and input
binding, then sent the result back to Harness to build the Tool owners.
Both the base-only and Store-selected Session routes also called Coding's
`_build_coding_base_owners_from_admissions` to turn verified admissions into
Tool and Command owners. The alternative Worker paths reviewed here already
delegate ordinary preparation to Harness Session and Windows crash recovery to
Package Product. Their nominal entry points remain in Coding.

In `7b86ac1ca` and `5d4f2f772`, the existing Harness Session workspace
binder takes a Product policy that supplies Plugin identifiers, journal names,
the distribution-evidence resolver, the Tool specifications and the result type.
During plan finalization that policy configures the declaration host. At
workspace binding the prepared Session uses the compiled Plugin assembly to
approve activation and bind inputs. Tool binding and
delivery run inside the same original cleanup scope. Coding supplies its
approval issuer, admission rules, initial Windows recovery policy and exact
resume-parent checks. The Coding workspace override and the Product activation
forwarder have exited production. The compatibility entry delegates to the same
operation. The journal and graph retain their existing write and release duties.

In `89fef7494`, the published base and Store selection both reach
`ProductBasePluginPolicy.bind_registration_packs`. It checks the compiled
admissions using the existing registration gate and supplies that same gate to
both owners. The Coding helper's owner-construction body has exited. The Product
still defines the named Tool and Command owners and their capabilities.

The frozen pre-batch workspace binder and candidate matched on successful
handoff, cancellation during approval, Tool binding failure and failed delivery.
The comparison covered cleanup order, original handle identity, transfer flags,
and the constructor signatures, dataclass fields, slots and serialized layout
of the preparation and assembly. The base registration comparison used eight
real compilations across Linux and Windows profiles, varying Tool and Command
selection independently. Both implementations used the very same admission
objects for each comparison. All 48 outcomes matched, including wrong scope or Tool contribution,
invalid options and clock, expiry and empty selection. Windows profiles ran on Linux.

| Physical source lines | Fixed main 5d88cb405 | Batch base 0fcd7540c | Candidate 89fef7494 |
| --- | ---: | ---: | ---: |
| Coding directory | 58,232 | 57,469 | 57,368 |
| Previously identified Coding outside the directory | 1,235 | 1,097 | 1,097 |
| Measured Coding responsibility subtotal | 59,467 | 58,566 | 58,465 |
| Harness | 419,676 | 420,867 | 420,945 |
| Four production roots | 675,208 | 675,498 | 675,475 |

The workspace handoff removed 93 Coding lines and added 30 lines of policy and
compatibility wiring. Harness gained 54 net lines and production shrank by nine.
The base owner change removed 52 Coding lines and added 14 lines for binding
and import compatibility. Harness gained 24 lines and production shrank by 14.
Together the changes reduce Coding by 101 lines and production by 23. The
existing definition journal, activation journal, admission verifier and graph
cleanup already served these routes and receive no additional deletion credit.
The measured subtotal is at least 43,465 lines above the target.

A second comparison ran each revision independently, supplying the same
preflight nonce sequence to the test fixture. The 48 serialized results,
including the full admission documents on success, were byte-identical.
The 66 focused approval, startup and rollback cases passed before and after
the workspace handoff. The nine base registration and lease cases passed
before and after the registration change. Focused Ruff and mypy passed.
Five focused architecture cases passed. A sixth expects to find the owner
projection call in the old Coding module. The same assertion failed on fixed
main `5d88cb405`. Native Windows/macOS evidence, the full P1–P4 acceptance
and the final ownership audit remain open.

After the cumulative measured reduction reached 1,002 lines, the broader
Linux regression covered Harness Session, approval, Plugin authoring and
management, and Coding bootstrap and Plugin lifecycle. It finished with
1,044 passed and three skipped in 29m44s. The Session contract tests emitted
36 warnings about the default tool selection. This route excluded live,
host-runtime, terminal and end-to-end smoke tests.

## Capability plan preparation for published and Store-selected Plugins

The batch starts at `c93d45aa4`. On ordinary startup,
`prepare_coding_capability_plugin_composition` gave the acquired runtime and
leases to its nested `compile_selected`. Coding compiled the published plan,
narrowed the approval issuer, requested Definition resolution, joined the
approved selection to Provider authorities and constructed the preparation.
Store startup also entered `_prepare_capability_plugin_plan` after capturing
its selected revisions. Both routes recrossed the Session boundary to deliver
the same kind of preparation.

At `729212705`, the existing Session workspace policy has a configured
`CapabilityWorkspacePlanPolicy`. The managed group's lease custodian calls
`prepare_published` with the acquired revisions. The Store preparation scope
calls `prepare_plan` with its captured manifests. Both reach the same plan
operation in `harness/session/product_composition_assembly.py`. It narrows
an issuer that accepts exact instance bindings, opens the Definition host,
uses the existing Catalog and Provider compiler, and returns the original
typed preparation to its custodian. The Coding `compile_selected` closure,
`_bind_default_approval_request_to_plan`, and the execution bodies behind
`_prepare_capability_plugin_plan` and `_finalize_selection` have exited.
Coding still defines which issuers, resume parents, Providers and Tools it
accepts, and which Windows recovery authorization is valid. Store and
published startup read the same authority ceiling and Tool authority factory.

For the Worker comparison, ordinary binding already delegates to
`_WORKER_SESSION_COMPOSITION.prepare_ordinary`. Linux history review and
registered recovery delegate to `review_history` and
`recover_registered_no_effect` in Package Product. Windows offline inventory
and its retirement checks use `WindowsProductWorkerHistoryJournals`.
These paths contributed no deletions to this batch.

Thirty frozen-source versus candidate comparisons covered managed, capability-only
Store and combined Store plans, including stage failures. Twenty-two additional
comparisons called the public Coding preparation entry with instrumented
runtime and journal dependencies. They checked issuer identity with and without
instance binding, cancellation, empty selection and rejection during plan or
Provider compilation. When compilation and the first runtime close both failed,
the original custodian retained the failure. Retry closed the runtime before
releasing the lease and cleaning management, state and private state. All 52
traces matched. The 13 inspectable exported callables in the two composition
modules kept their signatures, and the exported dataclasses kept their fields
and slots.

| Physical source lines | Fixed main 5d88cb405 | Batch base c93d45aa4 | Candidate 729212705 |
| --- | ---: | ---: | ---: |
| Coding composition component | 6,879 | 6,244 | 6,166 |
| Coding directory | 58,232 | 57,368 | 57,290 |
| Previously identified Coding outside the directory | 1,235 | 1,097 | 1,097 |
| Measured Coding responsibility subtotal | 59,467 | 58,465 | 58,387 |
| Harness | 419,676 | 420,945 | 421,055 |
| Four production roots | 675,208 | 675,475 | 675,507 |

The Coding diff removes 142 lines and adds 64, including the retained Product
policy, compatibility bindings and relocated declarations. Harness adds 110
net lines. The 32-line production increase covers the typed plan policy and
its two startup routes. The older compilation, journal, Store capture and lease
cleanup implementations already served production. Only the 78-line net
Coding reduction counts toward this batch.

The installed Store deferred-start/reopen and dual-capability construction
rollback scenarios passed at the pre-batch worktree. A source-only archive
could not satisfy installed distribution evidence for those two scenarios.
The final installed candidate passed 61 Linux cases covering both of those
routes, ordinary eager and deferred LSP use, cleanup retry order and 56
archived approval outcomes including journal bytes. Focused Ruff and the
repository's mypy mode passed on all three affected modules.

The declaration-host and product-dependency architecture checks passed on
fixed main and the candidate. The private composition importer inventory
failed on both. Main lists four additional importers and the candidate lists
six, including `agent_product.py` and `plugin_lifecycle/_composition_cleanup.py`.
The inventory's AST reader found identical membership before and after this
batch in all three changed production files. Native Windows/macOS evidence,
the full P1–P4 routes and the final ownership audit remain open.

### Store-selected capability preparation

At `96e5dbb63`, the capability-only and combined base/Capability Coding
entries supplied a capture scope, a dictionary of compiler inputs and a
callback into the workspace plan preparer. At `7869c65c2`, both enter
`CapabilityWorkspacePlanPolicy.prepare_store`. Session opens the existing
Package Product capture scope and keeps it through plan approval, compilation,
resource-body capture and final result construction. The same scope closes the
opened runtime on failure. A successful preparation receives its revision
recheck before handoff. Coding retains configuration admission, Store budgets,
policy revisions, resource owners, approval request and nominal result types.
The intermediate fenced-plan function, its input dictionary, its separate
preparation protocol and the Coding runtime-opening closure have been removed.
The fixed-main import of `selected_runtime_recheck` again resolves to Package
Product's original function.

| Physical source lines | Fixed main 5d88cb405 | Batch base 96e5dbb63 | Candidate 7869c65c2 |
| --- | ---: | ---: | ---: |
| Coding composition | 6,879 | 6,166 | 6,148 |
| Coding directory | 58,232 | 57,290 | 57,272 |
| Previously identified Coding outside the directory | 1,235 | 1,097 | 1,097 |
| Measured Coding responsibility subtotal | 59,467 | 58,387 | 58,369 |
| Harness | 419,676 | 421,055 | 421,052 |
| Four production roots | 675,208 | 675,507 | 675,486 |

Coding removed 39 lines and added 21, including the three-line compatibility
import restoration. Harness removed 75 lines and added 72. Production fell by
21 lines in this batch and is 278 lines above fixed main. No test or gate
changed.

Both public preparation entries produced the same 42 frozen-source and
candidate traces. These cover failure or cancellation at revision capture,
lineage validation, compilation, approval and preparation, plus resource-body
and combined-result construction errors. The comparisons checked close-error
precedence and revision rechecks after handoff. Thirteen exported callables
and their dataclass layouts matched the batch base. Four installed Linux
cases passed before the switch and again afterwards, including eager failure
rollback, capability-only startup and deferred LSP reopen. With the existing
resume-parent tests the candidate run passed 13 cases. Focused Ruff, mypy and
the restored import identity check passed. These results cover the Store part
of P2. Native Windows/macOS, full P1–P4 and the final attribution audit are open.

### Embedded resume admission and delivery to the original session

The public Coding runtime's `prepare_resume_continuation` is called by the
embedded first-input coordinator. At `aa349da2f` it checked the history view,
borrowed the Writer factory and Product selection, checked the lifecycle slot,
bound current approval and epoch checks, and handed those pieces back to
Harness. At `61409f938`, the existing `AgentProductSessionRuntime` owns that
sequence through `_prepare_application_resume`. It captures both owners
after history validation and before checking the idle slot. The existing
`SessionLifecycleRuntime.prepare_retained_candidate` retains the resulting
candidate, closes it on rejection and owns delivery, cancellation and cleanup
retry. Coding supplies its native continuation, recovery error and public result.
The Coding preflight and intermediate coroutine returning a session/continuation
pair have exited. No second lifecycle slot, journal or cleanup queue was added.

| Physical source lines | Fixed main 5d88cb405 | Batch base aa349da2f | Candidate 61409f938 |
| --- | ---: | ---: | ---: |
| Coding runtime component | 492 | 492 | 471 |
| Coding directory | 58,232 | 57,272 | 57,251 |
| Previously identified Coding outside the directory | 1,235 | 1,097 | 1,097 |
| Measured Coding responsibility subtotal | 59,467 | 58,369 | 58,348 |
| Harness | 419,676 | 421,052 | 421,070 |
| Four production roots | 675,208 | 675,486 | 675,483 |

The Coding diff removes 29 lines and adds eight lines of Product binding,
including the adapter that keeps its concrete selection and result types.
Harness adds 26 lines and removes eight. Net production cost is −3 lines for
this batch and +275 since fixed main.

Eight direct comparisons invoked the same public entry in the batch base
and candidate with instrumented owners. A view check that replaced the owners
selected the new pair. Replacing the pair during the idle check still delivered
the previously captured pair to the native constructor. Rejections covered
missing owners, a busy slot, denied view or approval and a stale epoch with a
custom delivery-error implementation. All event and error traces matched.
Seven callable signatures and the public result's fields and slots matched.

On Linux the same 53 cases passed at the batch base and the candidate:
16 persisted-session preparation/delivery cases and 37 archived lifecycle
traces covering failures, cancellation and retry. The final run passed 57
cases including that set, the eight-scenario comparison in one test, and three
first-input tests for successful execution, approval revoked at the final
barrier and replacement of the delivered session. Ruff, focused mypy and the
lightweight documentation check passed. Native Windows/macOS execution and
full P1–P4 acceptance remain open.

## Resume activation planning through Writer revalidation

At `e00d1a05e`, the configured Session planning slot and the Resume Writer
both entered Coding to assemble a V1 activation plan. Coding validated owner
references, observed Catalog inputs, rechecked composition, joined the history
and owner evidence, and constructed the plan. The Writer selected the current
composition again and passed the recorded inputs and selections back into
the builder.

At `7be9d66d8`, the same public functions delegate to
`harness.session._resume_continuation.ResumeActivationPlanner`. The configured
slot and `SessionManager._load_resume_writer` use its same build operation.
The planner also resolves and checks the recorded source before the Writer
asks it to rebuild. Transcript still orders the capability, source and
workspace checks and acquires the original exclusive Writer. Resources still
owns the synchronous Catalog receipt and the bounded asynchronous fingerprint
work, including cancellation. Session keeps only redacted owner references.

The old build, synchronous and asynchronous observation bodies, source check
and Writer reconstruction in Coding have exited. The planner reuses Session's
owner-reference checks, history matching and V1 identity projection, and the
two existing ResourceLoader preview operations. It compares composition both
before requesting Resource work and after receiving the result. Coding supplies
the composition policy, V2 path projector, V1 result and reference types,
fingerprint domain, limits and stale error. No storage format changed.

| Physical source lines | Fixed main 5d88cb405 | Batch base e00d1a05e | Candidate 7be9d66d8 |
| --- | ---: | ---: | ---: |
| Coding resume component | 2,419 | 2,373 | 2,292 |
| Coding session component | 2,342 | 2,273 | 2,265 |
| Coding directory | 58,232 | 57,251 | 57,162 |
| Previously identified Coding outside the directory | 1,235 | 1,097 | 1,097 |
| Measured Coding responsibility subtotal | 59,467 | 58,348 | 58,259 |
| Harness | 419,676 | 421,070 | 421,210 |
| Four production roots | 675,208 | 675,483 | 675,534 |

The Coding diff removes 122 lines and adds 33 lines of configuration and
compatibility wiring. Harness removes one line and adds 141, including the
read interfaces for the Product records. Production grows by 51 lines this
batch. Preview, foreground promotion and Writer revalidation now share the
same plan construction and the original freshness checks.

On Linux the original 21 activation-plan and Writer cases passed before the
migration and again within the final 69-case run. The latter also exercised
the configured planning slot, a hosted background slot, archived cancellation
and retry traces, and native Writer delivery. Two direct comparisons used
the same inputs against both revisions. Nine pure outcomes, exported callable
signatures and V1 plan fields matched byte for byte. Eleven sync and async
Resource observations matched on plan content, forwarded budgets and priority,
source changes during observation, errors, cancellation and suppressed reads.
Focused Ruff and mypy passed. Native Windows/macOS and P1–P4 acceptance remain
open. The measured Coding responsibility subtotal is 43,259 lines above target.


## First resumed input and original effect owners

On batch base `7f681781c`, both the Embedded coordinator and the deferred
Hosted session called `FirstInputEffects.bind` in Coding. It constructed the
V2 intent, chose a settlement callback and combined the Worker obligation with
the selected Plugin obligations. Coding also matched the receipt's owner set
before consulting the original Definition and Activation journals.

At `85562676c` the same two entry points reach Session's
`bind_resume_input_effects`. It binds the sorted obligations to the selected
plan and validates the observed intent each time the continuation requests settlement.
Approval checks the exact owner set before resolving either Plugin parent.
The selected route reads both sealed journals and compares their revisions
with the current receipt. The route without Plugins rejects any unexpected
Plugin revision and leaves both journals unopened. The Worker coordinator
issues its own obligation from its native scope and contract. Registration and
later parent selection share the same three phase tuples.

The old intent construction, settlement dispatch, Plugin parent reconstruction
and Worker obligation build have exited Coding. Coding still selects its
capability Plugins, names the state root, supplies the V2 type and maps
failures to its recovery codes. The original Worker activation coordinator
continues to enroll, seal and settle C5. Both versions used the same journal protocols and produced identical stored
intent documents in the comparisons below.

| Physical source lines | Fixed main 5d88cb405 | Batch base 7f681781c | Candidate 85562676c |
| --- | ---: | ---: | ---: |
| Coding package | 16,225 | 16,225 | 16,216 |
| Coding composition | 6,879 | 6,148 | 6,125 |
| Coding resume | 2,419 | 2,292 | 2,270 |
| Coding directory | 58,232 | 57,162 | 57,108 |
| Previously identified Coding outside the directory | 1,235 | 1,097 | 1,097 |
| Measured Coding responsibility subtotal | 59,467 | 58,259 | 58,205 |
| Harness | 419,676 | 421,210 | 421,319 |
| Four production roots | 675,208 | 675,534 | 675,589 |

The Coding diff removes 80 lines and adds 26 lines of Product binding and
compatibility wiring. Harness gains 109 lines, and production grows by 55.
The phase definitions previously repeated in issuance and selection now have
one source. The pre-existing journal, receipt and C5 proofs are reused.

For all four combinations of Plugin and Worker participation, direct comparisons
on the frozen base and candidate matched the intent documents and digests, every
parent context, the order of state-root and journal calls, stable errors and
success on retry after a settlement failure. Public callable signatures and
the first-input record fields also matched.

On Linux the 63 original focused cases passed on the batch base. The candidate
passed 96 focused cases, including Embedded, native Plugin journals, Worker
recovery and both managed and deferred AppHost model-selection routes. Two
Hosted cases hit their original 60-second limit in an intermediate run. Both
passed on the candidate with that same limit and also passed on a matching
editable installation of the frozen batch base (31.40 and 28.36 seconds).
Pairing the archive with a different checkout's editable installation had
returned `session_unavailable` and was excluded from the baseline comparison.
Native Windows and macOS, full P1–P4 and the final ownership audit remain open.
The measured Coding responsibility subtotal is 43,205 lines above target.

## Session workspace authority on Catalog refresh

At `345bf347d`, the Coding constructor installed a closure on each AgentSession.
On every refresh that closure applied current Skill settings and Host workspace
roots, then selected the loader, working directory and legacy compiler for the
next Catalog generation. At `9605a24ce`, the constructor binds a new method
on the same startup owner, `SessionStartupCustody.prepare_resource_catalog_refresh`. It orders
these reads before calling its existing `prepare_catalog_refresh` operation.
The Product supplies its legacy-base selection and compiler. The compiler is
bound after rediscovery and before validating the pinned Catalog. The ordinary
Session refresh gate still controls generation publication and rollback.

| Production measure | 345bf347d | 9605a24ce | Change |
| --- | ---: | ---: | ---: |
| Coding composition | 6,125 | 6,115 | −10 |
| Coding directory | 57,108 | 57,098 | −10 |
| Measured Coding responsibility including 1,097 outside the directory | 58,205 | 58,195 | −10 |
| Harness | 421,319 | 421,338 | +19 |
| Four production roots | 675,589 | 675,598 | +9 |

Sixteen Coding lines exited and six lines bind the Product inputs. The Harness
operation receives readers for the current working directory and workspace roots. The removed
closure orchestrated one refresh per call. The existing Skill discovery,
Catalog admission, publication and rollback implementations are reused.

Nine Linux cases passed before and after the change. They cover exactly one
successor generation, updated Skill depth and access, cancellation, refusal
before publication and restoration after publication failure. Five controlled
comparisons at the installed callback boundary also matched the calls, return
values and exceptions for local, attached, private, revoked and failed reads.
Both versions refused revoked roots before reading the Catalog. RCP54 fails at
the same assertion on the frozen source and on this branch. It looks for
`ResourceSkillStatusCatalogCapabilityConsumer` in the publication method,
which constructs `ResourceSkillDiscoveryCatalogCapabilityConsumer`. Focused
Ruff and mypy passed. With transitive dependency reporting enabled, mypy
reported the same 250 errors in 16 dependency files on the frozen batch base
and the migration checkout. Native Windows/macOS and full P1–P4 acceptance
remain open.

For the next batch, 110 Python files directly under Coding package whose
filename contains `worker` account for 7,585 physical lines, including 2,092
lines of import statements. Of 161 functions, 19 contain an explicit branch,
loop, context manager or exception handler in their own body. The largest of
these is the 32-line operator query. Its production call already runs through
`_query_selected_worker_once`. The Session constructor and composition bootstrap
are a larger review surface. Their bodies cover 276 and 414 lines respectively
when nested definitions, docstrings and gaps between direct statements are
excluded. Both include Product policy and argument wiring. These measurements
identify where to trace ownership and do not establish removable line counts.

## Initial tool selection in ordinary Session startup

At `73f8beb7c`, the ordinary Coding bootstrap selected defaults from the base
and registry before calling `AgentSession`. The constructor assembled a second
view of that intent for its tool controller. At `5303154b1`, Coding supplies one
revisioned `DefaultToolProfileSnapshot` with its original names, exclusions
and fingerprint. It still chooses the selected base and implements its
no-tools policy. The same two production entry points call
`initial_workspace_tool_names` and `workspace_default_tool_profile` in Harness
Session. These use the existing workspace selection code. An explicit list,
including an empty list, passes through the initial selection by identity.
The constructor probes the local host only when there is no selected base.

The legacy composition constructor and `AgentProductSession` both used to
enumerate enabled registry definitions and construct a fallback profile.
Both now call `registry_default_tool_profile`; each supplies its original
profile ID and automatic-selection fingerprint. The caller-supplied profile
and conflict checks retain their respective entry-point behavior.

| Production measure | 73f8beb7c | 5303154b1 | Change |
| --- | ---: | ---: | ---: |
| Coding composition | 6,115 | 6,106 | −9 |
| Coding Session | 2,265 | 2,237 | −28 |
| Coding resources | 837 | 847 | +10 |
| Coding directory | 57,098 | 57,071 | −27 |
| Measured Coding responsibility including 1,097 outside the directory | 58,195 | 58,168 | −27 |
| Harness | 421,338 | 421,393 | +55 |
| Four production roots | 675,598 | 675,626 | +28 |

The diff removes 50 Coding lines and adds 23, including the Product profile
and bindings. It removes 38 Harness lines and adds 93, including the common
registry fallback and the two Session operations. The existing public
compatibility helpers required zero new forwarding lines. The two former
registry fallbacks account for one duplicate implementation eliminated.

On Linux, the run started before the edit and the candidate run each passed
the same 37 tests. They covered the public Session factory and direct
constructor, allowed and disabled tools, ordered defaults, dynamic extensions,
publication failure and rollback. An additional comparison used the four
operation bodies from the batch base and candidate with identical inputs.
All 384 pairs matched, including 111 cases returning an exception. This
compared field values, list identity, errors and the order of base, registry
and host reads. Windows tool aliases used a supplied host observation.
The 235 pre-existing function and method parameter and return declarations
in the six touched files matched. Focused Ruff and mypy passed.

Relative to fixed main `5d88cb405`, measured Coding responsibility fell by
1,299 lines. A further 43,168 lines separate this subtotal from 15,000. Native
Windows/macOS, full P1–P4 acceptance and final attribution remain open.

## Process state and request history behind LSP status

At `1f2167e53`, `LspServerSupervisor.status` inspected Harness's pending starts,
live runtimes, errors and start counts. Coding also decided which process key
to evict on transitions from Harness and merged retired request counts with
the current JSON-RPC client. At `3c7eae45d`, the original
`ProcessClientSupervisor` performs those operations. The public path runs from
the LSP command or Provider through the runtime binding to the same supervisor
used by start, stop and dispose. Reading status acquires no process and starts
no task.

Coding supplies the 128-record soft limit, stable server ordering, LSP error
presentation, diagnostic counts and document counts. Harness protects keys
that are starting, stopping or still live. When space becomes available,
it evicts the oldest eligible key, clears its lifecycle and request history,
and tells Coding to clear the two diagnostic counters for that key. The limit
may be exceeded while all keys are protected. Status and history are in memory.

| Production measure | 1f2167e53 | 3c7eae45d | Change |
| --- | ---: | ---: | ---: |
| Coding LSP | 4,810 | 4,755 | −55 |
| Coding directory | 57,071 | 57,016 | −55 |
| Measured Coding responsibility including 1,097 outside the directory | 58,168 | 58,113 | −55 |
| Harness | 421,393 | 421,475 | +82 |
| Four production roots | 675,626 | 675,653 | +27 |

The Coding diff removes 65 lines and adds 10. Harness removes three and adds
85, including the typed status observation and protocol-statistics callback.
The known-key union now serves both observation and disposal. One calculation
of request totals serves both status queries and client retirement. The state
classifier and eviction loop each had one prior implementation. The existing
public LSP methods, runtime handles and status values required no compatibility
wrapper.

The 29 existing supervisor, runtime and fake-launcher cases passed before the
change and again on the candidate. The candidate's 77 focused cases included
those 29, the frozen JSON-RPC behavior comparisons, the LSP command and the
Provider. They cover pending-start cancellation, repeated dispose after a
cleanup error, request timeout, replacement, and bounded history. Comparing
the actual old and new status methods on controlled inputs produced identical
results for 480 state snapshots and 12 soft-limit scenarios. Focused Ruff and
mypy passed. The real Linux Harness launcher exercised the LSP handshake,
queries and graceful exit with the local fixture server. The Hosted command
test exercised status and guarded stop through its remote Session entry point.

All eight Session bootstrap cases for the LSP Plugin passed with the editable
installation bound to this worktree. An initial run used the control virtual
environment, whose editable metadata points to a different checkout. The
package distribution verifier refused that origin before starting a language
server. The corrected run exercised eager and deferred startup, selection
revocation, close retry and reopening from history with the original checks.

Measured Coding responsibility is 1,354 lines below fixed main `5d88cb405`
and 43,113 above the target. Native Windows/macOS evidence, complete P1–P4
acceptance and final ownership review remain open.

## Selection preflight for ordinary and resumed Sessions

At `ae30ac59c`, a model call or resumed graph entered Harness Session, then
Coding's AgentSession checked the workspace, checked pinned PackageProduct
selections, and read the active deferred generation. Coding also set the flag
that skips Desired State checks after the first successful preparation.
At `20ad8198b`, the same entries use
[Session's preflight](../../../../src/loushang/harness/session/_resume_continuation.py).
It checks the original workspace witness first, calls the existing
[PackageProduct selection owner](../../../../src/loushang/harness/package_product/_selected_plugin_revisions.py),
then reads the current slot and checks its active generation. Looking up the
slot after the package check preserves a generation change during that check.
Session sets the completed flag at the original ordinary-startup and resume
publication points. A failed preparation before that point keeps the Desired
State check eligible for retry.

Coding's remaining binding passes its workspace witness, a reader for its
deferred LSP slot, and its existing diagnostic policy. The ordered checks
and preflight flag writer have exited Coding. The four added lines in Coding
connect the existing owner and are included in the net figures. This batch
moves one execution body and reuses the existing manifest checks and error
translation. It removes no second manifest-checking implementation.

| Physical production lines | Before | After | Change |
| --- | ---: | ---: | ---: |
| Coding Session | 2,237 | 2,224 | −13 |
| Coding directory | 57,016 | 57,003 | −13 |
| Previously identified Coding outside the directory | 1,097 | 1,097 | 0 |
| Measured Coding responsibility | 58,113 | 58,100 | −13 |
| Harness | 421,475 | 421,512 | +37 |
| Four production roots | 675,653 | 675,677 | +24 |

On Linux, the same 32 controlled inputs produced byte-identical observations
on the old and new paths. They cover the workspace, Worker, Desired State,
base, capability, external manifest and deferred generation, with and without
a selected base and before and after completed preflight. The comparison
includes the order of reads, the deferred slot installed during a manifest
read, diagnostics, error types, codes and causes. Ruff, targeted mypy and
four existing Session architecture checks passed. Follow-up `e5c6a6f37`
keeps the exception translator import inside the active-generation check.
A cold standalone Harness Session import now leaves the selected-revisions
module unloaded, matching the batch base. The cost table includes this change.

The focused candidate run passed 51 tests, including the comparison probe,
ordinary Session startup, resumed publication, deferred activation, revocation,
close retry and history reopen. A separate lifecycle run started before the
source change and finished after it. It had 100 passes and two 20-second child
handshake timeouts while the candidate route was also running. On the final
commit, both cross-process identity and orphan-recovery cases passed serially
with the original deadline. The final five-case run also repeated the
32-input comparison, a real deferred revocation, and committed-input dispatch.
The final comparison output again matched the frozen original byte-for-byte.
Native platform coverage and end-to-end P1–P4 acceptance remain open.

Of the 461 current Coding production files, 66 (4,834 lines) match the
12-digit content fingerprints in the historical file inventory, 370
(50,771 lines) have changed, and 25 (1,398 lines) have no corresponding
Coding source link there. The 15,000-line target still requires 43,100
lines of attributable reduction. Package, composition and Session together
contain 24,546 physical lines. Even removing every line in all three would
leave 33,554 measured Coding lines. The remaining Hosted, adapter, domain,
entry and compatibility responsibilities still require review across P1–P4.

Two small components have concrete retention evidence. In Coding compaction
(440 lines), 266 lines define the summary Profiles. Its public adapters call
Transcript's existing compaction and branch-summary executors with those
Profiles and Coding's file-operation decoration. Coding's `_compat` directory
(122 lines) supplies historical module-name mappings. The 181-line import
finder is counted in the Coding root. For each of the four retired C07 facade
files, importing the two old paths and the Harness path in all six orders in
fresh interpreters returned the same module object with the Harness module
specification. Those 24 observations cover module identity only.

## Live Goal admission and cold Goal history (P3)

At `8aac39ed9`, `CodingGoal.open`, `CodingGoal.attach` and Hosted borrowed
Goal initialization all reached `CodingGoal._assemble_session`. Coding chose
the companion Work path, made the execution prompt and Goal header, supplied
the journal for admission, and acquired the Transcript reader before binding
its retention deadline. HarnessWork already selected or reused the Work backend,
retained the writer before opening it and sequenced cleanup after a failure.

At `a99776344`, the same three callers use
[`_SessionGoalLifetime._open_goal_work_history` and `_open_goal_transcript`](../../../../src/loushang/harnesswork/integrations/session_goal.py).
The lifetime owner now opens the original pair of histories and keeps the
reader before the first retention await. The existing Work implementation
checks backend compatibility. The existing cleanup releases delegated children
and the reader before retiring the owned Session and closing the writer.
Coding supplies its Work profile and factory, journal owner identity, reader
location, prompt policy and stop actions. The independent synchronous repository
inspector uses the same reader location and retains its own close-error contract.

Interactive task status, cold Goal inspection and the borrowed-reader source
query now use [one journal replay scope](../../../../src/loushang/harnesswork/integrations/goal_store.py).
The hand-written open/load/replay/finally-close in `read_task_history` exited.
Opt-in absence applies at open. The source query still validates supported
headers before replay, and the journal stays open while its caller projects
the result. The active and cold routes now share one Work filename derivation.

| Physical production lines | Before | After | Change |
| --- | ---: | ---: | ---: |
| Coding adapters | 5,122 | 5,112 | −10 |
| Coding directory | 57,003 | 56,993 | −10 |
| Previously identified Coding outside the directory | 1,097 | 1,097 | 0 |
| Measured Coding responsibility | 58,100 | 58,090 | −10 |
| Harness | 421,512 | 421,512 | 0 |
| HarnessWork | 10,640 | 10,685 | +45 |
| Four production roots | 675,677 | 675,712 | +35 |

Coding's diff removes 62 lines and adds 52, including factory wiring and
re-exports. The final import-compatibility commit adds 17 net Coding lines.
Separate interpreters loaded the frozen `main` and candidate. All 45 public
module names and five entry signatures matched. The five re-exports still
resolve to their original objects. Against fixed `main` at `5d88cb405`,
measured Coding has fallen by 1,377 lines. The remaining gap is 43,090.

On Linux, 12 real-entry tests passed before the live admission changes. The
60-test candidate run included the same cases, source and writer close retries,
a fresh-process historical read and frozen Work-source observations. The cold
history change passed a separate 57-test run. For both values of `missing_ok`,
24 controlled comparisons covered absence, other open failures, load failure,
cancellation, replay failure and a subsequent close failure. The return values,
call order, exceptions and exception contexts matched byte-for-byte. A real
expired admission with an injected reader-close failure also retained the
original reader and excluded a competing writer until the same owner retried.
The 15-test final run repeated the comparison, expired admission, frozen public
API and record checks, writer-last retry and failed ordinary attachment.
These runs overlap. Full P1–P4 acceptance and native Windows evidence remain open.

### P2 legacy Catalog compilation and original workspace handoff

At production commit `5b323af86`, both the initial Session projection and its
refresh factory enter `InitialCatalogHandoff.compile_legacy_composition`.
Previously Coding chose the pinned or refreshed base seed, invoked the Harness
selection compiler, and retained the returned base preparation for workspace
binding. Now `SessionStartupCustody._compile_legacy_workspace_catalog` owns
that sequence and reuses `compile_legacy_catalog_selection`. Initial success
retains the prepared base after its composition is readable. Refresh returns
its projection and leaves the original preparation available to
`hold_catalog_workspace`. Coding supplies the configured-resource policy,
the base compiler, and the concrete type consumed by its Session.

Compared with `53a9bc8be`, Coding removed 15 lines and added 5 lines of
adapter wiring. Harness Session added 36 lines. The four production roots
grew by 26 lines. This transferred one execution body and retired no second
compiler. Measured Coding is 56,983 directory lines plus 1,097 previously
identified outside, totaling 58,080, or 43,080 above the target. Compared
with the fixed main baseline `5d88cb405`, measured Coding is down 1,387
and the four production roots are up 530.

The same 43 non-live Catalog tests passed before and after on Linux, including
initial publication, refresh cancellation, rejected preflight, restoration
after failed publication and exactly-once compilation. A separate 240-case
comparison at the Coding entry exercised startup and refresh with absent,
successful or broken base preparation, supplied compositions, empty selections,
capability errors and prior retained owners. Returned projections, errors,
call order and retained owners matched byte-for-byte. Both changed modules
passed Ruff and focused mypy. Native Windows and full P1–P4 acceptance remain open.

### P4 compatibility of Package, Composition and Session at 737a66f1b

The audit used separate interpreters for the clean fixed main `5d88cb405` and
the migration tree. All 213 baseline modules in these three directories loaded.
The audit found 41 previously importable names missing across 11 modules,
including the Worker Resume owner identity and Continuity startup helper.
The declared export lists had concealed the direct-import regressions.
The restored names point to their original owners. This includes standard-library
names which were available to callers of the old modules.

The configured Continuity startup path and historical
`prepare_legacy_continuity_startup` entry now call the same Harness implementation.
It acquires registration, arranges release for an unpublished owner, and hands
the lease to the compatibility writer before reconciliation. Rereading the
selection after a write remains in the production caller.
In 160 comparisons against main, the old entry produced identical call order,
writer identity, failure and cleanup observations. Five existing non-live
Continuity startup cases passed before and after the repair.

The original Catalog handoff had acquired a different dataclass field order
during the preceding migration. Harness now provides storage for the original
base preparation through a slot. The concrete record declares the field in its
original position. Startup and refresh still use the same Harness selection
operation. All 240 prior Catalog entry traces matched, including the retained
owner on failed projection. Seven Catalog tests passed, covering failed initial
publication, cancellation, rejected preflight, and shared one-time compilation.

All baseline module names, explicit export lists and 748 inspected symbols
in these directories survived the final comparison. Checks covered 373 class
constructors, 243 dataclass schemas, 332 other callable signatures and 1,173
public method or accessor occurrences. Two interpreter runs exercised 214
historical-to-canonical module alias pairs with the ordering reversed.
Across revisions, 651 class or function references and a populated startup
record could be pickled and read in both directions. All 651 reference byte
streams matched. The transient handoff has a different slot traversal order
in its Python pickle. Both revisions restored the complete field state. These checks cover Python
imports, reflected contracts and these pickle cases on Linux. Native Windows,
all durable data formats, the remaining Coding directories and full P1–P4
acceptance still require their own evidence.

Seven existing Worker Resume cases passed on both fixed main and the migration
revision. They exercised idempotent enrollment, lost enrollment and seal
acknowledgements, refusal before a foreign-scope write, exact C5 outcomes and
rejection of unsealed membership. The final SDK and CLI loading-boundary route
passed all 46 cases. Ruff passed on the changed modules and focused mypy passed
on the four files that implement the registration, handoff and accessor changes.

| Production measure | Before this repair | After | Change |
| --- | ---: | ---: | ---: |
| Coding directory | 56,983 | 57,093 | +110 |
| Previously identified Coding outside the directory | 1,097 | 1,097 | 0 |
| Measured Coding responsibility | 58,080 | 58,190 | +110 |
| Harness | 421,548 | 421,574 | +26 |
| Four production roots | 675,738 | 675,874 | +136 |

Coding added 111 lines and removed one to restore compatibility. The 26 net
Harness lines cover shared registration and the Catalog record layout. This
batch retires no further Coding executor. Since fixed main, Coding is down
1,277 lines. The four production roots are up 666.

The remaining gap is 43,190 lines. Of the 57,093 directory lines, 20,291 fall
within function-body statement spans. This count takes the union of the AST
line ranges for statements after each function's leading docstring, including
nested and multiline spans once. Package accounts for 2,385 such lines out
of 16,219. The 108 physical files still under Package from the historical C07
list account for 793 such lines out of 7,476. In particular, ordinary Worker
selection already calls Harness composition, operator queries already enter
the Harness Session query transaction, and registered recovery delegates to
the Harness recovery bindings. Their whole-file sizes overstate the remaining
execution that can move.

Even eliminating every counted body span would leave 36,802 directory lines.
Together with the 1,097 identified outside, a further 22,899 lines would have
to exit to reach 15,000. The spans include product operations and omit module
initializers. This arithmetic measures what a body-only strategy can reach.
The minimum size of the required contracts remains unproven. Further candidate
batches should count imports, adapters, and declarations that can actually be
retired along with a complete operation, and verify historical entrypoints
before crediting those savings.

### P3 Resume model outcomes and Goal proposal replay

At `4cc8b41d8`, a Hosted Catalog preview and a native history-screen recovery
still enter `observe_coding_resume_model_outcome`. Coding checks the concrete
input types, the history budget and the permitted Binding versions. Transcript
now follows the exact V1 input through its digest to its first main invocation
and returns the recorded disposition in the caller's original observation type.
The operation reuses the existing bound-input lookup and model-call projection.
The Coding branches that joined those results and classified conflicts exited.
[Transcript implementation](../../../../src/loushang/harness/transcript/_resume_records.py)

At `06fd3ce28`, both live planning Work and the Goal batch replayer reach the
same V1 proposal decoder through the historical Coding parser entry. Calculator,
repository and interactive task profiles supply their action parsers, required
coverage and evidence rules. HarnessWork owns decoding the bounded document,
checking route correspondence and evidence references, and serializing the
result for report comparison. Coding retains its prompts, exception and record
types. The duplicate-key loop in Coding exited in favor of the Foundation JSON
pairs hook, which now also accepts the caller's error type. The standalone
calculator verifier retains its isolated standard-library decoder.
[Goal proposal implementation](../../../../src/loushang/harnesswork/goal/proposal.py)

| Change from the preceding production revision | Coding removed | Coding adapter and compatibility additions | Harness | HarnessWork | Foundation net | Four production roots net |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Resume outcome | 37 | 21 | +44 | 0 | 0 | +28 |
| Goal proposal | 96 | 30 | 0 | +115 | 0 | +49 |

Across both changes Coding declined by 82 physical lines and the four production
roots grew by 77 to 675,951. Coding has 57,011 lines inside the directory and
1,097 previously attributed outside, totaling 58,108. That is 1,359 fewer than
fixed main at `5d88cb405` and 43,108 above 15,000. The three Goal profiles
already shared the old Coding decoder. This counts its transfer once.

On Linux the same 31 non-live Resume cases and 45 Goal cases passed before
and after. They include changed and stale Hosted sources, denied or cancelled
first input, failed native transport, original Work evidence, a rejected
proposal followed by retry, interactive cancellation and historical replay.
Separate fixed-main comparisons matched all returned fields or errors across
126 Resume observations. Another 165 proposal comparisons matched the projected
documents or exception cause chains for all three profiles. Direct comparisons
also matched the original entry signatures, dataclass fields and pickle bytes
for a populated action, proposal and outcome. Ruff passed. Fresh-cache mypy with
silent dependency diagnostics passed for the five changed production files.
A dependency-following mypy invocation on the two Resume files reported 248
diagnostics in 15 files. Native Windows and full P1–P4 acceptance remain open.

### P2 first-party Plugin approval issuance

At production revision `56a56e852`, the Coding Capability and configured
Continuity Definition issuers validate the subject and supply the original
Product clock, authorization, expiry and epoch to Harness Approval.
Both call the existing execution journal through the same issuance operation.
For activation, Capability requests a fresh decision. Continuity first checks
the current snapshot for a live, available approval of the same subject. On
a miss it issues against that snapshot's revision. The journal continues to
own locking, conflict detection, cleanup and the durable record format.
[Harness Approval implementation](../../../../src/loushang/harness/approval/_plugin_issuance.py)

The two Coding Definition write bodies, the Capability activation write body
and the Continuity activation search and write body exited their callers.
The Capability and Continuity admission rules remain in Coding. The diff
removed 117 Coding lines and added 81, including relocated validation and
adapter calls. Harness Approval added 77 lines and Harness Continuity declined
by 18. No new public compatibility entry was needed. Coding fell by 36 to
58,072 attributed lines (56,975 inside and 1,097 outside). The four production
roots grew by 23 to 675,974. Fixed main is `5d88cb405`.

On Linux the same four non-live suites passed before and after (93 passed, 3
skipped on each run). The four production issuer paths matched fixed main in
80 deterministic observations of calls, results and exceptions. Three further
checks with actual journals covered fresh issuance versus reuse after reopen,
expiry and consumption, and a competing write between observation and append
followed by retry. The competing decision remained durable. Changed-file Ruff
and focused mypy passed. Native platform runs and full P1–P4 acceptance remain
outstanding.

### Interactive Goal review and Coding import compatibility

Embedded session commands and Hosted review submissions both enter
`InteractiveGoal.review`. At `a198ff59f`, HarnessWork's session Goal
lifetime validates the decision, rechecks the candidate before and after a
paused Goal resumes, advances Work, and clears the staged decision in a
finally block. Its existing TaskPolicy requires the latest matching
result for each required check to have completed and passed against the same revision and inventory.
Coding supplies the workspace inventory, tool execution, and report binding.
The Coding review command body and its evidence lookup exited. Inspect and
review now share the Coding report binding.
[Session Goal](../../../../src/loushang/harnesswork/integrations/session_goal.py)
and [TaskPolicy](../../../../src/loushang/harnesswork/goal/tasks.py)

Fixed main and the migrated entry returned identical outcomes and recorded
the same calls in 13 decision, stale-input, failed-resume, cancellation and
advance scenarios. Ten additional observations matched Work report values or
errors for accepted, rejected, missing, changed and superseded evidence.

At `2a46d8e5f`, seven Coding modules restore 17 historical import bindings by
referring directly to their owners. Across all 461 baseline Coding modules,
the audit matched 1,705 original symbols, including 459 dataclass shapes and
2,942 methods or accessors. Eight additional inherited methods are visible.
Both import orders resolve 303 of the 304 registered aliases to the original
module. The remaining private alias `loushang.coding._hosted_work_observation`
also has a missing target on fixed main.

| Production change | Coding | HarnessWork | Four production roots |
| --- | ---: | ---: | ---: |
| Interactive review | -68 | +77 | +9 |
| Compatibility aliases | +41 | 0 | +41 |

The two commits together reduce Coding by 27 lines. The directory contains
56,948 lines. With 1,097 previously identified outside, the attributed
subtotal is 58,045, down 1,422 from fixed main and 43,045 above the target.
The four production roots total 676,024 lines, up 816 from fixed main.

All 1,423 baseline class and function references that support pickle
round-tripped in both directions. The populated startup Catalog handoff also
reopened with the same fields. The local screen input router factory raised
AttributeError during serialization on both revisions.

A non-live Linux cross-component run started on `d87c8ba93` and finished
while the two changes were being committed. It passed 21 Worker cases, 10
startup and plugin cases, 75 embedded Resume and Hosted session or Goal cases,
and 40 SDK and legacy inventory cases. The installed Worker and registered
crash/reopen tests were skipped by the host-runtime selector. Native platform
coverage and full P1–P4 acceptance remain open.

The embedded and Hosted interactive Goal suites passed the same 25 cases
before and after the review migration on Linux. Both runs had zero skips.

### Local Wheel authoring, input custody and Worker recovery replay

The public Skill, Prompt, Theme and Worker SDK recipes now call the same
distribution packer as installed and legacy source Wheels. At `0a2b3fcd4`,
Harness Packages takes the declared distribution, dependency pins, headers,
compression and limits. It encodes the two metadata members, uses the existing
RECORD and ZIP encoder, then checks the final artifact size. The two author
recipes dropped their metadata assembly and final quota checks. Product still
selects valid names, document types, Worker platforms, pins and error messages.
[Distribution packer](../../../../src/loushang/harness/resources/packages/_wheel_archive.py)

At `25b8c8a4a`, the author CLI, local discovery validator and offline smoke
routes use the Harness Plugin Authoring file capture. Three Product-side
open/read/close sequences exited. A document build may pass an empty body on
to its recipe. The Worker build requires the opened file's length and visible
device and inode. Wheel validation compares the full revision, including
mode and both timestamps, at open and after closing. Smoke retains its own
visibility check. Each path reads through one descriptor with the existing
no-follow and nonblocking flags. The existing architecture inventory tracks
the same single read at its new module path.
[Author input capture](../../../../src/loushang/harness/plugin_authoring/input_capture.py)

Against fixed main, six authored Wheels matched byte for byte, and the tree
and artifact limit errors matched for each. A separate comparison covered
the builtin base, both builtin Capabilities and legacy executable permissions.
All 135 capture comparisons matched outcomes and the order of lstat/fstat
observations across the document, Worker, validation and two smoke paths.
These checks used Linux. The Windows-format Worker artifact exercised offline
authoring on that host.

| Batch | Coding-attributed | Harness | Other production | Four production roots |
| --- | ---: | ---: | ---: | ---: |
| Distribution packaging | −21 | +40 | 0 | +19 |
| Author file capture | −70 | +42 | −2 | −30 |
| Both batches | −91 | +82 | −2 | −11 |

The author-side wiring adds 16 lines in the first batch and 25 in the
second. The latter also removes two standard-library imports that the
previous mixed-file audit did not charge to Coding. At `25b8c8a4a`, the
Coding directory is 56,948 lines, the four external recipe and validation
modules contain 721, and the exclusively Coding CLI and SDK spans contain
259 and 26. The measured subtotal is 57,954, down 1,513 from fixed main
and 42,954 above target. The four production roots total 676,013 lines.

For P1, ten Linux cases covered interrupted payload cleanup and reopening.
An additional paired CLI run used a single fixed-main workspace and the same
durable records. Twelve review, repair, rejection and replay requests produced
identical exit status, stdout and stderr on both revisions. The migrated
repair ran first on every mutation and the baseline immediately reopened it.
These checks exercised recovery without launching a contained Worker.

For P4, fixed main and the migration branch each wrote 367 distinct Coding
dataclass layouts with synthetic field values. Both revisions read all 2,295
fields written by the other. Two LSP opt-in layouts raised RecursionError
for synthetic instances on both revisions. This measures pickle layout
compatibility. Native platform coverage, remaining ownership attribution
and full P1–P4 acceptance are still open.

The author SDK, builtin Wheels and both offline Worker author recipes passed
37 tests. Input capture, discovery and smoke passed 47 tests, with the two
host-specific Worker smoke cases skipped. The extension author and SDK
authority checks passed four more. These suites overlap. The architecture
scan initially reported the same four site differences observed before this
batch. Its inventory now follows the existing preview method after its move
to Agent settings and the private directory open after its move to controlled
source IO. It recognizes exclusive-create Wheel publication when present.

Injected stream construction and read failures returned the original OS
error on both revisions. In the Worker and Wheel validator probes, read
failure and success closed the descriptor on both. Fixed main left the
descriptor open if the stream factory itself raised before taking ownership.
Harness closes it on that path through its existing descriptor owner.

### P3 detached Goal inspection and planning evidence

At `53eb24ea0`, the Coding SDK entries `inspect_goal`, `inspect_session_goal`
and `inspect_repository_goal` all delegate a cold observation to the existing
HarnessWork JSONL Goal store. The store holds its journal lease from replay
through projection. A Product rejection returns before the Work log or blob
store is opened. On admission the store checks the original Work associations
and constructs the Goal basis, unresolved facts and read-only blob access.
The repository and calculator both use the HarnessWork planning operation to
construct their detached policy. For repository inspection it binds the
independent transcript reader through assessment and trace generation and
closes it on return or exception. A failed close exposes the original reader
through Coding's historical error type. Coding supplies admission, the
policy factory, reader location and the user-visible view.
[Goal store](../../../../src/loushang/harnesswork/integrations/goal_store.py)
and [planning](../../../../src/loushang/harnesswork/integrations/planning.py).

Compared with `d68eb389c`, Coding removed 49 lines and added 36 lines of
product wiring, projection and historical imports. HarnessWork removed two
lines and added 62. The four production roots grew by 47 to 676,060. The two
detached policy constructors now share their initialization. The pre-existing
Work replay and journal cleanup are reused directly. The Coding directory has
56,935 lines. Adding the previously audited 1,006 external lines gives 57,941,
down 1,526 from fixed main and 42,941 above the target.

On Linux, 30 fixed-main/candidate observations agreed on returned fields or
errors, including the order of acquisition, assessment, trace and cleanup
under injected failures. Both revisions read the same fixed-main Goal and
Work files. Hashes matched for all 15 fixture files, including the lock files.
Cases include a malformed Work log behind a rejected policy, an admitted
malformed Work log, missing Goal or Session, interruption, simultaneous
assessment and close failures, and a second close on the original reader.
The probes also compared StopIteration at construction, acquisition, trace
and cleanup. Native platform evidence and full P1–P4 acceptance remain open.

The same Linux non-live SDK and repository cases ran on fixed main and on
the final production commit. Each run passed eight cases and skipped the
host-runtime-only calculator scenario under the existing selector. The
repository review case reopened its completed Goal. The final XML verifier
confirmed nine collected cases and zero failures or errors.

### P2 published base revision and lease ownership

On the managed startup route, Coding bootstrap's primary preparation calls
`prepare_managed_coding_base_plugin_assembly`. Harness Plugin Management
already resolves the installed revision and pins its lease. The production
change at `7f66567cf` hands both to Harness Session's prepared base
composition. That owner uses the existing Product base compiler to select
the exact package and binding. It holds the revision, lease and cleanup
state, projects inputs for the Session mount, and runs the existing prepared
composition retirement sequence. A lease failure leaves the state root
available until the same owner retries. The standalone base preparation
uses the same owner. Its publishing authority closes the original revision
handles if adoption fails. Coding retains the contribution policy, trust
inputs, revision format and historical concrete record.
[Session base owner](../../../../src/loushang/harness/session/product_composition_assembly.py)
and [publication handoff](../../../../src/loushang/harness/resources/plugins/authority.py).

The Coding implementation that paired the plan with its runtime and leases,
the standalone adoption rollback, the mount input projection and the base
lease release exited. Both routes already shared the former Coding assembly
function. The transfer counts that execution body once. Against `1cbaf0fbe`
Coding removed 72 physical lines and added 30 for the Product record,
compatibility and wiring. Harness Session grew by 95 and the Plugin authority
by 14. The four production roots grew by 67 to 676,127. Coding composition
now has 6,096 lines, the Coding directory has 56,893, and the previously
audited external attribution adds 1,006. The subtotal of 57,899 is 1,568
below fixed main and 42,899 above target.

On Linux the same 13 non-live cases passed on fixed main and the final
production revision, with zero skips. They cover ordinary Session startup,
rejection, interrupted installation, release after partial startup and
exclusive resume retry. A fixed-main installation on disk was reopened by
the candidate and then by fixed main with source access forbidden during
both replays. The selected plan, revision root, original binding, change
diagnostics and desired transition count agreed.

A separate 45-observation comparison matched all 32 Linux/Windows-profile
contribution combinations, publication and close failures, interrupted
adoption, repeated retirement, signatures, slots, fields and serialized
record bytes. Six failure-order comparisons caught an earlier migration
difference and now agree with fixed main. Source trust and revision
admission precede the first composition fingerprint, followed by Tool
discovery, the contribution-specific revision and the final fingerprint.
The Windows profile ran on Linux. Native Windows/macOS and full P1–P4
acceptance remain open.

### Passive diagnostic publication through runtime shutdown

The LSP client forwards a server notification to the supervisor, which calls
the existing Coding inbox. Coding checks the LSP envelope and document
identity and supplies severity order, diagnostic identity, UTF-16 range
conversion and character costs. At `d654eb4f9` Harness Diagnostics takes
over the version check, bounded raw scan, replacement of a complete set,
FIFO eviction, current-version reads and per-runtime release. Explicit stop
and unexpected server exit both release through the original supervisor.
The shared runtime-state owner accepts the existing document lookup and
clock. The existing DiagnosticsService coalesces individual recurring
events and cannot replace an entire document set or invalidate it when the
document advances. The original Coding record class still constructs each
entry, preserving its fields and serialized location.
[Supervisor](../../../../src/loushang/harness/workspace/process/_lsp_supervisor.py) and
[retained publication owner](../../../../src/loushang/harness/diagnostics/publications.py).

Against `b24ad3066`, the Coding diff removes 131 lines and adds 37 for
wiring, the concrete return signature and compatibility. This includes
the historical module import restored at `d61945464`. Coding LSP now has
4,662 lines. Harness Diagnostics adds 186 lines. One retention execution
body left Coding. No second pre-existing implementation was eliminated.
The four production roots grew by 92 to 676,219. Coding totals 56,799
directory lines plus the previously attributed 1,006 external lines,
or 57,805. Fixed main totals 59,467. The remaining gap is 42,805 lines.

On Linux, fixed main and the migrated implementation each passed seven
non-live cases covering the inbox, the client and supervisor, server
stdout closure, and a real Harness process launch and shutdown. A separate
two-interpreter replay matched all 14 publication outcomes and their
snapshots, including a clock interruption after raw-limit accounting,
retry, version invalidation, malformed input and eviction. Each revision
reopened the other's populated inbox and agreed at all four read, release
and prune checkpoints. The two serialized fixtures were byte-identical.

A separate compatibility survey across all 461 physical Coding modules
also tried serializing module-level class and callable references. Comparing
fixed main with the preceding migration revision found nine private helper
references that failed to reopen on the branch, and six private helper
references that failed in the reverse direction. These concerned Composition,
Hosted, Session or Resume, outside the LSP change. No failing public name
was observed in this probe. It covers callable references, not all persisted
product data. Native Windows/macOS and full P1–P4 acceptance remain open.

### Historical callable identity and Goal review settlement

A fixed-main catalog of 3,361 serializable Coding class and callable references
exposed two compatibility costs. Some old names had disappeared. Some new
bindings serialized their Harness receiver or its closures, which prevented
rollback to the previous Python code. The migration keeps module functions for
the affected Resource capture, Resume v2, Continuity, Worker selection, and
Capability composition calls. They delegate to the active owner. The built-in
approval policy uses the original Coding validators. Harness Session binds the
approved instances once for both the production and historical entries.
The authoring resource check and embedded task policy expose the old call shapes.
[Capability selection](../../../../src/loushang/harness/session/product_composition_assembly.py)
and [Coding entry points](../../../../src/loushang/coding/composition/capability_plugins.py).

The Hosted review submission now enters existing HarnessWork Goal execution.
That owner re-reads the review basis, checks its full digest before applying
a decision, requests cancellation on interruption, and verifies that a
completed Work run belongs to the returned receipt. The TUI and Hosted
projections use the same inventory comparison and digest. Coding still chooses
the 16-character display token for the embedded command, filters Hosted paths,
and presents both results. The existing Task policy supplies the check evidence
used by the review projection and actual review admission.
[Goal execution](../../../../src/loushang/harnesswork/integrations/goal_run.py)
and [task policy](../../../../src/loushang/harnesswork/goal/tasks.py).

Restoring the original raw Goal-record reader exposed another shared operation.
Both the raw reader and the current history projection now hold the store through
consumption and close it through the same failure handler. The history reader
owns replay and supported-header admission. Continuity's original failure
adapter can still supply its error type and factory to the current publisher.
[Goal store](../../../../src/loushang/harnesswork/integrations/goal_store.py)
and [Continuity publisher](../../../../src/loushang/harness/continuity/_binding_lifetime.py).

| Change relative to the preceding row | Coding | Harness | HarnessWork | Four production roots |
| --- | ---: | ---: | ---: | ---: |
| Callable compatibility through `fa6510c49`, from `03a695390` | +170 | +18 | 0 | +188 |
| Review execution and inventory comparison through `26e0eec85` | −18 | 0 | +56 | +38 |
| Historical reader, imports and failure adapter through `ede9bd4b6` | +27 | +4 | +23 | +54 |

The compatibility costs are included. Only the review row retires a Coding
execution body. It also consolidates the two inventory comparisons and digest
calculation. The four production roots total 676,499. Coding has 56,978
directory lines plus the 1,006 previously identified externally, or 57,984.
This is 1,483 below fixed main and 42,984 above the goal.

On Linux both revisions produced identical serialized bytes for the 3,361
references and reopened them across revisions. All 461 physical Coding modules
imported. The catalog compares baseline names, explicit exports, callable and
constructor signatures, public methods and dataclass fields. Separate replays
matched eight review outcomes and call orders, 20 raw store consumption and
cleanup cases, and 24 Continuity failure cases including custom exception
factories and lease release. These probes use local trusted fixtures.

The matching fixed-main and candidate installations passed 54 focused
non-live cases covering Resume, plugin selection, approval denial, Continuity
and Worker admission. Both also passed four authoring and Goal cases and 27
cold-history, Continuity and Resume cases. These groups overlap. An initial
baseline using an editable distribution from a different checkout correctly
refused its origin in 13 cases. The 54-case comparison above uses the installed
metadata for each checkout. Full P1–P4 and native Windows/macOS acceptance
remain open.

The five end-to-end embedded and Hosted review cases passed on the candidate.
Four passed together on fixed main. The last fixed-main case stalled during
Hosted close and was interrupted after 9 minutes 30 seconds with a cancelling
Goal command still pending. It passed in 34 seconds when run alone. The
candidate's five-case run and the independent diagnostic traces establish
the observed decisions and cleanup, while the fixed-main group stall remains
recorded separately.

### Application transcript startup and live workspace document publication

Embedded SDK startup now enters Harness Session to bind the application
transcript factory and history reader, initialize the Resume planning slot,
and select the concrete transcript manager. Session already retains that
factory through shutdown. Hosted Catalog and the SDK both use the two
admission checks on the existing Transcript session factory. Coding keeps
Worker materialization and persistence policy between those checks, including
its original error precedence. The duplicate ownership-flag and store-root
checks left the two product entry points.
[SDK entry](../../../../src/loushang/coding/runtime/agent_session_runtime.py)
and [Session lifetime](../../../../src/loushang/harness/session/agent_product_runtime.py).

Before this batch, a symbol query selected its LSP runtime and entered
Coding's document manager, which locked, read and hashed the file, installed a
revision, notified the client, and rolled back on failure. The same query
still enters that manager. At `8b499897d` Harness Workspace owns those steps,
the per-runtime snapshots and locks, and their release. Coding provides the
bounded workspace read, original snapshot class, and LSP notification payloads.
The diagnostic inbox still sees the provisional revision during notification.
The two Coding open/change paths previously published and rolled back separately.
They now use one operation. Workspace's existing process supervisor owns the
client lifetime and the existing path resolver enforces containment. Neither
previously maintained document revisions. This is one production integration
of the new revision operation.
[Query](../../../../src/loushang/coding/lsp/tools.py),
[protocol binding](../../../../src/loushang/harness/workspace/process/_lsp_documents.py) and
[Workspace revisions](../../../../src/loushang/harness/workspace/documents.py).

| Compared with `7ee201a7e` | Coding added | Coding deleted | Coding net | Harness net | Four production roots net |
| --- | ---: | ---: | ---: | ---: | ---: |
| Transcript selection, history startup and shared store admission | 22 | 27 | −5 | +42 | +37 |
| Workspace revision publication and cleanup | 40 | 69 | −29 | +72 | +43 |
| Total | 62 | 96 | −34 | +114 | +80 |

The added Coding lines include the product callbacks, concrete planning-slot
type and compatibility bindings. The original public methods and snapshot
record still live at their previous import paths. The package metrics script
counts 56,944 physical Coding directory lines. Including the previously
identified 1,006 external lines gives 57,950 attributed lines. Fixed main
`5d88cb405` has 59,467, leaving a reduction of 1,517 and a gap of 42,950.
The four production roots now contain 676,579 lines.

On Linux, the 28 existing LSP document, diagnostics, fake-launcher and real
process-launcher cases passed on both revisions. A separate public-entry replay
matched the LSP messages across both revisions and checked unchanged-content
identity, cancellation rollback, independent runtimes, release and replacement
during pending publication, failed first open, retry and serialization of
overlapping writes. The SDK and Hosted constructor replay matched all 438
cases including precedence of invalid inputs and the order of owner binding.

Of 48 existing embedded and Hosted session cases, 44 passed under the
standard managed test tree on each revision. Four reached the same
`transcript_writer:unsafe` rejection in directory ancestor validation.
Running the four original case bodies with private product directories
under `/tmp` passed on each revision. Both runs kept the managed test runner
and its disk-backed runtime root. The rejection in the standard tree remains
recorded. The baseline Coding import and signature survey found no lost
entry across 461 physical modules. Ruff and focused mypy passed. Native
macOS/Windows and full P1–P4 acceptance remain open.

### Foreground Goal commands and bounded workspace marker lookup

Before `8681c2df3`, an embedded `/goal cancel` entered Coding's command
dispatcher, queried the Goal revision and epoch, attempted to record a pause
and then asked the original controller to cancel Work. HarnessWork now owns
that operation. A failed pause write still propagates for a pause request.
For cancel and abandon, the original cancellation still runs after a failed
write. Coding presents both observations. Foreground run admission and
release also moved to the existing finite Goal runner. It keeps the running
flag set through status rendering and clears it on failure or cancellation.
Coding retains the command grammar, run budget, review token and messages.
[Embedded entry](../../../../src/loushang/coding/interaction/goal.py) and
[Goal run and control](../../../../src/loushang/harnesswork/integrations/goal_run.py).

Embedded task creation and Hosted Session attachment now share retention of
the owner returned by a successful open or carried by a construction error.
That same owner remains available for close retry. Hosted retains its admission
lock and publication check. Embedded retains its original behavior of reusing
an attached owner for a new task. Both paths also apply a state change to the
observed revision and epoch through the same operation used by interrupted
runs and review resumption. The existing Goal controller still owns journal
writes, receipts and cancellation of the original Work.
[Hosted attachment](../../../../src/loushang/apphost/integrations/_goal_commands.py)
and [review resumption](../../../../src/loushang/harnesswork/integrations/session_goal.py).

For active LSP queries, the original synchronous and asynchronous selector
entries now reach Harness Workspace for ordered marker probing. The search
checks the nearest directory first and checks markers in declaration order.
Both forms stop at the workspace boundary. The standard Session changelog
command now reuses the same path generator and synchronous first-match
search with its original filesystem-root boundary and file predicate.
Coding still selects the language server, ranks candidates and defines
the LSP error messages. The original method references remain loadable.
[Selector](../../../../src/loushang/harness/workspace/process/_lsp_selector.py),
[Workspace search](../../../../src/loushang/harness/workspace/paths.py) and
[changelog consumer](../../../../src/loushang/harness/session/changelog.py).

| Compared with `2927f0393` | Coding added | Coding deleted | Coding net | Harness net | HarnessWork net | AppHost net | Four production roots net |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Foreground Goal and partial attachment | 23 | 62 | −39 | 0 | +96 | 0 | +57 |
| Marker lookup and changelog discovery | 15 | 45 | −30 | +68 | 0 | 0 | +38 |
| Total | 38 | 107 | −69 | +68 | +96 | 0 | +95 |

The 38 added Coding lines include product bindings and compatibility adapters.
The duplicate partial-attachment paths, revision/epoch forwarding, and
synchronous ancestor scans exited their prior callers. Each component still
supplies its own policy. The directory script reports 56,875 Coding lines at
`22b4860cb`. Including the previous 1,006 external lines gives 57,881.
This is 1,586 below fixed main and 42,881 above target. The four production
roots total 676,674 lines.

Linux differential replay used identical arguments on the fixed baseline and
candidate. All 240 foreground command cases matched on phases, receipts,
result or exception, retained owner, selected Goal and busy flags. The 80
marker cases matched on path order, first match, rejection, exceptions and
coroutine closure. Five historical selector callable references serialized
identically. Ruff and focused mypy passed for the seven changed sources.
The fixed baseline and candidate each passed the same 55 Linux regression
cases covering embedded and hosted Goal commands, LSP and changelog lookup.
Full P1–P4 and native macOS/Windows acceptance remain open.

### Foreground Mux receipt import during managed startup

On fixed main `5d88cb405`, the managed Coding child selected its legacy
application root and ran the continuity import inside Coding. On
`329207c29`, the same child still selects that root and passes the original
managed bootstrap callback. Its construction closure now calls
[`apphost.local_application.import_foreground_continuity`](../../../../src/loushang/apphost/local_application.py)
directly. The foreground provisioner and the importer derive the historical
service ID with the same function. AppHost acquires the existing AppService
lease, reads the old receipt, verifies its service, invokes the original
managed Mux importer, commits against the observed revision and closes the
lease. The managed registry still owns its transaction and startup fence.
The Coding compatibility entry keeps its prior signature and pickle bytes.

Both revisions passed the same 16 focused Linux cases. The restart case
imported an existing foreground receipt after its registry rows had already
committed and recovered the same Mux on two managed openings. Twelve
injected cases checked the exact acquire/load/import/commit/close sequence,
including missing, already migrated and foreign records, operation failures
and cancellation exceptions. Three existing cases covered the legacy root
and foreground admission. The default managed pytest path has a group-writable
ancestor on this machine and the baseline rejected the storage fixture before
import. The restart comparison used a private fixture under `/tmp` on both
revisions with the same managed pytest runtime. Native launchd remains open.

Compared with `10168b6e8`, Coding added 12 and removed 17 physical lines,
including the compatibility imports and forwarding entry. Harness added zero.
AppHost added 28 and removed one. Production grew by 22 to 676,696 lines.
The former Coding import transaction exited and the two service-ID derivations
now share one implementation. The directory count is 56,870 and the existing
external attribution is 1,006, giving 57,876 Coding lines and a gap of 42,876.

### Frozen repository admission, inventory and review material

On fixed main `5d88cb405`, local Repository Goal admission and the Hosted
repository-closeout profile hashed protected inputs in separate loops. Both
used the Harness Git inventory, then ran the candidate comparison in Coding.
Hosted review read and checked each file in Coding and rechecked the candidate
before handing the material to review. On `399cbb125`,
[workspace inspection](../../../../src/loushang/harness/workspace/inspection.py)
performs those checks and the bracketed read. It uses the same digest as Git
inventory and the existing workspace operation guard. The original
[Hosted entry](../../../../src/loushang/coding/adapters/_goal_repository_hosted_task.py)
supplies the file scope, pinned baseline and snapshot reader. Its path adapter
uses the Harness member resolver. Local admission retains its original leaf
symlink rule and Hosted checks every component. Coding still specifies the
one-MiB file limit, required control files, selector groups and Goal errors.
The protected driver, manifest bytes and review envelope retain their formats.

The old candidate comparison, both protected hash loops, strict member walk
and Hosted material read loop exited Coding. Coding added 44 lines and removed
75 relative to `de8a2ad44`, including the old module exports and the four-line
Hosted member forwarding function. Harness added 95 and removed three. The
four production roots grew by 61 to 676,757. Directory lines fell to 56,839.
The existing 1,006 outside give 57,845 Coding-attributed lines, 42,845 over
the target.

The fixed baseline and candidate each passed the same 24 non-live Linux
cases. The Hosted client started twice with the same handle, completed full
verification and review with and without an inspection step, and retried
settlement after cancellation during review. Other cases exercised admission
before application resources, tampered manifests and inputs, scoped reads,
frozen budgets and the review size bound. A separate comparison matched all
49 returned values, exceptions and call-order observations across the two
revisions, including linked ancestors, bounded and oversized files, failure
on the second check, snapshot drift and UTF-8 decoding errors. Focused Ruff
and mypy passed. Native Windows/macOS and full P1–P4 remain open.

### Goal Work report execution and remaining volume

At `1fd53d799`, interactive Task inspection, repair and review call
[HarnessWork's final inventory report](../../../../src/loushang/harnesswork/integrations/session_goal.py)
and Repository Goal inspection and repair call its workspace change report.
The first executor publishes evidence on a failed delegate step before
propagating that error. The second checks the admitted workspace before the
delegate and publishes only after success. Both retain the original cancellation
authority. Coding supplies the existing inventory operation, repository target
groups and evidence publisher. Constructors, state attributes and the historic
execute and settlement callables still resolve at their original locations.

Against fixed main, 144 Linux comparisons matched on returned results, raised
exceptions and their identity, observed callback order, publication payloads
and cancellation settlement. They covered intermediate and final steps, absent
and failing delegates, cancellation, read errors, inventory drift, publication
failure and both forms of target selection. Eight serialized callable references
were byte-identical. Relative to batch base `52108239b`, Coding added 17 and
removed 35 lines including the retained adapters. HarnessWork added 38, Harness
itself added zero and all production roots grew by 20 to 676,777. Coding
attribution is 56,821 directory lines plus 1,006 outside, or 57,827.

A source census on this revision gives an upper limit for a strategy that only
moves function bodies. Across 461 Coding files, the union of the line spans of
statements inside function bodies (excluding a leading docstring) is 19,817.
Even if every such span exited, and the existing external attribution stayed
fixed, 38,010 attributed lines would remain. A further 23,010 would have to
exit elsewhere. Package alone has 16,219 lines, of which 4,064 are import
statements and 2,385 lie in function-body spans. These categories overlap.
Neither figure proves any individual import or declaration can be dropped.

For the next large candidate, compare ordinary-session construction, plugin
publication and cleanup with the existing Harness Session construction and
catalog guards. Count the old execution, adapters, declarations and imports
that the same production switch would retire. Assess the historical imports
and populated rollback fixtures before counting a facade removal. Keep the
existing target and record a contract-specific cost if no sufficiently large
group can retire. Full P1–P4 and native platform acceptance remain open.

The branch diff from fixed main through `1fd53d799` gives a second selection
signal. Composition removed 1,151 lines and added 519 (net 632 retired);
Session removed 198 and added 117 (net 81). Package removed 11 and added
five (net six) despite its 16,219-line size. The 938-line ordinary
`_create_agent_session` and 327-line `AgentSession.__init__` span 1,265
lines combined; this is a review surface. Existing calls already enter
`prepare_startup_choice`, `hold_catalog_workspace`, `guard_startup` and
the product construction binding. A deletion estimate must exclude those
delegations and the Coding admission and capability profiles they carry.

### Package attribution after tracing ordinary startup and history V2

At `1a5930338`, ordinary Session bootstrap enters
[the Coding Worker binding](../../../../src/loushang/coding/package/product_worker_session_composition.py),
which calls Harness Session's existing `_WorkerSessionComposition.prepare_ordinary`.
For POSIX retention the Coding entry supplies `HistoryProofBindings`; the
[Harness Package Product review](../../../../src/loushang/harness/package_product/_linux_worker_history.py)
acquires runtime quiescence and the GC snapshot guard. Staging, owner commit
and retirement already use the same configured POSIX cutover object. The
Coding-specific source selection, first-party plugin list, policy revisions
and persisted Session-scope digest domain are distinct inputs.

Of 188 Package Python files (16,219 physical lines), 110 with `worker` in
their filename account for 7,588 lines. The 15 files named
`product_worker_*_v2.py` contain 698 lines including 195 import lines and
37 lines in function-body statement spans; ten define no functions. Module
construction, class declarations and decorators can still have effects.
Static imports within these 15 reach seven other Package modules, and six
Package modules outside the group import back into it. In particular opt-in,
receipt and start-gate semantic bases reference their concrete record types.
A cutover validates the exact type of the semantic base and preview.

Two leaves, the activation and supervisor semantic bases, import no other
Coding Package module directly. On this revision a trusted local class
reference round-trip resolved both `CodingWorkerActivationSemanticBaseV2`
and `CodingWorkerSupervisorKeyBaseV2` through the historical flat
`loushang.coding.package_product_worker_*` names to the original objects.
This identifies a concrete compatibility boundary for a whole-family change.
It provides no requirement to keep all current files or imports. A proposed
replacement needs one authoritative record family, a one-way dependency from
the product, matching populated V1/V2 bytes and error/rollback evidence.
The 698 physical lines are a review scope, with no new reduction credited.

### POSIX Worker journal opening for launches and recovery

At `3857494b8`, the Coding Supervisor entry used by payload and recovery calls
`PosixProductSupervisorJournal.open_current`. The Harness Package Product
component checks the owner type and current GC authority before binding the
existing rooted Supervisor. For a Start Gate append, Coding supplies candidate
admission and the concrete record family. The same component opens the gate
and its C5 activation journal against the selected Product root. The existing
Worker stores retain their locking, replay, append and failure handling.
All five journals obtain the retained reader through the existing lazy
snapshot reader. Opening the gate and Supervisor modules can still occur
before importing Linux retention proof or native release.

Relative to `2b92ea99a`, six Coding files dropped 63 lines and added 24,
including the product bindings and the retained callable entry. The old
Coding gate constructor, gate-to-C5 journal lookup, Supervisor constructor
and Supervisor opener's authority check exited. Five separate local imports
of the V2 reader now share the snapshot lookup. Harness added 73 lines for
Product-bound opening over the existing stores. Across the four production
roots this batch added 34 lines. Package has 16,180 physical Python lines.
Coding has 56,782 directory lines plus the previously attributed 1,006
outside, or 57,788. Reduction from fixed main is 1,679.

The same 43 Linux cases ran on fixed main and on the candidate. Both had
41 passes and two failures against historical access traces. When scope
changes after construction, both revisions also read the store identity
before rejecting, while the old gate and Supervisor fixtures expect only
the scope read. Exceptions, guard release and the other projected fields
matched those fixtures. Coverage included five-stream V2 routing, snapshot
and checkpoint, partial stage and rollback, owner commit, reopening and
Supervisor cleanup debt. Six public signatures and serialized class or
function references matched fixed main byte-for-byte for the pickle
references. Three constructor refusals matched, including simulated
non-POSIX Supervisor access. Focused Ruff and repository-mode mypy passed
on all seven changed sources. This batch has Linux execution evidence only.

### POSIX Worker history evidence and Store base Session compilation

At `5233d195e`, both the public five-stream snapshot entry and the retention
review call `PosixProductWorkerSnapshots.capture_product`. The V1 cutover
preflight uses the same object's `read_product_histories`. The object checks
the Product before using the existing Worker snapshot reader, pinned root and
GC authority. The duplicate access construction in Coding and in the retention
bindings has exited. Checkpoints and retained readers still use the original
five journal formats. Importing the snapshot module on both revisions left
native release, retention preflight and the concrete V2 reader unloaded.

The POSIX retention proof and the Windows recovery inventory obtain the
Worker backup observation from `ProductBackupTopology.observe_worker_backup_absence`.
The topology owner reads the selected Product revision under the caller's
authority, refuses to attest absence when the Product admits a Worker backup
writer, and creates the evidence for that attempt. Coding supplies its supported
backup kinds, revision domain and public record type. Worker history owns the
Windows receipt and launch reference fields used by its existing projection.

For ordinary Store startup and preview, the Coding entry still selects Tool
and Plugin policy. `StoreBaseSessionCompilation.from_selected_store` now calls
the existing `ProductBasePluginPolicy.compile_store_resources` and constructs the
complete selected base. The old tuple unpacking and second assembly in Coding
have exited. Catalog validates the owner set and projects captured bodies through
the selected Package evidence. The external-only selection uses its original
public record over the Catalog fields. The standalone workspace route and the
combined Plugin route construct the base Session through
`ProductWorkspaceBaseSession`. In the combined route the Plugin preparation
still owns cleanup until the combined public result has been constructed.
The base and Capability Session share the same Session inputs.

| Change since `afe6255c4` | Coding added / removed | Harness added / removed | Four production roots, net |
| --- | ---: | ---: | ---: |
| Worker snapshot, backup evidence and record bindings | 35 / 56 | 106 / 22 | +63 |
| Selected Store compilation and workspace binding | 38 / 102 | 137 / 1 | +72 |
| Total | 73 / 158 | 243 / 23 | +135 |

Compatibility is included in the totals. The three public POSIX snapshot
functions occupy 18 lines including declarations and docstrings. Restoring
the two exported journal base types added six lines. Coding retains the
selected-resource methods at their historical module paths, with its own
read budget and error contract. Existing journal replay, publication and
retirement were already in Harness before this batch.

The same 29 POSIX tests passed on fixed main and the candidate across
preflight, checkpoint, stage, commit, reopen, rollback and retirement. These
include interrupted publication, partial deletion and refusal to commit a
changed source. Thirteen canonical wire values matched byte for byte across
revisions, including the five stream cutovers, five semantic bases, anchor,
owner index and deletion ledger. A populated preparation bundle and seven
public callable references produced identical protocol-4 pickle bytes and
loaded in both directions. The Windows attempt reference and backup evidence
also matched for reflected fields, signatures, populated pickles and rollback.
Twenty-four Windows recovery and reference cases and 14 frozen backup topology
comparisons passed on both revisions on Linux. The C54 one-way dependency
check passed on the candidate. Fixed main still has a direct Windows inventory
import of the retention fields outside the list accepted by that check.

Four public Store records matched field order, signatures, slots, comparison
and representation flags, and loaded from both revisions' populated pickle
fixtures. The fixture uses empty Resource admissions. Actual Store inputs are
exercised separately through ordinary Session, preview and disabled-base
external resource entrypoints. A comparison through the public combined
workspace binding injected rejection, cancellation, final result failure and
cleanup failure. Both revisions kept the same close ordering and transferred
the inputs only on success. The existing Product cleanup failure tests on both
revisions also retained the runtime lease until retry.

Package has 16,159 physical Python lines. Coding has 56,697 directory lines and
1,006 previously attributed external lines, or 57,703 in total. Since fixed main
`5d88cb405` the attributed reduction is 1,764. Harness has 422,643 lines, and
the four production roots have 676,946. The gap to the 15,000-line target is
42,703. Native Windows evidence and end-to-end P1–P4 acceptance remain open.

The ten Store startup and preview cases include ordinary base plus LSP and
Arch, base-disabled external resources, missing-manifest refusal and preview
failures after selection. The fixed-main run required an isolated editable
installation. Two earlier baseline attempts exposed a different checkout's
installed distribution and correctly refused both host-backed Plugin cases.
The isolated environment resolved the required definition file to fixed main.

The RCP2 shadow-import and RCP4 assembly-import inventory assertions failed
on fixed main and on the migration branch. The reported importer lists are
not identical across the cumulative branch. For each of the 14 production
files changed since `afe6255c4`, a direct AST comparison of the Catalog
module paths and the Session composition assembly module path used by those
two assertions found the same import sets before and after this batch.

### Ordinary Worker selection and configured Package compilation

Against fixed main `5d88cb405`, ordinary Session startup still selects the
Worker only on explicit Product request. At `9acbe3988`, the Session selects
the existing POSIX or Windows pending-input binding. That binding supplies
the receipt factory, exact receipt-owner type, base-policy type, Resume
settlement type and deferred preparation method for the same attempt. Coding
previously supplied those authorities a second time. The native receipt
implementations, ledger formats and deferred graph release are reused. The
old platform tuple type remains importable.

At `8216a032e`, a loader receipt entering
`build_coding_initial_resource_catalog_adapter` reaches
`CatalogPackageCompiler.compile` through `bind_product_catalog_receipt`.
Session prepares the package plan, returns early for an empty selection,
finalizes the plan and compiles it at the original evaluation time. Ordinary
startup and refresh use the same compiler to merge configured resources and
finalize the base selection. The Product still supplies trust and source
policy, errors and its base Session constructor. Two private synchronous
execution bodies have exited Coding, `_compile_package_composition` and
`_bind_base_catalog_plan` (19 and 8 physical lines on the batch parent).

| Change since `f7e875b97` | Coding net lines | Harness net lines | Four production roots, net |
| --- | ---: | ---: | ---: |
| Ordinary Worker selection | −8 | +3 | −5 |
| Configured Package compiler and base handoff | −42 | +71 | +29 |
| Total | −50 | +74 | +24 |

The ordinary Worker entry and three Catalog plan/selection adapters occupy
66 physical lines including signatures and docstrings, down from 97. They
are included in the totals. The four roots now contain 676,970 lines, Harness
422,717, and the Coding directory 56,647. Including 1,006 previously
identified external lines gives 57,653 attributed to Coding, down 1,814 from
fixed main. Package has 16,151 lines. The gap to 15,000 is 42,653.

On fixed main and the candidate, 80 frozen Worker graph/receipt-ordering
cases and two existing Session rejection cases passed. Another 14 controlled
comparisons at the ordinary Worker entry exercised both platforms' factory
identities, ordinary and Resume graph handoff, foreign scope, denied receipt,
launch-plan cancellation, pending failure and final composition failure. The
controlled ports record call order and do not start a native process. All
17 selected Catalog tests passed on both revisions, including configured
package admissions, single finalization/compilation, refresh cancellation,
preflight rejection and restoring the previous generation after publication
failure. Ten Worker and Catalog callable signatures matched, and their
protocol-4 references matched byte for byte and loaded in both directions.
Native Worker runs and full P1–P4 acceptance are still open.

The existing RCP2/RCP4 architecture file reported six passes and the same
four import-inventory failures on fixed main and the candidate (assertions
at lines 181, 244, 270 and 323). Between the batch parent and candidate,
all six changed production modules kept the same sets of Resource Catalog
module paths and Session composition assembly module paths. Ruff passed on
those six files. Focused mypy with dependency diagnostics suppressed passed
on both revisions. Unrestricted dependency traversal for the three Worker
files reported 255 errors on fixed main and 248 on the candidate.

### Windows private-data restore and SDK command scopes

On fixed main `5d88cb405`, the Windows private-data CLI submits an accepted
plan to `CodingWindowsArchBackupCandidateClientV1.restore`. The SDK checks
the Installation, opens a fenced Product, admits the backup writer, and
constructs a restore owner. Coding then checks the plan and root, constructs
the journal, enters the transaction, executes the restore and constructs the
public result before leaving the transaction.

At `19f0fee34` the same restore owner calls
[WindowsPrivateRestoreTransaction.restore_from_plan](../../../../src/loushang/harness/plugin_management/_private_data_restore_windows.py).
Harness checks the submitted type and installation root before acquiring the
journal. It holds the transaction through result construction. Explicit
confirmation uses the same journal factory and its existing confirmation
procedure. At `b8ba5a8bd` the SDK's ten writable-Product operations and
three read-only operations enter
[the Harness private-data custody component](../../../../src/loushang/harness/package_product/_private_data_custody.py).
It owns the scope through admission, command execution and release. Writer
commands targeting a narrower owner still enter the original backup authority
first. Read-only commands reopen the existing observation authority and check
the backup kind inside its scope. Coding supplies the selected native route,
Arch record types, admissible backup kind and concrete command owners.

| Change from `46cbae311` | Coding | Harness | Four production roots |
| --- | ---: | ---: | ---: |
| Restore and confirmation | −4 | +22 | +18 |
| SDK read and write scopes | −10 | +34 | +24 |
| Total | −14 | +56 | +42 |

The replaced Coding execution bodies were `restore`, `confirm`, `_owner`
and `_read_owner` on the restore owner and Windows candidate client. Those
four methods occupied 62 physical lines on the parent, including signatures,
decorators and docstrings. Their current adapters and the deferred
`_transaction` factory occupy 43. Both figures are included in the source
totals. The transaction engine, journal format and native IO were already
shared. This change removed the two nested scopes from product execution
and retired zero duplicate filesystem or journal engines.

The Coding directory contains 56,633 Python lines. Including the existing
1,006 externally attributed lines gives 57,639, down 1,828 from fixed main.
Package has 16,137 lines, down 88 from fixed main. Harness has 422,773 lines
and the four production roots have 677,012. The remaining gap is 42,639.

On fixed main and the candidate, the existing restore effects, transaction
and Windows CLI checks passed (59), as did deletion, expiry and the two
import-boundary/acyclicity checks (43). The
[repeatable SDK scope probe](../../../../tests/coding/probe_windows_private_data_sdk_scope.py)
also passed on both (seven cases). A successful SDK restore closed the
transaction, checked the workspace and closed the application. On execution
cancellation it closed the transaction and application and propagated the
cancellation. A foreign plan opened no Product. An additional local
comparison matched 75 combinations of five SDK entries and fifteen fault
settings, including faults outside the selected path. Twenty public callable
signatures and their serialized references matched fixed main.
The populated restore plan and outcome reopened in both directions.
Ruff and focused mypy passed for the changed production files. The native
Windows ACL, no-replace rename and process-reopen routes and full P1–P4
acceptance remain open. The probes used portable handles or controlled ports.

### Resume writer admission and native effect parents

Embedded and Hosted first input both reach
[prepare_coding_resume_continuation](../../../../src/loushang/coding/resume/continuation.py).
On fixed main `5d88cb405` this function chose the V1 or V2 writer, checked
the selected Worker, bound native parents, negotiated the journals, checked
the plan and separately chose the required capabilities when opening the
writer. At `fd823c30f` [Harness Session](../../../../src/loushang/harness/session/_resume_continuation.py)
owns that sequence. It returns the accepted parents, owner IDs and writer
capabilities together. An empty V2 owner set still requires the V2 writer.
V1 requests no V2 capability. Product selection and construction policy
remain in Coding.

The [Transcript codec](../../../../src/loushang/harness/transcript/_resume_records.py)
now selects the exact writer for admission and for committing the intent.
[Resume effects](../../../../src/loushang/harness/resume_effects.py) checks the
frozen owner membership and derives the causal parent used by native Plugin
and Worker journals. Coding retains its record classes, digest domain, wire
limits, selected plugin parent class and application admission policy. The
existing Session continuation owns commit, publication and failed-candidate
cleanup on both revisions.

Against `5e1558b7d`, Coding Resume lost 60 net lines. Harness gained 117
and the four production roots gained 57. The shared writer lookup replaces
two independent exact-version decisions. The old preflight branch, frozen
membership checks and parent construction have exited Coding. The two
historical V2 negotiation helpers and the public parent method now take
16 lines including signatures and docstrings, down from 45. These adapters
are included in the totals. The five touched production files passed Ruff
and focused mypy with imported dependency diagnostics suppressed.

The fixed-main and candidate SDK probes matched on 18 admission scenarios.
An unsupported subclass failed before Product selection, a refused subject
and cancellation opened no writer, and an unsupported V2 writer took
precedence over a stale plan. The populated V2 intent, owner and parent had
identical protocol-4 bytes, wire document and digests on both revisions.
Both revisions decoded each other's populated records. Nine callable
references and signatures, including the historical V2 helpers, matched.
The same five existing Resume continuation, activation-record and effect
test modules passed all 76 cases on both fixed main and the candidate on
Linux. The candidate also passed the existing checks for core-to-product
imports and cycles within Harness. Native platform and full P1–P4
acceptance remain open.

#### Coding component snapshot at fd823c30f

The fixed-main Coding directory has 58,232 Python lines and 1,235 previously
attributed lines outside it. The candidate has 56,573 and 1,006 respectively.
Coding attribution fell from 59,467 to 57,579. The remaining gap to 15,000
is 42,579. Harness has 422,890 production lines and the four roots have
677,069. This is a migration-branch snapshot.

The workspace package metrics script counted physical Python lines and
distinct explicit imports within Coding at depth one. Each subcomponent
includes its descendants. The root row contains only files directly under
Coding. All 27 components have the same in-degree and out-degree as on
fixed main, with 110 directed edges on each revision.
At depth one across `loushang`, the whole Coding subtree has an in-degree
of 0 and an out-degree of 15 on the candidate. The root row below measures
imports among components within Coding.

| Component | Python lines | Change from fixed main | In-degree | Out-degree |
| --- | ---: | ---: | ---: | ---: |
| package | 16,137 | -88 | 12 | 7 |
| hosted | 6,983 | -70 | 1 | 10 |
| composition | 6,173 | -706 | 13 | 14 |
| adapters | 4,922 | -200 | 4 | 3 |
| lsp | 4,603 | -207 | 6 | 2 |
| cli | 3,900 | 0 | 2 | 16 |
| session | 2,261 | -81 | 9 | 10 |
| resume | 2,233 | -186 | 6 | 5 |
| plugin_manager | 2,054 | 0 | 5 | 5 |
| ui | 1,814 | 0 | 3 | 7 |
| arch | 877 | 0 | 4 | 2 |
| resources | 815 | -22 | 6 | 5 |
| interaction | 738 | -38 | 4 | 4 |
| runtime | 468 | -24 | 6 | 4 |
| compaction | 440 | 0 | 1 | 0 |
| authoring | 427 | -37 | 0 | 6 |
| Coding root | 374 | 0 | 8 | 3 |
| presentation | 256 | 0 | 2 | 2 |
| diagnostics | 233 | 0 | 3 | 1 |
| control | 172 | 0 | 5 | 0 |
| prompt | 132 | 0 | 3 | 0 |
| workspace | 131 | 0 | 2 | 0 |
| _compat | 122 | 0 | 1 | 0 |
| _plugins | 104 | 0 | 1 | 2 |
| workflow | 82 | 0 | 1 | 1 |
| domain | 72 | 0 | 2 | 1 |
| platform | 50 | 0 | 0 | 0 |

### Selected Worker symbol query at 4fa43f860

Ordinary Coding startup selects a Worker and asks Harness Session to prepare
the corresponding turn Tool. Session checks the selected activation receipt
and rejects an existing registration for the Tool's exact name before
constructing the Session. The existing registration lease stages the definition,
activates it with the prepared graph, and retires it with the Session.
Harness owns the Tool's binding, invocation, and Model Call preparation
before consuming the selected Worker facet. The explicit operator query
uses the existing Harness Session transaction to check the native owner and
symbol, then reads the transcript and acquires the admitted Product runtime.
Coding retains the Worker selection policy, the symbol validator and facet
contract, the public class and method names, and the Tool's Product name and
description.

Against `7a5d76ec6`, Coding removed 62 lines and added 37. The three
historical Tool methods have one forwarding statement each. Package fell
from 16,137 to 16,109, Composition gained two, and Session gained one.
Harness added 118 lines and removed three, for +115. The four production
roots grew by 90 lines. This removes the original query admission and
Tool execution bodies from Coding. It retires no duplicate journal or
Worker launch executor.

The Coding directory now measures 56,548 lines. Another 1,006 identified
outside the directory give 57,554 lines attributed to Coding, 1,913 below
fixed main and 42,554 above the target. Harness has 423,005 lines and the
four production roots have 677,159.

The fixed-main and candidate public entry probes produced the same Tool
definition, bound and unbound results, duplicate bind rejection, propagated
denial and cancellation, and operator admission errors. The unbound Tool
carrying its selected Plugin ID and the five callable references had
identical protocol-4 bytes and loaded in both directions. Ruff and focused
mypy passed on all six changed production modules. The Coding component
scan still has 110 directed edges.

The isolated Tool and startup comparison covered 19 passing tests on the
batch base and the same 19 on the candidate during implementation. The
candidate also passed two architecture checks. The final production commit
passed six focused cases for the Tool, extension and peer registration,
early Worker refusal, and the two architecture boundaries. These local
routes used the existing host-runtime skip selector.

The existing native Linux public Session case ran outside the sandbox on
fixed main and the candidate. Both passed the assertions for real Worker
query execution, V2 history publication and retirement, and querying a
fresh Session after the cutover. Both subsequently hit the same 90-second
deadline in the first independent crash child. Each child had reported
imports, transcript creation and Session creation. The original deadline
was used. Native crash settlement and P1–P4 acceptance remain open.

### SDK compatibility imports at 395ec356e

The first Coding component import reaches the original deferred hook on the
Coding facade. It registers the frozen Product routes with
[Harness SDK](../../../../src/loushang/harness/sdk_surface.py).
Harness selects the original implementation finder, preserves its loader
and module specification, and resolves the historical Python identities
used by pickle. It also owns registration of the compatibility finder.
The Coding hook still defers registration until the first component import.
Coding supplies the historical path table and the names whose serialized
identities must be retained.

Against `779763cd2`, Coding removed 155 lines and added nine, for −146.
Harness added 188 and removed one, for +187. The four production roots
grew by 41 lines. The two test lines allow the Harness SDK implementation
in the existing isolated product import probe. No duplicate loader was
removed. The production switch retires the original Coding finder, two
loaders and callable identity restoration implementation.

The package metrics script counted 228 lines at the Coding root and
56,402 in the Coding directory. With the 1,006 externally attributed
lines the total is 57,408, down 2,059 from fixed main and 42,408 over the
target. Harness has 423,192 lines. The four production roots have
677,200 lines. Coding still has 110 internal static dependency edges.

The original loader and the candidate were each exercised in fresh
interpreters with both orders of importing the historical and implementation
names. All 303 resolvable aliases returned their implementation module with
its original specification. The existing missing private Work observation
alias failed on both. In each order, 948 class and function observations had
identical serialized references and each reference restored the same object.
The scoped Ruff and mypy checks passed.

The first parallel local runs ended with 25 passes and five child-process
timeouts on fixed main, and 48 passes and three child-process timeouts on
the candidate. The candidate run also included the Harness SDK, Worker
history and architecture probes. Its lazy facade cases passed, including
the custom implementation finder and error propagation checks.
All three candidate cases and all five fixed-main cases passed when run
serially with their original deadlines. These checks cover local Python
imports and serialization. Full P1–P4 and native platform acceptance
remain open.

### Standalone private-data command dispatch at 2ade439fb

The `loushang-plugin-private-data` entry now enters
[Harness Package CLI](../../../../src/loushang/harness/cli/package_lifecycle.py)
to parse arguments, check platform and Installation admission in order,
resolve the workspace, and route existing read and write clients. The
Windows candidate route then uses the same Harness restore, confirmation,
expiry and deletion executors as before. Coding supplies platform
eligibility, the Arch Plugin ID, record decoders, concrete clients and
operator policy. The Linux mutation binding supplies the existing scoped
Product and its domain owners. The command does not add a journal or
change the native read and write scopes.

Against `ce2942025`, Coding removed 83 lines and added 40, for −43.
The old parser and platform routing body in `main` and the Windows
subcommand dispatcher exited. Their adapters are included in the Coding
subtotal. Harness gained 156 lines and the four production roots gained
113 lines. The new portion of Harness contains the command dispatcher
and typed client inputs. The existing IO, journal and output functions
are reused.

The Coding CLI now has 3,857 lines. The directory contains 56,359
lines and 110 internal static dependency edges. The 1,006 externally
attributed lines give 57,365 Coding lines, down 2,102 from fixed main
and 42,365 above the target. Harness has 423,348 lines and the four
production roots have 677,313.

The fixed-main and candidate command entries matched in 280 controlled
comparisons. All 13 commands had a successful case on each platform
route. The comparison covered refusal before opening, injected failures,
changed plan fingerprints and missing command documents. It compared
exit codes, output records, call order and POSIX Product scope release.
The supplied Windows client used controlled ports. Ruff and scoped mypy
passed on both changed modules.

The same 17 existing CLI, SDK and Windows client tests passed on fixed
main and the candidate. They include real POSIX archive retention, delete
confirmation, restore, independent confirmation, expiry and replay, plus
refusal when an existing lock or journal is incomplete. The candidate
also passed the two existing architecture checks for core-to-product
imports and Harness internal cycles. Native Windows acceptance and full
P1–P4 remain open.

### Deferred Capability startup at 8ce55353b

Ordinary and reopened Coding Sessions hand the selected LSP profile to
[Harness Session startup](../../../../src/loushang/harness/session/bootstrap_construction.py).
That owner transfers the management cleanup handle to the existing deferred
generation, checks the Store selection when applicable, and installs the
original dormant slot. On first demand it acquires the preparation root,
reopens the selected capability evidence, prepares the Plugin, and binds the
unpublished generation to the original workspace. The existing deferred
generation owns staging, publication and retirement. The startup owner
cleans up an assembly that fails before the generation takes custody.
Coding supplies the LSP configuration, storage names, Tool names, and the
fenced or managed Product compiler.

The separate Harness deferred binding entry and Coding's workspace assembly
closure have exited. The existing preparation-root custody, selection recheck
and deferred generation install are reused. Against `f382bf61d`, Coding
removed 24 lines and added nine, for −15. Harness removed 38 lines and added
76, for +38. The four production roots gained 23 lines. No journal, Provider
or lifecycle executor was duplicated.

The package metrics script counted 6,160 Composition lines, with in-degree
13 and out-degree 14. Coding's 56,344 directory lines and 1,006 externally
attributed lines give 57,350, down 2,117 from fixed main and 42,350 above
the target. Harness has 423,386 lines and the four production roots have
677,336. Coding still has 110 internal static dependency edges.

With each checkout's own editable distribution, all ten existing Linux
cases passed on fixed main and on the candidate. They exercise real deferred
Tool activation, reopened dormant sessions, revocation, registration failure
and retryable cleanup. The candidate also passed two architecture checks.
The shared virtual environment initially reported another checkout's
distribution, so the two runs used separate editable metadata with the
same local interpreter and managed pytest wrapper. The old and new binding
matched in 120 controlled comparisons of installation, selection recheck,
cancellation and partial-root cleanup. Ruff and scoped mypy passed. Native
platform and full P1–P4 acceptance remain open.

### Standalone Package GC lifecycle at 17de6fd82

The installed `loushang-package-gc` entry now hands the complete command to
[Harness Package GC](../../../../src/loushang/harness/cli/package_gc.py).
The existing operator parses the arguments, checks the native route before
resolving the workspace, opens the fenced application, binds the platform's
Worker history proof, dispatches the command, and closes the application
before emitting the result. Coding supplies the Windows candidate admission,
the Product opener, the two history bindings, and the durable repair identity.
The ten subcommands still use the original GC owner, journals and repair flow.

Against `015fdee22`, Coding removed 49 lines of the old entry and imports and
inserted 18 lines, including the Product adapter. Harness added a net 49
lines. Total production grew by 18 lines. The package metrics script reports
3,826 lines in Coding CLI and 56,313 in the Coding directory, with 110
internal dependency edges. The 1,006 attributed lines outside the directory
give 57,319 lines, down 2,148 from fixed main and 42,319 above the target.
Harness has 423,086 Python lines, or 423,435 when its three transcript
export templates are included in the production count.

All 150 controlled comparisons between fixed main and the candidate matched
on exit status, output and call order. They covered every subcommand on both
admitted platform routes, help, parser failures, platform and workspace
refusals, opening and history failures, cancellation, and close failures.
The same two installed GC cases passed on both checkouts on Linux. The
tests exercise an actual Package root deletion and replay plus dependency
debt review, refusal, repair, and replay. The candidate also passed the two
import-boundary checks, scoped Ruff and mypy. Native Windows execution and
full P1–P4 acceptance remain open.

### Installed Continuity definition and activation approval at f75eca9a1

The public configured Continuity startup reaches
[Harness Session Plugin Lifecycle](../../../../src/loushang/harness/session/plugin_lifecycle/_continuity_installed_plugins.py)
after reopening exact Package revisions. Harness uses the same Product
policy for the definition and activation steps. It verifies the proposed
subject against the selected scope, source evidence and authority ceiling
before reading the approval clock. The definition issuer uses the existing
execution decision journal. Activation still reuses an available current
decision or issues through the original activation journal and host. Coding
supplies the revisions, scope, trust classification, ceiling, authority and
error factory.

The original Coding definition issuer, two subject validators and approval
clock reader exited. Against `3779aba10`, Coding removed 120 lines and
inserted 28, for a net reduction of 92. The 28 include the Product policy
and its adapter. Harness added a net 106 lines and production grew by 14.
The journal issuance and activation decision reuse come from existing
Harness owners.

The component script counted 6,068 Composition lines and 56,221 directory
lines, with 110 Coding dependency edges. The 1,006 attributed lines outside
the directory give 57,227 lines, down 2,240 from fixed main and 42,227 above
the target.

The same 30 configured startup cases passed on fixed main and the
candidate on Linux, including an installed Plugin, restart, old revision
replay, rejection before Plugin evaluation, and explicit retry after
failure. In 35 controlled comparisons the return values, errors, clock
ordering and definition issuance inputs matched. The candidate also passed
the two import-boundary checks, scoped Ruff and mypy. Native platform and
full P1–P4 acceptance remain open.

### Native Worker probe attempt at 1b1bd7f18

The installed `loushang apphost canary run` enters
[Harness Worker attempt lifecycle](../../../../src/loushang/harness/worker/_product_attempt_lifecycle.py)
after Coding admits its ephemeral AppHost candidate. Harness issues the
attempt's receipt, enters the existing bounded process probe, owns readiness
and failure state, and settles probe cleanup on close. The shared Hosting
probe still holds the process lease and host. AppHost still settles the
ephemeral Session and its composition. Coding supplies its admission
policy, protocol identity and typed status and error projections.

Against `9320c60b2`, Coding removed 120 lines from its attempt owner and
imports and inserted 18 lines of Product binding, for a net reduction of
102. Harness added 118 lines and production grew by 16. The original
receipt and process probe implementations are reused. The component script
counted 6,881 Hosted lines and 56,119 directory lines, with 110 Coding
dependency edges. Including the 1,006 lines attributed outside the directory
gives 57,125, down 2,342 from fixed main and 42,125 above the target.

The same 17 canary and control cases passed on fixed main and the candidate,
including the installed command on the native Linux process-group backend,
rollback linearization, cancellation and process close, and preservation of
user Session roots. Each checkout used its own editable installation and
interpreter for the minimal-environment child. Sixteen additional controlled
comparisons matched exact receipt and attempt fingerprints, readiness,
protocol and Hosting errors, cancellation propagation and close retries.
The candidate also passed two import-boundary checks, scoped Ruff and mypy.
Native Windows execution and full P1–P4 acceptance remain open.

### Detached Hosted Resume planning at 78150eb1d

The Hosted Session factory starts planning when it takes a detached history
source. The [Harness Session planning owner](../../../../src/loushang/harness/session/agent_product_runtime.py)
now holds the optional planning slot. It rechecks the source around workspace
model loading, starts background work through the existing slot, checks
fresh foreground inputs before promoting its result, and closes the slot on
promotion or Session shutdown. A failed close leaves the original slot
available for the close retry. Coding retains its model loader, source and
policy reads, planning configuration, and the requirement for an activatable
Plan. Input activation and detached model changes reach the owner through
the same Hosted current-plan entry.

Against `10b216d3c`, Coding removed 27 lines and added 19, for a net
reduction of eight. Harness added a net 56, and production grew by 48.
The existing Resource planning, promotion and waiter settlement remain the
execution path. The trial transfers of the Resume confirmation API and the
Embedded first-input coordinator were reverted after inspecting their
repository callers. Their source has zero net change in this batch.

The component script counted 6,873 Hosted lines and 56,111 Coding directory
lines, with 110 Coding dependency edges. The 1,006 attributed lines outside
the directory give 57,117, down 2,350 from fixed main and 42,117 above target.

The installed-source Linux comparison covered the Hosted first-input flow
and the detached model-selection flow. Both passed on the candidate. The
first-input flow passed on fixed main. The model-selection test first hit
its existing 60-second deadline on fixed main, then passed when rerun alone
with the same configuration and deadline. Eleven additional controlled
comparisons matched outcomes and call order, including source rejection,
cancellation, promotion failure and close retry. The candidate also passed
two import-boundary checks, scoped Ruff and mypy. Full P1–P4 and native
platform acceptance remain open.

### Canary control command and settled probe evidence at 62a0cbaa8

The installed `loushang apphost canary` entry dispatches its four operations
through the existing [private selection journal](../../../../src/loushang/harness/journal/_private_operations.py).
The Journal handles status and generation changes and keeps the admitted
snapshot locked until the run has settled. During a run, the existing
[Harness Worker attempt component](../../../../src/loushang/harness/worker/_product_attempt_lifecycle.py)
holds the bounded process probe and one produced attempt. It verifies the
backend's publication, exit and close observations before reporting readiness.
For failure it joins the attempt status to the cleanup outcome and selects
the original stable code. Coding supplies the candidate and Worker policy,
the protocol and control schemas, and the public report constructor.

Against `74d6d74da`, Coding removed 132 lines of control and observation
coordination and added 27 lines of Product binding and compatibility, for
a net reduction of 105. Harness gained 144 and production grew by 39.
The journal format, process probe, and AppHost attach and close operations
are reused. The component script counted 6,768 Hosted lines and 56,006
directory lines, with 110 internal Coding dependency edges. Including the
1,006 attributed lines outside the directory gives 57,012, down 2,455 from
fixed main and 42,012 above the target.

The same 17 canary and control cases passed on fixed main and the candidate
on Linux, including the installed native canary, rollback linearization,
cancellation cleanup, and preservation of user Session roots. Each checkout
used its own installation for the CLI and probe child. Twenty-one further
controlled comparisons matched reports and operation order for control
admission, release and failures, as well as observation rejection and the
precedence of cleanup and attempt errors. The candidate passed the two
import-boundary checks, scoped Ruff and mypy. Native Windows and full
P1–P4 acceptance remain open.

### POSIX private-data command scope at 20a347a6d

The installed `loushang-plugin-private-data` command previously acquired
the fenced Product in Coding and sequenced restore, backup expiration, and
deletion. Those actions now enter
[the Harness Package CLI](../../../../src/loushang/harness/cli/package_lifecycle.py).
The CLI holds the original Product fence while reading the submitted plan
and applying the selected operation. For deletion, it rechecks root GC
authority and binds the confirmation and deletion journals within the fence.
Coding supplies the Arch installation key, record bindings, policy values,
and concrete owners. The existing restore, expiration, and deletion engines
continue to apply the submitted operations.

Against `4bbcb0c48`, Coding removed 82 lines and added 25 lines of binding
and imports. Harness added 127 lines and production grew by 70. The batch
retires the Coding CLI's three coordinator bodies. It leaves the existing
filesystem and journal engines in place. The component script counted
3,769 CLI lines and 55,949 Coding directory lines. The 110 internal edges
matched fixed main. With the 1,006 externally attributed lines, the Coding
total is 56,955, down 2,512 from fixed main and 41,955 above the target.

Twenty-four controlled comparisons against the previous CLI matched the
result and operation order across the five commands, including stale
acceptance, input failure, GC refusal, and failure inside the Product fence.
Scoped Ruff and mypy passed. The installed Linux SDK-and-CLI replay
comparison below also covers these commands. Full P1–P4 remain open.

### POSIX private-data SDK scope at 8dbb5bec1

The installed CLI's backup access, restore confirmation, and confirmation
verification enter the same Coding SDK used by Python callers. The SDK
now submits its read and write operations through
[the Harness Package Product custody](../../../../src/loushang/harness/package_product/_private_data_custody.py).
It admits the original route, opens the original read-only owner or
fenced application, executes the operation, and runs workspace checks
and cleanup in the original order. Coding supplies the route admission,
workspace and installation binding, command owners, and records. The
status projection continues through the existing management reader.

Against `649fcd03c`, Coding removed 62 lines and added 45 lines of
binding and callback invocation. Harness added 32 lines and production
grew by 15. Ten SDK method bodies relinquished direct scope management.
The held Product and read-only epoch implementations are reused. The
component script counted 16,092 Package lines and 55,932 Coding directory
lines, with 110 internal dependency edges. With the 1,006 attributed
outside the directory, Coding totals 56,938 lines, down 2,529 from fixed
main and 41,938 above target.

The previous and current SDK matched all 12 inspected public method
signatures and 144 comparisons of result, error, and operation order,
including route refusal, workspace change, operation failure, and
cleanup failure. Scoped Ruff and mypy passed. Three existing installed-source
Linux cases passed on fixed main `5d88cb405` and the candidate. They covered
backup and deletion with CLI/SDK restore and expiry replay, rejection after
workspace replacement, and refusal to repair an incomplete epoch from
read-only SDK and CLI operations. Each checkout used its own CLI and child
process installation. Full P1–P4 remain open.

### Catalog startup and Worker query attachment at 177af9d3a

Ordinary Coding startup now passes the explicitly selected Worker identity
and factories to [Session Startup Custody](../../../../src/loushang/harness/session/bootstrap_construction.py).
That owner binds the Catalog workspace, checks for the required base and
runtime, stages the existing Worker compilation and optional query Tool,
and attaches the Tool after the Session adopts its runtime and finishes
product wiring. It retains the existing Catalog rollback and unpublished
Plugin cleanup. The public Coding query forwards to the prepared
[Harness Agent Product Session](../../../../src/loushang/harness/session/agent_product.py).
Coding supplies the receipt and Provider policy, error codes, and exact
Tool and Consumer. Its three Tool forwarding methods were removed.

Against `8368de00f`, Coding removed 67 lines and added 59, for a net
reduction of eight. Harness gained 39 and production grew by 31.
The existing Worker plan, native launch, registration and graph cleanup
remain the execution path. The component script counted 16,075 Package
lines, 55,924 Coding directory lines and 110 internal dependency edges.
The 1,006 externally attributed lines give 56,930, down 2,537 from fixed
main and 41,930 above target.

Five existing Session and Tool cases passed on fixed main `5d88cb405` and
the candidate. They exercised ordinary and minimal Catalog startup,
failed initial publication, and the selected Tool's query and CLI
admission. Another 112 controlled comparisons matched outcomes and order
for missing and selected Workers, Tool conflicts, cancellation,
construction rollback and finish failure. Scoped Ruff, mypy and two
import-boundary checks passed. This batch has portable Worker evidence.
Native Worker startup and the full P1–P4 acceptance remain open.

### Plugin management workspace binding at 144a762c0

The Coding management CLI and the SDK's management snapshot now call
[Harness CLI workspace binding](../../../../src/loushang/harness/cli/plugin_management.py).
It canonicalizes the directory, captures and checks its identity, selects
the original fenced, pre-fence or empty read route, and completes legacy
command publication in the existing startup scope. Coding supplies the
layout resolver, Source and policy, error codes, and compatibility writer.
The canonical path and layout comparison is shared by the Coding
management and backup SDK clients through the existing
[Harness Package Product layout](../../../../src/loushang/harness/package_product/_legacy_runtime.py).

Against `43168b14e`, Coding removed 113 production lines and added 40
lines of binding, for a net reduction of 73. Harness added 132 and
production grew by 59. The three Coding management owner bodies and
directory probe and check helpers exited. The original epoch,
management-ledger and lease implementations remain in use. The component
script counted 1,981 Plugin Manager lines, 16,075 Package lines, and
55,851 Coding directory lines with 110 internal dependency edges.
Including 1,006 lines attributed outside that directory gives 56,857
Coding lines, down 2,610 from fixed main and 41,857 above target.

The working-directory replacement test now injects the same swap and
restore through the Harness observer and the same read-binding port.
The legacy Coding observer used by the previous test was removed. The
fixed baseline and candidate passed the same 18 existing Linux cases for
legacy startup and Resume, management read/write and rollback, workspace
replacement, and unfenced SDK denial. Another 132 controlled comparisons
matched results and order across the three routes, expected identities,
failures and cancellation. Scoped Ruff, mypy and the candidate's Product
import-boundary check passed. Full P1–P4 remain open.

### Legacy Plugin startup and Session membership at 8d37d1f1c

Ordinary Coding Session startup, the management read/write entries and
Continuity share the same
[Harness Package Product startup binding](../../../../src/loushang/harness/package_product/_legacy_runtime.py).
That binding resolves the original startup lease, opens the existing
ledger assembler in its scope and releases only the registration acquired
by a failed open. Read-only opens keep the original no-acquisition
behavior. Coding supplies the layout, startup policy, deployed identifiers
and concrete ledger or port factories.

The existing [Harness Session membership owner](../../../../src/loushang/harness/session/plugin_lifecycle/_membership.py)
now constructs the returned Plugin Session lease while it still owns
acquisition rollback. The public Coding lifecycle supplies the nominal
lease class. The owner uses the original selected revision, family,
contribution list and process lease, and preserves release ordering
when construction fails.

Against `dee3b85ee`, Coding removed 36 lines and added 21 lines of
binding and compatibility. Harness gained 78 lines and production
grew by 63. The batch reuses the existing lease registry, ledger
assembler and Session family operation. The component script counted
1,966 Plugin Manager lines, 16,075 Package lines and 55,836 Coding
directory lines with 110 internal dependency edges. With the 1,006
externally attributed lines, the Coding total is 56,842, down 2,625
from fixed main and 41,842 above target.

The same 11 Linux cases passed on fixed main `5d88cb405` and the final
candidate. They cover old workspace startup and Resume, read-only
partial-tail refusal, Continuity registration, Session lease reuse, and
startup failure and orphan recovery. Seventy-five controlled comparisons
matched result and rollback order for owned and borrowed startup
registrations, read and command routing, cancellation and Session lease
construction. Scoped Ruff, mypy and two import-boundary checks passed.
Full P1–P4 remain open.

### Offline private-data deletion and backup expiry at 37f684c51

The existing Coding CLI and SDK still open the product-specific clients.
For Windows deletion, the client reaches the Coding deletion owner, which
supplies the Installation root resolver, confirmation owner and journal to
[the original Harness Windows deletion transaction](../../../../src/loushang/harness/plugin_management/_private_data_deletion_windows.py).
That transaction now checks the submitted command, resolves the root and
admits the confirmation authority before opening the journal for execution
or replay. Receipt lookup uses the original journal and its recorded
evidence. For Windows backup expiry, the Coding
client supplies the original journal to
[the Harness expiry transaction](../../../../src/loushang/harness/plugin_management/_private_data_expiry_windows.py).
Harness validates execution acceptance before opening it, and holds the
borrowed Restore transaction through confirmation or expiry and receipt
return. Coding supplies the record types and persisted identities.

The POSIX management command and the read-only SDK both preview deletion
through [the existing Installation roots owner](../../../../src/loushang/harness/package_product/_private_data_custody.py).
It resolves the target before acquiring the supplied offline fence and opens
the journal inside that fence. For expiry confirmation the
[existing POSIX expiry journal](../../../../src/loushang/harness/plugin_management/_private_data_expiry.py)
validates the current preview before opening the journal to record a separate
acceptance. The published record identities, archive effects and native
journal engines use their previous owners.

| Change from `f1b1ddeb3` | Physical lines |
| --- | ---: |
| Coding lines removed | 47 |
| Coding binding lines added | 41 |
| Coding net | −6 |
| Harness net | +87 |
| Production net | +81 |

The POSIX deletion-preview scope now has one implementation shared by two
entry points. The batch reuses the original Windows mutation and POSIX read
scopes. The component script counted 16,069 Package lines, 55,830 Coding
directory lines and 110 Coding dependency edges. With the 1,006 externally
attributed lines, Coding has 56,836 lines, down 2,631 from fixed main
`5d88cb405` and 41,836 above the target.
The local architecture method was `0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e`.

Seventy-seven controlled observations across seven public operations
matched fixed main, including results, exception precedence, cancellation,
and lease acquisition and release order. Their inspected public call
signatures and nominal method references also matched.

Eighteen focused cases passed on fixed main and on the candidate, including
portable Windows commands and recovery and three POSIX CLI and SDK
refusals preserving persisted state. The candidate passed 40 in total
with SDK-scope and frozen record and journal probes plus the Harness
acyclicity check. The additional POSIX full CLI runs were stopped after
both checkouts waited in the selector. The complete POSIX success
lifecycle, native Windows evidence and full P1–P4 remain open.

### Interactive Hosted Goal dispatch and observation at ecd482833

The explicitly selected Hosted execution port enters
[AppHost's Session control integration](../../../../src/loushang/apphost/integrations/session_control.py)
for status, creation, command submission, review and detached recovery.
The integration retains the same admitted binding. It checks current
authority around a create attempt, reobserves the original attachment
after a recoverable error, and projects the original transport error.
Coding supplies the live and detached binding types, the opt-in
predicate and its construction error.

The existing
[AppHost Goal attachment](../../../../src/loushang/apphost/integrations/_goal_commands.py)
owns the unattached status read. It observes the original journal through
settled IO and rechecks for a concurrent attachment on completion or on a
read failure. Coding supplies the original read-only journal reader and
its Session, model and tool admission. Command receipts and retries use
the same attached Goal and the existing command owner.

Against `0d75ebf9c`, 121 Coding lines exited and 23 lines of Product
binding and compatibility were added, for a net reduction of 98.
AppHost grew by 174 lines and production grew by 76. The historical
Coding class inherits the original entries from AppHost. Fixed main's
seven inspected signatures match and all five previously serialized
callable references reopen at the corresponding execution methods.
The only architecture inventory change removes the retired direct
AppService import from the Coding Goal module.

The component script counted 6,670 Hosted lines, 16,069 Package lines
and 55,732 Coding directory lines with 110 internal dependency edges.
With the 1,006 previously attributed external lines, Coding totals
56,738, down 2,729 from fixed main `5d88cb405` and 41,738 above the target.
Local architecture method revision was
`0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e`.

The same eight Linux Hosted cases passed on fixed main and the final
candidate. They cover the real-binding requirement, execution conflicts,
close retry, Review decisions, read-only recovery of a persisted Goal,
close during creation, client disconnect and cancellation, and two
construction cleanup failures. The candidate also passed five existing
architecture checks, scoped Ruff and mypy. Native-platform coverage and
full P1–P4 acceptance remain open.

### Offline Plugin management and Package repair entrypoints at 434f07466

The existing Coding SDK, TUI and RPC command clients select the Product
settings and actor policy and bind through
[Harness workspace management](../../../../src/loushang/harness/cli/plugin_management.py).
The read client captures the workspace before resolving the Product layout,
checks the expected directory identity and rechecks the constructed client.
Its typed snapshot validates the scope before opening the Product ports.
Its management snapshot holds the original workspace guard through route
binding, the query and result conversion. The command client resolves the
layout and checks for the Product fence before capturing the directory.
Harness rechecks the workspace around command port binding.

The installed CLI's Desired repair uses the same Harness integration to
authorize the fence, bind the workspace guard and replay through the
existing Desired command owner. Coding still supplies the actor, policy
revision and Product selection. The Package repair SDK now enters
[the established Package Product owner](../../../../src/loushang/harness/package_product/_application_runtime.py)
for both client admission and execution. Platform refusal, workspace
capture, layout resolution and installed-version loading preserve their
original order. Repair still uses the original fenced application and
releases its attempt or application through the existing close scopes.

Against `d23d5b920`, Coding removed 134 lines and added 57 lines of binding
and compatibility, a net reduction of 77. Harness gained 174 lines and
production grew by 97. The operations share the existing workspace
guard, management ports and Package repair runtime. The component script
counted 16,054 Package lines, 1,904 Plugin Manager lines and 55,655 Coding
directory lines with 110 dependency edges. Including the 1,006 previously
attributed external lines gives 56,661, down 2,806 from fixed main
`5d88cb405` and 41,661 above the target.
The local architecture method was `0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e`.

Eleven inspected public signatures and 75 controlled comparisons match
fixed main. The cases include distinct read and write admission order,
workspace replacement, invalid scope, unavailable platform, before and
after observation failures and original result encoding.

The same 14 Linux SDK and CLI tests passed on fixed main and the
candidate. They exercise exact Desired State revisions, pre-open and
post-open directory replacement, mutation refusal, recovered CLI and SDK
operations, stable terminal receipts, and Package repair cleanup after
unbound factory failure. The two existing Harness direction checks and
scoped Ruff and mypy passed. Platform refusal was exercised with a
controlled platform observation. Native Windows evidence and full P1–P4
acceptance remain open.

### Hosted Worker handoff and symbol query at 50773ff09

The admitted Coding Product factory used by AppHost and the explicit
Linux canary now enters
[the existing Harness Worker attempt owner](../../../../src/loushang/harness/worker/_product_attempt_lifecycle.py)
before reading the candidate. The owner settles prior cleanup debt,
checks the exact Product key, acquires and adopts the attempt, then
validates the receipt and recovery before start. It publishes the
same attempt and returns its settled binding. This preserves
cleanup and retry for a failed or cancelled unpublished attempt.
Coding supplies the nominal Product registration, expected Product id,
error type and frozen, non-owning profile projection. The existing G8
architecture guard follows the lifecycle source for its unchanged
custody assertions.

Both the explicitly selected Worker command and the ordinary Session
Tool now query through
[the Harness Worker facet consumer](../../../../src/loushang/harness/worker/facet_proxy.py).
The consumer checks the exact declared facet view and proxy, invokes it
while the original graph lease is current and checks the typed result.
Coding supplies its symbol rule, text decoder, peer policy and Tool
declaration. The ordinary route enters
[the shared Session query method](../../../../src/loushang/harness/session/agent_product.py)
directly through inheritance and prepares the same Session before
capturing the Consumer. Existing proxy revocation and grant validation
remain the effect authority.

Against `c1832afbe`, Coding removed 101 lines and added 27 Product binding
lines, reducing Coding by 74. Harness grew by 151 lines and production
grew by 77. Package has 16,041 lines, Hosted 6,613 and Coding Session
2,261. The component script counted 55,581 Coding directory lines and
110 internal dependency edges. The 1,006 previously attributed
external lines bring Coding to 56,587, down 2,880 from fixed main
`5d88cb405` and 41,587 above the target.
The local architecture method was `0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e`.

The same 20 G8 and canary cases passed on fixed main and on the handoff
candidate, including an explicit native Linux child, receipt rejection,
cancellation, compensation and close retry. The same 14 selected query,
Tool and original selection facts tests passed on fixed main and the
final candidate. Eleven existing architecture checks passed across the
two changes. Seven inspected signatures and old callable references
matched, along with eight controlled Consumer outcomes and the original
Session preparation order. Native Windows and the installed native
Worker symbol-entry route remain open, as does full P1–P4 acceptance.

### Offline Plugin private-data deletion at 16d7532e0

The installed `loushang-plugin-private-data` command reaches the
[Harness deletion owners](../../../../src/loushang/harness/package_product/_private_data_custody.py)
for confirmed execution and receipt lookup. The POSIX SDK preview still
opens the read-only fenced Product and evaluates the same bound deletion
journal. The Windows candidate client reaches the native deletion and
confirmation owners through the original dispatcher.
On POSIX, the owner validates the bound confirmation and deletion journals
and retains the Product fence through the existing deletion transaction.
Its [bound journal](../../../../src/loushang/harness/plugin_management/private_data_deletion_journal.py)
applies the same target and identity policy to read-only preview and
confirmed execution. On Windows, the owner joins the same confirmation
authority with the native transaction that holds quiescence through
receipt publication and closes before releasing the borrowed descriptor.
The Product supplies the deployed layout, Installation kind, record
classes and receipt and tombstone identities. Existing Coding class names
and historical module routes resolve to the Product bindings.

Coding removed 137 physical lines and added 43 lines of bindings and
imports, a net reduction of 94. The separate Coding bodies for the POSIX
and Windows deletion owners, the Windows confirmation preview and the POSIX
journal preview exited. The POSIX preview and execution share one bound
policy. Harness gained 172 lines and total production grew by 78.
Package has 15,947 lines and Coding has 55,487 directory lines with
110 component import edges. The 1,006 externally attributed lines
bring Coding to 56,493, down 2,974 from fixed main `5d88cb405`
and 41,493 above the target.
The local architecture method was `0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e`.

Four constructors, ten method signatures and historical class and callable
references matched fixed main. The same nine Linux deletion-owner and
portable Windows journal cases passed on both revisions. The cases cover
removal admission, exact receipt replay, interruption after rename and
refusal of tampered recovery state. The 16 original Windows deletion
procedure fixtures passed on both revisions. The probe now substitutes
the shared confirmation entry and preserves the original expected traces.
The original first CLI lifecycle case and a focused comparison of the same
CLI preview, confirmation, removal refusal, deletion and receipt replay
passed on both revisions. The extended restore and expiry variants were
stopped after the representative pass to keep this batch focused. Six
journal replay and architecture checks also passed. Twelve controlled
POSIX and sixteen controlled Windows owner comparisons matched results and
operation order. The Windows comparisons run on Linux. Native Windows
execution and full P1–P4 acceptance remain open.

### Legacy local Plugin adoption and replay at ad4a85a9f

The existing Package cutover CLI calls the
[Harness POSIX local adoption owner](../../../../src/loushang/harness/package_product/_legacy_local_migration.py)
through one bound Installation. The same binding opens the fenced Product for
explicit installation and enablement and opens a read-only Product for replay
settlement. The owner opens Settings, binds the selected acceptance, consumes
the legacy Source selection and resolves the retained or reacquired Wheel
through the existing Source catalog before calling Product Desired State.
The acceptance owner now supplies the catalog's exact review and first-fence
inputs for both the standalone Source-binding entry and the full adoption.
Coding supplies the Product admission rules, trust classes, receipt types and
labels, reviewed builtin choices and compatibility entry signatures.

Coding removed 84 physical lines and added 40 lines of Product configuration,
projection and compatibility, reducing Coding by 44. Harness grew by 76
lines and total production grew by 32. The repeated Coding binding assembly
for adoption, installation and settled read exited. The previous Harness
callback assembly collapsed into the bound Installation used by these paths.
The component script counted 15,903 Package lines and 55,443 Coding directory
lines. The same 110 component edges appear on fixed main and the candidate.
With the 1,006 externally attributed lines, Coding totals 56,449, down 3,018
from fixed main `5d88cb405` and 41,449 above the target.

The same six Linux cases passed on fixed main and the candidate. They cover the
production CLI's accepted local Skill, interruption after acceptance and
installation, restart before completion, replay after the original Source is
gone, typed Prompt acceptance and installation or enablement refusal. The
candidate also passed the three existing architecture checks. Twelve public
entry or record signatures matched, and the corresponding historical module
names and serialized callable references resolved on both revisions. Scoped
Ruff, mypy and documentation checks passed. Full P1–P4 acceptance remains open.

### Linux Worker recovery evidence at 96268add0

The existing Linux Worker recovery entry and the registered payload repair
reopen host and boot observations through
[the Package Product recovery owner](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py).
The read path now uses its current recovery binding when reopening those
facts. It no longer constructs another Product binding through the Coding
evidence constructor. [The history proof](../../../../src/loushang/harness/package_product/_linux_worker_history.py)
uses one configured intent type for both publishing the original repair
record and reopening that record from its existing journal.
The guarded C5 recovery still uses the original nominal static authority
types. Changing the trust identity to a property failed the original
settlement probe, so the static type-level validation was preserved.
The recorded ID, fingerprint, transaction order and journal format are
part of the existing durable contract.

Coding removed 13 physical lines and added three Product bindings, for a
net reduction of 10. Harness gained 16 lines and production grew by six.
The independent creation binding for the same repair intent and the
unneeded read-stage callback into Coding exited.

The same 88 recovery and POSIX history cases passed on fixed main and the
candidate. These compare read and write order, refusal and injected failure,
retained bytes, GC proof and repeated settlement. The candidate also passed
three existing architecture checks. Installed native Worker recovery and
non-Linux runtime coverage remain open.

### Hosted detached candidate handoff at 591a28957

The existing AppHost
[canonical transcript catalog](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)
now reopens the read-only binding from the exact discovered reference,
retains it until publication and selects the existing Writer factory and
manager while the current catalog record is pinned. Its candidate retains
the display and Writer pair up to transfer or close. Registered workspaces
use the same history route through the AppHost workspace catalog, and the
native workspace open continues to select its original writable route.
Coding supplies the admissible history read, exact Product binding and
Resume source constructors. Session creation still uses the original
idempotent create route.

Coding removed 45 lines and added 25 lines of typed Product binding, for
a net reduction of 20. AppHost gained 55 lines and total production grew
by 35. Across both batches Coding has 55,413 directory lines with 110
component import edges. Package has 15,893 lines and Hosted 6,593.
Including 1,006 externally attributed lines, Coding totals 56,419,
down 3,048 from fixed main `5d88cb405` and 41,419 above the target.

The same 26 Hosted cases passed on fixed main and the candidate. They include
the registered workspace catalog, the original Writer handoff, changed and
fenced candidates, close and read-only reopening of a persisted Goal. The
candidate passed sixteen additional AppHost architecture checks. Seven
portable value observations matched across the two revisions, including the
five cases whose older frozen assertions already fail on fixed main. The
comparison retained their original results, record bytes or errors and
cleanup observations. Eleven constructor or callable signatures and old
serialized lookup paths also matched across the Worker and Hosted batches.
Scoped Ruff, mypy and documentation checks passed. Native Windows and macOS
verification and complete P1–P4 acceptance remain open.

### Hosted Goal execution and first Resume input

At `edcecd7c5`, the existing Hosted Goal execution and observation
entries use [AppHost Session Control](../../../../src/loushang/apphost/integrations/session_control.py)
for initialization, bounded progress, verification closeout and budget
observations. The invocation applies the existing deadline and release
operations. Coding supplies the Goal controller, repository evidence,
review policy and the public session adapter. The old Coding phase driver
and initialization observation dispatch exited in this batch.

At `738a1871f`, submitting the first input to a detached Hosted history
enters the same AppHost control for the fenced source read, current subject
check, stable input identity and publication of the prepared continuation.
The existing activation lock covers those steps and the existing history
to Writer handoff. Coding supplies Product policy, epoch selection, the
continuation request and presentation of the published session. Its
separate admission and handoff coordination exited.

| Production change | Coding lines removed | Coding lines added | Coding net | AppHost net | All production net |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hosted Goal | 104 | 28 | −76 | +125 | +49 |
| First Resume input | 48 | 29 | −19 | +71 | +52 |
| Both | 152 | 57 | −95 | +196 | +101 |

The added Coding lines include Product binding and projection. The two
routes continue to use the existing storage formats and factories.
The same 43 Hosted Goal cases passed on fixed main and the migration branch.
They cover initialization, repository verification and review, deadline and
cancellation, and cleanup failure and retry. Eight additional Hosted
architecture checks passed on the migration branch.
The stable first-input and original Writer handoff selection passed all
ten cases on fixed main and the migration branch. The separate legacy
profile case hit its test timeout on both revisions before first input.
Fixed main timed out during history seeding and the candidate timed out
while opening the member. The legacy profile therefore still needs a
completed run. Nine constructor or callable signatures and their serialized
lookup paths matched. Scoped Ruff and mypy passed.

The package metrics script counted 55,318 Coding directory lines and 110
internal directed component edges. The edge set matches fixed main. Hosted
has 6,498 lines. The prior audit attributes 1,006 more lines outside the
directory, giving 56,324 total against 59,467 on fixed main `5d88cb405`.
The remaining gap to 15,000 is 41,324. Across the two revisions, Harness,
HarnessWork and AppHost gained 5,267, 510 and 452 physical Python lines,
respectively. The net change across all production Python under `src` is
+3,084 lines. The final responsibility inventory, native platform
verification and full P1–P4 acceptance remain open.

### Package private-data retention and Windows Worker retirement proofs

At `dea931897`, the installed management query and backup SDK still use
their existing Coding backup entries. The
[Package Product retention projection](../../../../src/loushang/harness/package_product/_backup_topology.py)
now opens the original expiry Journal and enumerates archives through
the native archive implementation. POSIX checks the Product epoch before
deriving the Installation key and after observing retention. Windows
checks read authority on either side of the original GC read guard and
preserves its staged-expiry and tombstone handling. Coding supplies the
Installation policy, journal and archive profile. The two local archive
enumeration closures exited.

At `be7dc1280`, the existing
[Windows Worker history owner](../../../../src/loushang/harness/package_product/_windows_worker_recovery.py)
uses the same complete retirement owner for the inventory and for a
normal retirement proof. It invokes the existing partial, crash and
unlaunched owners directly and preserves the excluded current attempt,
proof selection, failure translation and GC checks. Coding supplies the
nominal records, diagnostics and lazy bindings to the retirement owners.
The Coding inventory forwarder and per-operation assembly of verification
callbacks exited.

| Production change | Coding lines removed | Coding lines added | Coding net | Harness net | All production net |
| --- | ---: | ---: | ---: | ---: | ---: |
| Backup retention | 28 | 10 | −18 | +30 | +12 |
| Windows Worker proofs | 21 | 16 | −5 | +10 | +5 |
| Both | 49 | 26 | −23 | +40 | +17 |

The same 20 backup cases passed on fixed main and the migration branch.
The Windows backup comparison matched 17 controlled observations,
including pending expiry, reappearing archives, changed identities,
refusal, and authority checks in order. Four constructor and method
signatures and their serialized lookups matched. The same 44 retirement
and inventory cases and 85 frozen recovery compatibility cases passed on
both revisions. Twelve controlled Worker comparisons matched proof
selection, the pinned-attempt exception, original error chains and GC
check order. The migration branch also passed the two original dependency
checks. Scoped Ruff and mypy passed.

The package metrics script counted 15,870 Package lines and 55,295 Coding
directory lines with 110 internal directed edges. Adding the audited
1,006 external lines gives 56,301 attributed to Coding, down 3,166 from
fixed main `5d88cb405` and 41,301 above target. These checks run on Linux.
Native Windows and full P1–P4 acceptance remain open.

### Foreground open reservation and managed execution lease

Through `bed817393`, the existing AppService Session-open entry calls
[AppHost Session Control](../../../../src/loushang/apphost/integrations/session_control.py)
for exact discovery-scope admission, canonical create or resume, and the
single-use reservation for Method and Goal opens. Failure before lease
delivery releases the reservation. A failed adapter projection closes
the Profile lease before closing its Session and releases the reservation
after that cleanup. The already-claimed check retains the original
execution owner. AppHost owns the managed scope projection and seals it
against the current binding, lease and control before Coding constructs
the managed execution adapter.

Coding supplies the exact managed catalog and resolver types, limits,
Product diagnostics, and the selected normal, execution, Method or Goal
presentation. The Product reservation, two cleanup callbacks, execution
seal dispatcher and concrete lease state declarations exited Coding.
The existing G11 check still requires that the optional execution
adapter be imported only in its explicit branch. Its expected imports
now reflect the removal of the old Coding seal dispatcher.

Coding removed 99 physical lines and added 39, a net reduction of 60.
AppHost gained 72 and production grew by 12. Hosted has 6,438 lines.
The component script counted 55,235 Coding directory lines and 110
Coding dependency edges. With the 1,006 previously audited external
lines, Coding totals 56,241, down 3,226 from fixed main `5d88cb405`
and 41,241 above target.

The original create, turn, resume and close route, scope rejection,
lease cleanup, managed projection substitution, fixed Method and Goal
cases matched fixed main in the initial comparison. A separate
comparison matched seven controlled observations of failure before
attachment, cancellation, failed adapter construction, unsuccessful
cleanup, existing execution ownership, scope denial and historical
open denial. Three public entry signatures and serialized lookup paths
matched.

The initial managed reopen failed on both revisions because the shared
editable distribution metadata pointed to a different checkout. A
scratch copy of the project virtual environment for each revision was
reinstalled offline against its own source. The original managed adapter
failure and reopen case then passed on fixed main and the candidate.
The legacy profile resume test passed on the candidate and passed
on fixed main when run separately after a concurrent baseline run
reached its original 30-second timeout. The final candidate selection
passed 18 cases covering those two routes, eight managed projection
replacement attempts and the eight existing G11 checks. Scoped Ruff,
mypy and documentation checks passed. The shared environment was left
intact. Native platform verification, full P1–P4 acceptance and the
final responsibility inventory remain open.

### Retired private composition routes and Worker preparation encoding

The LSP-only opt-in module forwarded preparation and workspace binding to
the same Capability composer used by ordinary Session startup. It added a
second approval source label, translated errors and wrapped the prepared
objects. Coding deleted that module in `08df69946`. Its tests now exercise
the Capability composer directly, including definition and activation denial,
failed cleanup and deferred Tool publication. The Session still accepts an
already composed Capability assembly through the LSP constructor option.
In `99833bd8f`, the Catalog tests switched to the production adapter and
Coding removed the private shadow import and its aliases.
The candidate passed 23 LSP and Arch/LSP production cases. The fixed-main
comparison passed its first 18 cases before it was stopped to free test
resources. Five focused Catalog and Session publication cases passed
on the candidate.

In `f852b3333`, Worker preparation stopped emitting or resolving the old
Pickle identity under `loushang.coding.package_product_worker_history_stage_v2`
for the preparation intent and error. The fixed main class lookup loads the
old identity. The candidate refuses it and round-trips a newly serialized
error through its current identity. The original
[Harness history codec](../../../../src/loushang/harness/worker/history/_preparation.py)
still owns the canonical Worker preparation data. Eight focused Linux tests
passed, covering durable staging, exact reopen, partial stage and rollback,
and commit retry. The change is confined to the serialized Python identities.

### Goal Session tool admission and prompt scope

Current-Session attachment, SDK Goal opening, Hosted Goal preparation and
delegated Goal preparation run the original Session checks through the
[HarnessWork integration](../../../../src/loushang/harnesswork/integrations/session_goal.py)
in `7e6dbd440`. HarnessWork checks workspace identity, replacement hooks,
file Tool admission, prepared-request transport, and the original Session
execution configuration. It scopes each Goal prompt and stops the Session's
existing retry, command and compaction operations in their original order.
Coding supplies the exact Tool names, its domain-specific error label, the
selected planning Tool policy and the standard transport identity
(`e01f653f8`). This slice removed 51 Coding lines and added 13, and added
75 lines net to HarnessWork.

The original Goal selection passed 13 cases and had one skip on fixed
main and on the candidate. The candidate's focused Session and composition
check passed nine cases. The exact standard transport case also passed
after Coding began supplying the stream identity.

### Local adoption and first-cutover replay

In `89e19adfc`, the
[POSIX Package Product replay owner](../../../../src/loushang/harness/package_product/_legacy_local_migration.py)
owns the progression from prerequisite removals to reviewed local Source
adoption. The same owner reopens the acceptance and checks settlement on a
subsequent first-cutover command. It calls the existing frozen and live Source
admission and binding operations directly. The read-only inventory scope
still closes before reopening the write routes. The Coding CLI continues to
supply its review types, policy decisions, remaining product routes and result
fields. Three Coding source adapters exited this production call path.

The fixed main selection passed 14 Package cases. The initial candidate
run passed four cases and two fresh-process replays hit the original
90-second limit. Both cases passed in the focused retry. The
mixed active and removed Source case and the typed Prompt reopen case
also passed. The SDK public signature and smoke checks passed.
The dedicated SDK cold-import and fresh-mypy subprocess checks reached
their original limits. The representative cold-import case failed on
fixed main as well. Running its exact identity and Pickle assertions in
an isolated Python process with its normal bytecode cache passed all 48
public exports.

Across the six source commits since `68df33670`, Coding removed 469
physical lines and added 32. Harness added 27 lines net and HarnessWork added
75 lines net. Production shrank by 335 lines. The component metric counted
54,798 lines in the Coding directory and 109 internal directed edges. Including
1,006 previously audited external lines gives 55,804 Coding-attributed lines,
down 3,663 from fixed main `5d88cb405` and 40,804 above the goal. Native
Windows/macOS and full P1–P4 acceptance are still open.

### Eager Capability startup custody

In `ca625acc5`, both routes from Coding Session startup into the initial
Catalog use
[Harness Session startup custody](../../../../src/loushang/harness/session/bootstrap_construction.py)
to prepare Capability roots before constructing configuration. The managed
route also uses the same owner to open the preparation once, select the
requested Plugin IDs and choose the policy revision from the admitted
seed. The fenced route passes admitted Plugin IDs to the root owner.
The same custody still owns the prepared group and startup rollback.
Coding supplies the temporary directory naming, persistent root resolver,
LSP and Arch configurations and the managed admission policy.

Fixed main and the candidate each passed the same five Linux cases for
eager preparation failure and lease cleanup, deferred LSP execution and
reopen, and shared Arch/LSP assembly. The candidate also passed three
existing fenced cases covering unseen, removed and enabled capability
selection. Scoped Ruff, mypy and documentation checks passed.

Compared with `2b96818e2`, Coding deleted its root allocator and fenced
input-preparation wrapper, and uses narrower product inputs for the
managed route. It removed 48 lines and added 38. Harness added 54 lines
net. Production grew by 44 lines. The component script counted 6,064
Composition lines and 54,788 Coding directory lines with 109 internal
directed edges. The attributed subtotal is 55,794, or 40,794 lines above
the goal.

### Writable Hosted candidate publication

In `06b299a3d`, the Coding hosted factory gives the ordinary writable
candidate to the
[AppHost canonical catalog](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py).
The candidate keeps its original Writer across resource-tool selection,
approval resolver creation, Package Product factory selection, model
resolution, Session construction and publication. It transfers the Writer
after projection succeeds. The existing failed-candidate path keeps the
original disposal callback when a retry is required. Coding binds the
workspace and supplies its composition, runtime factory and presentation.

Fixed main and the candidate each passed four existing cases. They cover
the real create, turn, resume and close route, both factory refusal paths,
and a construction failure with retained cleanup. Scoped Ruff and mypy
passed. The candidate passed another 12 cases covering the detached history
route, cleanup failure following restore rejection and the existing
AppHost dependency boundaries. The hosted factory constructor,
`create_session` and `close` signatures matched the batch base.

The POSIX private-data SDK was considered for the same batch. Its offline
fence, archive, restore and expiry transactions already use the Harness
Package Product owners. An implementation that also moved the SDK facade
reduced Coding by 27 lines and added 209 lines to Harness, a net increase
of 182. The experiment was withdrawn and is excluded from the source
counts.

For the retained Hosted change, Coding removed 54 lines and added 30.
AppHost added 98 lines net. Production grew by 74 lines. The script counted
6,414 Hosted lines and 54,764 Coding directory lines, with 109 internal
edges. Including 1,006 attributed external lines gives 55,770, or 40,770
above the goal. Native platform and full P1–P4 acceptance remain open.

### Frozen Package evidence and local Source reacquisition

First-B cutover already reads authenticated lock, desired state, operation
and retirement evidence through the
[Harness Package Product inventory](../../../../src/loushang/harness/package_product/_legacy_inventory.py).
Installed and removed local Source adoption and replay use the
[Harness local review owner](../../../../src/loushang/harness/package_product/_legacy_local_review.py)
to resolve the exact accepted revision and controlled Wheel. The production
CLI keeps its current review and adoption contract. The owner continues to
read the authenticated on-disk evidence under the original admission rules.

In `b1e245c28` and `b2dc2b1e4`, Coding dropped the test-only inventory and
reacquisition projections and four duplicate frozen-evidence facades. The
existing cases now exercise the inventory, decoders and local review that
the production path uses. The nominal product errors remain the same.
The two commits removed 527 Coding source lines and added one. No Harness
source or compatibility adapter lines were added. The full production
change was minus 526 lines.

Fixed main passed ten representative Linux cases. The first candidate
selection passed 13 cases. The second passed 16, including the real CLI
adoption of a mixed active and removed local installation set, ambiguity
refusal, binding downgrade refusal, and preserved desired state without
reading the changed legacy roots. The two candidate selections overlap.
Scoped Ruff and mypy passed. The test scope for this batch was focused.

Package now has 15,329 physical lines. The component script counted 54,238
lines inside Coding and 109 internal directed edges. Adding 1,006 attributed
external lines gives 55,244, down 4,223 from fixed main `5d88cb405` and
40,244 above the goal. Native platform and full P1–P4 acceptance remain open.

### Goal Session assembly and hosted planning budget

In `8b10014dc`, independent `CodingGoal.open`, current-Session attachment,
and Hosted borrowed initialization enter the same
[HarnessWork Goal lifetime owner](../../../../src/loushang/harnesswork/integrations/session_goal.py).
Owned SDK Sessions are validated before the execution scope attaches.
Current-Session attachment holds its candidate reservation during validation
and publication. Hosted initialization prepares the original Session
inside its scope before validation. The owner assembles the existing Work
writer, Transcript reader, blob root, verification binding and Controller.
Coding supplies its Work and repository policies, journal identity,
verification profile and delegated Session factory. Failed construction
continues to retire the retained dependencies and close the original Writer.

In `93e6dc8b2`, Hosted Goal submits its deadline checkpoint and immutable
budget to the [HarnessWork planner](../../../../src/loushang/harnesswork/integrations/planning.py).
The planner combines the original checkpoints in order and projects the
budget into the existing prompt and planning limits. The interactive task
and calculator allowances share initialization and retain their own phase
and provider limits. The public Coding allowance and exception retain their
original names and signatures.

The fixed main `5d88cb405` passed five assembly and nine allowance cases.
The first candidate passed ten assembly and cleanup cases, with one
existing host-runtime case skipped by the local selector. The combined
candidate passed 51 focused cases, including the embedded and Hosted
business-result comparison, verification cancellation, original journal
fixtures, deadline and budget admission, public signature checks and
architecture boundaries. Scoped Ruff, mypy and documentation checks passed.

Compared with `8a55824db`, Coding Adapters removed 175 source lines and added
69. HarnessWork added 144 lines net. System production code grew by 38
lines. The component script counted 4,778 Adapters lines and 54,132 Coding
directory lines with 109 internal directed edges. Including 1,006
attributed external lines gives 55,138 Coding-attributed lines, down 4,329
from fixed main and 40,138 above the goal. Native platform and full P1–P4
acceptance remain open.

### Built-in Capability approval issuance

In `5f74a34c1`, ordinary, managed and fenced Capability composition use
the [Harness session Capability approval issuer](../../../../src/loushang/harness/approval/_plugin_issuance.py)
for exact instance binding, Definition and Activation subject checks and
issuance through the original Approval journals. The workspace plan binds
the selected instance revisions before issuing decisions. Coding supplies
the first-party Arch and LSP specifications, Product trust and revision
policy, exact authority limits, clock validation, actor and source.
The Windows first-approval recovery still checks the nominal Coding issuer
and original default source. Resume continues to use its enrolled parent
journals.

The same 60 issuer comparisons on fixed main and the candidate matched on
refusal codes, instance rebinding, clock checks, returned decisions and
the full Definition and Activation JSONL bytes. They used deterministic
decision identities and actual journal owners for both Arch and LSP.
In `14c899bb6`, three unused or probe-only Coding plan and approval
forwarders exited. The existing compatibility probe now reaches the
shared workspace policy directly and retains its frozen observations.
The existing canonical contribution-route assertion follows the
Harness projector. Its CI route and scope stay the same.

Fixed main passed five production startup, lazy activation, Resume and
construction-cleanup cases. The candidate passed those five with its
opt-in and frozen approval probes, 75 cases in total. After the old
forwarders exited, 62 focused cases passed against the shared workspace
entry, including original Resume journals, refusal before Definition use,
and contribution-type ownership. The two candidate selections overlap.
Scoped Ruff, mypy and documentation checks passed.

Compared with `ca720134c`, Coding Composition removed 240 physical lines
and added 18. Harness added a net 145. System production code shrank by
77 lines. The component script counted 5,842 Composition lines and
53,910 Coding directory lines with 109 directed internal edges. Adding
1,006 external lines gives 54,916 Coding-attributed lines, down 4,551
from fixed main and 39,916 above the goal. Native platform and full
P1–P4 acceptance remain open.

### Accepted local data Source admission and replay

In `a1d2d0410`, the first-B CLI's exact live Source admission calls
[Harness Package Product's snapshot admission](../../../../src/loushang/harness/package_product/_legacy_data_admission.py)
directly. The pre-fence callback retains Coding's lifecycle and preparation
type checks. The existing verified snapshot still supplies the workspace's
original lock and Desired State, and the Resource Item authoring owner
inspects the reacquired Wheel.

The [existing POSIX local adoption owner](../../../../src/loushang/harness/package_product/_legacy_local_migration.py)
continues to verify a frozen acceptance, consume the original configured
Source, publish the approved Wheel, replay install and enablement, and
test settlement. The bound adoption closes the frozen reader before
examining handoffs and Desired history. The typed Skill, Prompt and Theme
CLI actions keep their established output receipts. In `545e1d908`, two
obsolete internal modules and redundant per-step helper entry points exited. Their
verification cases call the real owners and assert the original evidence
and failure contracts. The remaining Coding record bindings supply the
product-specific requirements and error identities.

Fixed main passed the 12 admission and seven adoption cases. The candidate
passed 43 admission, exact Wheel, retained evidence and cleanup cases
and ten adoption and CLI cases, with overlapping selectors. Two frozen
fresh Arch and LSP Wheel hash assertions failed with exactly the same
sizes and digests on fixed main and the candidate. The retained Wheels
reopened successfully. The frozen fixture remains unchanged. Scoped Ruff,
mypy and documentation checks passed.

Production code removed 339 lines and added seven in Coding. Harness
source and compatibility adapter growth were zero. System production code
fell 332 lines. Package now has 14,997 physical lines. The component script
counted 53,578 Coding directory lines with 109 directed internal edges.
Including 1,006 externally attributed lines gives 54,584 Coding lines,
4,883 below fixed main and 39,584 above the 15,000-line goal. Native
platform and full P1–P4 acceptance remain open.

### Hosted workspace opening and detached planning handoff

In `ab6690c56`, the Coding Hosted factory asks the existing
[AppHost canonical catalog owner](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)
to verify the binding's admitted type and identity. A display-only candidate
still returns before workspace IO. Both executable routes use the same
settled workspace lookup, admitted tool ceiling, and settings directory.
After a detached candidate transfers its display and original Writer source,
that source starts the existing background planner inside its unpublished
cleanup scope. A failure closes the transferred source. The writable
candidate continues to keep its Writer until live Session delivery. Coding
supplies the workspace resolver and builds the product Session bindings.

In `5094213f2`, the unused Python client-settings request dispatcher exited.
The [desktop client](../../../../gui/src-tauri/src/client_settings.rs) owns
connection request routing. The
[AppHost preferences module](../../../../src/loushang/apphost/client_preferences.py)
continues to own the Python read and write operations, with the existing
Coding import aliases and configuration schema.

Fixed main passed 12 focused Hosted cases. The final candidate selection
passed 22 cases, including the same entry points and the focused retry of a
tool-choice case that timed out in the earlier selection. Four AppHost
preferences cases passed on both revisions. The existing optional-adapter
consumer inventory failed on the extra edges from `hosted/resume.py` and
`hosted/_goal_work.py`. The same two extra edges and no missing edges were
reproduced against the archived `ca1b0a617` source with the original
assertion. Scoped Ruff, mypy and documentation checks passed.

Compared with `ca1b0a617`, Coding removed 105 physical lines and added 37.
AppHost added 103 lines net, with zero Harness changes. System production
code grew by 35 lines. The component script reports 6,346 Hosted lines and
53,510 lines under Coding, with 109 internal edges. The 1,006 attributed
external lines give 54,516, down 4,951 from fixed main and 39,516 above
the goal. Native platform and full P1–P4 acceptance remain open.

### Installed builtin Wheel publication and verification

In `689352651`, ten superseded internal Coding entry points for POSIX and
Windows Wheel publication, inspection, and local policy composition exited.
The fenced Package Product application already routes policy composition to
[`FencedProductSourceCatalogs.compose_policy`](../../../../src/loushang/harness/package_product/_application_runtime.py)
and uses
[`InstalledProductWheelInventory`](../../../../src/loushang/harness/resources/packages/plugin_lifecycle/_exact_product_source.py)
for installation and verification. The inventory lost its unused alternative
capability binding method. Tests exercise the same owner directly. The recipe,
accepted native Wheel digests, persisted records, and retained Wheel readers
keep their established representation.

The fixed-main selection passed eight cases. The candidate passed ten cases,
including the same integrated session routes, retained Wheel reopening and the
remaining frozen reflection values. Each selection skipped the Windows-native
case. The reflection comparison excludes the ten retired entry points.
The POSIX live-epoch Session composition case passed on fixed main and the
candidate, including configured Source, CLI installation and retained
Capability revisions. In `aee687966`, its assertions consume native inventory
pairs directly. Scoped Ruff, mypy and documentation checks passed.

Compared with `6c8d1f618`, production code shrank by 145 Coding lines and 22
Harness lines, including zero new compatibility lines. System production code
shrank by 167 lines. Package now has 14,852 physical lines. The component
script counted 53,365 Coding directory lines with 109 directed internal
edges. Including 1,006 externally attributed lines gives 54,371, down
5,096 from fixed main and 39,371 above the goal.

### Compatible workspace Catalog startup and refresh

In `8f6a7e316`, the ordinary Coding Session bootstrap hands its pinned base
selection, configured package policy and optional peer composition to
[`SessionStartupCustody`](../../../../src/loushang/harness/session/bootstrap_construction.py).
Harness now chooses the Catalog clock, merges the loader-issued receipt with
the base plan, prepares the admitted Capability or Base owner, and holds the
original preparation for Session binding. The same custody compiles a
replacement Catalog from the current workspace on refresh. A refresh keeps
the existing owner and skips new Capability preparation. Coding supplies its
compiler policy, exact Plugin configuration and diagnostics. The original
catalog generation, workspace fence and failure cleanup entry points remain
in use.

The nine selected behavior cases passed on the starting revision. The committed
candidate passed all 11 behavior cases, covering admission, old workspace
reopening, generation replacement, cancellation and startup or publication
rollback. Static comparison matched five Session construction signatures and
the two original Catalog rollback methods. Scoped Ruff, mypy with
`--follow-imports=silent` in the task environment, and documentation checks
passed. The RCP1
import inventory and RCP54 refresh-source assertion failed before and after
the transfer. An archive of `f3c7bc88f` reproduces the two additional Skill
discovery imports with no missing consumers, and the absent
`ResourceSkillStatusCatalogCapabilityConsumer` marker. The assertions retain
their previous scope.

Compared with `f3c7bc88f`, Coding removed 56 lines and added 23; Harness
removed 84 and added 67. The resulting decreases are 33 Coding lines, 17
Harness lines and 50 system production lines. There is no new compatibility
adapter. The package metrics script counted 5,809 Composition lines,
53,332 Coding directory lines and 109 internal edges. The 1,006 externally
attributed lines give 54,338 Coding lines, down 5,129 from fixed main and
39,338 above the goal.

### Legacy Plugin enablement publication and mutation guard

In `71b2c46da`, the workspace Plugin management CLI and compatible startup
still bind the same Coding writer type and settings cache. The writer inherits
the complete publish and mutation-guard operation from
[Harness Plugin Management](../../../../src/loushang/harness/plugin_management/_enablement_capture.py).
Plugin Management constructs the installation key and evaluates the original
permit from the captured migration journal. The existing
[Config registry](../../../../src/loushang/harness/config/agent/_legacy_compatibility.py)
publishes after releasing those journal locks and acknowledges each
publication before notifying settings listeners. Coding supplies the native
layout, existing projection and Product error mapping.

The starting revision passed 33 selected cases. The committed candidate passed
37, including frozen publication and cache behavior, concurrent mutations,
restart repair, root replacement, corrupt records and the existing
owner-store architecture assertion. Each selection skipped one Windows-native
root replacement case. Scoped Ruff and mypy passed.

Compared with `86b82ec21`, Coding removed 32 lines and added 18. Harness
removed three and added 61, a net system increase of 44 lines. The product
compatibility type remains as a thin binding, with zero new compatibility
routes. The package metrics script counted 1,890 Plugin Manager lines,
53,318 Coding directory lines and 109 directed internal edges. Including
1,006 externally attributed lines gives 54,324, down 5,143 from fixed main
and 39,324 above the goal.

### Guarded Linux Worker recovery evidence

In `03c9ee217`, the registered-no-effect and offline crash C5 entry points
both construct their lock-scoped evidence in
[Harness Package Product](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py).
The Product supplies the original authority ID and fingerprint. Harness
binds them as plain class strings and uses the same pair for coordinator
admission. The existing static admission rejects properties and instance-only
values. The guarded evidence then uses the existing runtime lease and GC
snapshot for the original witness and C5 state transaction. The two
Coding-specific guarded evidence classes exited.

The starting revision passed 143 selected cases. The candidate passed
144, including the same frozen recovery traces and the Product root
replacement rejection. Three real-host cases were skipped by the existing
local selector. Source comparison matched the Coding entry point exports
and signatures. Scoped production Ruff and mypy passed.

Compared with `430db2894`, Coding removed 20 lines and added four, and Harness
removed six and added 18. System production code shrank by four lines with
zero new compatibility entry points. Package now has 14,836 physical lines.
The component script counted 53,302 Coding directory lines and 109 directed
internal edges. Including 1,006 externally attributed lines gives 54,308,
down 5,159 from fixed main and 39,308 above the goal.

### Repository Goal phase budget and command lifetime

In `a51f43b0f`, the original Repository Goal open, advance, verification and
review entry points pass the closeout phase rules and limits to
[HarnessWork Goal tasks](../../../../src/loushang/harnesswork/goal/tasks.py).
The shared task code decodes the frozen version-one budget, counts admitted
history and reserves the required follow-up phases. The same decoder serves
local and Hosted Repository Goal. The existing
[HarnessWork Session Goal lifetime](../../../../src/loushang/harnesswork/integrations/session_goal.py)
holds exclusive command admission across preflight and Work and clears pending
inputs before releasing that admission. Coding supplies the phase graph,
the limits, the pending-input assignments and the existing product errors.
The former Coding budget decoder, history counting and reservation logic,
and per-operation busy flag and cleanup blocks exited.

The differential comparison of the previous Coding predicates against
HarnessWork matched all 244,944 phase-budget and pending-intent decisions.
Focused Ruff and mypy passed. The comparison also matched 17 selected
entry point and task method signatures. The original and migrated revisions
each passed the same 34 local cases. They cover successful closeout, exhausted
budgets, frozen manifest reads, host verification replay and refusal,
cancellation, and pending command cleanup. The ordinary scratch layout
produced the same 18 passes and 15 failures on both revisions, including the
existing `transcript_writer:unsafe` ancestor-directory rejection. The green
comparison uses a private disk-backed `tmp_path` and `TMPDIR` under a trusted
sticky directory. Both runs use the existing managed test wrapper, its
disk-backed runtime and the non-live and host-runtime selectors.

The Coding source delta is −49 lines, comprising 99 removed and 50 added
across the three Adapters files. HarnessWork grew by 84 lines and total
production Python grew by 35. The new Coding lines bind the existing entry
points and policy. The component scan counted 4,729 Adapters lines and
53,253 Coding directory lines with 109 directed internal edges. Including
1,006 externally attributed lines gives 54,259, down 5,208 from fixed
main and 39,259 above the goal. Full P1–P4 and native-platform acceptance
remain open.

### Frozen Hosted Repository Goal inputs and review material

In `e48c8c97e`, the existing Hosted application factory still admits the task
against its digest before following any manifest members. The task then gives
the exact admitted bytes, file sets and file predicate to
[Harness Workspace](../../../../src/loushang/harness/workspace/inspection.py).
Workspace reuses its existing path resolver, protected-input verification
and checked text reader. It owns the manifest comparison, physical-file
uniqueness check, selector path check and revalidation around material reads.
Local Repository Goal uses its existing digest-checked manifest reader for
budget loading. Coding retains its task schema, required input names, limits,
interpreter and root admission, and protected Method choice.

The existing Hosted reviewer receives material captured by
[HarnessWork Session Goal](../../../../src/loushang/harnesswork/integrations/session_goal.py).
HarnessWork requires successful verification, reads the candidate through the
checked Workspace reader, matches the initial material to the frozen digests,
and enforces the Coding size bound before returning immutable evidence.
The former Coding protected-file verification body, checked-read assembly
and review material capture body exited. The Hosted task and review bindings
keep their existing signatures.

The same 20 selected local and Hosted cases passed on both revisions,
including changed manifests, protected input and file topology refusals,
checked and bounded review material, a real Session through tools and
verification, and refusal when the candidate changes during review. Both
runs used the repository test wrapper with the existing selectors and a
private disk-backed fixture directory. Six selected task and reviewer
signatures match by source comparison. Focused Ruff and mypy passed.

Compared with `c561778b3`, Coding removed 69 lines and added 17, a net
reduction of 52. Harness Workspace and HarnessWork grew by 64 and 55 lines
respectively, for 67 lines of system production growth. The product bindings
include the task and review handoffs, with no new compatibility entry point.
The component scan counted 4,696 Adapters lines, 6,327 Hosted lines and
109 directed internal edges. Coding has 53,201 directory lines and 54,207
attributed lines, down 5,260 from fixed main and 39,207 above the goal.
Full P1–P4 and native-platform acceptance remain open.

### Hosted canonical Catalog scope and store admission

In `b7b03ddda`, the ordinary Hosted Catalog and its managed subclass both
send the admitted scope type, storage arguments and Writer factory to the
[canonical AppHost Catalog](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py).
AppHost checks ownership flags, application store admission, scope uniqueness
and physical view roots before constructing the catalog state. Ordinary views
require distinct roots and managed views keep the single shared root rule.
The existing Transcript factory still opens the Writer when requested.

AppHost also builds the canonical scope and create digests and projects the
candidate reference and envelope. Coding supplies the namespaces, format
ID, compatible record types, logical workspace identity and the original
header metadata. The existing scope validation order and historical-origin
rule are preserved. The original Coding scope-admission, digest and
projection bodies exited. `daa3bbcd0` retains the historical
`SessionCandidateMode` import used by the compatibility probe.

The three production-path suites passed all 56 cases on each revision.
The older persisted-value probe had the same 22 passes and nine failures
against its historical fixture on each revision. An independent capture
of those same 31 inputs on the two current revisions matched all
normalized observations, including the current public reflection, stored
bytes, candidate refusal and ownership retry. The comparison used its
existing normalization for declared filesystem roots and derived IDs.
Focused Ruff and mypy passed.

Compared with `b27f3db19`, Coding removed 45 lines and added 18, including
one retained compatibility import. AppHost removed five and added 59.
Production therefore shrank by 27 Coding lines and grew by 27 lines overall.
The repository graph script counted 6,300 Hosted lines and 109 directed
internal Coding edges. The directory holds 53,174 Python lines and the
attributed total is 54,180, down 5,287 from fixed main and 39,180 above the
goal. Full P1–P4 and native-platform acceptance remain open.

### Hosted stdio and terminal launch admission

In `49a8ba0ae` the installed Coding stdio and TUI entries now delegate
foreground option admission, path-free configuration display and command
selection to the existing
[AppHost launch integration](../../../../src/loushang/apphost/integrations/_foreground_launch.py).
AppHost assembles the terminal client's child request with the original
isolated interpreter, environment and stdio contract. The existing
[inherited stdio owner](../../../../src/loushang/apphost/integrations/_foreground_stdio.py)
checks activation flags and budgets before creating an application attempt,
acquires the inherited descriptors and uses the original process runner to
settle them. The existing foreground control still owns the terminal, Mux
admission and child cleanup.

Coding supplies the installed command and module names, help text, child
arguments, application factory and UI shell. The original Product entry
points, library parser signature and legacy parser's flag restrictions are
preserved. The former Coding foreground parse and dispatch bodies and child
request assembly exited.

The same 14 command invocations matched return code, stdout and stderr
byte for byte, with empty launch roots after help, describe and refusals.
Seventeen original Coding CLI signatures matched. The focused candidate
run passed 46 cases, including a real isolated child, admission refusals,
startup budget, cancellation, and controlled cleanup retries. The same
AppHost consumer-list assertion fails on the starting revision, which
also reproduces the real retained-controller test timing out before
its diagnostic on stderr. The focused baseline plus the two archive
fixture checks passed 45 cases with the two real subprocess cases
initially deselected. A separate baseline interpreter loaded the original
source in isolated children for the retained-controller comparison.
Focused Ruff and mypy passed.

Compared with `eb4ad51f7`, Coding removed 118 lines and added 44. AppHost
added 162 and removed two. That yields a 74-line reduction in Coding and
86 lines of system production growth. The added Coding lines bind the original entry points to AppHost.
The component scan counted 3,695 CLI lines, 53,100 Coding
directory lines and 109 directed internal edges. Including 1,006 externally
attributed lines gives 54,106, down 5,361 from fixed main and 39,106 above
the goal. Full P1–P4 and native-platform acceptance remain open.

### Local Mux entry and managed service dispatch

In `77a064d9c`, the installed local Mux command passes the original parsed
request to
[AppHost foreground control](../../../../src/loushang/apphost/integrations/_foreground_client_control.py).
That integration admits terminal input, resolves the connection root, and
selects the existing server, client or managed service owner. The foreground
route emits readiness through the existing systemd foreground operation and
retains cleanup through the original process runner. Coding supplies the
application construction, Product identity, Shell and installed log command.

[AppHost launch admission](../../../../src/loushang/apphost/integrations/_foreground_launch.py)
owns service flag registration, instance ID validation, platform refusal,
reply projection, and the handoff of the one-shot notification socket.
The coordinator still performs the accepted native service operation.
Coding's original local routing, service validation, platform dispatch,
and reply-rendering bodies exited. The existing Coding entry points
continue to expose their original signatures and messages.

Each revision passed 41 selected cases, including the real server
surviving stdin EOF, separate authenticated management clients,
systemd readiness after publication, SIGTERM cleanup, and
retained-owner settlement. The Windows native service case was skipped
on Linux. The AppHost consumer-list assertion reported the same two
pre-existing entries on both revisions. The 16 direct CLI comparisons
matched exit code, stdout and stderr with empty launch roots after
inspection and refusal. Ten source signatures matched. Focused Ruff
and mypy passed.

Compared with `b28aea695`, Coding removed 113 lines and added 48.
AppHost added 143 and removed three. Coding shrank by 65 lines and system
production grew by 75 lines. The added Product lines bind the original
entry points and retain their service and UI policy. The component scan
counted 3,630 CLI lines, 53,035 Coding directory lines and 109 directed
internal edges. Including 1,006 externally attributed lines gives 54,041,
down 5,426 from fixed main and 39,041 above the goal. Full P1–P4 and native
platform acceptance remain open.

### Package private-data SDK admission and read custody

In `7deac827f`, the existing Linux backup SDK and Windows backup candidate
SDK use the same
[Package Product custody](../../../../src/loushang/harness/package_product/_private_data_custody.py)
to check workspace identity before testing the Product fence. Package
Product also validates the Windows candidate's workspace and layout binding
with the original checks in order.

The Linux SDK hands its retention scope to the existing POSIX access owner.
That owner admits the route, selects the single Installation, and releases
the retention scope. On Windows, the existing read owner now opens the
read-only Product directly, admits the backup kind under that scope, and
holds it until the preview or verification finishes. Coding supplies the
product layout, Arch installation key and kind, and error text.

The same 26 selected cases passed before and after the change. Three real
Linux CLI and SDK round trips covered backup and status, reopening in
another process, restore, expiry and repeated commands. The Linux refusal
cases covered a replaced workspace, an absent fence, missing read locks
and partial state visible to readers. The portable Windows cases checked
read-product routing and the order of admission, cancellation and cleanup.
Public signatures and constructor fields matched in 36 comparisons. Scoped
Ruff and mypy passed. Native Windows and full P1–P4 acceptance remain open.

Coding removed 38 lines and added 32. Harness removed four and added 51.
Production Python grew by 41 lines, with a six-line Coding reduction and
no new compatibility entry points. Package has 14,830 lines. Coding contains
53,029 directory lines plus 1,006 externally attributed lines, giving
54,035, down 5,432 from fixed main. The gap to the target is 39,035 lines.
The component scan found 109 directed internal edges.

### Explicit Hosted Worker composition and settlement

In `fab393e3f`, the
[explicit Hosted Worker canary](../../../../src/loushang/apphost/integrations/_coding_explicit_canary.py)
continues to create the Coding composition through its existing factory.
[AppHost ownership](../../../../src/loushang/apphost/_ownership.py) validates
the request identifiers and ports, derives the admitted Profile identifiers,
assembles the catalog input, and calls its existing construction and cleanup
operation. It also validates the durable rollback latch and the settlement
report with the same completion rule that the lifecycle uses when closing.
Coding supplies its activation token, Product registration, nominal records,
and policy limits. The Coding request, latch and report validation bodies
and catalog assembly exited.

The same 16 tests passed on both revisions, covering explicit admission,
in-flight rollback, cancellation of a caller, ordered release, retry after
cleanup or latch failure, and durable selection after restart. A separate
23,686-observation comparison matched the public signatures, error
classes and messages, and protocol 4 and 5 pickle output for valid latch
and report records. Scoped Ruff and mypy passed.

Coding removed 115 lines and added 33. AppHost removed five and added 127.
Production Python grew by 40 lines, with an 82-line Coding reduction and
zero new compatibility entry points. Hosted has 6,218 physical lines.
Coding contains 52,947 directory lines plus 1,006 externally attributed
lines, or 53,953 in total. This is 5,514 below fixed main and 38,953 above
the goal. The component scan found 109 directed internal edges. P1–P4 and
native-platform acceptance remain open.

### Hosted candidate route and factory closure

In `226a90652`, the real Coding Hosted Session factory passes its borrowed
candidate and Session key to
[AppHost candidate construction](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py).
AppHost owns the factory admission flag and settlement state. It validates
the original candidate, transfers a display-only binding before workspace
or service loading, and prepares the workspace before starting either
writable route. For deferred resume it takes the original source and calls
the source's existing preparation and cleanup operation. For an ordinary
Writer it constructs resource access from that Writer and the admitted
workspace. Coding supplies its concrete session builders, product runtime
selection, settings and tool policy. The original factory routing and close
state and the Coding resource binding body exited.

The same 13 selected Hosted Session cases passed at both revisions,
covering history transfer and refusals, persisted live input, missing
runtime factories, and failed construction with retained cleanup for retry.
Four public entry signatures matched, including the inherited Writer
construction method. Scoped Ruff and mypy passed.
The current revision also passed the deferred first-input/model restore
case and the corresponding managed case on its standalone retry. The
managed case timed out in the concurrent comparison. Both cases reached
the final submission on the complete baseline checkout and ended with
`session_unavailable`, so these additional cases provide current
successful runs without a matching green baseline.

Coding removed 56 lines and added 47. AppHost added 87. Production
Python grew by 78 lines with nine fewer lines in Coding. The added lines
bind the three candidate routes to the existing AppHost construction and
cleanup methods. This batch added zero compatibility entry points.
Hosted has 6,209 physical lines. Coding has 52,938 directory lines and 1,006 externally
attributed lines, or 53,944 in total, down 5,523 from fixed main and 38,944
above the goal. The graph scan found 109 directed internal edges. Full P1–P4
and native-platform acceptance remain open.

### Repository Goal verification producer and evidence read

The local and Hosted Repository Goal policies use the existing
[HarnessWork VerificationProfile](../../../../src/loushang/harnesswork/integrations/verification.py)
to build the protected task's Work request. That component binds the
original operation identity and candidate inventory, uses its existing
isolated script preparation, and reopens the retained report and its output
blobs. It checks collection coverage, Work identity, task digest, current
inventory, and agreement with the command verdict before returning evidence
to the Coding review policy.

The [standalone verifier source](../../../../src/loushang/harnesswork/integrations/_repository_verifier.py)
moved byte for byte. The original Coding import supplies that same source
to task materialization. Its original in-place script entry dispatches to
the shared source, and an already frozen task still executes its own
manifest-protected driver file. Coding supplies the phase and task policy,
review decision and verification profile identity.

The 410 observations matched, including Work payloads and sources,
validation errors, the legacy validator signature and the standalone
source digest. The original in-place script and the HarnessWork file
rejected a mismatched task digest identically under isolated Python.
The original validator import was restored before the final verification
run. The same 21 selected cases passed before and after the migration.
They cover the original Goal and file-tool entry points, complete and
failed checks, cancellation of a waiter, duplicate requests, cold evidence
reads, and process-group settlement after the immediate child exits.
Scoped Ruff and mypy passed.

Coding shrank by 201 physical lines. HarnessWork grew by 259, a net increase
of 58 production Python lines. The former driver body, Work request assembly
and evidence checking bodies exited Coding. The original driver path and
validator import account for the retained compatibility code. The component
scan counted 4,495 Adapters lines, 52,737 Coding directory lines and 109
directed internal edges. With 1,006 lines externally attributed, Coding
has 53,743 lines, down 5,724 from fixed main and 38,743 above the goal.
P1–P4 and native-platform acceptance remain open.

### Local and Hosted Repository Goal task inputs

In `a55baa167`, the original local `RepositoryTask` and Hosted
`HostedRepositoryTask` entry points use
[HarnessWork repository task admission](../../../../src/loushang/harnesswork/integrations/repository_task.py).
It admits the digest-checked manifest and file scope, then uses the
existing Workspace inventory and protected input checks. The Hosted task
uses the existing Workspace frozen reader for physical aliases, protected
members, selector paths, and checked reads. HarnessWork checks the Hosted
task's storage separation and trusted interpreter before Coding compiles
the requested repair Method. Coding provides the local policy identifier,
the required Hosted review criteria, and the bounded closeout budget.

All 39 observations matched between the original and migrated revisions.
They include both constructor signatures, Hosted's inheritance and policy
identity, admitted snapshots and materials, and the error class and message
for refused manifests, protected files, paths, and stale reads. Both
revisions passed the same 20 selected cases. They include rejection before
AppHost acquires resources, local cold journal read, and real Hosted Work
with file tools, independent verification and review. Scoped Ruff and mypy
passed.

The previous manifest, snapshot and material-read bodies exited Coding.
Coding removed 210 lines and added 31. HarnessWork added 213 lines, for
a net increase of 34 production Python lines. The component scan counted
4,330 Adapters lines, 6,195 Hosted lines and 109 directed Coding edges.
Coding has 52,558 directory lines and 1,006 externally attributed lines,
or 53,564 in total. This is 5,903 below fixed main and 38,564 above the
target. Full P1–P4 and native-platform acceptance remain open.

### Repository Goal evidence projection and assessment

In `721500b5d`, local and Hosted Repository Goal use the existing
[batch planning policy](../../../../src/loushang/harnesswork/goal/batch_planning.py)
to project inspect, repair, verification and review Work. The policy
reads the original reports through the admitted readers, preserves a
partial delegated result, and measures progress from the same inventory,
check outcomes and reviewed findings. The existing
[trusted review record](../../../../src/loushang/harnesswork/goal/tasks.py)
evaluates current verification and its exact review to determine the
Goal status. Coding provides the task's read ports, review identity and
coverage requirements, and the invalid-plan and no-progress limits.

The same 576 controlled observations matched between revisions. They
included busy, unresolved and missing evidence, stale verification,
single and conflicting approvals, rejection, planning limits, projected
partial Work and its progress bookkeeping. Both revisions passed the same
14 selected cases, including original local and Hosted verification and
review, review cancellation and failure, provider failure and resume,
cached command replay and cold reads. Scoped Ruff, mypy and documentation
checks passed.

Coding removed 133 lines and added 15. HarnessWork removed two and
added 147, so system production Python grew by 27 lines while Coding
shrank by 118. The original Coding observation and assessment methods
now call the HarnessWork operations. This batch added zero compatibility
entry points. Adapters has 4,212 lines. Coding contains 52,440 directory
lines and 1,006 externally attributed lines, or 53,446 in total. This is
6,021 below fixed main and 38,446 above the target. The component scan
found 109 directed internal edges. Full P1–P4 and native-platform
acceptance remain open.

### Repository Goal command staging and rechecks

In `aed7df217`, the original local and Hosted Repository Goal commands
use [HarnessWork Session Goal](../../../../src/loushang/harnesswork/integrations/session_goal.py)
to stage trusted verification and review. Session Goal reopens the accepted
task inputs, checks the current inventory, phase budget, command identity
and available Work slots, and prepares the original Work through the
existing controller. It clears staged input before releasing the command
scope on success, refusal or cancellation. Coding supplies the task
profile, phase budget, admitted verification and review builders, and
delegated candidate policy. The original Coding staging, host command
routing and dynamic task recheck bodies exited.

The 612 controlled comparisons matched, including the public command
signatures, phase refusal, foreign delegation, revoked Transcript source
and pending review and verification inputs. Scoped Ruff and mypy passed.
The baseline passed all 16 selected production-path cases. The migrated
revision passed 15 in its concurrent comparison. The pause and resume
case reported `CodingVerificationFailed` during initial verification in
that run and passed on a separate rerun. The selected cases cover command
replay, cancelled waiters, recording failures, and local and Hosted review.

Coding removed 223 lines and added 21. HarnessWork added 243 lines,
including the assessment hook declared in `4904c6f1d`. The result is a
202-line reduction in Coding and 41 lines of production Python growth.
No new compatibility entry points were added. The component scan counted
4,010 Adapters lines, 52,238 Coding directory lines and 109 directed internal
edges. Adding 1,006 externally attributed lines gives 53,244, down 6,223
from fixed main and 38,244 above the goal. Full P1–P4 and native-platform
acceptance remain open.

### Delegated Goal child construction and cold replay

In `51ccefc5f`, the
[HarnessWork delegation owner](../../../../src/loushang/harnesswork/integrations/delegation.py)
constructs the child family with the existing MultiAgent control and
Session subagent runtime. It checks that Work still admits child creation,
retains the new child runtime, and verifies that the child's selected model
matches the parent's admitted model. The same owner retains the tool
policy until child disposal succeeds. Coding supplies the concrete Session
factory, role, tool profile and Session admission check.

The
[Session Goal command scope](../../../../src/loushang/harnesswork/integrations/session_goal.py)
now owns execution-context selection and release. Coding's original
choice and view type names inherit the shared fields and validation.
In `bc7bbf5f8` cold replay derives its evidence contract from the same
delegated family settings that produce Work. The former Coding runtime
construction, scope selection, and duplicate replay binding bodies exited.

The 599 controlled observations matched, including the public choice,
execution policy and context view signatures, their serialization and
rejections, and the child creation arguments and registration. The
writer and cold reader use the same history codec, choice class, payload
key, phase and report roles. The same 14 selected cases passed on both
revisions, covering fresh, inherited and reused Sessions, cancellation
during creation and rounds, capacity refusal, retryable cleanup and cold
Work recovery. The final recording-contract commit also passed a separate
run of the real child reuse and cold Work proof case. Scoped Ruff and mypy
passed.

Coding removed 144 lines and added 37. HarnessWork removed four lines
and added 158. The net changes are a 107-line reduction in Coding and
47 additional production Python lines. The script counted 3,903 Adapters
lines and 109 directed internal edges. Coding has 52,131 directory lines
and 1,006 externally attributed lines, or 53,137 in total. This is 6,330
below fixed main and 38,137 above the target. Full P1–P4 and
native-platform acceptance remain open.

### Configured Continuity installation preparation

In `8dfbc6f1b`, Coding CLI Resume and TUI startup call the same configured
Continuity entry. [Installed Continuity Lifecycle](../../../../src/loushang/harness/session/plugin_lifecycle/_continuity_installed_plugins.py)
now checks the supplied materializer against the existing Package authority,
opens the default materializer, prepares private and temporary directories,
and opens the installed lifecycle. It binds the existing definition and
activation issuers to the exact layout, then passes them to the existing
recovery and publication operation after startup registration is handed off.
Coding supplies the fenced-route admission decision, layouts, materializer
and lifecycle factories, source trust, generation binding, and error policy.

The same 30 configured bootstrap and five CLI/TUI routing cases passed before
and after this change on Linux. The bootstrap cases exercise rejection before
writes, registration and materializer order, refusal of foreign Package
authority, cleanup before retry, restart from an exact installed revision,
and compatibility reconciliation. The CLI/TUI cases exercise routing into
the original entry, bind failure cleanup, and reuse of an already published
composition. Scoped Ruff and mypy passed.

Coding removed 66 lines and added 30, with zero new compatibility entry
points. Harness added 68 lines, for 32 additional production Python lines
across both roots. The former Coding installation closure and standalone
authority validation body exited. Composition has 5,773 lines, and the
Coding directory has 52,095 lines and 109 internal directed component edges.
With 1,006 lines attributed outside the directory, Coding has 53,101 lines,
down 6,366 from fixed main and 38,101 above the goal. Full P1–P4 and native
platform acceptance remain open.

### Offline private-data SDK command scope

In `e2ce8c39e` and `b7a7134d4`, the original
[Coding POSIX backup client](../../../../src/loushang/harness/package_product/_coding_posix_private_sdk.py)
and its CLI callers enter
[Package Product SDK custody](../../../../src/loushang/harness/package_product/_private_data_custody.py)
for offline command admission and Installation binding. Custody checks the
workspace and platform before opening the fenced Product. It resolves the
operation on the acquired reader or owner and supplies its Installation key.
The existing read and write scopes release their own resources. The
[expiry plan](../../../../src/loushang/harness/plugin_management/_private_data_expiry.py)
now checks its Installation for the SDK and operator paths on both platforms.
Coding supplies the Arch Installation identity, record types, owner
constructors and operator policy.

All 15 inspected SDK and plan-validator signatures matched fixed batch
base `af1135690`. The same 17 POSIX and modeled Windows cases passed on
the batch base and the initial migration, including the CLI and SDK archive
lifecycle with refusal, replay, restore and expiry. The 31 controlled
observations matched for successful
operations, unfenced refusal, workspace failure, and faults at reader and
writer acquisition, invocation and release. The final source commits passed
the seven selected workspace-refusal and modeled Windows CLI cases. Scoped
Ruff and mypy passed.

Coding removed 38 lines and added 21. Harness removed 14 and added 68,
for a 17-line Coding reduction and 37 additional production Python lines.
This batch added zero compatibility entry points. Package contains 14,813
lines, with seven outgoing and 12 incoming Coding dependencies. Coding has
109 internal directed component edges. Its 52,078 directory lines plus
1,006 lines attributed outside the directory total 53,084 lines. That is
6,383 below fixed main and 38,084 above
the goal. Full P1–P4 and native-platform acceptance remain open.

### Language server handshake and document synchronization

In `9722bce5d`, the Coding Plugin and standalone LSP binding use
[Workspace Process](../../../../src/loushang/harness/workspace/process/language_server.py)
for the language-server handshake, configuration replies, diagnostic
notification accounting and graceful exit. It runs on the existing bounded
JSON-RPC process transport. [Workspace Documents](../../../../src/loushang/harness/workspace/documents.py)
prepares and publishes full-text open and change notifications through the
existing version and rollback implementation. Coding supplies server
selection, the advertised client capabilities and retry policy, its typed
errors and snapshot, and the query tools.

The same 62 protocol, fake-launcher and document cases passed at batch base
`5dddbb56f` and the migrated revision. They cover initialization failure and
shutdown, cancellation, timeout, process replacement, document version
rollback and diagnostic accounting. The initialization request expression
matched exactly, and all 19 inspected signatures and resolved Python type
hints matched. The same four Linux cases passed with a real local process,
eager and deferred Plugin activation, and deferred Session reopen. The
batch base needed its own offline editable installation so its distribution
origin matched the checkout. Scoped Ruff and mypy passed. Both revisions
reproduced the existing core import-boundary and Harness component-cycle
test failures. The ownership review used archmethod revision `0f9bd3f`.

Coding removed 245 lines and added 53. Harness added 278 net, for 86
additional production Python lines overall. The original Coding client and
document manager names supply the retained SDK entries. This batch added
zero compatibility entry points. LSP has 4,096 lines and Coding has 51,886
directory lines with 109 internal directed component edges. Including the
1,006 lines attributed outside the directory gives 52,892 Coding lines,
6,575 below fixed main and 37,892 above the target. Full P1–P4 and native
platform acceptance remain open.

### Language server diagnostic publication and wire coordinates

In `45c36d416`, the Coding Provider forwards server publications to
[Harness Diagnostics](../../../../src/loushang/harness/diagnostics/language_server.py).
That inbox admits the report against its current document, normalizes the
diagnostic values, and supplies identity, order and measured size to the
existing versioned replacement and budget operation. Coding supplies the
configured limits, the document lookup, and its public diagnostic types.
[Workspace Process](../../../../src/loushang/harness/workspace/process/lsp_positions.py)
now validates and converts the UTF-16 coordinates used by both active
queries and passive diagnostics. Coding still projects the public position
and range records and supplies the original error classes.

The same 39 cases passed at batch base `402624fc5` and at the source commit.
They cover the Provider API, diagnostic publication and release, document
rollback, cancellation, and a real local language server on Linux. All 706
controlled observations matched, including malformed publications, stale
and future versions, duplicate reports, UTF-16 boundaries, 11 inspected
signatures, and protocol 2 through 5 pickle bytes for the original public
records. Scoped Ruff and mypy passed. Each new Harness module imports only
within its existing component or the standard library. The preceding
repository-wide import and cycle findings remain open.

Coding removed 347 lines and added 33. Harness added 460 lines, for 146
additional production Python lines overall. The original Coding position,
diagnostic and snapshot entry points bind the shared implementation. This
batch added zero compatibility entry points. LSP has 3,782 lines and Coding
has 51,572 directory lines with 109 internal directed edges. The 1,006
previously attributed external lines give 52,578 total, down 6,889 from
fixed main and 37,578 above the target. Full P1–P4 and native-platform
acceptance remain open.

### Language server supervision and declaration replay

In `8ec2347fc`, the same Coding foreground and Plugin routes use
[Workspace Process supervision](../../../../src/loushang/harness/workspace/process/language_server_supervision.py)
to apply the admitted launch environment, initialize the client, assemble
read-only status, and settle runtime-local diagnostics and documents.
It reuses the existing shared start, stop and replacement transactions.
Coding supplies the selected server, the launcher admitted by its Workspace,
and the public handle, status and error types.

In `4d0933aeb`, [the shared configuration codec](../../../../src/loushang/harness/workspace/process/language_server_config.py)
validates and freezes the declaration used by that supervisor. Provider
replay and discovery use the same decoder and canonical encoder. The shared
registry owns duplicate-ID refusal and sorted definition reads. Coding
supplies its defaults, executable admission and configuration precedence.
The existing Coding declaration and status names remain the nominal record
types for consumers.

The same 58 focused cases passed across batch base `969de33cc` and the two
source commits. They include request cancellation, cancelled startup waiters,
concurrent stop and close, startup and release failures, configuration
refusals, and a real local Linux process. All 246 controlled observations
matched, including server definition admission and canonical Provider
documents, public signatures and resolved types, and status pickle bytes.
The candidate passed all 88 cases in the twelve LSP test modules, including
the installed Plugin and deferred Session routes, and all 41 frozen
supervisor and transport cases. Scoped Ruff and mypy passed. The new production imports stay within Workspace
Process and the standard library on the Harness side.

Coding removed 567 lines and added 64 in these two commits. Harness added
676, so production Python increased by 173 lines overall. The existing
nominal entry points and product bindings are included in the Coding
count. Across the three LSP batches starting before `9722bce5d`, Coding
fell by 1,009 lines. LSP has 3,279 lines. Coding has 51,069 directory
lines and 109 internal edges. The 1,006 external lines bring the
attributed total to 52,075, down 7,392 from fixed main and 37,075 above
the goal. Full P1–P4, the repository-wide architecture findings, and
remaining native-platform acceptance stay open.

### Published and fenced Capability preparation preflight

In `c66a97d90`, the original Coding published Plugin and fenced Store
entry points both use the
[Session Capability preparation owner](../../../../src/loushang/harness/session/product_composition_assembly.py)
to admit the configurations, scope, exact base and approval inputs. The
published route hands decisions to the existing group cleanup custodian.
The fenced route prepares its approval state root after admission and uses
the same ordered plugin IDs for reopening and checking Store revisions.
Coding supplies the allowed configurations, Product classes and policies,
and the existing platform-specific state-root initializer.

All 383 controlled observations matched batch base `d728b739b`, including
configuration refusal, clock and cleanup validation order, the handoff to
the original state root and scope, and three entry signatures. The same
17 cases passed before and after the change. They include approval denial,
failed preparation cleanup and retry, eager and deferred fenced LSP
activation, and the shared Arch/LSP Session graph on Linux. The baseline
used its own offline editable installation to match its distribution
origin. Scoped Ruff and mypy passed.

Coding removed 124 lines and added 23. Harness removed five lines and
added 150, for 101 fewer Coding lines and 44 additional production Python
lines overall. Both paths reuse the same configuration type and ordering
checks. The Coding directory contains 50,968 lines and 109 internal
component edges. Composition has 5,672 lines. With the 1,006 lines attributed
outside the directory, Coding has 51,974 lines, down 7,493 from fixed main
and 36,974 above target. Full P1–P4 and native-platform acceptance remain
open.

### Base Plugin publication, managed replay and Store selection

The three existing Coding preparation entries now call the
[Session Base Plugin preparation owner](../../../../src/loushang/harness/session/product_composition_assembly.py)
in `9f6533156` and `db34f33c3`. Direct publication hands the original package
revision from Resources to the existing Session plan compiler. Managed
startup hands the exact replayed revision and its lease from Plugin Management
to the same compiler. Fenced Store selection uses Package Product's inert
manifest capture before compiling the plan. Coding supplies its reserved
Plugin request, contribution choices, Source, revision identifiers and error
types. The previous Coding assembly and Store plan compiler adapters exited.

The same 16 focused cases passed on batch base `1b137e368` and the candidate
on Linux. They cover ordinary fenced startup with the shared runtime lease,
managed replay of disabled state, crash-interrupted installation, corrupt or
changed committed state refusal, Session reopen, and simulated Windows Tool
selection. The final revision also passed the six direct Base Plugin cases
and two scoped architecture checks. All 1,168 controlled observations matched,
including the three entry signatures, ordered validation, policy revision,
the resource and lease handoffs, and exact refusal messages. Scoped Ruff and
mypy passed. The Harness dependencies between Session and Resources, Package
Product and Plugin Management already existed at batch base.

Coding removed 178 lines and added 42. Harness removed one line and added
203, for 136 fewer Coding lines and 66 additional production Python lines
overall. The existing three Coding entries keep their signatures and no new
compatibility entry was added. Composition has 5,536 lines. The Coding
directory contains 50,832 lines and 109 internal component edges. With 1,006
externally attributed lines, Coding has 51,838 lines, down 7,629 from fixed
main and 36,838 above target. Full P1–P4 and native-platform acceptance
remain open.

### Embedded and Hosted first-input preparation

In `31f731180`, the Embedded history-screen input and deferred Hosted
activation both call the
[Session first-input operation](../../../../src/loushang/harness/session/_resume_continuation.py)
before asking the original Transcript Writer to prepare the continuation.
Session uses the caller's current Product epoch, captures the selected
Plugin and optional Worker obligations, then acquires the input identifiers.
It binds the sorted obligations to the original V2 intent and chooses the
receipt settlement path. Plugin Approval and Worker activation keep their
existing state owners. The two Coding entries supply their existing admission,
identifier sources, Plugin choices and state path. The Coding effects carrier
and its settlement-binding method exited. The Embedded path still checks its
clock before allocating the Transcript record ID, and Hosted still takes its
stable request and record IDs from the admitted execution input.

The same 59 focused cases passed on batch base `6dee603ae` and the candidate
on Linux. They covered the Embedded inputs, changed epoch and subject fences,
cancelled or revoked preparation, and Hosted recovery without replay. All
40 controlled comparisons matched across effect combinations, failures before
input identification, owner ordering, and repeat settlement of the same
prepared intent. Scoped Ruff and mypy passed.

Coding removed 92 lines and added 68. Harness removed 11 lines and added
22, for 24 fewer Coding lines and 13 fewer production Python lines overall.
No new compatibility entry was added. Coding has 50,808 directory lines and
109 internal component edges. With 1,006 externally attributed lines, Coding
has 51,814 lines, down 7,653 from fixed main and 36,814 above target. Hosted
has 6,197 lines and Resume has 2,207. Full P1–P4 and native-platform
acceptance remain open.

### Language-server catalog discovery and selection

In `d35a8195c`, CLI `lsp status` and `lsp doctor`, ordinary Session startup,
and deferred LSP activation all use
[Workspace Process discovery](../../../../src/loushang/harness/workspace/process/language_server_discovery.py).
Workspace reads the bounded global and project files, applies configuration
precedence and masking, resolves eligible executables, and produces the same
catalog generation using its existing declaration codec. SDK definitions keep
their existing admitted route. Coding supplies the built-in servers, settings
paths, launch environment allowlist, and the rule that a project declaration
cannot introduce a new command or process environment override.

Queries use the [Workspace Process selector](../../../../src/loushang/harness/workspace/process/language_server_selection.py)
for filename and language matching, existing synchronous and asynchronous
workspace marker access, and candidate ranking. Coding still constructs the
original result and error types. Its configuration reads, discovery loop,
generation builder, selection loop and ranking implementation exited.

The same 19 focused cases passed on batch base `09dc21e63` and the candidate
on Linux. They cover discovery and selection, ordinary startup, deferred
activation and graph rollback. Six existing CLI cases also passed on the
candidate. All 374 controlled comparisons matched, including configuration
precedence, invalid and oversized inputs, executable admission order, exact
generation and record bytes, workspace boundary and root choices, and six
public signatures. Scoped Ruff and mypy passed.

Coding removed 440 lines and added 61. Harness added 477 lines, for 379
fewer Coding lines and 98 additional production Python lines overall. No new
compatibility entry was added. Coding LSP has 2,900 lines. The Coding
directory contains 50,429 lines and 109 internal component edges. With 1,006
externally attributed lines, Coding has 51,435 lines, down 8,032 from fixed
main and 36,435 above target. Full P1–P4 and native-platform acceptance remain
open.

### Language-server semantic query execution

In `817d80e0d`, the original Coding inspect-symbol and document-outline tools
run through [Workspace Process queries](../../../../src/loushang/harness/workspace/process/language_server_queries.py).
The shared operation selects the admitted server, starts or reuses its runtime,
checks the advertised capability, synchronizes the document and requests the
result. It normalizes the location, hover and symbol results using the same
Workspace reads and UTF-16 position codec. Coding keeps the public Tool and
result records, prompts, display budgets and Product error types. The old
query bodies, capability checks and result normalizers have exited Coding.

The same 24 focused cases passed on batch base `7e268d998` and the candidate.
They cover the Tool entry, protocol request and document-open order, unsupported
queries, bounded results and outlines, transient response retries, cancellation,
restart and shutdown. The 487 controlled comparisons matched hover and
outline wire shapes and bounds, public signatures, and the Coding Tools
record representation and pickle bytes. Scoped Ruff and mypy passed.
On Linux, the candidate also passed all four selected real-launcher and
installed/deferred Plugin cases and all 88 cases in the existing LSP suite.
Coding had fallen by 1,123 lines since the preceding full LSP suite run.

Coding removed 522 lines and added 39. Harness added 668 lines, for 483
fewer Coding lines and 185 additional production Python lines overall. The
existing two query methods keep their signatures and no new compatibility
entry was added. Coding LSP has 2,417 lines and Coding has 49,946 directory
lines with 109 internal component edges. With the 1,006 externally attributed
lines, Coding has 50,952 lines, down 8,515 from fixed main and 35,952 above
target. Full P1–P4 and native-platform acceptance remain open.

### Language-server Provider configuration and Bundle custody

In `3f74d962d`, the same builtin and installed LSP Plugin entries use the
[Harness Provider owner](../../../../src/loushang/harness/capabilities/language_server_provider.py)
for canonical configuration, admission of its declared Workspace Read and
Process Launch facets, lazy runtime creation, and Bundle disposal. The codec
reuses the existing exact Provider input and language-server definition
decoders. The Bundle uses the existing capability facet projection and
shared-owner checks before disposal. Coding supplies its Product identity,
configuration version, limits, public nominal records, facet views and
runtime factory. No workspace lookup or process launch is made during the
factory call. The original Coding configuration codec, facet operation adapters
and runtime-owner disposal implementation exited.

The same 18 focused cases passed on batch base `824a52261` and the candidate
on Linux, including exact builtin Plugin definition, Provider lifecycle,
installed execution, deferred activation, and reopening a dormant Session.
Three additional candidate cases covered shutdown retry and revocation of the
active deferred selection.
All 499 controlled comparisons matched, including exact wire fields, refusal
messages and ordering, malformed and oversized inputs, absent or malformed
Workspace facets, lazy Bundle assembly, and seven signatures. Scoped Ruff and
mypy passed.

Coding removed 176 lines and added 37. Harness added 269 lines, for 139
fewer Coding lines and 130 additional production Python lines overall. No
new compatibility entry was added. Coding LSP has 2,278 lines and Coding has
49,807 directory lines with 109 internal component edges. With the 1,006
externally attributed lines, Coding has 50,813 lines, down 8,654 from fixed
main and 35,813 above target. Full P1–P4 and native-platform acceptance
remain open.

### Language-server Session assembly and stop admission

In `22d73e7ac`, the standalone Coding SDK and installed LSP Provider share
[Workspace Process session assembly](../../../../src/loushang/harness/workspace/process/language_server_supervision.py).
It constructs the catalog, selector, document revisions, diagnostic inbox,
supervisor and query adapter in their original order. It joins the inbox to
the document snapshot reader and hands document counts and release to the
existing supervisor. Explicit `/lsp stop` now uses that supervisor's catalog
lookup and workspace boundary before constructing the same runtime key.
The supervisor remains responsible for process, document and diagnostic
retirement. Coding supplies the nominal constructors, error type and
boundary message. Its assembly and stop-admission bodies exited.

On Linux, baseline `79cc24865` and the candidate passed the same 26 cases,
including real local process launch, explicit stop and replacement, shutdown
and cancellation. Four additional candidate cases covered installed Plugin
queries and deferred Session shutdown retry. All 122 controlled comparisons matched, including the
assembly order, callback identities, failure interruption and ten signatures.
Scoped Ruff and mypy passed.

Coding removed 44 lines and added 16. Harness removed one line and added
66, for 28 fewer Coding lines and 37 additional production Python lines
overall. No new compatibility entry was added. LSP has 2,250 lines and
Coding has 49,779 directory lines with 109 internal component edges.
The 1,006 externally attributed lines give 50,785 in total, down 8,682
from fixed main and 35,785 above target. Full P1–P4 and native-platform
acceptance remain open.

### Hosted foreground admission and Continuity application preparation

In `11fb71c5a`, ordinary foreground startup and Continuity reopen use the
[AppHost foreground input](../../../../src/loushang/apphost/integrations/_foreground_application.py)
for ordered preflight, Product and Profile registrations and the final
application request. Foreground startup calls the existing AppHost catalog
admission and failed-construction settlement from the same owner. Continuity
still hands the prepared catalog and application to its original lease and
retry owner. Coding supplies scope and managed selection policy, exact Method
and Goal admission, its Product and Profile factories and resolver choice.
The old Coding registration, request assembly and common preflight bodies
exited.

The same 32 cases passed on Linux at batch base `e634c2b7c` and on the
candidate, including canonical create and resume, cleanup retry, lock and
adoption behavior. All 1,047 controlled input and registration comparisons
matched. All 23 Continuity probe cases passed before and after the probe was
pointed at AppHost's request constructor in `c7428951c`. They include 22
frozen traces and the existing cached-open case. Five additional candidate
cases passed for managed admission and real reconnect and reopen. Scoped Ruff and
mypy passed. The G12/G13 architecture checks had the same 11 passes and one
failure on both revisions. The failing G12 assertion looks for the create
identity fields in `session_product.py`, while the resolver carries them in
`session_control.py`.

Coding removed 106 lines and added 26. AppHost added 215 lines, for 80
fewer Coding lines and 135 additional production Python lines overall. The
Coding request and public foreground entry keep their signatures. No new
compatibility entry was added. Hosted has 6,117 lines, and Coding has 49,699
directory lines and 109 internal component edges. With 1,006 externally
attributed lines, Coding has 50,705 lines, down 8,762 from fixed main and
35,705 above target. Full P1–P4 and native-platform acceptance remain open.

### Hosted canonical identity and detached history candidate assembly

In `b5631173b`, [AppHost's canonical catalog](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)
uses the same identity policy for ordinary create, existing transcript reads,
and managed views. It derives the canonical filename, validates the create
identity against the selected scope, and projects the existing record. The
managed read also runs the Product's restore admission check within the same
record projection. Detached open constructs the candidate with the original
Writer factory under the existing catalog fence and failed-open cleanup.
Coding supplies the existing namespaces and formats, restore admission rule,
Session composition metadata, and concrete scope, record and binding types.

The same 49 focused cases passed on Linux at batch base `25b0a1e06` and on the
candidate. The older catalog values probe reported the same nine mismatches
on both revisions. Its recorded reference was kept intact. All 31 observations
matched between the actual batch base and candidate after normalizing only
the declared fixture paths and derived identity values. Three managed catalog
cases covering ordinary, CWD and home histories also passed. Scoped Ruff and
mypy passed. The existing G12 canonical identity assertion was retargeted to
the Session resolver in `f5ea52053`, keeping its checks for both identity
fields and the router's validate-before-route order. All 12 existing G12/G13
architecture cases passed.

Coding removed 92 lines and added 30. AppHost removed 17 lines and added
92, for 62 fewer Coding lines and 13 additional production Python lines
overall. No new compatibility entry was added. Hosted has 6,055 lines, and
Coding has 49,637 directory lines with 109 internal component edges. With
1,006 externally attributed lines, Coding has 50,643 lines, down 8,824 from
fixed main and 35,643 above target. Full P1–P4 and native-platform acceptance
remain open.

### Windows offline private-data SDK command scope

In `f2482b64b`, the existing Windows private-data CLI continues through the
same public Coding candidate client. Its 13 operations now execute inside
[Package Product SDK custody](../../../../src/loushang/harness/package_product/_private_data_custody.py).
Package Product admits the workspace and fence, opens the existing writable
or read-only authority, constructs the operation owner, executes the command,
and completes the original checks and cleanup. It reuses the same writable
fenced application and the same non-repairing reader. The old Coding write
scope, read scope, and fenced workspace admission bodies exited. Coding
binds the Arch types, Installation identity, plan admission, and concrete
storage policies.

The same 12 Linux cases passed on batch base `41d8c7d3a` and the candidate,
including CLI read-only dispatch and the restore transaction's cancellation
and cleanup order. A separate controlled comparison across all 13 SDK
operations matched 143 observations with inert owners, including failure
followed by retry, and all 16 public signatures. Scoped Ruff and mypy passed.
Native Windows effects and recovery across native filesystem changes still
require the original platform route.

Coding removed 71 lines and added 65. Harness removed 39 and added 54.
Coding fell by 6 lines and the production Python total grew by 9. The 65
Coding additions contain the operation bindings and no new compatibility
entry. Package has 14,807 lines. Coding has 49,631 directory lines and 109
internal component edges. With the 1,006 externally attributed lines,
Coding has 50,637 lines, down 8,830 from fixed main and 35,637 above target.
Full P1–P4 acceptance remains open.

### Interactive Goal task admission and Work

In `60f719278` and `a5ecf2183`, the existing local and Hosted Interactive Goal entries use
[HarnessWork Session Goal](../../../../src/loushang/harnesswork/integrations/session_goal.py)
to reserve the borrowed Session, prepare the workspace inventory, and publish
the task contract. HarnessWork also prepares the inspect, execute,
verification, and review Work, associates each with its original executor
and cancellation authority, and publishes or reads the existing evidence.
It reuses the Session reservation, scoped Work, report publication, and
verification routes. Coding supplies the Method selection and turns, proposal
vocabulary and prompts, workspace limits, and Coding Work and evidence
profiles. The old task publication, Work staging, and report execution
bodies exited Coding.

The same 25 local and Hosted cases passed on Linux at batch base `1c3ebd399`
and on `60f719278`. They cover original tool use, independent verification,
policy refusal, stale review, cancellation, failed publication, close
retry, disconnect, and cold reopening of the original journals. Six
controlled task action comparisons matched the Work operations, specs,
source facts and retained report bindings. Seven public signatures also
matched. After the typed admission follow-up, the two focused Hosted
publication and admission-race cases passed again. Scoped Ruff and mypy
passed.

Coding removed 220 lines and added 35. HarnessWork gained a net 223 lines,
for 185 fewer Coding lines and 38 additional production Python
lines overall. No new compatibility entry was added. Adapters has 3,718
lines. Coding has 49,446 directory lines and 109 internal component edges.
With 1,006 externally attributed lines, Coding has 50,452 lines, down
9,015 from fixed main and 35,452 above target. Full P1–P4 acceptance remains
open.

### Repository Goal action, report, and trusted review Work

In `007dbdb35` and `35e8ae2da`, the local Repository Goal and explicit
Hosted Repository Goal advance through
[HarnessWork Session Goal](../../../../src/loushang/harnesswork/integrations/session_goal.py)
for model-selected actions and trusted review. The existing closeout policy
prepares inspect, repair, verification, and review Work. It retains the
original local or delegated executor and cancellation authority, publishes
reports through the existing Work evidence codec, and reads original
verification, delegation, and review facts during replay. It uses the
existing Session admission, Work verifier, inventory and review checks, and
delegation coordinator. Coding supplies the accepted Method, prompts, budget
and review policy, Work and evidence profiles, and the delegated Session
policy. The old action staging, review binding, and report executor bodies
exited Coding.

The same six cases passed on Linux at batch base `ae5f374b7` and on the
candidate. They cover Hosted inspect, repair, verification, and review,
the local failed check, review replay and cold read, delegated child reuse,
and cancellation during verification and review. Four additional candidate
cases passed for an unknown review publication acknowledgement, verification
capacity and source checking, and shared planning bindings. Nine controlled
action comparisons matched the Work operation, spec, source and executor
binding, including refusal and a changed protected Method. Six inspected
signatures matched. Scoped Ruff and mypy passed.

Coding removed 252 lines and added 36. HarnessWork gained a net 215 lines,
for 216 fewer Coding lines and one fewer production Python line overall.
No new compatibility entry was added. Adapters has 3,502 lines. Coding has
49,230 directory lines and 109 internal component edges. With the 1,006
externally attributed lines, Coding has 50,236 lines, down 9,231 from fixed
main and 35,236 above target. Full P1–P4 acceptance remains open.

### Detached Hosted history authority and input identity

In `8d6a17ae5`, the original canonical Hosted resume candidate transfers its
detached source to
[AppHost Session control](../../../../src/loushang/apphost/integrations/session_control.py).
That controller uses the same source for plan subject identity, model reads,
read-side Goal recovery and input lookup. It owns the retained input lookup
identity and rechecks the selected subject after planning and before opening
the original Writer. Initial activation still uses the existing fenced
handoff, now with the attempt identity supplied by the same AppHost
preparation input. [Hosted presentation](../../../../src/loushang/apphost/integrations/_session_projection.py)
owns the detached resource and approval setup and release. Coding still
supplies the record codecs, writer factory, workspace and plugin policy,
and the concrete Session and activation records.

All 53 selected Linux cases passed at batch base `fb537ca2c`. The
candidate passed 51 on the first invocation. The two model and thinking
selection cases reached their existing scenario deadline while awaiting
input completion and passed when run separately as a pair. The original
read-only Goal recovery and stable resume submission tests also passed.
These cases cover stale attachments during Writer admission, unchanged
history after refusal, approval during first-input activation, and a
single durable record for a repeated submission. Scoped Ruff and mypy
passed. Two AppHost import inventories reported the same failures on the
batch base and candidate for the existing Hosted Goal and Resume consumers.

Coding removed 77 lines and added 18. AppHost added a net 114 lines, for
59 fewer Coding lines and 55 additional production Python lines overall.
No new compatibility entry was added. Hosted has 5,996 lines. Coding has
49,171 directory lines and 109 internal component edges. Adding the 1,006
externally attributed lines yields 50,177, down 9,290 from fixed main and
35,177 above target. Full P1–P4 acceptance remains open.

### Installed Hosted request preparation and local launch admission

In `79a4fedb6`, `d28ec043a`, `56d794815`, and `4daa597bf`, the ordinary, managed,
and explicit Work launch routes use
[AppHost foreground preparation](../../../../src/loushang/apphost/integrations/_foreground_application.py)
to bind discovery scope, installed Product and Profile identities, and the
selected execution capability. The existing
[Continuity preparation](../../../../src/loushang/apphost/integrations/_continuity_preparation.py)
creates the owner epoch and binds the existing file store before publishing
the unopened attempt. [AppHost local startup](../../../../src/loushang/apphost/local_application.py)
validates the managed invocation and Mux identity, checks storage separation,
selects the existing tunnel record, and owns command initialization through
the first continuity attempt. Coding supplies the nominal launch and
request types, concrete Session factory, Product admission selections,
shutdown budget, and the Method and Goal Profiles. The old Coding request assembly and
managed local admission bodies exited.

The installed request batch passed the same 30 Linux cases at base
`451f0855a` and on the candidate, with three additional real managed
reconnect and Continuity cases. The local launch batch passed the same 68
cases at base `79a4fedb6` and on the candidate, including identity refusal
before path I/O, storage isolation, startup cancellation and retry, and
settlement after handoff. Eighteen controlled comparisons matched the
foreground input fields, scope and execution selection, order of factory
calls, and Continuity construction. Three entry signatures matched. The
G11 installed execution ownership assertions passed in isolation. The full
G11 AppService consumer inventory reported the same pre-existing mismatch
on the batch base and candidate. Six focused startup cases passed after the
shutdown-budget follow-up. Scoped Ruff and mypy passed.

Coding removed 114 lines and added 51. AppHost gained 154 net lines, for
63 fewer Coding lines and 91 additional production Python lines overall.
No new compatibility entry was added. Hosted has 5,933 lines. Coding has
49,108 directory lines with 109 internal component edges. Adding the 1,006
externally attributed lines gives 50,114, down 9,353 from fixed main and
35,114 above target. Full P1–P4 acceptance remains open.

### Agent CLI entry, screen startup, and RPC workspace scope

In `ec5b6c2d0`, `794b01d42`, and `b46c83921`,
[Harness CLI entry](../../../../src/loushang/harness/cli/application.py)
owns the ordered entry checks, Wheel preflight, standalone Plugin
management, root command dispatch, and application host acquisition.
The shared session host binds the screen-first route to the same prepared
application, host, and runners. For the default Product RPC entry,
[Harness RPC](../../../../src/loushang/harness/host/rpc/routing.py)
binds the existing Plugin and Package command routes to the shared scope,
which clears the prior workspace pin before admitting the selected Session.
Coding still owns its grammar, legacy refusal text, workspace admission rule, command
inventory, runner choices, and concrete SDK clients.

The same 84 entry and screen cases passed on Linux at `fc9f04210` and on
the final candidate. The three RPC cases passed before and after the RPC
change, covering Session workspace replacement, Desired State commands,
and JSONL prompt delivery. Two additional candidate cases passed for real
Wheel installation and refusal of an invalid Theme Wheel. Scoped Ruff
passed. The scoped mypy comparison
reported the same 41 existing diagnostics before and after the changes.

Coding removed 202 lines and added 150. Harness gained a net 166 lines,
for 52 fewer Coding lines and 114 additional production Python lines
overall. No new compatibility entry was added. CLI has 3,583 lines,
Plugin Manager has 1,885, and Coding has 49,056 directory lines with
109 internal component edges. Adding the 1,006 externally attributed
lines gives 50,062, down 9,405 from fixed main and 35,062 above target.
Full P1–P4 acceptance remains open.

### POSIX Installation backup, restore and expiry

In `d433a9e96` and `270d098f4`, the existing
[Package Product custody](../../../../src/loushang/harness/package_product/_private_data_custody.py)
owns the POSIX Installation archive operations for both the original
[Coding CLI](../../../../src/loushang/coding/cli/plugin_private_data.py)
and [SDK](../../../../src/loushang/harness/package_product/_coding_posix_private_sdk.py).
The same Installation binding and offline Product fence now enclose backup
retention, snapshot and verification, restore preview and publication,
restore confirmation and reopening, and archive expiry and recovery.
Package Product reuses the existing tree IO, restore and expiry effects,
and journal transitions. Coding binds its Arch-only writer policy,
Installation and archive identities, preparation policy, and current
record and journal codecs. The three former Coding execution bodies and
the obsolete private fence alias exited. CLI and SDK signatures and the
persisted record formats retain their existing definitions.

The same 38 fault-injection cases matched the frozen traces at branch base
`db9afab05` and on the migration branch. They compare offline entry and
release, interrupted restore and expiry, reopening, replay, error
precedence, journal transitions, remaining files and descriptor release.
The probe changes redirect their injected ports to the current owners.
The same two real-archive lifecycle cases, three fenced CLI and SDK
lifecycle cases, and 16 record, journal and confirmation binding cases
passed on both independent checkouts on Linux. The CLI cases reopen the
retained archive in child processes and compare refusal, restoration,
independent confirmation, expiry, and replay through the original entries.
Scoped Ruff and mypy passed. The repository-wide import-boundary and
Harness cycle checks failed on both branch base and candidate, reporting
six boundary offenders and two cycles on each.

Coding removed 192 lines and added 80. The existing Harness components
gained 123 net lines, so production Python grew by 11 lines overall. The
80 Coding additions include the typed bindings in the existing owner
classes. No new compatibility entry or second journal was added.
Package has 14,695 lines and remains at in-degree 12 and out-degree 7.
Coding contains 48,944 directory lines and 109 internal component edges.
With 1,006 externally attributed lines, Coding totals 49,950, down 9,517
from fixed main and 34,950 above target. Native platform evidence and full
P1–P4 acceptance remain open.

### Hosted canary admission and Worker runtime handoff

The installed `loushang apphost canary` route now runs through the original
[AppHost Product Session owner](../../../../src/loushang/apphost/integrations/session_product.py)
for the entire ephemeral candidate lifetime. In `dc74ac939`, AppHost took
over allocating the static Session identity, preparing the admission sources
and borrowed Profile, attaching the candidate, and settling it. It reuses
the existing static catalog, Profile lease and ordered close path. The
[Coding canary](../../../../src/loushang/apphost/integrations/_coding_explicit_canary.py) supplies
the product identifiers, policy selection, shutdown budget and report.
The durable selection journal still gates the entire operation.

In `726ee7f17`, the same AppHost integration took over reading the opened
candidate, applying the existing Worker receipt and readiness checks, and
handing the joined Worker to the exact runtime close owner. It reuses the
existing Worker join and unpublished cleanup in Harness. The
[Coding Product factory](../../../../src/loushang/apphost/integrations/_coding_explicit_product.py)
continues to supply the typed attempt, error codes and non-owning binding
projection. The former Coding implementations of the static candidate and
Profile assembly, scoped runtime wrapper and receipt/status joining exited.

In `ce3a7ac87`, the existing [AppHost Launcher](../../../../src/loushang/apphost/launcher.py)
took over the foreground child request. The original request still uses the
same interpreter, isolated module invocation, environment and stream modes.
The Hosting contract dependency now lives at the launcher boundary.

On Linux, 59 canary, composition and Worker handoff cases passed on branch
base `d9e6e7bdd` and the final candidate. They run the installed native
entry, fail-closed control, cancellation and lease cleanup, exact receipt
and recovery checks, and retry of unsettled owners. Seven more foreground
client admission cases passed on both checkouts, including the launch of a
real child from a workspace with interpreter shadowing inputs. The original
G10 dependency check failed on the base because foreground argument
admission imported a Hosting process contract. It passes after moving that
construction to the existing launcher boundary. The final selected routes
passed 67 cases. Scoped Ruff and mypy passed.

Coding removed 155 lines and added 52, including the Product bindings.
AppHost gained 121 net lines, for 18 additional production Python lines
overall. The existing public signatures, report and durable journal wire
formats keep their definitions. Hosted has 5,832 lines, in-degree 1 and
out-degree 10. Coding contains 48,841 directory lines and 109 internal
component edges. With 1,006 externally attributed lines, Coding totals
49,847, down 9,620 from fixed main and 34,847 above target. Native platform
evidence and full P1–P4 acceptance remain open.

### Embedded and Hosted first Resume input

In `87e52b219`, the existing
[Session continuation owner](../../../../src/loushang/harness/session/_resume_continuation.py)
carries the first input from current epoch and effect-owner selection through
input identity assignment, Writer admission and the existing continuation.
It supplies the same attempt-shape guard to live admission and effect
settlement in both
[Embedded](../../../../src/loushang/coding/resume/embedded.py) and
[Hosted](../../../../src/loushang/coding/hosted/resume.py).
The existing Writer admission now negotiates participants before the fixed
continuation opens the transcript or prepares the Session. Coding retains
the Profile, input identity and clock sources, workspace and actor admission,
and the concrete Writer and Session bindings. The original continuation
entry and durable intent, user input and runtime records retain their
definitions.

The existing [approval interaction](../../../../src/loushang/harness/session/approval_interaction.py)
also owns Root permission actions and presenter detachment before Embedded
Resume has a Session. The Coding dataclass retains its original resolver,
settings and constructor. It borrows the Root's resolver throughout.

The same 142 cases passed on Linux in independent checkouts of branch base
`272407611` and the migration candidate. They cover Embedded first-input
coordination and native Worker participation, Writer capability and
publication checks, rejection and cleanup, and the original Hosted
execution submission, recovery and reuse of a stable input. Scoped Ruff
and mypy passed.

Coding removed 116 lines and added 104, including the typed ports and
product bindings. Harness gained 68 net lines, for 56 additional production
Python lines overall. The structural gain is one input admission and
settlement sequence for both entry points. Resume has 2,197 lines, in-degree
6 and out-degree 5. Hosted has 5,830 lines. Coding contains 48,829 directory
lines and 109 internal component edges. With 1,006 externally attributed
lines, Coding totals 49,835, down 9,632 from fixed main and 34,835 above
target. Native platform evidence and full P1–P4 acceptance remain open.

### Ordinary Worker selection and Session staging

In `204d5ddf7`, the original
[Session startup custody](../../../../src/loushang/harness/session/bootstrap_construction.py)
takes the explicit Worker request from runtime preflight through Session
admission. It carries the admitted native Product factory into the
existing workspace Catalog scope. There it obtains the exact Product
owner, invokes the existing ordinary Worker composition, then stages the
optional query Tool against the same graph. The existing Catalog rollback
and Plugin cleanup handle failures in the same scope. The
[Coding startup](../../../../src/loushang/coding/composition/bootstrap.py)
supplies the admitted Product factory classes, composition policy, concrete
Worker and Tool constructors, and error codes. The public Session inputs
and Worker record definitions retain their existing signatures and formats.

The same 57 cases passed on Linux on the independent branch base
`be3368a41` and on the candidate. They cover the original SDK signatures
and Session entry, rejection before borrowing an unmaterialized Worker
transcript, cleanup of an unbound runtime, the preserved Worker graph
relations and provider inputs, and the non-native selected Wheel,
receipt and retained-history route. The installed native Worker start
and settlement routes require separate platform evidence. Scoped Ruff
and mypy passed.

Coding removed 61 lines and added 24, including its explicit policy
bindings. Harness gained 83 net lines, for 46 additional production Python
lines overall. Composition has 5,499 lines, in-degree 13 and out-degree
14. Package has 14,695 lines. The Coding directory has 48,792 lines and
109 internal component edges. With 1,006 externally attributed lines,
Coding totals 49,798 lines, down 9,669 from fixed main and 34,798 above
target. The native platform routes and full P1–P4 acceptance remain open.

### Windows Installation restore and archive expiry

In `9a640e800`, the original
[Package Product custody](../../../../src/loushang/harness/package_product/_private_data_custody.py)
took over Windows restore, confirmation and expiry transaction admission.
The existing Coding private-data CLI and
[SDK](../../../../src/loushang/harness/package_product/_coding_windows_private_sdk.py)
continue to submit the same plans and confirmations. Package Product
enters the same native restore scope, yields the expiry transaction over
that original restore owner and descriptor, and releases the borrow
through ordinary or exceptional exit. The existing Plugin Management
native transactions still perform the filesystem effects and journal
transitions. The restore and expiry plan-to-transaction methods that were
previously split between Coding and those transactions now run in
Package Product. Coding supplies the Installation root resolver, Arch
bound types, preview, and original event and result formats.

Commits `ee6372916` and `0fe49e4cc` share journal access and transaction
opening with the existing Windows deletion owner. The original journal
access seam remains usable by deletion failure injection. The same 142
portable cases passed in Linux checkouts of branch base `2ec1dc4fd` and
candidate, including two new assertions of restore scope release after
normal and exceptional expiry exit. The frozen observations cover exact
readmission and replay, CLI/SDK scope and cancellation, effect failures,
remaining files and release order. Scoped Ruff and mypy passed. Native
Windows filesystem and process-reopen evidence remains open.

Coding removed 82 lines and added 50, including the exact typed bindings.
Harness added 75 net lines, for 43 additional production Python lines
overall. Package has 14,663 lines, in-degree 12 and out-degree 7.
The Coding directory has 48,760 lines and 109 internal component edges.
With 1,006 externally attributed lines, Coding totals 49,766, down
9,701 from fixed main and 34,766 above target. Full P1–P4 acceptance and
the final attribution review remain open.

### Base and installed Continuity binding

Commits `6337c493a` and `6455b2119` route the existing configured startup
through the same Coding base and installed binding entry points. The
[Continuity binding lifetime](../../../../src/loushang/harness/continuity/_binding_lifetime.py)
applies the existing Profile binder and Hub factory for both routes. It
retains the base composition, reserves the runtime slot before activating
an installed generation, and releases it through the existing settlement
and retry logic. The [Coding bindings](../../../../src/loushang/coding/composition/continuity.py)
supply the nominal composition and reservation types, Provider, activation
bridge and product policy. The product-local base composition constructor,
installed publication callback and unused retention helper have exited.
The public entry points and persisted formats retain their definitions.

The same 35 cases passed on Linux at branch base `6f50accf2` and final
production commit `6455b2119`. They cover configured startup, real plugin
restart, scope and policy rejection, explicit retry, shutdown and
cancellation, and one process-level Hub construction authority. Scoped
Ruff and mypy passed.

Coding removed 122 lines and added 32, including the product bindings.
Harness gained 63 lines, for 27 fewer production Python lines overall.
Session has 2,155 lines, in-degree 9 and out-degree 10. The Coding directory
has 48,670 lines and 109 internal component edges. With 1,006 externally
attributed lines, Coding totals 49,676, down 9,791 from fixed main and
34,676 above target. Full P1–P4 acceptance, remaining native platform
evidence and the final attribution review remain open.

### Owned, attached and staged Goal Session entry

Commits `ac4e96414` and `ea6d8fd65` move Goal Session acquisition to the
original [HarnessWork Session Goal lifetime](../../../../src/loushang/harnesswork/integrations/session_goal.py).
`CodingGoal.open` and the Repository Goal entry use it to open or restore the
original SDK Session and retire it on failed startup. `CodingGoal.attach`
and Interactive Goal use it to identify the persistent Transcript, bind the
current transport, and enter the existing Session execution scope. Hosted
Goal uses the same lifetime's staged entry with the AppHost-owned Session
and its current allowance. The existing initialization, publication guard,
writer-last cleanup and retained-owner retry handle these paths. The former
Coding acquisition, attachment, staged initialization and SDK disposal
sequences have exited. The [Coding adapter](../../../../src/loushang/coding/adapters/goal.py)
keeps its public calls, SDK factory inputs, prompts, planning policy, and
domain evidence. Goal and Work records retain their existing formats.

The same eight checks passed on Linux at branch base `e409ed765` and the
migration candidate. They cover failed construction retaining the cleanup
owner, early Session context rejection and the model-call architecture
inventory. Two targeted cases passed on `ea6d8fd65`, covering transport
replacement and the owned Session planning allowance. Scoped Ruff and mypy
passed.

The production-entry comparison at `e409ed765` and `ea6d8fd65` passed four
cases on each checkout: Embedded and Hosted business-result equivalence,
and Repository Goal review, pause/resume and cold read. The SDK persistence
case marked `requires_host_runtime` was skipped on both checkouts. An earlier
expanded selection was stopped to keep this batch focused after 67 baseline
and 56 candidate cases had passed without a reported failure.

Coding removed 127 lines and added 33, including the product factory and
policy bindings. HarnessWork gained 162 net lines, for 68 additional
production Python lines overall. Adapters has 3,408 lines, in-degree 4 and
out-degree 3. Coding contains 48,576 directory lines and 109 internal edges.
With 1,006 externally attributed lines, Coding totals 49,582 lines, down
9,885 from fixed main and 34,582 above target. Full P1–P4 acceptance and the
final attribution review remain open.

### Session language-server startup and commands

In `376577b99`, [Workspace Process discovery](../../../../src/loushang/harness/workspace/process/language_server_discovery.py)
captures the existing launch environment and explicit declarations at
Session startup. It resolves initial paths on both routes, discovers the
eager catalog at startup, and reopens the current settings paths when an
on-demand generation is prepared. Coding supplies its default servers,
source-admission policy and installation configuration factory.

The existing [Session Tool owner](../../../../src/loushang/harness/session/tool_owner_binding.py)
checks requested tool names and current permissions before preparing the
Session and joining the retained deferred slot. It filters the dormant Tool
projection without constructing a Provider. The original slot and published
generation continue to own rollback, retry and retirement.
[Session command execution](../../../../src/loushang/harness/session/commands/execution.py)
now uses one argument parser for local execution and Hosted mutation
classification. It observes or stops the exact existing server, with the
same structured status and errors. Coding keeps the command descriptor,
disabled message, display formatter and public functions. The old Coding
catalog read, deferred admission, Tool filtering, and command bodies exited.

The same 12 focused cases passed on Linux at branch base `e7e1ca0b5` and
the candidate. They exercise eager and deferred installed Plugin execution,
disabled routes, deferred shutdown retry, dormant Session reopen, command
syntax and status, and Hosted read/write admission and stop. The first
baseline ran against unrelated editable metadata and failed distribution
admission. An independent editable install of the baseline resolved those
failures. Scoped Ruff and mypy passed.

Coding removed 158 lines and added 43, including the product bindings.
Harness gained 179 net lines, for 64 additional production Python lines
overall. Composition has 5,481 lines, Session has 2,149, and LSP has 2,159.
The Coding directory contains 48,461 lines and 109 internal component edges.
With 1,006 externally attributed lines, Coding totals 49,467 lines, down
10,000 from fixed main and 34,467 above target. Full P1–P4 acceptance and
the final attribution review remain open.

### Worker Canary Product and Session admission

In `34426712a`, the existing
[Worker attempt lifecycle](../../../../src/loushang/harness/worker/_product_attempt_lifecycle.py)
classifies missing, disabled, degraded and selected routes at the
[Coding Canary entry](../../../../src/loushang/harness/worker/_product_attempt_lifecycle.py).
Only the selected route checks the caller's Product Session evidence and
rechecks the original locator through Transcript discovery. It then resolves
the admitted start-gate types and binds the same POSIX or Windows native
profile, activation coordinator and Hosting route. Coding still supplies the
Product label, fingerprint, validator, native profile IDs, error type, status
record and lazy start-gate types. The former Coding classification sequence,
Session evidence checks and Current attempt wrapper have exited. The public
signature, durable records and runtime settlement order retain their forms.

The same 32 focused cases passed on Linux at base `d55df71bc` and candidate
`67b077aea`. They exercise the default route, exact Session evidence, source
conflicts, required and optional failures, rollback, recovery, gate handling
and portable Windows dispatch. The existing architecture assertions follow
the moved implementation. Scoped Ruff and mypy passed. Native Windows
execution evidence remains open.

Coding removed 75 lines and added 14, including its policy bindings. Harness
gained 62 net lines, for one additional production Python line overall.
Hosted has 5,769 lines, in-degree 1 and out-degree 10. The Coding directory
has 48,400 lines and 109 internal component edges. With 1,006 externally
attributed lines, Coding totals 49,406 lines, down 10,061 from fixed main
and 34,406 above target. Full P1–P4 acceptance and final attribution review
remain open.

### Offline Extension and Plugin authoring entry

Commits `a8b367680` and `ba44ca138` route the installed Extension command
through the existing [CLI application](../../../../src/loushang/harness/cli/application.py).
It parses the command and emits the same scaffold and smoke reports.
[Tool authoring](../../../../src/loushang/harness/tools/authoring.py)
publishes the same echo scaffold with an exclusive create. The original
[Plugin authoring proof](../../../../src/loushang/harness/plugin_authoring/_offline_smoke.py)
now binds the canned model and retains its registration through Session
disposal for both the Extension Tool and data Wheel proofs. It uses the
existing Session custody and verification logic. Coding supplies the
installed command/profile names, disposable Product inputs, original
model identities, Session builders and Theme presentation. The former
Coding parser, source publication and repeated offline transport setup
have exited. The public entry points, generated bytes and report fields
retain their forms.

The same eight Linux behavior cases passed at branch base `a7f673c5b` and
candidate `ba44ca138`. They cover no-replace scaffolding, offline Tool use,
failed source/selection reports, Skill and Prompt prepared input, Theme
consumption and refusal before claiming Plugin selection. The existing raw
Plugin package boundary inventory also passed on both checkouts. Scoped
Ruff and mypy passed.

Coding removed 128 lines and added 53, including product bindings. Harness
gained 187 net lines, for 112 additional production Python lines overall.
Authoring has 352 lines, in-degree 0 and out-degree 6. The Coding directory
has 48,325 lines and 109 internal component edges. With 1,006 externally
attributed lines, Coding totals 49,331 lines, down 10,136 from fixed main
and 34,331 above target. Full P1–P4 acceptance and final attribution review
remain open.

### Workspace import-graph Provider configuration and custody

In `0d753389a`, the existing Arch Plugin entry in
[Coding](../../../../src/loushang/coding/arch/_provider_api.py)
delegates its closed configuration, Workspace facet admission, construction
and disposal to the [Harness Provider](../../../../src/loushang/harness/capabilities/import_graph_provider.py).
Harness admits the original Read, List and Search facets before creating the
existing ImportFactCache and WorkspaceImportGraph. The original facet binding
and disposal checks use one graph owner. Arch and LSP use the same
[Product admission check](../../../../src/loushang/harness/capabilities/provider_binding.py)
before reading configuration or capabilities. Coding supplies the nominal
configuration, Provider and facet views, quota and version policy, and
Windows Product cache writer. The old Coding codec, facet validation,
cache construction and disposer bodies have exited. The wire fields and
cache name retain their forms.

A controlled comparison matched 40 canonical and rejected configuration
inputs and five public signatures at branch base `eb618cbac` and the
candidate. It covers error codes, messages, field order, direct construction
and decoded wire values.

The same 18 focused Linux cases passed on both revisions. They exercise
virtual Workspace sources, cancellation before cache publication, closed
Bundle disposal, foreign Product rejection, Arch-only startup and the
installed Arch and LSP composition. Scoped Ruff and mypy passed. The
Windows ACL writer remains an injected binding and was not exercised on a
native Windows host in this batch.

Coding removed 126 lines and added 27, including its bindings. Harness gained
180 net lines, for 81 additional production Python lines overall. Arch has
778 lines, in-degree 4 and out-degree 2. The Coding directory has 48,226 lines
and 109 internal edges. With 1,006 externally attributed lines, Coding totals
49,232 lines, down 10,235 from fixed main and 34,232 above target. Full
P1–P4 acceptance and final attribution review remain open.

### Windows private-data SDK command ownership

In `29c068b73`, the installed private-data CLI and the direct
[Coding Windows candidate client](../../../../src/loushang/harness/package_product/_coding_windows_private_sdk.py)
run the same thirteen backup, status, deletion, restore and expiry
operations through the existing
[Harness Package Product private-data owner](../../../../src/loushang/harness/package_product/_private_data_custody.py).
The shared SDK implementation validates submitted deletion, restore and
expiry plans before opening their respective Product routes. It invokes the
same native operation owners under the existing read and write custody.
Coding binds the exact Arch Installation, the nominal record and owner
types, the candidate opt-in and the workspace identity. The prior Coding
command bodies have exited. The factory signature, method parameters,
specialized result types, journal formats and existing close ordering
retain their forms.

The same 15 portable cases passed on Linux at `26d0ac1af` and `29c068b73`.
They cover CLI routing, read-only restore and expiry observations, refusal
before opening, and restore success, cancellation and exceptions at the
Product fence, backup verification, target binding and transaction exit.
The factory and 14 public client methods and properties match after
specializing the inherited annotations. The existing Package boundary
inventory, scoped Ruff and mypy passed. Linux skipped both selected
Windows-native recovery cases.

Coding removed 175 lines and added 27, including the product bindings.
Harness gained 227 lines, for 79 additional production Python lines
overall. Package has 14,515 lines, in-degree 12 and out-degree 7. The
Coding directory has 48,078 lines and 109 internal edges. With 1,006
externally attributed lines, Coding totals 49,084 lines, down 10,383
from fixed main and 34,084 above target. Full P1–P4 acceptance and final
attribution review remain open.

### POSIX private-data SDK and read ownership

In `547b11db1`, the installed private-data command and the direct
[Coding backup client](../../../../src/loushang/harness/package_product/_coding_posix_private_sdk.py)
now dispatch their SDK operations in the existing
[Harness Package Product private-data owner](../../../../src/loushang/harness/package_product/_private_data_custody.py).
Harness applies the same submitted-plan checks and uses the original
Product lease for backup, restore, confirmation and expiry. The read
owner also executes backup verification, deletion and restore preview,
confirmation verification and expiry preview under the existing
non-repairing lease. It checks the current workspace and Desired state
before observing history and rechecks workspace identity before closing
the SDK read. Coding supplies the Arch layout, codecs, record and
operation owner types, expiry policy and local actor. The old Coding
command bodies and two one-use archive bindings have exited. The SDK
factory, operation and reader parameters, specialized result types,
alias, and dataclass fields keep their original shapes.

The same 22 focused Linux cases passed at branch base `146695b21` and
`547b11db1`, including the complete SDK backup, restore, confirmation
and expiry workflow. All four existing deletion owner cases passed on
the candidate, including interruption after rename, before receipt,
and detection of tombstone drift. A separate 18-case comparison also
passed on both versions, including the portable Windows CLI entries.
The existing Package boundary inventory, scoped Ruff and mypy passed.

Coding removed 163 lines and added 52, including product bindings.
Harness gained 200 net lines, for 89 additional production Python lines
overall. Package has 14,404 lines, in-degree 12 and out-degree 7. The
Coding directory has 47,967 lines and 109 internal edges. With 1,006
externally attributed lines, Coding totals 48,973 lines, down 10,494
from fixed main and 33,973 above target. Full P1–P4 acceptance and final
attribution review remain open.

### Startup capability routing and configuration roots

In `a85639699`, [Harness Session startup](../../../../src/loushang/harness/session/bootstrap_construction.py)
decides whether the managed Plugin startup needs a temporary root. The
Catalog custody prepares only requested configurations and chooses the
existing temporary, legacy or Product private-data root before calling
the Product factory. It also handles the declared management-disabled
outcome for eager preparation. When a dormant Capability is first used,
the same owner selects fenced or managed preparation, passes the managed
cleanup directly to the existing failure custodian, and attaches the
temporary-root cleanup to the acquired fenced preparation. Coding
supplies Plugin IDs, stable directory names, configuration factories,
the management-disabled code, and exact first-party approval policy.
The Coding root choice, eager suppression and deferred dispatch bodies
have exited.

The same six Linux cases passed at branch base `50f1f6e30` and the
candidate. They cover legacy disable, managed base startup, dormant LSP
activation and reopen, cleanup retry, and late Session construction
rollback. The Catalog route that compiles LSP and configured resources
without a base Plugin also passed. Seven existing RCP5 architecture
assertions passed. The other two failed identically on both revisions:
the exact-v4 source inventory and the expected v4 consumer in refresh
still refer to the earlier skill Catalog implementation. Scoped Ruff
and mypy passed.

Coding removed 115 lines and added 80, including the Product bindings.
Harness gained 49 net lines, for 14 additional production Python lines
overall. Composition has 5,446 lines, in-degree 13 and out-degree 14.
The Coding directory contains 47,932 lines and 109 internal edges. With
1,006 externally attributed lines, Coding totals 48,938 lines, down
10,529 from fixed main and 33,938 above target. Full P1–P4 acceptance
and the final attribution review remain open.

### Hosted detached Resume Catalog and bounded history reads

In `ffb760b4b`, the
[canonical AppHost Catalog](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)
takes a discovered reference through Header preview, snapshot, display
binding and candidate construction. It checks the same source revision
before and after reading, retains the original selected Writer factory,
and closes a display if candidate delivery fails. Both the direct Hosted
and Managed Catalogs use those operations.
[Harness Session Resume](../../../../src/loushang/harness/session/_resume_continuation.py)
applies the snapshot budget and reads the Header, selected branch or
unverified tail through its existing transcript readers. Coding binds
the history codecs, nominal result and display types, and the public
call signatures. The old Coding candidate and read bodies and four
one-use AppHost delegations have exited.

The same 27 Linux cases passed at base `64f8243b7` and `ffb760b4b`,
covering Hosted selection, source drift, original Writer transfer,
Embedded selected paths and tails, and first-input activation. Four
additional Managed Catalog cases passed on the final implementation.
Seven public entry signatures matched after specializing the Catalog
method types. Ruff and scoped mypy passed. The existing G11 consumer
inventory failed identically on both revisions because it omits the
existing foreground application consumer.

Coding removed 75 lines and added 24, including the product bindings.
Harness gained 29 and AppHost gained 23, for one additional production
Python line overall. Hosted has 5,728 lines and Resume has 2,187.
The Coding directory has 47,881 lines and 109 internal edges. With 1,006
externally attributed lines, Coding totals 48,887 lines, down 10,580
from fixed main and 33,887 above target. Full P1–P4 acceptance and final
attribution review remain open.

### Prepared Session assembly, registration and runtime lease claims

In `4e69f03ea`, ordinary and Hosted Agent Sessions use the existing
[Harness Product composition owner](../../../../src/loushang/harness/session/product_composition_assembly.py)
to admit the supplied assemblies before reading Worker or Workspace
evidence. It enforces the mutually exclusive base routes, requires a
composed legacy base after Product evidence has been checked, and
claims eager capability owners before the original base Session lease.
The [Session registration owner](../../../../src/loushang/harness/session/tool_owner_binding.py)
resolves exact capability Tool owners and selects the managed or fenced
base pack for registration. The startup owner chooses when an ambient
execution provider is available to Tools. Coding binds the nominal
assembly and pack types, Plugin IDs, nominal error label, and runtime
claim identity.

The same six Linux cases passed at branch base `d8603021e` and the
candidate, covering Worker and capability admission rejection,
dual-capability startup rollback, dormant LSP activation, ephemeral
lease/root cleanup, and Hosted first input. The late construction
rollback case and three additional registration and shared-lease cases
passed on the candidate. The existing exact Tool and Command publisher
architecture assertion, scoped Ruff and mypy passed. The AgentSession
constructor signature matches the base.

Coding removed 98 lines and added 46, including the Product bindings.
Harness gained 130 net lines, for 78 additional production Python
lines overall. Session has 2,106 lines and Composition has 5,437.
The Coding directory has 47,829 lines and 109 internal edges. With
1,006 externally attributed lines, Coding totals 48,835 lines, down
10,632 from fixed main and 33,835 above target. Full P1–P4 acceptance
and final attribution review remain open.

### Fenced Package state, preview and Session opening

In `b418971c7`, the
[Harness Package Product owner](../../../../src/loushang/harness/package_product/_application_runtime.py)
admits the lifecycle layout and native epoch before recovering management
state. It feeds the selected scope, epoch and current-admission checks
to the backup topology owner, and publishes the recovered journal set.
It also admits the layout before opening a read-only manifest preview
and binds both native Session routes to the selected state and workspace
scope. The original workspace witness calls the admitting factory from
Harness. Coding retains the concrete state and witness types, installed
Source and journal policies, and the public opening functions.

The same seven Linux cases passed at base `3129c7bf1` and
`b418971c7`. They cover Resume revocation before state recovery and
after the backup GC gate, confirmation ownership, a shared Session
runtime lease, Hosted first input, and an inert preview that preserves
the persisted files. Seven public signatures, both record layouts and
three refusal messages matched the base. The existing single
Desired State writer assertion, scoped Ruff and mypy passed. Native
Windows execution remains to be verified.

Coding removed 95 lines and added 25, including the Product bindings.
Harness gained 88 net lines, for 18 additional production Python lines
overall. Package has 14,334 lines, in-degree 12 and out-degree 7. The
Coding directory has 47,759 lines and 109 internal edges. With 1,006
externally attributed lines, Coding totals 48,765 lines, down 10,702
from fixed main and 33,765 above target. Full P1–P4 acceptance and
final attribution review remain open.

### Package repair client and transport evidence

In `f9bac423f` and `5b6790364`, the
[Harness Package repair client](../../../../src/loushang/harness/package_product/_application_runtime.py)
admits the action and operation ID, rechecks workspace identity on
both sides of opening the original fenced application, holds that
application through repair, and closes it on completion or failure.
The [Package contract](../../../../src/loushang/harness/resources/packages/product_contract.py)
owns the checkpoint and settlement record projection. The
[RPC repair owner](../../../../src/loushang/harness/host/rpc/commands/package_repair.py)
delegates to the bound local client after checking its original
Product and scope. Coding retains its public SDK and RPC types,
installed application opener, byte budget and error identity.

The same 17 Linux cases passed at base `3eaeb430a` and during the
migration. They cover workspace replacement before and after opening,
unbound factory release, scoped result validation, terminal redaction,
and committed-handoff recovery through startup, SDK, CLI, RPC and TUI.
The final revision passed 13 of the same cases rerun after the type
correction, including real RPC handoff recovery.
Eight public signatures, three record layouts, four result documents
and RPC scope matched the base. The existing Package boundary assertion,
scoped Ruff and mypy passed.

Coding removed 57 lines and added 29, including the Product bindings.
Harness gained 75 net lines, for 47 additional production Python
lines overall. Package has 14,306 lines, in-degree 12 and out-degree 7.
The Coding directory has 47,731 lines and 109 internal edges. With
1,006 externally attributed lines, Coding totals 48,737 lines, down
10,730 from fixed main and 33,737 above target. Full P1–P4 acceptance
and final attribution review remain open.

### Fenced Plugin Desired State clients

In `d14e6a88c`, the
[Harness workspace command client](../../../../src/loushang/harness/cli/plugin_management.py)
validates the bound workspace, checks the Product fence at client opening and
command admission, and opens the existing command ports with the pinned
workspace guard. The
[Harness Desired State route](../../../../src/loushang/harness/plugin_management/desired_command.py)
owns RPC submission, lookup and repair through those same ports. Coding still
supplies the layout and fenced owner, nominal SDK and RPC types, error codes,
and the distinct SDK, TUI and RPC actor identities and policy revisions. The
CLI continues using its original actor and the same durable Desired State
owner. Journals and recovery cross-checks stay with their existing owners.

The Linux comparison exercises exact revision conflicts, idempotent resubmits,
workspace replacement before and during owner opening, missing locks,
exclusive actor repair, and pending operation recovery across CLI, TUI, SDK
and JSONL RPC. The same 86 Linux cases passed before and after migration.
Five Windows-specific cases were skipped in both runs. The existing
Package ownership and JSONL route assertions passed on the candidate.
Both client dataclass layouts and 12 public callable signatures
match the baseline `c6ffbe65d`. Ruff and scoped mypy passed. The private
Product identity annotation added in `a3d650e62` contributes two stub lines,
which the physical Python source metric excludes.

Coding removed 84 lines and added 30, including the Product bindings.
Harness added 115 and removed 5, for 56 additional production Python lines
overall. Plugin Manager has 1,831 lines, in-degree 5 and out-degree 5.
The Coding directory has 47,677 lines and 109 internal edges. With 1,006
externally attributed lines, Coding totals 48,683 lines, down 10,784 from
fixed main and 33,683 above target. Full P1–P4 acceptance and final attribution
review remain open.

### Hosted execution claims and close ownership

In `1d796d8c3`, the
[AppHost Session adapter](../../../../src/loushang/apphost/integrations/session_control.py)
checks the exact control and close owner before claiming live execution.
The same component now validates the projected Runtime, profile lease,
binding, and admitted scope, releases a failed construction claim, and
guards model changes against interactive Goal, title, and execution state.
The existing foreground owner still closes the profile lease before closing
the original Runtime Session. Coding supplies the admitted binding types,
including history and deferred Resume, and retains its Product commands,
Goal policy and profile selection. Three Coding constructor and factory
signatures match the base `5c969cf52`.

The same 21 Linux cases passed at the base and during the migration, with
two additional architecture checks on the candidate. The final revision
also passed four focused tests for the interactive Goal gate, managed claim
rollback, duplicate claim refusal, and stable Resume input. Scoped Ruff and
mypy passed. The G11 source inventory showed the same unlisted foreground
consumer on both revisions. After `c4adb7fdb` recognized that existing
consumer, the full G11 assertion passed. Native platform evidence is open.

Coding removed 35 production Python lines and added seven. AppHost gained
54 net lines, including the shared ports for the live claim and the
compatibility re-export. The production Python total gained 26 lines.
Hosted has 5,700 lines, in-degree 1 and out-degree 10. The Coding directory
has 47,649 lines and 109 internal edges. With 1,006 externally attributed
lines, Coding totals 48,655 lines, down 10,812 since fixed main and 33,655
above target. Full P1–P4 acceptance and final attribution review remain open.

### Managed Plugin startup custody

In `cb4ed49e6`, the
[Harness Session construction owner](../../../../src/loushang/harness/session/bootstrap_construction.py)
keeps the original lifecycle and materializer, the admitted primary assembly,
and the separate eager and deferred cleanup leases. Eager preparation passes
the admitted base and plan seed to the existing compiler. First use of the
deferred capability creates a request from the selected Plugin IDs with its
own cleanup lease. Both routes keep the same workspace authority and process
startup owner. Coding supplies its lifecycle layout, product compiler, request
policy and diagnostics. The ephemeral and durable paths keep their existing
startup recovery and cleanup order.

The same 17 Linux cases passed at base `b3cf19c3b` and candidate
`cb4ed49e6`. They cover real eager and demand-driven LSP, reopening after
first use, retryable close, admission refusal, preservation of the recorded
legacy disable, and failed startup diagnostics. The two existing Session
construction and Capability dependency assertions passed. Eight bootstrap
callable declarations match the base. Scoped Ruff and mypy passed.

Coding removed 128 Python lines and added 61, for a net reduction of 67 lines.
Harness added 94 and removed six, for a production Python increase of 21
lines overall. Composition has 5,370 lines, in-degree 13 and out-degree 14.
The Coding directory has 47,582 lines and 109 internal edges. With 1,006
externally attributed lines, Coding totals 48,588 lines, down 10,879 from fixed
main and 33,588 above target. Full P1–P4 acceptance, native platform evidence
and final attribution review remain open.

### Worker symbol query Provider and facet policy

In `4bf232d81`, the
[Harness Worker facet owner](../../../../src/loushang/harness/worker/facet_owner.py)
uses one read-only symbol query profile for the Provider declaration, exact
owner allowlist, facet binding and bounded text decoder. The ordinary Session
and explicit operator query use that same owner policy. It still checks the
current snapshot before admitting the facet, and the existing proxy still
rechecks it when issuing a grant. Coding supplies the capability and facet
identities, Provider and policy names, symbol validation and result limit.

The same 13 Linux cases passed at `2f1c10027` and the candidate. They cover
the installed Product candidate with supplied native facts, detached operator
selection and disposal, and query interruption, invalid results and revoked
grants in the Harness adapter. The candidate also passed the frozen Session
composition probe and current-route ownership assertion, for 63 passing
cases in the run. Direct comparison matched six public function signatures,
Provider values, the owner snapshot, eight decoder inputs and four facet
grant or refusal cases. Scoped Ruff and mypy passed. Installed native Worker
execution was outside this test run.

Coding removed 56 production Python lines and added 20 for its bindings.
Harness added 97 and removed three, for 58 additional production Python lines
overall. Package has 14,270 lines, in-degree 12 and out-degree 7. The
Coding directory has 47,546 lines and 109 internal edges. With 1,006
externally attributed lines, Coding totals 48,552 lines, down 10,915 from
fixed main and 33,552 above the target. Full P1–P4 and final attribution
remain open.

### Workspace Plugin read SDK and support evidence

In `70e9f714f`, the
[Harness workspace read client](../../../../src/loushang/harness/cli/plugin_management.py)
builds typed preview and explanation requests while it holds the original
workspace witness. The
[support evidence owner](../../../../src/loushang/harness/plugin_management/support_evidence.py)
reads management and preview evidence and rechecks the original owners before
projecting status. The
[fenced Package operation reader](../../../../src/loushang/harness/package_product/_application_runtime.py)
applies Product repair guidance after its final workspace check. The SDK
and TUI use the shared read client. The RPC explanation continues through the
same fenced reader with its Session workspace witness. Coding supplies the
workspace layout, composition choice, repair text, Product error identity and
nominal SDK and RPC bindings.

The same 33 Linux cases passed at base `8a00754a4` and candidate
`70e9f714f`. They include workspace replacement during read binding and epoch
opening, SDK, TUI and RPC observations, support evidence drift, and interrupted
retention handoff evidence. The two existing cold-entry tests and the
Package boundary ownership assertion also passed. Eleven signatures and
both nominal dataclass layouts match. Scoped Ruff and mypy passed.

Coding removed 44 production Python lines and added 18. Harness added 111
and removed two, for a production Python increase of 83 lines overall.
The new code includes the explicit read-side interfaces that keep the
workspace witness and both evidence owners together. Plugin Manager has
1,805 lines, in-degree 5 and out-degree 5. The Coding directory has 47,520
lines and 109 internal edges. With 1,006 externally attributed lines, Coding
totals 48,526 lines, down 10,941 from fixed main and 33,526 above the target.
Full P1–P4 acceptance and final attribution remain open.

### Fixed Hosted Method selection and Work ownership

In `80625a0ba` and `e295008af`, the
[AppHost fixed Method selection](../../../../src/loushang/apphost/integrations/_fixed_method.py)
deep-freezes the declared descriptor, computes its stable digest, and
validates the projected fixed plan before admission. The
[AppHost Session adapter](../../../../src/loushang/apphost/integrations/session_control.py)
owns the Method Work runtime, the retained invocation, its observation and
disposal. It opens Work on the original Session through the existing
HarnessWork adapter and execution guard. Coding keeps the nominal Method
and Hosted Session types, its domain plan compiler, the selected Method step
and prompt adapters, and the Product Work profile.

The same 20 Linux cases passed at base `05e9f1e52` and the candidate.
They cover two-step execution on the original Session, the fixed-plan
admission and recording limits, cancellation and cleanup retry, retained
owner observation, and release after successful close. The G11 ownership
assertion passed. Six public callable signatures, the selection dataclass
layout, and seven descriptor and plan cases matched the baseline, including
the digest and the prepared turns. Scoped Ruff and mypy passed.

Coding removed 147 production Python lines and added 28. AppHost gained
203 lines net, for 84 additional production Python lines overall. The
Product bindings retain the public entry and reuse the shared invariants
with the same existing Work runtime. Hosted has 5,581 lines, in-degree 1
and out-degree 10. The Coding directory has 47,401 lines and 109 internal
edges. With 1,006 externally attributed lines, Coding totals 48,407 lines,
down 11,060 from fixed main and 33,407 above the target. Full P1–P4,
native platform evidence and final attribution are open.

### Hosted Goal admission and retained owner

In `94db49a05`, the
[AppHost Session adapter](../../../../src/loushang/apphost/integrations/session_control.py)
owns the one-shot Goal binding, invocation admission, progress and full
observation, and retryable close. It installs the invocation into the same
execution guard and releases Work references after Session close. The
[foreground launch validator](../../../../src/loushang/apphost/integrations/_foreground_launch.py)
also checks the original Goal workspace and rejects overlapping application,
Session and Goal record roots before opening owners. Coding constructs the
calculator or repository Goal, supplies budgets and the product-specific
invocation, and retains repository policy and redaction.

The same 52 Linux cases passed at base `2062a4b68` and candidate
`94db49a05`. They exercise the calculator and repository product entries,
interrupt and deadline handling, review revocation, stale-scope reads,
recording failure, same-owner close retries and root overlap refusals. The
G11 ownership assertion also passed. Direct comparison matched ten
callable signatures, the configuration layout and five foreground root
admission cases. Scoped Ruff and mypy passed.

Coding removed 61 production Python lines and added 18 for its bindings.
AppHost gained 112 lines net, for 69 additional production Python lines
overall. Hosted has 5,538 lines, in-degree 1 and out-degree 10. The Coding
directory has 47,358 lines and 109 internal edges. With 1,006 externally
attributed lines, Coding totals 48,364 lines, down 11,103 from fixed main
and 33,364 above the target. Full P1–P4, native platform evidence and final
attribution review remain open.

### Coding CLI prompt, Channel and scenario command bindings

In `844d9f70b` and `bab1ae760`, the
[HarnessWork Session port](../../../../src/loushang/harnesswork/integrations/session.py)
binds each plain prompt message to direct Session submission or the selected
Work backend. It uses the existing first-turn projection for attachments and
Method metadata. Coding still selects whether to record, supplies the renderer
and model preparation, and uses the existing Work plan entry for fixed plans.

The [Channel adapter](../../../../src/loushang/channel/adapters/harnesswork.py)
resolves the active Session, selects the supplied Work runtime or creates one
through the Coding profile factory, and binds the standard runtime event view.
The existing Channel port still owns subscriptions, cancellation and close.
The [Harness scenario CLI](../../../../src/loushang/harness/scenario/cli.py)
binds the active Session's Exec service and projects command results and
timeouts. Coding supplies its existing shell arguments and model preparation.
Both routes retain their prior fallbacks when the caller supplies no backend.

The same 26 Linux cases passed at base `23da7d61b` and candidate `844d9f70b`.
They cover first and subsequent prompts, recorded Work turns, the fixed plan
route, Channel rejection, cancellation and subscription cleanup, and scenario
command binding, timeouts and cancellation. The nine scenario and boundary
cases passed again after the type correction. Seven callable declarations
match the baseline. Scoped Ruff and mypy passed.

Coding removed 71 lines and added 16 lines of bindings. Harness scenario added
40 lines net, HarnessWork added 19, and Channel added 49. Production Python
increased by 53 lines overall. The batch replaces the previous execution
closures and backend selection without separately deleting a duplicate
execution engine. Coding has 47,303 directory lines and 109 internal edges.
With 1,006 attributed lines outside the directory, the total is 48,309, down
11,158 from fixed main and 33,309 above the target. Full P1–P4, native platform
evidence and final attribution review remain open.

### First-B reviewed removal identities and native admission

In `7284f591c` and `e151cebb3`, the [Package Product bootstrap owner](../../../../src/loushang/harness/package_product/_plugin_bootstrap.py)
validates the explicit Windows builtin-adoption candidate before resolving any
roots. It continues to use the original acceptance journal, epoch handoff and
Desired State replay. The existing review owners derive the persistent removal
IDs. The [builtin review](../../../../src/loushang/harness/package_product/_legacy_inventory.py)
uses the original store and review identity. The
[local review](../../../../src/loushang/harness/package_product/_legacy_local_review.py)
shares the original first-fence ID across separately reviewed installations.
The [removal review](../../../../src/loushang/harness/package_product/_legacy_removed_review.py)
uses that shared identity for the configured base Plugin and the original
store and review identity for other removals. Coding supplies its prefixes,
identity domain, base Plugin and nominal review records.

The baseline at `9e7b2b81e` passed 19 Linux cases. The candidate passed five of
those same cases through the production cutover entries, covering builtin
review and adoption, persisted base removal, removed-local adoption and
replay, mixed active and removed local state, and sharing one tombstone across
two active local reviews. A direct comparison matched 15 operation IDs and
refusals, eight platform admission observations, seven callable declarations
and three review record field layouts. Scoped Ruff and mypy passed. The Windows
first-fence test skipped on Linux in both runs.

Coding removed 57 lines and added 23 for bindings. Harness Package Product
added 55 lines, for a net increase of 21 production Python lines. The change
reuses the existing acceptance journal and replay engine and retires the old
Coding decision and identifier bodies. Coding has 47,269 directory lines and
109 internal edges. With 1,006 externally attributed lines, Coding totals
48,275 lines, down 11,192 from fixed main and 33,275 above the target.
Full P1–P4, native platform evidence and final attribution review remain open.

### Managed child local launch and foreground handoff

In `04e7d7c54`, the [AppHost local application owner](../../../../src/loushang/apphost/local_application.py)
binds the already-admitted child to the existing managed launch and Mux
binding, validates the exact connection, instance and durable roots, and
prepares output capture on the original bootstrap deadline. It resolves
retained foreground state and transfers its continuity before replacing the
immutable application roots and binding capture. The existing managed child
entry retains the process and settles all phases. Coding supplies the launch
and command constructors, its identity and endpoint, and the macOS legacy
marker and Product launchd policy.

The same 35 cases passed on Linux at base `5951dd8e2` and candidate
`04e7d7c54`, including the installed managed entry's start, reconnect and
stop, launch refusals, shutdown cleanup and legacy receipt replay. Three
native cases skipped in both runs. Four direct handoff comparisons matched
the ordinary Linux path and simulated macOS paths with absent legacy state,
successful import and refusal before capture. Seven declarations matched.
Scoped Ruff and mypy passed. Both runs reproduced the same four consumer
inventory differences from earlier Hosted migrations. The AppHost inventory
passed after `462d14246` recognized those existing imports by symbol.

Coding removed 70 lines and added 29 lines of bindings. AppHost added 130
lines net, for a production Python increase of 89 lines overall. The shared
launch and continuity owners remain in place, and the prior Coding
validation and handoff execution bodies have exited. Coding has 47,228
directory lines and 109 internal edges. With 1,006 externally attributed
lines, Coding totals 48,234, down 11,233 from fixed main and 33,234 above the
target. Full P1–P4, native platform evidence and final attribution remain open.

### Remaining source at the Linux acceptance checkpoint

The source checkpoint is `972cb4bad`, with fixed main at `5d88cb405`. The
existing [source accounting script](../../../../scripts/dev/harness_reduction_report.py)
reports 680,555 lines in the four production source roots, up 5,347 from
675,208. Harness contributes 431,219 lines, up 11,543. HarnessWork gained
2,501 Python lines, AppHost gained 2,489, Channel gained 49, and Plugin lost
231. Coding lost 11,004 directory lines and 229 lines from its earlier
external attribution. The six external files still match the source
checkpoint at `25b8c8a4a`, so the existing external subtotal is 1,006.
The measured Coding total is 48,234, with 33,234 lines to the target.

The 456 Coding Python files contain 13,137 lines within the union of AST
statement spans in function bodies after omitting leading docstrings.
Even subtracting every one of those spans would leave 35,097 attributable
lines with current external attribution fixed. This calculation describes
the limit of a function-body-only approach. It gives no deletion budget
for a particular function or record. Package has 14,236 physical lines,
including 1,491 function-body lines and 3,832 lines in import statements,
with overlap between those categories. The 108 physical files linked by the
[historical C07 inventory](c07-worker-current-dispositions.md) account for
7,294 lines and 647 function-body lines. The four replaced facade files
retain their historical import names in the existing compatibility table.

Further reduction needs full sets of imports, declarations and bindings
to exit with their operation. Verify each set from its production callers
and its serialized, persisted and import consumers. The Package Worker total
includes the existing nominal records and policies after the shared history and
recovery owners already took the execution. The fenced and legacy branches
in [Coding bootstrap](../../../../src/loushang/coding/composition/bootstrap.py)
remain a comparatively larger execution surface, at 2,107 function-body
lines across the composition component. Both production branches already
call [Harness Session construction](../../../../src/loushang/harness/session/bootstrap_construction.py);
the remaining selection and handoff should be reviewed against that owner.

### P1–P4 Linux acceptance checkpoint

Three runs targeted the production source at `972cb4bad` using the managed
pytest wrapper with `--skip-host-runtime -m 'not live'`. The main matrix
passed 146 and skipped four. The persisted-data and architecture run passed
14, and the controlled Worker run passed two. The JUnit case entries give
the following coverage.

| Wave | Passed | Skipped | Proven scope and open evidence |
| --- | ---: | ---: | --- |
| P1 Worker | 10 | 4 | Coding candidate catalog admission with controlled native facts, rejection before Product selection, retained start-gate history, and Worker parent enrollment and settlement. The selector skipped the installed Worker Session, exact orphan crash recovery and both V2 recovery variants. |
| P2 Startup, Plugin and Session | 27 | 0 | Default capability profile, extension replacement and rejection, startup rollback, deferred Plugin retry and retirement, and Resume Session shutdown. A complete startup and refresh ownership audit remains open. |
| P3 Hosted and execution | 88 | 0 | Managed admission and continuity, fixed Method, calculator Goal and repository Goal, including cancellation, stale scopes, recoverable cleanup and repeated close. Native routes and the remaining Continuity scenarios need separate evidence. |
| P4 Entrypoints and existing data | 32 | 0 | CLI prompts and recorded fixed plans, Channel, workflow, SDK signatures and smoke, Package repair workspace refusal, old Source admission and durable disabled-only acceptance and replay. The final inventory of remaining Product and compatibility contracts remains open. |
| Existing architecture checks | 5 | 0 | Product and Harness host bindings, neutral Scenario and Package Projection boundaries, and existing Coding source budgets. |

The checkpoint advances verification of the accumulated change. It leaves
full P1–P4 acceptance open alongside the platform runs, the remaining
responsibility audit and the 15,000-line target.

### Base Plugin Session preparation and workspace binding

At `1ef165686`, [Harness Session's prepared composition](../../../../src/loushang/harness/session/product_composition_assembly.py)
validates the base selection seed, invokes the existing Agent Session
composition compiler, binds the original workspace Provider, and projects
the resulting Session inputs from the same assembly. The legacy managed
and standalone published Base paths use this operation when preparing their
Session. The fenced Store route continues through its existing workspace
owner because it binds an already selected Store compilation. Coding
retains its Base Plugin identity, nominal preparation and assembly records,
and the historical callable and imported names.

The same 17 Linux cases passed at base `a4251224f` and candidate
`1ef165686`. They cover published and managed Base preparation, fenced
selection, registration and cleanup after failed preparation, staging and
commit. Eight direct old/new observations matched successful compilation
and binding, missing or invalid selection, and compiler and Provider
failure. Both wrapper signatures matched. Scoped Ruff and mypy passed.

Coding removed 15 lines and added 11 for compatibility and binding. Harness
Session added 30, for 26 additional production Python lines overall. The
two prior execution bodies exited and both paths continue to reuse the
same compiler and graph. Coding has 47,224 directory lines and 109 internal
edges. With 1,006 externally attributed lines, Coding totals 48,230, down
11,237 from fixed main and 33,230 above the target. Full P1–P4, native
coverage and final ownership review remain open.

### Terminal tool preview projection

In `b129fd530` and `01e5c5c51`, the existing
[HarnessTUI transcript display owner](../../../../src/loushang/harnesstui/conversation/transcript_display.py)
projects Tool headings, commands and output for the window. It owns the
terminal row count, compact marker fallback, and bounded head and tail
capture. The original record continues to supply full text when expanded.
It reuses the existing terminal cell implementation and Harness Tool
output policy. Coding supplies the row limit, rail widths and marker text
alongside its existing screen presentation Profile.

The same 84 Linux cases passed at base `04c4f6ce4` and candidate
`b129fd530`, with architecture assertions retained. The existing
performance probes now patch the display owner and still exercise Coding's
normal screen. They cover the two-million-character output path and
100,000 short lines. A direct comparison matched 1,200 projected records
including narrow windows, Unicode, command expansion, text, and diffs.
Scoped Ruff and mypy passed.

Coding removed 183 lines and added 34 for bindings and compatibility.
HarnessTUI added 192 lines net, for a 43-line increase in production Python.
The old Coding projection and bounded wrapping bodies exited. Coding UI
has 1,665 lines, in-degree 3 and out-degree 7. Coding has 47,075 directory
lines and 109 internal edges. With 1,006 externally attributed lines,
Coding totals 48,081, down 11,386 from fixed main and 33,081 above target.
Full P1–P4, native coverage and final ownership review remain open.

### Live screen Session binding and capability declarations

In `da7533b7b` and `a3713c03c`, the
[HarnessTUI Agent screen binding](../../../../src/loushang/harnesstui/conversation/agent_application.py)
owns startup label installation, the original event source, approval
interaction lookup and the generation key used for live capability
observations. The generation follows the active Session identity and each
observation reads current operation declarations. Startup and live refresh
now share label installation. The existing binding still owns history
replacement, subscriptions and presenter cleanup. Coding supplies its
theme, completion policy, product actions and clipboard declaration.

The same 38 Linux cases passed before and after the switch. The final
candidate passed 104 cases with the cold screen and first-frame handoff
suite included. Direct comparison matched 72 capability combinations,
five observations across changes in the active Session and its resolver,
and four startup observations including a reused app and completion
failure. The Coding capability entry's signature matches. Scoped Ruff and
mypy passed.

Coding removed 91 lines and added 31 for bindings and compatibility.
HarnessTUI gained 104 lines net, for 44 additional production Python lines.
The prior Coding declaration and screen startup coordination bodies
exited. Coding UI has 1,605 lines, in-degree 3 and out-degree 7. Coding has
47,015 directory lines and 109 internal edges. With 1,006 externally
attributed lines, Coding totals 48,021, down 11,446 from fixed main and
33,021 above target. Full P1–P4, native coverage and the final ownership
review remain open.

### CLI runtime admission and embedded Resume

At `9c9eb632d`, the [Harness CLI runtime binding](../../../../src/loushang/harness/cli/agent_args.py)
constructs and copies the tool registry, applies the narrowed delegation
allowlist and decides when a persistent print Session can activate the
Worker query facet. The [Harness Session runtime](../../../../src/loushang/harness/session/agent_product_runtime.py)
binds the original interactive approval owner and Resume planner. Coding
provides its composition, tool identity, supported platform and
composition error, and retains the CLI runtime builder signature.

The same 22 Linux tests passed at `8bac0bc96` and `9c9eb632d`. They cover
the Worker tool turn, delegate opt-in and restrictions, tool settings and
the original interactive approval during embedded Resume. Scoped Ruff
passed. The additional three-file mypy invocation reports 41 diagnostics
in the Coding CLI file on each revision.

Coding removed 62 lines and added 41 lines for Product bindings and
compatibility. Harness gained 105 lines. Product Python grew by 84 lines.
Coding totaled 48,000 attributed lines, including 46,994 in its directory
with 109 directed internal dependency edges.

### Durable profiled Goal creation

At `9cd3dba46`, the [HarnessWork Session Goal lifetime](../../../../src/loushang/harnesswork/integrations/session_goal.py)
owns profiled create admission, delegated-owner checks, reuse of durable
create metadata, capture of planning and hosted allowances on new
commands, and publication through the original Goal controller. Calculator
and Repository Goal entries use the same operation. Coding supplies its
requirements, initial evidence and Profile limits. Interactive task
creation continues through the Session Goal lifetime's existing task entry.

A direct comparison matched 960 outcomes and publication traces across
default and explicit limits, command replay, delegated owners, fenced
owners and failures during metadata capture or journal publication.
The public create signature matched. Scoped Ruff passed.
The same 25 production-entry Linux tests passed on both revisions. They
cover embedded, current Session, Repository and Hosted Goal behavior,
replay, and pre-refactor records. The HarnessWork Session Goal module
passed scoped mypy.

Coding removed 41 lines and added 15 for Profile inputs and binding.
HarnessWork gained 53 lines net. Product Python grew by 27 lines. Coding
totals 47,974 attributed lines, including 46,968 in its directory with 109
directed internal dependency edges. The gap to the target is 32,974 lines.

### Worker symbol query Consumer capture

At `8376a424d`, [Harness Session](../../../../src/loushang/harness/session/agent_product.py)
captures the exact Profile requirement from the prepared Product graph and
constructs the Consumer. Both the ordinary Coding Session and the
[operator-only query](../../../../src/loushang/harness/session/_worker_operator_query.py)
use that capture. The operator captures after activation publication and
continues to recheck the same receipt witness after the query.
[Harness Worker](../../../../src/loushang/harness/worker/facet_proxy.py)
owns the facet field and its validation. Coding supplies the symbol
grammar, the capability identity and the existing compatibility names.

The same 25 scoped Linux tests passed before and after the switch. The
operator rejection and runtime disposal test passed. Ten paired
observations through ordinary Session query matched preparation order,
selected and unselected requirements, a wrong facet, symbol refusal and
decoder output refusal. The original Consumer constructor and bind
signatures matched. Scoped Ruff and five-file mypy passed. This batch
has controlled graph evidence and leaves native launch evidence open.

Coding removed 13 lines and added seven binding lines. Harness gained
20 lines net. Product Python grew by 14 lines. Coding Package has 14,230
lines, with in-degree 12 and out-degree 7. Coding totals 47,968 attributed
lines, including 46,962 in its directory with 109 directed internal edges.
The remaining gap is 32,968 lines.

### Hosted workspace transcript catalog routing

At `1275a9224`, the [AppHost workspace transcript catalog](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)
owns workspace catalog state, native and managed directory selection,
scope admission and stable Mux naming. The existing child catalogs keep
their respective transcript Store and Writer authority. The existing parent
catalog still owns registration, fencing and retryable close. Coding
supplies its concrete catalog, scope, runtime workspace and model bindings.

The same 16 Linux tests passed before and after the switch. They cover
current and legacy workspace roots, unavailable paths, registry release,
Resume Writer transfer and simulated Windows namespace selection. Thirty-six
paired observations matched concrete construction inputs, Mux names and
scope admission, including a failed root lookup. The constructor and
admission signatures matched. The 13 existing AppHost and runtime
architecture checks passed, as did scoped Ruff and mypy.

Coding removed 56 lines and added eight for contract imports and bindings.
AppHost gained 47 lines net, leaving one fewer production Python line
overall. Hosted totals 5,449 lines, with in-degree 1 and out-degree 10.
Coding totals 47,920 attributed lines, including 46,914 in its directory
with 109 directed internal edges. The remaining gap is 32,920 lines.

### Hosted Resume first-input preparation

At `f320d44c2`, the [AppHost deferred Session control](../../../../src/loushang/apphost/integrations/session_control.py)
supplies the original durable request and record IDs, attempt identity,
clock, and current-subject check to the Harness first-input operation
while holding its existing transition lock. The same control still
publishes the live binding and settles failed handoffs. Coding supplies the
Product epoch and plugin selection, its continuation profile and the live
Session binding.

The 52 Linux baseline tests passed. The candidate matrix passed 51 tests.
Its simulated Windows legacy case timed out while opening the member,
before the resume input. The same case passed in an isolated candidate
rerun. The 24 paired observations matched the public signature and
outcomes for creation and refusal under both workspace configurations,
including input cancellation and failure before or during handoff.
Scoped Ruff and mypy passed. Native platform validation remains open.

Coding removed 52 lines and added 43 for Product bindings. AppHost gained
nine lines net and the production Python total was unchanged. Coding
Hosted has 5,440 lines, with in-degree 1 and out-degree 10. Coding totals
47,911 attributed lines, including 46,905 in the directory with 109 directed
internal edges. The gap to the target is 32,911 lines.

### Workspace capability startup selection

At `b8d02d9c2`, [Harness Session composition evidence](../../../../src/loushang/harness/session/composition_evidence.py)
selects eager and deferred workspace Plugin mounts from the admitted
composition, requested modes, workspace tool authority, and original
startup receipt. The [Coding Session bootstrap](../../../../src/loushang/coding/composition/bootstrap.py)
uses that one selection for Resume participation, language-server
discovery, managed startup, fenced Catalog preparation, and dormant
installation. Coding provides the Plugin identities and decides which
Plugin may defer, including the invocation Profile's LSP restriction.

The 6,912 paired observations matched eager and deferred selection,
ordered Catalog requests, and the decision to read historical startup
evidence, including rejection of malformed historical evidence.
All 16 production-entry Linux cases passed on both revisions, including
eager and deferred mounts, reopen behavior, failed preparation rollback,
and Worker selection. Scoped Ruff and Harness-side mypy passed.

Coding removed 47 lines and added 21 for Profile inputs and startup
bindings. Harness gained 48 lines net, bringing the product Python
increase to 22 lines. Composition totals 5,340 lines with in-degree 13
and out-degree 14. Coding totals 47,885 attributed lines, including
46,879 in its directory with 109 directed internal dependency edges.
The gap to the target is 32,885 lines.

### Managed Capability Plugin resolution and approval admission

At `aea29d51c`, the [Harness workspace composition policy](../../../../src/loushang/harness/session/product_composition_assembly.py)
calls the original managed Plugin resolver with the ordered selection and
derives its capability and Tool owner contributions. Its existing custodian
retains the original leases and preparation state on failure. The
[Harness approval issuer](../../../../src/loushang/harness/approval/_plugin_issuance.py)
admits approved selection and revision inputs before issuing any decisions.
Coding supplies the selected Plugin specs, error policy, and approval defaults
through the existing composition and request entry points.

Ninety-six paired approval requests and 32 managed resolver input traces
matched, including invalid approval inputs, legacy disabled selection, the
unmanaged publishing route, contribution IDs and cleanup-owner identity.
Both public signatures matched. Scoped Ruff passed. The four-file mypy
check passed at `a040f8ab2` after retaining the lifecycle protocol type
through the existing nominal check.
The preceding baseline passed 18 behavior tests. Its existing PLC9 inventory
test failed because the expected `disabled_plugins` file set omits the
Harness Session startup and Continuity modules already present at that
baseline. The candidate matrix matched the baseline outcomes for all 19
tests, including the existing inventory mismatch.

Coding removed 58 lines and added four for policy bindings. Harness gained
56 lines net, adding two lines to product Python. Composition now has 5,286
lines with in-degree 13 and out-degree 14. Coding totals 47,831 attributable
lines, including 46,825 in its directory with 109 directed internal edges.
The remaining gap to the target is 32,831 lines.

### Bounded Resume history preview in the Product runtime

At `dc79cfd35`, [Harness Session runtime](../../../../src/loushang/harness/session/agent_product_runtime.py)
owns validation of the snapshot and recent-page byte budgets before
discovery, supplies the discovered file and authority fingerprint to the
same readers, and retains both routes under the same read capacity, source
revalidation and cancellation settlement. Coding still exposes its
snapshot and recent-page entry points along with the nominal results,
snapshot limit and existing fallback policy. Its duplicate budget and
source adapters have exited.

The same 21 Linux tests passed on both revisions. They cover byte-budget
rejection before discovery, transcript replacement, cancelled waiters and
runtime close, and fallback above the full-history limit. All three public
preview signatures matched. Scoped Ruff and two-file mypy passed.

Coding removed 37 lines and added seven for reader bindings. Harness
gained 49 lines net and product Python grew by 19 lines. Coding runtime
has 438 lines, with in-degree 6 and out-degree 4. Coding totals 47,801
attributed lines, including 46,795 in its directory with 109 directed
internal dependency edges. The gap to the target is 32,801 lines.

### Embedded Resume first-input preparation

At `520afa64a`, [Harness Session Runtime](../../../../src/loushang/harness/session/agent_product_runtime.py)
loads and checks the original displayed plan, borrows the current Root
approval owner, then supplies epoch admission, input identifiers and
timestamp validation to the existing first-input preparation operation.
Coding supplies the selected Plugin effects, optional Worker owner,
product policy and terminal attachment projection.

The same 65 Linux cases passed before and after the switch. They cover
fixed input identities, Plugin and Worker effect owners, approval binding,
cancellation, and concurrent changes at the first-input barrier. Scoped
Ruff and mypy passed.

Coding removed 28 lines and added 16 lines of input bindings. Harness
gained 48 lines, adding 36 lines to product Python. The Coding Resume
component totals 2,175 lines, with in-degree 6 and out-degree 5. Coding
totals 47,789 attributable lines, including 46,783 within its directory
with 109 directed internal edges. The gap to the target is 32,789 lines.

### Read-only Workspace query Tool execution

At `715dfae30`, [Harness Workspace import graph inspection](../../../../src/loushang/harness/tools/workspace/import_graph/inspection.py)
owns the model-facing Schema and the authorized filesystem action for
`inspect_import_graph`. The [Harness language-server Tool bindings](../../../../src/loushang/harness/tools/workspace/language_server.py)
own the bounded Schemas, request forwarding and dataclass result
projection for `inspect_symbol` and `document_outline`. The three Coding
Tool entries use these definitions in the existing registration route.
Coding still supplies the tool names, prompt text and product limits.

All three public factory signatures, complete JSON Schemas, user-facing
text, execution modes and authorization adapters matched the old
definitions. Scoped Ruff and four-file mypy passed.
The 27 existing Tool pack compatibility cases passed, including failed
staging, retirement and retry on the original owner.
The tool and SDK matrix passed 21 of 26 cases before the change and 22 of
the same 26 afterward. All Workspace query cases passed on both revisions.
The remaining cases exceeded SDK subprocess time limits. All four
candidate timeout cases passed when rerun serially on `ffefc86fa` using
the same non-live Linux route. The complete matrix was not rerun.

Coding removed 162 lines and added 19 for the product bindings. Harness
gained 228 lines net, bringing the increase in product Python to 85 lines.
Architecture has 700 Coding lines, in-degree 4 and out-degree 2. LSP has
2,094 lines, in-degree 6 and out-degree 1. Coding totals 47,646 attributed
lines, including 46,640 in its directory with 109 directed internal
dependency edges. The gap to the target is 32,646 lines.

### Offline LSP status, doctor and discovery environment

At `ffefc86fa`, [Harness CLI](../../../../src/loushang/harness/cli/language_server.py)
owns the offline language-server report parser, directory and service
admission, catalog rendering and exit status. [Harness Workspace discovery](../../../../src/loushang/harness/workspace/process/language_server_discovery.py)
owns the existing environment allowlist used by both CLI discovery and
Session startup. Coding supplies its config locations, default servers,
capability identity and help text. The CLI still reads only catalog facts.

Fifty-four paired CLI observations matched exit status, stdout, stderr
and discovery call order. They cover disabled, missing, admitted and
rejected servers, unusable directories and invalid arguments, and failed
configuration reads. Four environment comparisons and the public CLI
signature matched. The same eight Linux behavior tests passed on both
revisions, including CLI short circuit, lazy Session startup and the
environment allowlist. Scoped Ruff and four-file mypy passed.

Coding removed 149 lines and added 31 for product inputs. Harness added
179 lines, for a net increase of 61 production Python lines. Coding CLI
has 3,468 lines with in-degree 2 and out-degree 16. LSP has 2,061 lines
with in-degree 6 and out-degree 1. Coding totals 47,528 attributed lines,
including 46,522 in its directory with 109 directed internal edges. The
gap to the target is 32,528 lines.

### Fixed verification for the Calculator Goal

The Coding Goal open and attach routes and the Hosted Goal route continue
to select the calculator profile. At `be5237734`,
[HarnessWork's fixed verification policy](../../../../src/loushang/harnesswork/integrations/fixed_verification_goal.py)
captures the initial baseline and immutable input references, checks the
protected workspace and pending input, prepares the original verification
Work, and reopens its report under the recorded run and input identity.
The same policy owns the fixed verification and repair decision and the
acceptance evidence projection. It reuses the existing Work verification
profile and runtime to run the command and settle cancellation. Coding still
selects the requirements, mutable source, bounded inventory, verifier and
repair Method. The original isolated driver stays at its deployed path, with
the same source bytes, artifact naming and persisted evidence keys.

The branch before the switch passed 111 cases and skipped five in the
non-live Goal feature suite. The same 26 focused cases gave matching
results on the original revision and the initial switch (`e2d95df97`):
23 passed and three skipped. They include failed verification, cancellation,
unsupported repair Methods, Hosted limits and cleanup, and the embedded
and app-local routes. The final profile commit preserved the public
entries and driver checksum. The final route comparison passed both
embedded/app-local cases and the public signature test. It skipped two
tests under the existing host-runtime selector. A controlled comparison
also matched initial metadata, Blob digests, command inputs and the
acceptance and refusal observations with timestamps and fixture locations
normalized. Scoped Ruff and mypy passed on the final policy and binding.

During the final check the existing import boundary reported the same
six violations before and after the policy move. At `3266b5467`, the
[existing Work Agent bridge](../../../../src/loushang/harnesswork/integrations/agent_session.py)
owns the three Agent accesses needed by the Session Goal. The Goal still
performs the transport identity and admission decisions and emits the
original failure messages. The existing architecture assertion was used
without changing its policy. It passed on the repaired revision along
with the seven existing Session Goal transport cases. Those cover the
standard and declared transports, prior Work history and backend
preservation, and refusal after the original transport changes.

The main switch removed 366 Coding lines and added 37 for domain bindings
and compatibility, for a net reduction of 329. HarnessWork added 450
physical lines for the moved policy and another 19 for the Agent boundary
repair. The four production roots grew by 140 lines across the batch.
The Coding adapters component has 3,043 lines, in-degree 4 and out-degree 3.
Coding totals 47,199 attributed lines, including 46,193 in its directory
with 109 directed internal edges. The gap to the target is 32,199 lines.
Full P1–P4 acceptance, native platform evidence and the final attribution
review remain open.

### Hosted Resume control from detached history to live execution

The canonical AppHost attachment route constructs
[`CodingDeferredHostedSessionV1`](../../../../src/loushang/coding/hosted/resume.py)
from the claimed history candidate. At `452d7626d` that binding uses
[AppHost's existing Session control module](../../../../src/loushang/apphost/integrations/session_control.py)
to keep the same control identity, model and thinking changes, approval
dispatch, Goal-history recovery and execution selection through first-input
activation. AppHost now opens the original Writer against a revalidated
plan and calls the existing serialized handoff and close operations. The
control still joins handoff cleanup before closing either the detached
approval and history or the transferred live Session, then settles the
existing planning owner. History resources use the same source check.
Coding still supplies the Product permissions and plan inputs, Writer
factory, diagnostics and nominal binding types.

The same nine non-live Linux cases passed at the old and new revisions.
They include managed and detached model selection before first input,
rejection without consuming the submission, transfer of the original
Writer owner, interruption before the model call and unopened close.
Three platform parameter cases are simulated checks of the existing Writer
boundary. At `ff5ea7c57`, all 13 exposed signatures and 12 resolved
annotation sets matched the old binding. On that revision, detached model
reopen and read-only recovery of existing Hosted Goal history passed.
The recovery case refused any Goal Writer lease during observation.
Scoped Ruff and mypy passed.

Coding removed 90 lines and added 12 for the Product binding. AppHost
gained 139 lines net. The four production roots grew by 61 lines. Hosted
has 5,362 Coding lines, in-degree 1 and out-degree 10. Coding totals
47,121 attributable lines, including 46,115 in its directory with 109
directed internal edges. The gap to the target is 32,121 lines. Full
P1–P4 acceptance, native platform evidence and the final ownership review
remain open.

### Catalog workspace staging and Session handoff

At `d2de36d25`, Coding's ordinary and Resume Session startup paths call
[the existing Harness Session startup custody](../../../../src/loushang/harness/session/bootstrap_construction.py)
to bind the workspace, stage installed Plugin and Worker owners and construct
the real Session under the Catalog adapter's publication guard. The complete
operation returns the Session and a finish callback. That callback retains
the existing deferred Plugin setup and Worker Tool binding order.
The startup custody now derives tool activation defaults, the no-tools
projection and the refresh factory from the same selected owners.
The previous Coding context-manager consumer and its positional handoff
have exited. Coding still supplies the Product constructor, named owners,
tool defaults and workspace limits.

The same 22 non-live Linux cases passed before and after the switch. They
cover legacy and fenced selection, an absent manifest without fallback,
retirement on failed startup, partial publication rollback, refreshed
Catalog generations, explicit allowed and empty Tool sets and Resume using
the original Header. The final commit, `3beed875d`, matches all 19
bootstrap function signatures and passed four focused cases for partial
publication rollback, no-tools startup and lease custody through cancelling
the construction suffix on both synchronous and running-loop routes.
Scoped Ruff and mypy passed.

Coding removed 121 lines and added 115 in the constructor binding, including
the explicit types of its concrete owners. Harness Session gained 68 lines
and the four production roots grew by 62 lines. The automatic Catalog
and Plugin executors are reused by the one new handoff operation.
Coding composition totals 5,280 lines, in-degree 13 and out-degree 14.
Coding totals 47,115 attributable lines, including 46,109 in its directory,
with 109 directed internal edges. The gap to the target is 32,115 lines.
Full P1–P4 acceptance, native platform evidence and the final ownership
review remain open.

### Installed AppHost canary command and selection reports

The installed `loushang apphost canary` route still uses Coding's lazy
entrypoint and its existing control file, native helper and approval
policy. At `e0e9eca0e`,
[Harness CLI](../../../../src/loushang/harness/cli/apphost.py)
owns the command grammar, workspace admission, runner dispatch, bounded
text and JSON rendering, and exit status. The
[existing AppHost Session integration](../../../../src/loushang/apphost/integrations/session_product.py)
validates the request and report and runs the original selection Command
through its Journal. The shared AppHost owner projects selection and
failure reports and hands the admitted run to the same native attempt.
The Journal preserves the original enable, rollback and run-lock scope.
Coding supplies the product labels, private path, native profile, attempt
policy and public nominal request and report types. The old Coding parse,
report validation and selection-projection bodies have exited.

The same 23 non-live cases passed on the original and migrated sources.
They include the installed command on native Linux, rollback refusal
before process creation, close after cancellation, refusal without
fallback, consecutive durable generations and the cross-process lock.
The final follow-up kept the Journal types out of ordinary AppHost
imports. At `b1fbc8b88` the same 23 cases passed again. Direct comparison matched the public signatures and ordered
V1 record fields, and reopened the original V1 request and report
pickles with the current Coding classes and report projection.
Scoped Ruff and mypy passed.

Coding removed 221 lines and added 43 for Product bindings, a net
reduction of 178. Harness CLI gained 120 lines and AppHost gained 163,
so the four production roots grew by 105 lines. Coding CLI totals 3,392
lines, in-degree 2 and out-degree 16. Hosted totals 5,260 lines, in-degree
1 and out-degree 10. Coding totals 46,937 attributed lines, including
45,931 directory lines with 109 directed internal edges. The gap to the
target is 31,937 lines. Native Windows evidence, full P1–P4 acceptance
and the final ownership review remain open.

### Disposable Plugin authoring Wheel proof

At `ead30804d`, the existing
[Harness Plugin authoring module](../../../../src/loushang/harness/plugin_authoring/_offline_smoke.py)
owns the data Wheel proof from platform and identifier admission through
opening the offline Session, checking Resource consumption and leaving
Session custody. It uses the same captured Wheel, Package install and
Plugin enable commands, transcript evidence and cleanup context. For
inert Worker candidates, the same Harness module owns native platform
admission, report initialization and command setup, then uses the existing
capture, install, enable and selection read-back. The public
[Coding authoring entries](../../../../src/loushang/coding/authoring/plugin_smoke.py)
provide Product identity, CLI modules, the Session constructor and Theme
selection and rendering. The original Coding preflight, Worker command
assembly and nested Session proof bodies have exited.

At `52422cc3b` and `ead30804d` the same nine non-live Plugin and
Extension cases passed and the same two platform-selected cases were
skipped in the ordinary run. The existing qualified-owner architecture
assertion and scoped Ruff and mypy passed at `ead30804d`. Comparing both
versions also matched the three public signatures and the contents and
field order of seven refusal reports, including a simulated unsupported
platform and identity rejection on Linux and Windows. The existing
separate native Linux host-runtime case passed at both commits and
proved installed Worker admission and selection. The public author-to-target
journey also passed at both revisions. It generated and proved Skill and
Prompt Wheels, installed and enabled them in a separate target Product,
then observed both Resources in prepared model inputs. Native Windows
Wheel selection remains open.

Coding removed 104 lines and added 40, a net reduction of 64. Harness
Plugin authoring gained 67 lines, for a net increase of three across the
four production roots in this batch. Coding authoring has 288 lines,
in-degree 0 and out-degree 6. Coding totals 46,873 attributed lines,
including 45,867 directory lines and 109 directed internal edges. The
gap to the target is 31,873 lines. Full P1–P4 acceptance and the final
attribution review remain open.

### Hosted catalog attachment and read-only Resume input

The final source at `88f35b340` routes the installed native Hosted
attachment through the existing
[AppHost transcript catalog](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py).
It opens the bounded history view, validates the claim against the
original candidate and envelope, and returns the opened binding to the
existing construction owner. The catalog already holds the display and
the original Writer factory for the transfer. The shared Resume source
checks the display's nominal history and closes it through the existing
owner. The
[AppHost Session service adapter](../../../../src/loushang/apphost/integrations/session_control.py)
now dispatches optional input observations and handles closing,
missing-capability and invalid-result errors. Coding keeps the identity
namespace, nominal query and result records, compatibility bindings and
transcript format. AppService still authorizes the reads.

All 29 current Hosted test cases passed at both `c49653f55` and
`88f35b340`. The cases exercise stable-input activation on Linux, original
Writer transfer, resumed input observation, create replay, stale candidate
refusal, cleanup failures and lease contention across processes. The
platform-parameter cases exercise branch selection with simulated
platform facts. At the final commit, scoped Ruff and mypy passed and 38
direct public method signatures matched the baseline. The separate
historical catalog value probe returned 22 passes and the same nine
existing failures with identical assertion messages on both revisions.
Those probe failures remain open under the historical fixture.

Coding removed 49 lines and added 18 for Product binding and
compatibility, a net reduction of 31. AppHost gained 48 lines net. The four
production roots gained 17 lines. Hosted has 5,229 Coding lines, in-degree
1 and out-degree 10. Coding totals 46,842 attributed lines, including
45,836 in the Coding directory with 109 directed internal edges. The
gap to the target is 31,842 lines. Full P1–P4, remaining native platform
evidence and final attribution remain open.

### Embedded Agent runtime startup and transcript ownership

At `128e71dc8`, both the ordinary Coding runtime and the internal
one-shot delegation runtime use
[Harness Session bootstrap services](../../../../src/loushang/harness/session/bootstrap_services.py)
to select the standard transcript store, open each Session with its cwd-bound
services and hold the original Package Product factory guard through
construction. The existing admission checks the Writer before borrowing
the factory. The same guard releases an unbound factory on failure. The
application still retains its selection, and a transient Session still clears
its Agent session identifier after construction. The existing
[Harness Agent Product runtime](../../../../src/loushang/harness/session/agent_product_runtime.py)
admits the transcript and Product owners before creating a transcript factory
or starting Resume planning. Coding supplies the platform facts, Product
Profile, the selected Worker, header projection and concrete Session builder.

The same 15 existing Coding cases passed at `04a4d6f29` and `128e71dc8`.
They cover cwd-specific services, internal delegation, a preflight
refusal before borrowing, release after failed construction, interrupted
Product startup retry, and native Linux create, restore and fork with
the original Writer lease. Native Linux cases also verify that canonical
legacy assets survive enrollment, a custom legacy store is refused, and
the embedded runtime respects an existing application Writer. Three
existing Harness bootstrap tests passed on the final commit. Scoped
Ruff and mypy passed. A direct comparison matched five signatures, eight
ordered admission error outcomes and six sets of constructor options from
controlled Linux, Windows and macOS platform facts. The platform injection
checks only the options; native Windows and macOS verification remains open.

Coding removed 89 lines and added 70, including the re-indented Product
builder and runtime binding. The net Coding reduction is 19. Harness
Session gained 95 lines net. The four production roots gained 76 lines.
Coding composition now has 5,269 lines and runtime has 430. Coding totals
46,823 attributed lines, including 45,817 in the Coding directory with
109 directed internal edges. The gap to the target is 31,823 lines.
Full P1–P4 acceptance and final attribution remain open.

### Agent CLI grammar for Method, Work and Plugin operations

At `eee309344`, the original
[Coding argument entry](../../../../src/loushang/coding/cli/args.py)
calls the existing [Harness Agent CLI](../../../../src/loushang/harness/cli/agent_args.py)
for both initial parsing and the pass after Extension flag discovery.
Harness CLI registers flags, normalizes aliases, captures unknown long
options for discovery and projects typed constructor values. The same
owner declares the [Method, Work and Plugin management grammar](../../../../src/loushang/harness/cli/profile.py).
Method subcommand rewrites belong to the existing Method listing module.
The generic profile parser and the Agent parser now share the same
ownership projection, and Coding no longer lists each parsed Product
field a second time. Coding supplies the Profile, capability and Worker
options, help text for its specific operations and the original nominal
`CliArgs` record. The removed-resource admission rule and execution
policies still use the original Coding routes.

The same 31 focused cases passed before and after. Direct comparison
matched all 109 root argument declarations in order, the 120 dataclass
fields, eight public callable signatures, 11,707 bytes of parser help,
and output, errors and values for 45 ordinary and six dynamic-flag cases.
Scoped Ruff and mypy passed.

The 74 additional cases passed on both commits, including production
Method listing and plan display, Work log inspection, local Plugin
inventory, rejection of combined writes and unfenced preview, and the
existing Coding and Harness cold-import constraints. The two groups
contain 105 distinct successful tests.

Coding removed 286 lines and added 33, for a net reduction of 253.
Harness CLI gained 282 lines. The four production roots grew by 29
lines. Coding CLI now has 3,139 lines, in-degree 2 and out-degree 16.
Coding totals 46,570 attributed lines, including 45,564 in the Coding
directory with 109 directed internal edges. The gap to the target is
31,570 lines. Full P1–P4 acceptance, remaining native evidence and
final attribution review remain open.

### CLI Method input, listing order and prompt Work

At `20b19ad48`, the installed Coding CLI uses
[Harness Agent host input preparation](../../../../src/loushang/harness/cli/agent_host.py)
to read the same prompt and attachments, invoke the original Method
policy and project ordinary and planned turns. The
[Harness CLI operation sequence](../../../../src/loushang/harness/cli/host_operations.py)
runs Method visibility before Skill listing and Package listing before
Plugin listing, with the same export continuation and failure behavior.
The [existing Session Work host port](../../../../src/loushang/harnesswork/integrations/session.py)
binds the direct or recorded prompt and submits a fixed plan through the
original Work runtime. The prior Coding input and ordering bodies have
exited. Coding still selects the Method profile, factories, policy and
presentation. The public CLI and Work record shapes stay the same.

The 28 matching Coding tests passed on `4cf834d60` and `20b19ad48`,
including missing and disabled Method selection, ordinary and fixed
plans, Package and Method output, a single Work run for a fixed plan,
and first-turn-only attachments and metadata. The current revision
also passed 13 existing Harness Host checks. Four public callable
signatures matched exactly. Scoped Ruff passed.

The scoped mypy comparison removed three original Method preparation
diagnostics and introduced none. The same 38 other CLI application
diagnostics remain.

Coding removed 89 lines and added 31, a net reduction of 58. Harness CLI
gained 99 and HarnessWork gained 33. The four production roots grew by
74 lines. Coding CLI has 3,081 lines with in-degree 2 and out-degree 16.
Coding totals 46,512 attributed lines, including 45,506 directory lines
with 109 directed internal edges. The gap to the target is 31,512 lines.
Full P1–P4 acceptance, remaining native evidence and final attribution
remain open.

### Read-only Goal inspection and original Work sources

At `599122679`, the original Coding standalone, attached-Session and repository
Goal inspection routes call the existing
[HarnessWork Goal store](../../../../src/loushang/harnesswork/integrations/goal_store.py)
to construct the read-only Journal against the original directory and
header, replay Work history, and pass the original Blob store to the
Policy view. The same component now opens the read-only Journal for
historical Work-source inspection after checking the caller's exact
reader. It borrows that reader and releases or retains the Journal under
the existing cleanup contract. The
[HarnessWork planning integration](../../../../src/loushang/harnesswork/integrations/planning.py)
opens the planning transcript and builds the detached observation context.
Repository reads keep the independent transcript reader and retryable
cleanup error. The calculator trace and repository view retain their
separate unavailable-evidence rules. Coding supplies the allowed policy
IDs, limits, assessment, view types and the nominal cleanup errors.

The historical probe also uses the original `goal_journal_path` import
from the Coding source module. That import was restored at `b2ad9caf2`
while HarnessWork retained path execution. Four public cold-read
signatures and four nominal view and error declarations matched the
baseline. Scoped Ruff and mypy passed.

At `95ba6e816` and `599122679`, the same 15 ordinary tests passed
and the same existing host-runtime selector skipped one. This exercised
original Session attachment, transcript reopen after a fresh process,
repository review and delegated Work evidence, and retained-owner cleanup.
The native Linux test omitted by that selector passed separately at the
baseline and at `b2ad9caf2`. The 39 frozen Work-source probes passed
against the baseline and final revision. The final source also passed
the eight attached-Session cases and all three real Journal close-failure
cases, including cancellation.

Coding removed 47 lines and added 33 for a net reduction of 14.
HarnessWork gained 95 lines and the four production roots gained 81.
Coding adapters now have 3,029 lines, in-degree 4 and out-degree 3.
Coding totals 46,498 attributed lines, including 45,492 in the Coding
directory and 109 directed internal edges. The gap to the target is
31,498 lines. Full P1–P4 acceptance, remaining native evidence and final
attribution review remain open.

### Hosted local deployment and managed workspace storage

At `2e896bfdb`, the original Coding local and managed-local commands
use the existing [AppHost local startup owner](../../../../src/loushang/apphost/local_application.py)
to prepare explicit Session roots where required and bind the connection
instance, Mux availability and tunnel to the local runtime that adopts the
application. That owner also applies the same launch budget validator when
closing is retried. The explicit managed bridge admits the Product identity,
constructs the local launch and checks the original pair of Session roots
in the same order. Coding still supplies the admitted launch types,
application factories, profile budget and execution capability selection.

At `a06d7f1db`, the existing
[AppHost transcript catalog](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)
constructs the managed workspace registry and uses the same explicit or
default store-admission path. It passes those dependencies to the original
Coding catalog type. The same catalog remains responsible for workspace
and transcript cleanup. The durable layout and public entry points are
unchanged.

The scoped type check and Ruff passed. The nine direct public callable
signatures matched. Both the detached baseline `fc6b493d5` and the final
source passed the same 30 targeted managed launch and architecture cases.
They cover wrong-Product admission before path access, disjoint Session
roots, and the existing AppHost dependency boundaries. Five existing Linux
tests passed at both revisions through the real local listener, including
disconnected execution and reopening both Session scopes. The broader
targeted Hosted run passed 62 cases on the final source and 61 in the
detached baseline checkout. The workspace continuity case reached its deadline
after directory loss and rebinding in the detached baseline group run. It
passed on the final source and on the detached baseline when run alone.
The two model-selection cases failed on both revisions.
Their failures included timeouts and `session_unavailable` on the first
submission after restoring the model. Model-selection recovery remains open.

Coding removed 51 lines and added 13 for its original entry-point and
Product bindings. AppHost gained 33 net and the four production roots
lost five. The batch added no compatibility entry points. Hosted now has
5,191 physical lines with in-degree 1 and out-degree 10. Coding totals
46,460 attributed lines, including 45,454 in the Coding directory with
109 directed internal edges. The gap to the target is 31,460 lines.
Full P1–P4 acceptance, native evidence and final attribution remain open.

### LSP handshake and terminal Plugin workspace custody

At `68bb984a8`, the existing
[Workspace Process LSP client](../../../../src/loushang/harness/workspace/process/language_server.py)
builds the read-only initialize payload, projects JSON-RPC response errors and
classifies ContentModified retries. The same connection already owns request
futures, initialize negotiation, cancellation and graceful exit. Coding
retains its reported client identity, task names, and original protocol error
types. The former payload builder and retry predicate have exited Coding.

The same 80 cases passed on detached `b82263098` and on `68bb984a8`. These
include the normal Provider and launcher routes, rejected initialization,
timeout and task cancellation, shutdown, and the existing frozen transport
and supervisor cases. A direct comparison matched six serialized initialize
payloads, seven response and retry cases, six callable signatures, and three
lookups of the original serialized error type. Scoped Ruff and mypy passed.

At `b787fc998`, the original Coding conversation controller sends the
reserved `/plugins` command to
[Harness CLI Plugin management](../../../../src/loushang/harness/cli/plugin_management.py).
Harness CLI binds the default preview, list, status, explanation, Desired
command and Package repair operations to the current Session workspace.
It checks the same Session and path before work and before publishing a
result. The existing dispatcher still refuses attachments and command
collisions and reuses the original query and command effect owners.
Coding supplies renderers, actor policy through its original command
ports, the read client factory and optional caller-provided operations.

The same four terminal production cases passed on detached `b82263098`
and `b787fc998`, including shared Desired state across CLI, TUI, SDK and
RPC, original terminal actor identity, and repairing an interrupted
terminal write. Both revisions also passed all 15 existing Plugin-support
cases and five controlled terminal comparisons. The latter cover active
workspace and settings selection, correlation IDs, Session and pathname
changes during execution, Package repair, explicit callbacks, and refusal
before filesystem access. Scoped Ruff and mypy passed.

| Migration | Coding removed | Coding added | Coding net | Harness net | Production net |
| --- | ---: | ---: | ---: | ---: | ---: |
| LSP protocol | 63 | 6 | −57 | +57 | 0 |
| Terminal Plugin custody | 80 | 18 | −62 | +107 | +45 |
| Total | 143 | 24 | −119 | +164 | +45 |

Both batches added zero compatibility entry points. Coding LSP has 2,004
lines, in-degree 6 and out-degree 1. Coding UI has 1,543 lines, in-degree 3
and out-degree 7. Coding totals 46,341 attributed lines, including 45,335
directory lines and 109 directed internal edges. The gap to the target is
31,341 lines. Full P1–P4, native platform evidence and final attribution
remain open.

### Fenced Package CLI admission and Agent runtime construction

At `000bcbcaa`, the original Coding install, update and uninstall entries
call the existing
[Harness Package CLI](../../../../src/loushang/harness/cli/package_lifecycle.py).
The same component now rejects a foreign CLI scope before instantiating the
Package owner, supplies the original operator commands in output, and
derives the persisted uninstall operation ID from the configured namespace,
scope, Plugin and revision. It enters the existing change or removal
transaction and continues to report repair evidence from the original owner.
Coding supplies the source admission, Product and Desired authority
factories, operation namespaces, and deployed command names. Both historical
public functions retain their signatures.

At `07843e942`, the original Coding runtime builder uses the existing
[Harness Agent CLI application](../../../../src/loushang/harness/cli/application.py)
to order tool selection, delegated resource restrictions, option preparation,
Worker-query admission, the selected runtime factory and Session discovery.
Failed profile admission, Worker admission or runtime construction exits
before publishing discovery. Coding still supplies the ordinary and
delegated constructors, the Product Profile and Composition selection, the
Worker policy and the ordinary embedded Resume binding.

The same eight Package cases passed before and after, covering real Coding
CLI install and removal, retention handoff recovery, stale update refusal,
and keeping the other selected Package intact after a rejected update. Ten
ordinary, delegated and Worker-query CLI tests also passed at both revisions,
including CWD-bound services, discovery, tool ceilings and invalid Worker
selection. The test routes were non-live on Linux.

A direct comparison matched three public callable signatures, six Package
entry observations and seven runtime construction traces. The Package
comparison includes project-scope success, foreign-scope refusal before
opening management, operator command output and the same removal-operation
ID. The CLI comparison includes ordinary and delegated options, explicit
composition, Worker selection, and exits after profile, Worker or
construction failure. The two existing Package source-inventory checks
passed. Scoped Ruff passed. The same mypy invocation reported five existing
diagnostics after the change compared with 38 before it. The difference
comes from the former Coding-side runtime keyword assembly call.

| Migration | Coding removed | Coding added | Coding net | Harness net | Production net |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fenced Package CLI | 54 | 39 | −15 | +78 | +63 |
| Agent CLI runtime | 90 | 59 | −31 | +68 | +37 |
| Total | 144 | 98 | −46 | +146 | +100 |

Neither migration added a public compatibility entry. Coding Package has
14,215 lines, in-degree 12 and out-degree 7. Coding CLI has 3,050 lines,
in-degree 2 and out-degree 16. Coding totals 46,295 attributed lines,
including 45,289 directory lines and 109 directed internal edges. The gap
to the target is 31,295 lines. Full P1–P4, native platform evidence and final
attribution remain open.

### Root multiagent binding and child Session factory

At `13221756d`, the original Composition startup hook calls
[Harness Session subagent construction](../../../../src/loushang/harness/session/subagent.py)
to combine the selected base Tools and selected capability Tools, bind
the current Session model and workspace lease factory, and install the
child factory into the existing root input and control owner. The same
Harness component now validates the child factory's workspace, resolves
its model and host defaults, and constructs the existing child runtime
and cleanup owner. Coding's root Session and Goal delegation both keep
using the original `CodingSubagentFactory` entry. Coding supplies role
definitions, the exact Tool identities, workspace ceiling, worktree
policy and runtime constructor.

Fifteen ordinary non-live tests passed at both revisions. They exercise
root and child Session assembly, read-only Tool limits and refusal,
existing root queue attachment, isolated worktree leases, and approval
cleanup on disposal and cancellation. Direct comparison matched two
callable signatures and five constructor traces, including missing
directory refusal before host discovery and duplicate or unknown exact
Tool refusal. Scoped Ruff and mypy passed. The Arch case with an actual
child and a fenced first-party Plugin also passed on both revisions in
environments with one editable installation matching the corresponding
source tree. The default environment refused that case at both revisions
because its editable metadata named another checkout. The final baseline
used an offline editable build with a separate environment so no competing
distribution metadata was visible.

Coding removed 72 lines and added 30 for its existing entry points and
policy bindings. Harness gained 98 net and the four production roots
gained 56. The batch added zero compatibility entry points. Composition
now has 5,242 lines with in-degree 13 and out-degree 14. Session has
2,091 lines with in-degree 9 and out-degree 10. Coding totals 46,253
attributed lines, including 45,247 directory lines and 109 directed
internal edges. The gap to the target is 31,253 lines. Full P1–P4, native
platform evidence and final attribution remain open.

### Active Plugin restart preflight before Catalog refresh

At `25f70245e`, the original Agent Session checks the active Plugin
selection through
[Harness Session lease admission](../../../../src/loushang/harness/session/plugin_lifecycle/_session_lease.py).
For legacy management it reads Capability changes first and reads the
Base lease only if those checks allow refresh. The same operation records
the first refusal before any settings reload or package-root refresh.
The fenced Package selection keeps its existing currentness and deferred
slot checks. Harness Session now projects their refusal into the original
error type, message and diagnostic evidence. Coding supplies the Product
identity, Plugin identities and existing exception constructors.

The same eight non-live Linux cases passed before and after. They exercise
successful Catalog publication, cancellation and restoration after publication
failure, Base and Arch Package selection changes, and a revoked Product
selection after deferred LSP activation.

The direct comparison matched three callable signatures and thirteen
traces. These cover absence and unchanged management, Base and Capability
changes, first-Capability precedence, failure in either journal read, and
all six fenced-selection phases. The traces include diagnostic contents
and ordering with settings reload. Scoped Ruff and mypy passed.

Coding removed 75 lines and added 18 for its original entry points and
policy bindings. Harness gained 119 net and the four production roots
gained 62. The batch added zero compatibility entry points. Coding Session
now has 2,034 lines with in-degree 9 and out-degree 10. Coding totals 46,196
attributed lines, including 45,190 directory lines with 109 directed
internal edges. The gap to the target is 31,196 lines. Full P1–P4, remaining
native platform evidence and final attribution remain open.

At this checkpoint, 11,665 directory lines fall within the union of
function-body statement spans, excluding leading docstrings. Package has
1,455 such lines, Composition 1,975, Hosted 1,639 and Adapters 1,337.
Subtracting every counted span would still leave 34,531 attributable
physical lines, including the existing 1,006 outside the directory. This
calculation includes Product code in the hypothetical subtraction. It
quantifies the limit of moving function bodies by themselves and leaves the
required inventory of removable declarations, adapters and public contracts
open.

### Offline backup and repair workspace binding

At `3f43769b9`, both Coding Arch backup SDK factories and the existing
Package repair factory use
[Harness Package workspace admission](../../../../src/loushang/harness/package_product/_application_runtime.py)
to resolve the caller's path, pin its directory identity and bind the
offline client under the resolved or explicitly supplied layout. The original
client classes keep the same installation policy, nominal records and error
messages. The POSIX backup client's layout and identity admission now runs
in the same Harness component as the Windows SDK checks. The existing
operation-time fences and cleanup continue to govern the readers and writers.

Direct comparison with `0629cc46f` matched three signatures and 67
observations, including missing paths, ordinary files, symlink resolution,
directory replacement, invalid identities, caller-provided layouts and
the order of platform, layout and deployed-version checks. The final
non-live Linux runs passed eight focused backup SDK and Windows CLI
routing cases and four Package repair SDK cases. The Windows CLI tests
use controlled adapters and provide no native Windows execution evidence.
Scoped Ruff and mypy passed.

The three POSIX CLI/SDK end-to-end variants passed on both the frozen
`0629cc46f` baseline and the migrated source. They exercised subprocess
reopen, retained and tampered backup status, private-data deletion, restore
confirmation and replay, and archive expiry through the CLI or SDK.
Each revision used a matching editable installation and an unchanged
checkout throughout its run. An earlier run crossed the source edit while
restarting CLI subprocesses and produced two mixed-revision import errors.
The isolated runs supersede that result.

Coding deleted 29 lines and added 26 for the existing entry points and
policy inputs. Harness gained 27 net and the four production roots gained
24. No compatibility entry was added. Coding Package has 14,212 lines
with in-degree 12 and out-degree 7. Coding totals 46,193 attributed lines,
including 45,187 directory lines and 109 internal edges. The gap to the
15,000-line target is 31,193. Full P1–P4 acceptance, remaining native
evidence and final attribution remain open.

The managed and deferred Hosted model recovery cases also passed at
`0629cc46f` using an editable installation matching the source tree.
They restore the recorded model before first input and reject unavailable
selection without consuming the pending submission.

### Hosted Resume source binding and first-input continuation

At `af6f3053d`, the original Hosted Session uses
[Harness Session continuation](../../../../src/loushang/harness/session/_resume_continuation.py)
to open the detached Writer with its original source route and Plan inputs,
and to assemble the first-input continuation from the admitted Plan, source
history, effect selection and original Writer factory. The existing AppHost
control still holds the transition lock, validates the client subject and
completes handoff, including closing the original history before publishing
the live binding. The
[fenced Product selection](../../../../src/loushang/harness/package_product/_application_runtime.py)
now owns the Hosted anchor and historical-origin binding for Resume epoch
preparation, with its original caller recheck. Coding supplies the Product
continuation and effect policies, tool and model inputs and live projection.

The six focused non-live Linux cases passed before and after. They exercise
stable first-input execution with duplicate submission, compatible legacy
history, and detached discovery, permission interaction and recovery with
both scopes and controller variants. The two additional managed and
deferred model restoration cases passed on the final revision. Direct
comparison matched the Hosted activation signature and 22 traces across
anchored and unanchored workspaces, including refusal before epoch
selection, errors in history or effect selection, continuation cancellation,
and errors during history close and live binding. Both existing Coding
source budget checks, scoped Ruff and mypy passed.

Coding removed 50 lines and added 30 for the original entries and policy
inputs. Harness gained 119 net and the four production roots gained 99.
The batch added zero compatibility entries. Coding Hosted has 5,171
lines, in-degree 1 and out-degree 10. Coding totals 46,173 attributed lines,
including 45,167 directory lines with 109 directed internal edges. The gap
to the target is 31,173 lines. Full P1–P4 acceptance, remaining native
platform evidence and final attribution remain open.

### Standard Agent CLI startup and fenced Package dispatch

At `6e41125e0`, the existing
[Harness CLI host](../../../../src/loushang/harness/cli/agent_host.py)
selects the Product RPC route only when the ordinary mode and RPC adapters
are both selected. Explicit runner overrides keep their original precedence.
The
[Harness CLI application](../../../../src/loushang/harness/cli/application.py)
binds startup and Session observability, opens the registry with its
prepared services and approval owner, and supplies the configured
Continuity opener with the current workspace, Session directory, settings
and diagnostics. Coding supplies the RPC scope, diagnostics source resolver,
services and configured Continuity policy. The existing application retains
startup recovery and cleanup.

At `fa9b5df35`, the original CLI uses the
[Harness Package lifecycle routes](../../../../src/loushang/harness/cli/package_lifecycle.py)
for both read-only Wheel preflight and the fenced pre-runtime mutation route.
Harness resolves the Product layout, observes its fence, applies the
fresh-input refusal when necessary, and dispatches install, update or
uninstall through the existing authority and settlement owners. The
[pre-runtime host](../../../../src/loushang/harness/cli/host_operations.py)
keeps Plugin listing ahead of mutation. The prior Coding callable entries
remain available, and production dispatch uses the shared routes directly.

Twelve Coding CLI cases passed before and after the host binding change.
Four Harness host cases also passed. The two cold import probes that
timed out during concurrent runs passed when repeated separately on the
final source, with the same time limit. Thirty-two directly compared host
dispatch outcomes matched, including default and overridden RPC, TUI
and file-input refusal. Forty-two Package comparisons matched including
layout and fence ordering, read-only listing failure, mutation priority
and fresh-input settings admission. Nine Package and capability override
cases passed before and after the second change, including real Wheel
installation, interrupted retention handoff recovery and keeping the peer
Package unchanged after rejection. Scoped Ruff passed. The baseline and
final mypy invocations report the same five existing Coding CLI diagnostics.

Coding deleted 79 lines and added 32 for the retained entry bindings and
Product policy inputs. Harness gained 117 net and the four production roots
gained 70. No compatibility entry was added. Coding CLI has 3,002 lines,
with in-degree 2 and out-degree 16. Package has 14,213 lines, with in-degree
12 and out-degree 7. Coding totals 46,126 attributed lines, including
45,120 directory lines and 109 directed internal edges. The gap to the
15,000-line target is 31,126. Full P1–P4 acceptance, remaining native
platform evidence and final attribution remain open.

### Managed Plugin startup admission and rollback

At `7f6e6c410`, the original Coding Session entry uses
[Harness Session startup custody](../../../../src/loushang/harness/session/bootstrap_construction.py)
to decide whether it needs managed legacy Plugin startup. A fenced Package
route, a separately supplied Catalog composition, and an empty managed
selection bypass legacy acquisition. On the managed route, Harness selects
the durable workspace layout or the temporary Session layout, retains
startup leases and cleanup shares, reports coded startup failures and
runs the existing rollback when preparation fails. The Catalog guard reads eager and
deferred cleanup from the same retained owner. Legacy enablement is
reconciled by the existing writer while Harness stages the initial Catalog.
Coding supplies layout factories, Plugin assembly and error policy, and
the compatibility writer for its deployed records.

The same nine non-live Linux tests passed before and after. Their production
entries exercise fenced refusal and avoiding legacy materialization, managed
base and capability failure, startup lease and root disposal, rollback
during publication, Catalog diagnostics and the LSP Session route. Direct
comparison matched 156 startup observations, including all combinations of
the three route exclusions, persistent and temporary selection, configured
settings, supplied materializer, authority errors and errors during recovery
or preparation. Scoped Ruff and mypy passed.

Coding removed 77 lines and added 48 for its remaining policy bindings.
Harness gained 49 net and the four production roots gained 20. The batch
added zero compatibility entries. Coding Composition has 5,213 lines with
in-degree 13 and out-degree 14. Coding totals 46,097 attributed lines,
including 45,091 directory lines and 109 directed internal edges. The gap
to the 15,000-line target is 31,097 lines. Full P1–P4 acceptance, remaining
native platform evidence and final attribution remain open.

### Worker operator native release and Product custody

At `e5a279f4d`, the existing
[Harness Worker candidate operator](../../../../src/loushang/harness/cli/worker_candidate.py)
applies the Worker and platform flags when it opens the original fenced
Product. Capture and read-only status keep their original placement before
the write route. The backend command obtains the original approval owner
under the selected Product and applies the existing approval and release
operations. Linux opens the approval owner before every release action.
Windows opens it only for status, revoke and approval mutation, and invokes
review and install through their existing owners. Coding supplies the
operator names, policy, exact approval factories and Product opening hook.

The Windows installed backend now projects its native closure and
approval generation in the existing
[Harness backend release custodian](../../../../src/loushang/harness/package_product/_windows_worker_backend_release.py).
It uses the original Coding record and preserves its serialized fields.
The factory's keyword contract is explicit at `2d90ac5e8`.

The same seven non-live operator cases passed before and after, with one
Windows-native test skipped on Linux. Direct comparison matched 108
release outcomes, approval and read ordering, stale review refusals and
native closure values. A separate controlled comparison of the Windows
custody and DTO probes matched 96 observations on the frozen predecessor
and the final source. Both reproduce the same 67 differences against the
historical frozen fixtures, including source and Wheel fingerprints.
These controlled runs provide no native Windows proof.
Scoped Ruff and mypy passed.

The existing Linux native operator test passed on the final source as a
separate non-live run. It built a native Wheel, exercised approval and
installation across CLI processes, queried the installed Worker through
an existing Session, updated and retired the candidate, verified Package
GC, and revoked the native approval. The dedicated test used the existing
native route and completed in 1,077 seconds.

Coding removed 34 lines and added 16 for its remaining call bindings.
Harness gained 48 net and the four production roots gained 30. The batch
added zero compatibility entries. Coding Package has 14,205 lines with
in-degree 12 and out-degree 7. Coding CLI has 2,992 lines with in-degree 2
and out-degree 16. Coding totals 46,079 attributed lines, including 45,073
directory lines and 109 internal edges. The gap to the 15,000-line target
is 31,079. Full P1–P4 acceptance, remaining native platform evidence and
final attribution remain open.

### Capability Plugin authority derivation and Resume admission

At `e7390f528`, the legacy managed and fenced Product paths both use
[Harness Session's workspace plan policy](../../../../src/loushang/harness/session/product_composition_assembly.py)
to open the exact Resume parent lookups before resolving definitions and
to build Provider and Tool owner authorities from the selected capability
specifications. When Resume parents are supplied, the policy checks those
parents before reading the approval issuer and resolving definitions.
Without Resume parents it can use the Product's initial approval recovery
input. Coding supplies the exact parent type, the first-party capability and
Tool policies, and the eligibility rule for that initial recovery.

The same eight non-live Linux tests passed on `96579a49a` and
`e7390f528`. They cover published owner generations, LSP Session startup,
rollback after Tool staging failure, base revision cleanup and original
Resume journal reconciliation and refusal. A direct comparison matched
60 observations across Provider and Tool authority snapshots, selected
definitions, and approval owner and Resume parent outcomes. It includes an
invalid Plugin ID, omitted or closed parents and non-default issuers. Ruff,
scoped mypy and the diff check passed.

Coding removed 71 lines and added 14 for the remaining policy and existing
Tool authority entry binding. Harness gained 58 net and the four production
roots gained one. The batch added no compatibility entry. Coding Composition
has 5,156 lines with in-degree 13 and out-degree 14. Coding totals 46,022
attributed lines, including 45,016 directory lines and 109 directed internal
edges. The gap to 15,000 is 31,022 lines. Full P1–P4 acceptance and final
attribution remain open.

### Hosted catalog admission and candidate ownership

At `65b54124e`, foreground request validation, resolver admission and
Continuity startup share the
[AppHost managed catalog policy](../../../../src/loushang/apphost/integrations/_foreground_application.py).
The policy checks that managed activation agrees with the selected profile,
requires explicit scopes for a workspace catalog, and reuses the existing
scope projection for the exact canonical catalog. AppHost also decides when
to load the workspace catalog before the application opens. Coding supplies
the Product ID, managed Profile and exact catalog types.

The [canonical transcript catalog](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)
now initializes the candidate before handing it to the existing claim and
close path. The candidate keeps its original record, binding and claim
types. Existing writable and detached history routes still open through
the original catalog.

The same 28 non-live Linux cases passed on `ced54aa0d` and `65b54124e`.
They exercise canonical create, stale source refusal, detached history
transfer, startup and restart, ambiguous identity rejection, close debt
and registry cleanup. Direct comparison matched 150 managed catalog
selection outcomes, and verified the original candidate claim type and
initial state. Ruff, scoped mypy and the diff check passed.

Coding removed 47 lines and added 28 for Product bindings. The existing
AppHost integration gained 68 net, Harness directory size was unchanged,
and the four production roots gained 49. No compatibility entry was added.
Coding Hosted has 5,152 lines with in-degree 1 and out-degree 10. Coding
totals 46,003 attributed lines, including 44,997 directory lines and 109
directed internal edges. The gap to the target is 31,003 lines.

### Linux registered Worker recovery

The dedicated non-live Linux Worker run at `ced54aa0d` passed the exact
registered orphan recovery before effects. Both V2 recovery variants
timed out in the independent registered-crash Python subprocess at its
original 90-second deadline. A separate run of the previously failing
`mixed-before-v2` variant passed on the same revision in 266 seconds
with the original child deadline. The `v2-active` variant passed separately
on the immutable `10746dd1b` checkout in 237 seconds, with the same
child deadline. These runs close the three Linux registered-recovery
gaps from the P1 checkpoint. Native Windows and full P1–P4 acceptance
remain open.

At `7cf10b7ed`, the existing tests share the same child invocation and
report its last stdout and stderr on timeout. The command, environment,
deadline and success assertion were checked against both original callers.

### Remaining Package source inventory

Four disjoint filename groups account for 11,711 of Package's 14,205
physical lines at `65b54124e`. The body count is the union of source
statement spans inside functions, excluding each function's leading
docstring. The family counts are a way to locate source for the next
ownership review. They include declarations and bindings still used by
current production routes.

| Package files | Files | Physical lines | Body-statement lines | Top-level classes |
| --- | ---: | ---: | ---: | ---: |
| Windows Worker (`product_worker_windows*.py`) | 50 | 3,100 | 214 | 71 |
| Other Worker (`product_worker*.py`, excluding the Windows group) | 56 | 4,071 | 419 | 111 |
| Private data (`private_data*.py`) | 28 | 2,500 | 271 | 47 |
| Pre-B (`legacy_*.py`, `pre_b_snapshot.py`, `source_snapshot.py`) | 29 | 2,040 | 211 | 42 |

These groups contain 1,115 body-statement lines, including Product code.
Migrating body statements alone in these groups would leave the bulk of
the Package count. Complete-operation batches also need the current
callers of the corresponding record types, import entries and route
bindings. The inventory has no reduction credit.

### Fenced Plugin revision selection

At `e7922419c`, the installed Capability-only and combined builtin/data
entries use the same [Harness Package revision owner](../../../../src/loushang/harness/package_product/_selected_plugin_revisions.py).
The owner checks the requested Capability group and its order, matches
the external data selection to the live Store when the base is included,
and then opens the verified revisions. Harness Session uses that same
owner inside its existing preparation scope. Coding provides the
first-party group and policy, and keeps the existing public entries.

The two revisions matched all 48 controlled observations with the same
Wheels built from the fixed baseline. The successful cases include
Capability-only, combined builtins and combined external data. The
remaining observations exercise rejection, cancellation, failed capture,
cleanup and retries. The separate historical fixture replay matched
between revisions and reproduced the same 39 discrepancies on both.
Four exported function signatures and six exports matched. Scoped Ruff
and mypy passed.

The four targeted non-live production cases passed before and after.
They cover the LSP-only Session route when the base is disabled or
removed, an installed external data skill, and refusal when the base
revision is missing. The initial baseline's two LSP-only cases failed
editable-origin verification because its installation named the migrated
checkout. Both passed after an offline editable installation of the
fixed baseline checkout.

Coding removed 45 lines and added 15 for the retained entries and policy
bindings. Harness gained 57 net and the four production roots gained 27.
No compatibility entry was added. Package has 14,180 lines with in-degree
12 and out-degree 7. Composition has 5,151 lines with in-degree 13 and
out-degree 14. Total Coding attribution is 45,973 lines, including
44,967 directory lines and 109 internal edges. The gap is 30,973 lines.

### Linux registered Worker recovery entry ownership

At `3c555bb9b`, the Linux Worker operator and its historical Python
entries share the
[Harness Package recovery bindings](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py).
The shared entry opens the Product binding once per operation and
dispatches review, orphan lease repair, payload intent read and repair,
and C5 settlement to their existing owners. Coding supplies the concrete
record types, error types and Product authority identities. The existing
locks, journal readers and mutation order still belong to the original
recovery programs.

The two revisions matched 85 controlled recovery observations, the
frozen historical observations and the reflected record shapes. The
cases exercise refusal, cancellation, review drift, interrupted payload
removal, same-disk retry and V2 reopen. Scoped Ruff and mypy passed.
The retained internal Python entries now resolve to bound Harness
methods. Their reflected definition location and annotations follow
those methods. All seven preserve the original parameter names, kinds
and defaults; old callable pickles load and the new bound methods
round-trip. The existing Linux-native exact orphan recovery case passed
on this revision in 288 seconds, exercising the real operator refusal,
partial payload recovery and C5 settlement.

Coding removed 115 lines and added 27 for its original entries and
bindings. Harness gained 57 net and the four production roots decreased
by 31. No compatibility entry was added. Coding Package has 14,092 lines
with in-degree 12 and out-degree 7. Coding totals 45,885 attributed lines,
including 44,879 directory lines and 109 directed internal edges. The
remaining gap is 30,885 lines.

### POSIX Worker history cutover and snapshot entries

At `99c204193` and `63edd511c`, the original POSIX history commands for
seal, stage, reopen, rollback, commit and retirement use the existing
[Harness Package cutover owner](../../../../src/loushang/harness/package_product/_linux_worker_history.py).
The command binding fixes the Product's existing error types and calls
the original guarded operations. The original cutover class retains
its serialized layout so that its previously bound callables can still
load. Five-stream snapshot calls use the existing POSIX snapshots
owner directly. Coding retains the original entry names, Product record
types and policy bindings.

The fixed baseline and final revision matched 19 controlled observations
covering checkpoint, V2 snapshot and publication traces. Nineteen
callable contracts matched for parameter names, kinds and defaults,
including the existing exception classes and prior bound pickle
references. Both revisions reported 41 passes and the same two
pre-existing fixture differences, limited to the recorded definition
path of the preparation-intent type in `stage-retry` and `stage-paused`.
Scoped Ruff and mypy passed. The dedicated Linux-native `v2-active`
case passed at `63edd511c` in 217 seconds, with the original child
deadline. It exercises physical V2 publication and retirement, then
reopens and settles a registered crash through the production route.

Coding removed 175 lines and added 56 for its retained policy and
entry bindings. Harness gained 71 net and the four production roots
decreased by 48. No compatibility entry was added. Coding Package has
13,973 lines with in-degree 12 and out-degree 7. Total Coding attribution
is 45,766 lines, including 44,760 directory lines and 109 internal edges.
The gap is 30,766 lines.

### Private backup retention across POSIX and Windows

At `d4c2f02e0`, `ddbbf7f4a` and `304c71bd5`, the shared
[Package private-data custody](../../../../src/loushang/harness/package_product/_private_data_custody.py)
checks and opens the POSIX backup-retention source used by the management
queries and backup owner. The existing Windows backup owner admits its
writer and projects retained archives and expiry receipts under the
original Product gate. Both use the existing retention projection with
the Installation key, archive codec and expiry reader supplied by
Product policy. The original Coding classes and public method signatures
remain available.

The same 55 non-live cases passed on the fixed baseline and final
revision. They cover the POSIX Product's retained, pending, expired and
untrusted states, including managed Package query snapshots; controlled
Windows tests cover expiry projection and archive behavior. Scoped Ruff
and mypy passed. This batch has no new native Windows run.

Coding removed 59 lines and added 44 for the retained bindings and
signatures. Harness gained 63 net and the four production roots gained
48. No compatibility entry was added. Package has 13,958 lines, in-degree
12 and out-degree 7. Coding totals 45,751 attributed lines, including
44,745 directory lines and 109 directed internal edges. The gap is 30,751.

### Session Package route and managed Catalog startup

At `b60ed26e4` and `4fdf1d77e`, the original Coding Session entry uses
[Harness Session startup custody](../../../../src/loushang/harness/session/bootstrap_construction.py)
to select fenced or legacy Package authority. The same selection admits
an explicit Worker, checks legacy Catalog conflicts and delegated authority,
reads the original settings and opens legacy materialization only when
the selected route needs it. Harness also binds eager managed Capability
preparation to its legacy Catalog callback, so preparation and rollback
use the same Catalog owner. Coding supplies the composition and Catalog
policies, Product owner types, diagnostics and Plugin configuration.

The same eight non-live Linux cases passed on the fixed baseline and
final source. They exercise Worker refusal, a peer materializer, legacy
sources and roots, fenced materializer avoidance, cleanup after base or
Capability failure, and delegated child approval. The initial candidate
raised during import because its shared callback type named a type-only
dependency before it was available. The follow-up defers the reference;
a cold import, Ruff, scoped mypy and the final production cases passed.
Direct comparison matched 3,840 route outcomes and ordered observations.

Coding removed 63 lines and added 37 for its retained bindings. Harness
gained 76 net and the four production roots gained 50. No compatibility
entry was added. Composition has 5,125 lines, with in-degree 13 and
out-degree 14. Coding totals 45,725 attributed lines, including 44,719
directory lines and 109 internal edges. The gap to target is 30,725 lines.

### Hosted Resume first-input custody

At `9d94f530f`, the original
[Coding Hosted Resume entry](../../../../src/loushang/coding/hosted/resume.py)
calls its [AppHost control](../../../../src/loushang/apphost/integrations/session_control.py)
directly. The control uses the detached source it already holds to select
effect owners, bind the continuation to the original Writer and close
history during live handoff. These steps remain behind the same subject
checks and transition lock. Harness Session still supplies Writer opening
and first-input preparation. Coding supplies Product admission and effect
policy, Package epoch selection and the live Session projection.

The eight original Hosted Resume method signatures match the fixed batch
baseline, and scoped Ruff and mypy passed. The focused Linux runs cover
stable first input, duplicate submission, rejection before claim, history
transfer, discovery in both scopes, close and recovery. All 71 applicable
runtime cases passed on both revisions across the first runs and isolated
retries. Three current cases and one baseline case met their original time
limits on the isolated retries. The Windows-native case was skipped.
The Coding size tests and nine AppHost architecture cases passed. The
AppHost consumer inventory assertion already lists the Hosted Resume
module as unexpected on the fixed baseline and reports the same module
on the current revision. The AppHost import inventory did not change.

Coding removed 11 lines and added 5. AppHost gained 32 net, Harness lost
60, and the four production roots lost 34. No compatibility entry was added.
Hosted has 5,146 lines,
in-degree 1 and out-degree 10. Coding has 44,713 directory lines and
45,719 attributed lines, down 13,748 from the fixed goal baseline with
30,719 remaining to the target.

### Managed Base and deferred Capability startup handoff

At `40ea5b58c`, the original
[Coding Session entry](../../../../src/loushang/coding/composition/bootstrap.py)
binds deferred publication directly to
[Harness Session startup custody](../../../../src/loushang/harness/session/bootstrap_construction.py).
The Catalog custody reads retained Base package inputs and closes the
same Base preparation during rollback. For deferred LSP, custody selects
the original persistent or temporary root, reads deferred management
cleanup from the same managed startup that prepares the capability, and
transfers that cleanup before the existing desired-state check and slot
installation. Coding supplies the mount decision, LSP configuration,
state-directory label and Session projection. Startup still prepares the
same managed revision and deferred activation still owns the same current
selection recheck.

The same 16 non-live Linux cases passed before and after. They exercise
on-demand LSP in ordinary and managed Product Sessions, disabled
selection, Base and LSP preparation failure, startup lease and root
release, partial registration rollback, shared Arch and LSP publication,
plugin management replay and the concurrent SDK import. The two Coding
size cases and the existing durable-caller fence check also passed.

Scoped Ruff and mypy passed. Coding removed 48 lines and added 24.
Harness removed 19 and added 43. The four production roots have no net
change, and the batch added no compatibility entry. Composition has
5,101 lines, in-degree 13 and out-degree 14. Coding has 44,689 directory
lines, 109 internal edges and 45,695 attributed lines. It is down 13,772
from fixed main and 30,695 above the target.

### Private-data Installation archive binding

At `72fa1fc46`, the existing Coding restore, read-only and expiry owners
use [Harness Installation roots](../../../../src/loushang/harness/package_product/_private_data_custody.py)
to bind the POSIX restore archive. That binding selects the Installation
and archive paths and scopes deletion, restore and confirmation journals
to the Product state root. Windows backup and restore evidence derive the
archive parent from the same Installation roots. Coding supplies its
archive codec, tree observations, stage naming and journal record types.
The existing offline gates and receipt transitions still hold the
operation from admission through release.

The same 82 non-live Linux cases passed on the batch baseline and the
proposed revision. They cover the CLI and SDK backup, deletion, restore,
confirmation and expiry workflow, workspace replacement refusal, durable
record and journal replay, 38 POSIX restore and expiry failure-order
probes, and controlled Windows routes. The same 22 Windows expiry parent
probes failed on both revisions while trying to patch a removed
`backup_parent` test hook, before exercising the operation. Windows
coverage here is controlled evidence from Linux. Scoped Ruff and mypy
passed.

Coding removed 20 lines and added six. Harness removed one and added 40,
and the four production roots gained 25 net. No compatibility entry was
added. Package has 13,944 lines, in-degree 12 and out-degree 7. Coding
has 44,675 directory lines, 109 internal edges and 45,681 attributed lines.
This is 13,786 below fixed main and 30,681 above the target.

### Fenced Package management state and Source binding

At `98e362b9a`, the existing
[Harness fenced management application](../../../../src/loushang/harness/package_product/_application_runtime.py)
resolves its epoch and binds the management Source projection through
one Source Catalog. For writes it passes the original workspace guard
into Product state recovery and reads Desired and management from the
returned state owner. The same application controls management reads,
commands and the retained backup projection. Coding binds the Catalog,
Product state opener and Arch backup policy. CLI, TUI, SDK and RPC use
their original ports and actor profiles.

The same seven non-live Linux cases passed on both revisions. They cover
one Desired State across CLI, TUI, SDK and RPC, actor-bound repair, a
pending operation preserved by listing, refusal after workspace
replacement, refusal before repairing the replaced workspace's GC tail,
and backup retention after source deletion. The Desired State writer
architecture check passed. The ten Coding exports and the seven locally
defined exported function signatures match the baseline.

Ruff and scoped mypy passed. Coding removed 31 lines and added three.
Harness removed 19 and added 25. The four production roots lost 22 net
and no compatibility entry was added. Package has 13,916 lines,
in-degree 12 and out-degree 7. Coding has 44,647 directory lines,
109 internal edges and 45,653 attributed lines. This is 13,814 below
fixed main and 30,653 above the target.

### First-B cutover and reviewed Product adoption

At `2bfd7a154`, the existing
[Harness Package bootstrap](../../../../src/loushang/harness/package_product/_plugin_bootstrap.py)
uses one
[native snapshot cutover owner](../../../../src/loushang/harness/package_product/_legacy_runtime.py)
to resolve the epoch layout, prepare roots, require fresh inputs and reopen
the committed fence. The builtin-only, removed-local and disabled-only
adoption commands call the same bootstrap directly. It holds the existing
acceptance epoch through the receipt and releases it before reopening the
Product application for Desired State replay. Coding supplies the
review types, accepted choices, platform admission inputs and Product
identity. Public Coding wrappers retain their existing signatures.

The same seven non-live Linux cases passed on the baseline and on the
candidate. They cover creating and reopening a persistent fence, refusing
unreviewed choices, immutable legacy review, interruption after a durable
acceptance and replay. AST comparison matched all 29 public export names
and 19 function signatures across the four touched Coding modules.
Ruff, scoped mypy and a cold CLI import passed. Native Windows and full
P1–P4 acceptance remain open.

Coding removed 18 lines and added ten. Harness removed 87 and added 73.
The four production roots lost 22 net and no compatibility entry was
added. Package has 13,908 lines, in-degree 12 and out-degree 7. Coding
has 44,639 directory lines, 109 internal edges and 45,645 attributed
lines. This is 13,822 below fixed main and 30,645 above the target.

### Shared evidence for first-B review and admission

At `a352e1bcf`, the existing
[Harness Source evidence reader](../../../../src/loushang/harness/package_product/_legacy_local_migration.py)
binds the Source member, Product label, inventory reader and operation
diagnostics for the builtin-only, removed-local and disabled-only reviews.
It gives builtin and removal pre-fence admission the same binding.
The local Skill, Prompt and Theme admission also draws its Source policy
and snapshot reader from that owner when admitting or reopening a
selection. Coding supplies the original review and receipt record types
and Product-specific refusal codes. Each route still performs its own
validation against the same frozen evidence.

The same 17 non-live Linux cases passed on both revisions. They cover
pre-fence refusal, verified builtin and removal reviews, interruption and
durable receipt replay, and reopening a Prompt acceptance after its
original Source is absent. The 17 exported names and six locally declared
public function signatures match. Ruff, scoped mypy and a cold CLI import
passed. The legacy enablement token inventory reports the same two
Harness paths and one Coding path out of sync on the baseline and on the
proposed revision.

Coding removed 34 lines and added 14. Harness removed 36 and added 76.
The four production roots gained 20 net and no compatibility entry was
added. Package has 13,888 lines, in-degree 12 and out-degree 7. Coding
has 44,619 directory lines, 109 internal edges and 45,625 attributed lines.
It is down 13,842 from fixed main and 30,625 above the target.

### Resume Writer acquisition

At `26b19e96f`, the existing
[Harness Session continuation](../../../../src/loushang/harness/session/_resume_continuation.py)
opens the original Writer directly after the existing admission checks.
The same opening operation serves Hosted model and thinking-level changes
while detached, and first-input activation. It forwards the original
path, Plan, owner inputs and transcript factory. First-input activation
also forwards negotiated capabilities and the Hosted workspace when
present. The continuation reads the composition comparison from its
Plan. Coding still supplies
the Session construction and activation policy, and its public
continuation signature matches the fixed batch baseline.

Direct comparison matched ten original Writer calls, including the
presence, values and order of each optional keyword. Scoped Ruff and
mypy passed. The same 36 non-live Linux cases passed on both revisions.
They cover V1 and V2 admissions, owner rechecks, cancellation, uncertain
commit, cleanup debt, first-input publication and stable Hosted
submission. Native Windows and full P1–P4 acceptance remain open.

Coding removed 12 lines and added four. Harness removed 15 and added 55.
The four production roots gained 32 net and no compatibility entry was
added. Resume has 2,167 lines, in-degree 6 and out-degree 5. Coding has
44,611 directory lines, 109 internal edges and 45,617 attributed lines.
It is down 13,850 from fixed main and 30,617 above the target.

### Catalog startup construction and rollback

At `18c7d775f`, [Coding Session startup](../../../../src/loushang/coding/composition/bootstrap.py)
hands the legacy and fenced Catalog preparers to the existing
[Harness Session startup owner](../../../../src/loushang/harness/session/bootstrap_construction.py).
The owner resolves the Session workspace inside its rollback boundary,
passes the original selected package inputs to construction, and binds the
fenced Product failure recorder only when fenced preparation is selected.
The same owner installs the deferred workspace Plugin using the Package
runtime held by its Catalog selection. Coding supplies the product policies,
the concrete Session constructor, and the LSP and Arch configuration.

The same six non-live Linux startup cases passed before and after the
cutover. They cover fenced startup refusal without legacy fallback, Catalog
publication, Base owner commit rollback, legacy package materialization,
LSP admission, and deferred Base tools. All eight public bootstrap
signatures matched by AST comparison. Scoped Ruff and mypy passed.
Four additional post-cutover cases passed for installed on-demand LSP,
Base and LSP preparation failures, and LSP graph rollback on Tool staging failure.

Coding removed 29 lines and added 21. Harness Session removed six and added
42, for a system-wide gain of 28 production Python lines. Compatibility
adaptation added zero lines. The Product-side Catalog construction and
runtime handoff exited. This batch leaves 44,603 Coding directory lines,
109 internal edges and 45,609 attributed lines. It is down 13,858 from the
fixed baseline and 30,609 above the target. Native Windows and full P1–P4
acceptance remain open.

### Managed Plugin startup leases retained by the Catalog

At `d9c7fb0f2`, [Harness Session startup custody](../../../../src/loushang/harness/session/bootstrap_construction.py)
retains the original managed Startup lease and the immutable workspace
capability selection. Legacy eager preparation, fenced Catalog observation,
deferred publication and startup rollback read those retained inputs.
The managed preparation still opens the original lifecycle and transfers
its original cleanup callbacks. Coding supplies the Plugin configuration,
admission errors and the Base assembler.

The same six Linux startup cases passed before and after the cutover.
They cover startup recovery, Base and LSP failure cleanup, deferred LSP
activation, Base publication rollback, and fenced materializer selection.
The eight public Coding bootstrap signatures matched. Scoped Ruff and
mypy passed. Three selected architecture checks passed. The Harness-wide
acyclicity check reported three existing components with cycles. Using
the check's own import collector, the only modified Harness source had
identical cross-component edges before and after, with no lazy exports.

Coding removed 25 lines and added 11. Harness Session removed 55 and
added 60. The old split Base, capability selection and cleanup bindings
exited from the Product call path. Compatibility added zero lines and
production Python fell by nine lines overall. Coding has 44,589 directory
lines, 109 internal edges and 45,595 attributed lines. It is down 13,872
from the fixed baseline and 30,595 above the target. Native Windows and
full P1–P4 acceptance remain open.

### Windows Worker crash admission and exact retirement

At `f8946609a` and `253dc942e`, the Coding Windows Worker CLI binds directly
to [Harness Package crash admission](../../../../src/loushang/harness/package_product/_windows_worker_recovery.py).
The historical SDK entry shares this binding. The existing Platform and
Product-owner checks still happen before the crash program is opened.
Recovery inventory selects the exact partial, crash, unlaunched, or full
retirement proof from one proof family. Recovery delegates review and
rechecked deletion to the original
[Windows retirement owner](../../../../src/loushang/harness/package_product/_windows_worker_retirement.py).
Coding keeps its nominal review and result records and Product error profile.

The same 193 controlled Linux cases passed before and after these changes.
The final targeted set passed 220 and skipped one native Windows case.
Direct comparison matched four admission paths and ten retained-attempt
outcomes, including rejection before opening, proof failure, and keeping
the target attempt. A controlled trace passed the original review to
retirement unchanged. Scoped Ruff and mypy passed.

Coding removed 21 lines and added 15. Two private test-only forwarding
names and the Product-side crash admission body exited. Harness removed 33
lines and added 57, and system production source gained 18. Compatibility
adaptation added zero lines. Package has 13,882 lines, with in-degree 12 and
out-degree 7. Coding has 44,583 directory lines, 109 internal edges and
45,589 attributed lines. It is down 13,878 from the fixed baseline and
30,589 above the target. Native Windows and full P1–P4 acceptance remain
open.

### Live Resume permission confirmation

At `64859d0a8`, the existing
[Harness Session Resume approval builder](../../../../src/loushang/harness/session/_resume_continuation.py)
rechecks the original activation target, subject, execution profile and native
Policy before rebuilding the canonical request and checking the original
Approval owner. Embedded and Hosted call the same verification. Coding
continues to supply subject admission, names, and request wording. The two
public request and recheck signatures and all eleven confirmation fields
matched the baseline.

The same 69 non-live Linux tests passed before and after the change. They
exercise Embedded and Hosted confirmation, permission revocation, the
original first-input route, and Resume continuation. Nineteen controlled
comparisons matched request payloads, rejection messages, and subject and
Approval owner call order. Scoped Ruff and mypy passed.

Coding removed 55 lines and added 34. Harness Session removed three lines
and added 57. The Product-side authority verification body exited, compatibility
adaptation added zero lines, and system production source gained 33. Resume
has 2,146 lines, in-degree 6 and out-degree 5. Coding has 44,562 directory
lines and 109 internal edges. Its 45,568 attributed lines are down 13,899
from fixed main and 30,568 above the target. Native Windows and full P1–P4
acceptance remain open.

### Goal verification submission and checked inspection reports

At `c6f954390`, the existing
[HarnessWork verification component](../../../../src/loushang/harnesswork/integrations/verification.py)
owns standalone command admission, submission and waiting on the original
Work log. Coding's verification wrapper supplies the existing operation ID
prefix and evidence Profile. Calculator Goal inspection calls
[HarnessWork's Session Goal report executor](../../../../src/loushang/harnesswork/integrations/session_goal.py)
to recheck the admitted inputs before reading and publishing a report.
Coding supplies the calculator parser, targets and report identity.

The same Linux selection passed 16 and skipped one before and after the
cutover. It covers command failure and cancellation, bound planning inspection,
and attaching to the original Session. The host-runtime SDK evidence case
was skipped under the existing local selector. The standalone constructor,
run call shape and executor ancestry match the previous entry. Scoped Ruff
and mypy passed.

Coding removed 67 lines and added 34, including one compatibility
Profile line for the original standalone wrapper. HarnessWork removed
one line and added 52. Production source grew by 18 overall.
Coding Adapters have 2,996 lines, in-degree four and out-degree three.
Coding has 44,529 directory lines and 109 internal edges. Its 45,535
attributed lines are 13,932 below fixed main and 30,535 above the target.
Native Windows and full P1–P4 acceptance remain open.

### Legacy Plugin startup and management handoff

At `2977b635a`, the existing
[Harness Package startup owner](../../../../src/loushang/harness/package_product/_legacy_runtime.py)
hands the same startup lease to legacy ledger assembly, lifecycle recovery,
and CLI command port binding. The previous Coding mode dispatcher exited.
The original assembly still runs the CLI handoff before leaving the lease
scope. The service's read-only route continues to observe existing state
without claiming a startup lease. The existing
[Harness Plugin Management capture](../../../../src/loushang/harness/plugin_management/_enablement_capture.py)
also owns the lock scope for a fresh compatibility view. Coding supplies
the deployed layout, runtime version source, and Product evidence constructor.

All 37 baseline Linux cases passed again. The final 40 cases also cover
startup fault injection and workspace-scoped command binding. Nine public
function signatures matched by AST comparison. Scoped Ruff, mypy and the
cold import passed.

Coding removed 62 lines and added 22. Harness Package added 47 lines and
Harness Plugin Management added 15 net. The system gained 22 production
Python lines and compatibility adaptation added zero lines.
Plugin Manager has 1,765 lines, in-degree five and out-degree five.
Coding has 44,489 directory lines and 109 internal edges. Its 45,495
attributed lines are 13,972 below fixed main and 30,495 above the target.
Native Windows and full P1–P4 acceptance remain open.

### One-shot delegate command compilation

At `fbdb0d83f`, the existing
[Harness Tools delegate](../../../../src/loushang/harness/tools/agent_delegate.py)
builds the actual one-shot command after authorizing the workspace, selected
agent role and intersected Tool set. Coding supplies the installed command
name, invocation profile, role policy and system prompt. The same production
tool registration enters the original execution and cancellation owner.

The eight Linux cases passed before and after the cutover, including the
real local subprocess, cancellation, workspace and Tool refusal, and
bounded output. Scoped Ruff and mypy passed.

Coding removed 29 lines and added three. Harness Tools removed one line
and added 23. System production source fell four lines, with no new
compatibility lines. Adapters has 2,970 lines, in-degree four and out-degree
three. Coding has 44,463 directory lines and 109 internal edges. The
45,469 attributed lines are 13,998 below fixed main and 30,469 above the
target. Native Windows and full P1–P4 acceptance remain open.

### Goal Session binding and detached observation

At `4eed4e191`, the existing
[HarnessWork Session Goal owner](../../../../src/loushang/harnesswork/integrations/session_goal.py)
selects or reuses the original Work backend for owned and attached Goals.
It sets the prompt execution scope, retains the matching verification policy,
and handles live command admission and trace observation. Coding selects
its tool policy, prompt, verifier and durable Goal record bindings. The
Coding adapter and HarnessWork also share the same default UTC callable so
an existing Work backend accepts an otherwise identical configuration.

[Fixed verification](../../../../src/loushang/harnesswork/integrations/fixed_verification_goal.py)
assesses retained evidence without a live Session. The
[planning integration](../../../../src/loushang/harnesswork/integrations/planning.py)
reopens the original planning records and preserves the distinct unavailable
trace result. Coding supplies the supported Profile and the projected view.

The same Linux selection passed 15 and skipped one before and after the
cutover. The retained local selector skipped the host-runtime completion
case. Twelve additional cases passed against frozen public Goal contracts and
retained data, including two Repository Goal lifecycle and cold-read cases.
Scoped Ruff passed. Mypy reported the same existing serializer parameter
mismatch in the baseline and candidate Agent Work adapter. The other changed
files passed their scoped type check.

Coding removed 73 lines and added 22. HarnessWork removed 21 and added 104.
The system gained 32 production Python lines, with zero compatibility
adaptation lines. Adapters has 2,919 lines, in-degree four and out-degree
three. Coding has 44,412 directory lines and 109 internal edges. Its 45,418
attributed lines are 14,049 below fixed main and 30,418 above the target.
Full P1–P4 and native Windows acceptance remain open.

### Interactive Goal admission, review and history

At `4907912c6`, the existing
[HarnessWork Session Goal owner](../../../../src/loushang/harnesswork/integrations/session_goal.py#L1973)
retains each task's allowance at journal publication and restores it for
execution. It checks the human review against the current Goal facts,
rechecks the evidence after a resume, and clears the staged decision when the
original Work returns or fails. The existing
[Goal store integration](../../../../src/loushang/harnesswork/integrations/goal_store.py#L397)
holds and releases the read-only lease on the original Session journal.
Coding supplies its Method selection, model limits, review evidence policy
and public adapter. The TUI and Hosted routes still enter that adapter.

The same nine Linux cases passed before and after the cutover. They cover
stale review refusal, cancellation, record publication with changed
admission, Hosted approval and rejection, and read-only replay of existing
records. Ten additional tests passed against frozen Goal contracts and
retained records. All eight public InteractiveGoal method signatures matched
by AST comparison. Scoped Ruff passed.

Coding removed 59 lines and added 15. HarnessWork removed 99 lines and added
152. The system gained nine production Python lines, with zero new
compatibility lines. The old Coding allowance and review dispatch bodies
exited. Core Work and Goal journal algorithms continue to use their
existing implementations. Adapters has 2,875 lines, in-degree four and
out-degree three. Coding has 44,368 directory lines and 109 internal edges.
Its 45,374 attributed lines are 14,093 below fixed main and 30,374 above the
target. Full P1–P4 and native Windows acceptance remain open.

### Fenced startup Catalog binding

At `f64bd5899`, SDK and Hosted Session construction pass the existing
[Harness Session projection](../../../../src/loushang/harness/session/bootstrap_construction.py#L2159)
directly to the normal bootstrap callback. That owner supplies the exact
fenced runtime to both capability configuration and preparation. It keeps
the existing order for Base admission, selected manifest capture, capability
state roots, cleanup and initial Catalog publication. Coding binds the
Base and data compilers, manifest budgets, configuration and Resume
participation requirements. Its per-projection dispatcher and runtime
rebinding closures exited.

The same 17 Linux cases passed before and after the cutover, including
fenced refusal without legacy fallback, Hosted create and resume, Resume
startup with the original Header, and the installed Product's deferred LSP
reopen. Three additional cases passed for owner publication, failure rollback
and combined LSP and Base publication. The eight public Coding bootstrap
function signatures matched by AST comparison. Scoped Ruff and mypy passed.

Coding removed 41 lines and added 29. Harness Session removed seven and
added 11. The system fell eight production Python lines with zero additional
compatibility lines. Composition has 5,067 lines, in-degree 13 and out-degree
14. Coding has 44,356 directory lines and 109 internal edges. Its 45,362
attributed lines are 14,105 below fixed main and 30,362 above the target.
Full P1–P4 and native Windows acceptance remain open.

The current inventory contains 456 Coding Python files. Statement spans
inside functions and methods cover 11,068 directory lines, counting each
physical line once and excluding the leading function docstring. Package
accounts for 1,297 of its 13,882 lines, Composition 1,813 of 5,067, and
Hosted 1,596 of 5,146. These spans include Product logic and calls that
already enter shared owners. Even removing the full 11,068-line span would
leave a further 19,294 attributed lines to reach the target. To assess that
cost, review which production adapters, declarations and historical
formats can exit with each operation and verify the consumers whose
contracts still apply. The span count omits module initializers and
provides no estimate of the minimum retained code.

### Windows Worker retirement proof selection

At `e78ce98a5`, the existing
[Windows Worker history owner](../../../../src/loushang/harness/package_product/_windows_worker_recovery.py#L405)
binds the complete-stage retirement reader for both inventory and GC proof.
Coding supplies the Product readers for partial, crash and unlaunched stages.
The inventory still opens only the complete-stage reader. GC resolves
partial, crash and unlaunched readers before opening that same complete-stage
reader and selecting the proof for each retained attempt. The Product
currentness checks, lock scope and wrapped proof failures keep their
original order.

The same Linux selection passed 56 and skipped one before and after the
cutover. Another 300 baseline comparisons matched proof selection, load
order, exception chains and results with fault injection. These comparisons
exercise the Linux contracts through controlled Product ports. Full
P1–P4 and native Windows acceptance remain open.

Coding removed nine lines and added six. Harness removed two lines and
added eight. System production Python increased three lines. Compatibility
adaptation added zero lines. Package has 13,879 lines, in-degree 12 and
out-degree seven. Coding has 44,353 directory lines and 109 internal
edges. Its 45,359 attributed lines are 14,108 below fixed main and 30,359
above the target.

The Windows Worker filename group has 50 Python modules and 3,091 physical
lines, with 205 lines in function or method statement spans. The other 56
modules with the `product_worker` prefix contain 3,864 physical lines and
353 statement-span lines. The two groups contain 1,946 lines occupied by
imports and 201 by annotated class fields. Imports inside functions can
overlap the statement count. These are source inventory counts, including
existing calls into shared owners and Product policies. The leading
function docstring is excluded. The counts help locate whole-module
consolidation and record ownership work. A remaining historical import or
record should be tested at its actual consumer before attributing savings
to removal.

### Coding screen and plain terminal runs

At `ff9ab9f37`, the existing
[Harness TUI Agent screen binding](../../../../src/loushang/harnesstui/conversation/agent_application.py#L270)
owns the screen startup and prepared run, including the Continuity reference
held across startup and released after normal or exceptional exit. It uses
the same Agent session binding for input capabilities, events, approval and
replacement-session observations. The existing SDK preparation owner still
runs and clears the screen's prewarm state. The
[plain Agent binding](../../../../src/loushang/harnesstui/conversation/agent_application.py#L1095)
prepares and owns the non-interactive prompt loop and event unsubscription.
Coding supplies its renderer, product controls, commands and themes, and
selects the configured Continuity composition before borrowing a reference.

The public `run_coding_tui` signature matched by AST comparison. The existing
tests follow the runner injection point and static ownership checks to the new
binding. The production route still starts at the same Coding TUI entry.
The candidate passed 146 existing Linux checks covering behavior, startup,
resume, profiles and import boundaries. Sixteen focused cases passed in the
frozen baseline, including the two ownership checks that must read the
matching revision's sources. The same three Linux tmux PTY cases and five
SDK warmup cases passed before and after the cutover. Scoped Ruff and mypy
passed.

Coding removed 98 lines and added 47. Harness TUI added 100 lines, for a
system production Python increase of 49. Compatibility adaptation added zero
lines. UI has 1,492 lines, in-degree three and out-degree seven. Coding has
44,302 directory lines and 109 internal edges. Its 45,308 attributed lines
are 14,159 below fixed main and 30,308 above the target. Full P1–P4 and native
Windows acceptance remain open.

### Hosted Resume first input and lookup

At `1ead11f2b`, the existing
[AppHost detached Session](../../../../src/loushang/apphost/integrations/session_control.py#L3189)
binds the selected model, original Hosted approval resolver, tool ceiling and
workspace policy to the first continuation. It records the admitted input
identity on the same control that owns the handoff. The
[AppHost lookup route](../../../../src/loushang/apphost/integrations/session_control.py#L2759)
dispatches to the admitted historical source or the activated binding. The
[live presentation owner](../../../../src/loushang/apphost/integrations/_session_projection.py#L694)
requires the original Session identity and rejects closing bindings before a
Writer lookup. Coding still supplies Resume admission and plugin selection,
the concrete continuation and live binding factories, and its record codec.

The 32-case Linux selection exercised stable first-input submission, scope
refusal, recovery without replay, live and detached lookup, and model
selection. The candidate's three timeouts passed on focused reruns under the
original limits, giving passing candidate evidence for all 32 cases. The
first baseline run passed 30 cases and timed out in both model-selection
cases. Focused baseline reruns from an archive and then a Git checkout returned
`session_unavailable` at final submission in both cases. Baseline equivalence
for those two cases remains unverified. The three Coding activation and
lookup signatures matched by AST comparison. Scoped Ruff and mypy passed. The same two existing AppHost architecture
inventory assertions reported identical differences in the frozen baseline
and candidate. Their test sources and gates keep the existing scope.

Coding removed 41 lines and added 20. AppHost removed 15 and added 71.
System production Python increased 35 lines and compatibility adaptation
added zero lines. Hosted has 5,125 lines, in-degree one and out-degree 10.
Coding has 44,281 directory lines and 109 internal edges. Its 45,287
attributed lines are 14,180 below fixed main and 30,287 above the target.
Across tracked Python source under `src/loushang`, the cumulative net
change from fixed main is an increase of 7,279 lines. This includes all
production packages and excludes tests and documentation. Full P1–P4 and
native Windows acceptance remain open.

### Deferred workspace tool ownership

At `26a5ede0e`, the existing
[Harness Agent Session](../../../../src/loushang/harness/session/agent_product.py#L497)
retains the deferred tool slot and its management cleanup. It projects
dormant tool descriptions, checks the requested tools against the Session
ceiling, activates the slot, and releases management after the same child
closes. It uses the original single-flight slot and the original
[Catalog installation](../../../../src/loushang/harness/session/bootstrap_construction.py#L2772).
Coding still supplies the LSP tool names, discovery metadata and access,
and keeps the public LSP installation entry. The two old private fields
exited. Existing tests observe the new owner, with the frozen cancellation
and fault trace labels retained. Three public method signatures matched by
AST comparison. Scoped Ruff and mypy passed.

The original 27 targeted startup and Tool cases passed before and after.
The final selection passed 149 cases, including the 27 startup cases,
120 frozen retirement observations and two Linux terminal activation
cases. The same terminal activation cases passed in both revisions,
including
input and Escape during deferred activation, with each checkout's own
offline editable distribution and an isolated dependency path. Initial
runs reproduced editable-origin rejection in both revisions when multiple
installed distributions were visible. Product origin checks stay in force.

Coding removed 47 lines and added 20. Harness removed 11 lines and added
57. System production Python increased 19 lines. The two private field
aliases introduced in the first commit exited in the second. Composition
has 5,064 lines and Session has 2,010. Coding has 44,254 directory lines
and 109 internal edges. Its 45,260 attributed lines are 14,207 below fixed
main and 30,260 above the target. Full P1–P4 and native Windows acceptance
remain open.

### Repository Goal delegated child construction

At `3000a18be`, the existing
[HarnessWork delegated Session owner](../../../../src/loushang/harnesswork/integrations/delegation.py#L482)
creates the child factory's registry, binds its parent model provider and
selected tools, and passes the existing model allowance and most-restrictive
tool policy into child runtime construction. The owner still retains that
child through the original round, cancellation and cleanup paths. The
[Coding binding](../../../../src/loushang/coding/adapters/_goal_delegation.py#L44)
supplies the workspace and Session paths, the SDK and subagent factories,
the composition set, the product tool policy and the child admission check.
The original constructor and delegated evidence identifiers are retained.

The same 38 frozen runtime traces passed at the baseline and at the
cutover. Of 29 frozen value probes, 24 passed on each revision. The five
older nominal API and dataclass discrepancies had byte-identical
normalized observations on the two revisions. The existing architecture
import assertion, scoped Ruff and scoped mypy passed.

The same eight production-entry Linux tests passed at both revisions
with the local fixture TMPDIR on disk. They cover fresh, reused and
inherited child Sessions, cold proof reads, cancellation at child
creation and during execution, capacity refusal and cleanup retry. The
initial selections encountered quota failures in the fixture's default
`/tmp`. Using `/var/tmp` for fixture directories satisfied the existing
Transcript path checks. Managed test leases used the same private
disk-backed runtime directory throughout.

Coding removed 23 lines and added nine. HarnessWork removed four and added
21. System production Python increased three lines, with zero additional
compatibility lines. Adapters has 2,861 lines, in-degree four and out-degree
three. Coding has 44,240 directory lines and 109 internal edges. Its 45,246
attributed lines are 14,221 below fixed main and 30,246 above the target.
Full P1–P4 and native Windows acceptance remain open.

### Worker start gate admission and activation state access

At `6c71f2bbd`, the
[Harness Package start gate](../../../../src/loushang/harness/package_product/_worker_product_authority.py#L2164)
checks the original receipt owner type before touching the launch request,
journal or pipe. The existing
[Harness Package gate journal](../../../../src/loushang/harness/package_product/_posix_worker_journals.py#L28)
checks the current Product policy for a Worker candidate before append.
Normal C5 preparation and offline recovery both use the POSIX activation
store in the existing
[Worker history access module](../../../../src/loushang/harness/package_product/_worker_history_access.py),
where the Windows counterpart already lives. POSIX still takes the
original write-capable GC guard and checks the root before and after
successful journal operations. Coding provides the admitted Product
type, original record codecs and error messages.

The same 92 Linux checks passed before and after, with one native Windows
case skipped on the Linux host. The selection includes real filesystem
V2 gate append after retired-file deletion, the production Package GC
refusal for compacted C5 state without a gate, and the frozen registered
recovery trace and records. A separate controlled comparison matched
five public signatures and the exact receipt and candidate refusals,
C5 read and compare-and-swap, and guard release after read failure.
The existing import boundary, scoped Ruff and scoped mypy passed.
Native Worker launch and P1–P4 acceptance are still open.

Coding removed 16 lines and added five. Harness removed 37 lines and
added 47. System production Python decreased one line, with zero
additional compatibility lines. Package has 13,868 lines, in-degree
12 and out-degree seven. Coding has 44,229 directory lines and
109 internal edges. Its 45,235 attributed lines are 14,232 below fixed
main and 30,235 above the target.

### Session startup Tool registry and multi-agent prompt

At `b94aeacde`, the existing
[Harness Session constructor](../../../../src/loushang/harness/session/bootstrap_construction.py#L293)
prepares the Tool registry, collaboration prompt and subagent Tool
registration decision from the same startup inputs. It reuses the existing
registry staging operation. The Session keeps the caller registry when
staging needs no isolation, copies it when capability or subagent Tools
can be registered, and keeps the original Tool ordering. The selected
agent types reach the existing child factory installation. Coding supplies
the product role catalogue, prompt text, platform data and workspace lease
factory. The old prompt and Tool registry decision branches exited from
Coding's Session assembly.

The controlled comparison matched 144 combinations of allowed Tools,
no-tools mode, capability and multi-agent settings, supplied registry and
ambient Tools. It compared registry identity and contents, handoff Tool
list, prompt, registration and Product callback order. The original
40 non-live startup and multi-agent tests passed on both revisions,
including owner handoff failure and retention, deferred base Tools and
real child Session execution. The candidate also passed 33 cold-start
route cases and the existing runtime import-boundary assertion. Scoped
Ruff and mypy passed. The real Arch child Session test passed separately
on both Linux revisions. Each used an offline editable installation
pointing to its own checkout so that the installed Plugin origin check
used the tested source.

Coding removed 29 lines and added 17. Harness removed one line and added
46. System production Python increased 33 lines, including the typed
handoff of the registry, prompt and Tool registration decision. No new
compatibility lines were added. Composition has 5,052 physical lines,
in-degree 13 and out-degree 14. Coding has 44,217 directory lines and
109 internal edges. Its 45,223 attributed lines are 14,244 below fixed
main and 30,223 above the target. Full P1–P4 and native Windows
acceptance remain open.

### Hosted claimed history and detached Session startup

At `335497ad2`, the existing
[AppHost candidate construction](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)
calls the claimed history binding's transfer methods directly. A read-only
candidate transfers only the detached display. A writable Resume candidate
also transfers the original Writer source and starts planning while AppHost
still owns failed construction cleanup. Workspace admission precedes that
transfer on the writable route.

The existing
[AppHost detached Session](../../../../src/loushang/apphost/integrations/session_control.py)
binds that source to the approval presenter, resource records, model
catalogue and execution control. It starts the original planning owner with
the attached project's model discovery, or the source workspace for an
unattached Session. Coding specifies model discovery, the allowed policy,
Plan construction, the Writer function, and the first-input binding.
Five Hosted constructor, factory, planning, activation and lookup
signatures matched by AST comparison. Scoped Ruff and mypy passed.

The broader Linux selection passed 26 cases at the baseline and after
moving detached startup. The final candidate transfer selection passed
13 cases, including the import boundary, original Writer transfer,
historical lookup and first input. The detached and managed model-selection
cases passed on both revisions with separate offline editable installations
pointing at their tested sources. The initial shared-installation runs
did not complete both cases. The managed case exceeded its 60-second
deadline when the revisions ran concurrently, then passed in 53.20
seconds at the baseline and 52.28 seconds at the final revision when
run independently under the original limit.

Coding removed 27 lines and added five. AppHost removed 16 lines and added
45. System production Python increased seven lines, with zero additional
compatibility lines. Hosted has 5,103 lines, in-degree one and out-degree
10. Coding has 44,195 directory lines and 109 internal edges. Its 45,201
attributed lines are 14,266 below fixed main and 30,201 above the target.
Full P1–P4 and native Windows acceptance remain open.

### Local Plugin discovery evidence custody

At `95fa8934d`, the existing
[Harness Plugin discovery operation](../../../../src/loushang/harness/plugin_management/current_preview.py#L1036)
compares the current workspace layout with the bound client's layout
before consulting the Product fence. For an admitted Product it opens
the existing read-only selected-manifest owner with that client's
workspace guard and classifies the exact observed revisions. The
existing fallback reader stays within the same discovery operation and
uses its row budget. Coding supplies the Product layout and fence,
legacy source classification, artifact validator, Catalog policy, and
nominal errors. The public Coding discovery signature stays the same.
The old Coding fence callback and production fallback callback exited.

The same 268 Linux cases passed before and after. These cover the
original CLI's read-only discovery, selected wheel evidence, support
status, changed source, and frozen fallback ordering. Eight additional
controlled comparisons matched fence and guard order, refuting a changed
layout, unfenced discovery, invalid input and partial Catalog fallback.
Four workspace-replacement cases and the existing architecture
import assertion passed. Scoped Ruff and mypy passed.

Coding removed 20 lines and added six. Harness removed 11 lines and
added 44. System production Python increased 19 lines, including the
typed Product owner and layout inputs. No compatibility lines were
added. Plugin Manager has 1,751 physical lines, in-degree five and
out-degree five. Coding has 44,181 directory lines and 109 internal
edges. Its 45,187 attributed lines are 14,280 below fixed main and
30,187 above the target. Full P1–P4 and native Windows acceptance
remain open.

### Guarded Plugin management ports for SDK clients

At `0a7e2fabc`, the existing
[Harness Plugin management integration](../../../../src/loushang/harness/cli/plugin_management.py)
opens the fenced Product ports through one workspace guard for typed read
snapshots and for SDK, TUI and RPC Desired State commands. Both routes
use the original pinned identity when opening the Product owner. A read
snapshot stays within that guard through query completion. The command
route still checks the fence before opening and passes the same guard
down to the canonical command owner for mutation and recovery. CLI
legacy reads keep their existing separate binding. Coding supplies the
layout and fence policies, Product port factory, actor profiles and
errors. Seven public functions or methods and both client initializer
field declarations matched the baseline by AST comparison.

The same 24 Linux tests passed before and after. They cover read
snapshots, workspace replacement during and after Product owner open,
refusal without writing, exact Desired revisions, interruption and
repair, and shared Desired State across CLI, TUI, SDK and RPC. The
existing import boundary, scoped Ruff and scoped mypy passed.

Coding removed 23 lines and added 11. Harness removed 31 lines and
added 40. System production Python decreased three lines, with no
additional compatibility lines. Plugin Manager has 1,739 lines,
in-degree five and out-degree five. Coding has 44,169 directory lines
and 109 internal edges. Its 45,175 attributed lines are 14,292 below
fixed main and 30,175 above the target. Full P1–P4 and native Windows
acceptance remain open.

### Windows Worker pending C5 recovery admission

At `863d3a169`, the
[Harness Package Windows receipt owner](../../../../src/loushang/harness/package_product/_worker_product_authority.py)
uses the same Product activation store for pending recovery admission and
native launch state writes. The
[Windows activation access owner](../../../../src/loushang/harness/package_product/_worker_history_access.py)
opens the original read-only journal for presence and opens it again at
the retained-attempt read site. The existing Session graph preflight
still checks the base policy first. The original refusal code and
native handoff are preserved. Coding supplies the journal record type
and Product failure policy. The old Coding recovery execution callback
exited; the private compatibility entry forwards to the same owner.

The same 12 Linux tests passed before and after. The native Windows C5
case skipped on Linux. Eight controlled invocations of the real pending
Host entry matched signatures, ordered effects and outcomes for absent,
uncommitted, settled and unsettled state, stale base, invalid generation,
and both journal read failure sites. The controlled comparison replaced
the native handoff and performed no native Windows launch. The existing
import boundary, scoped Ruff and scoped mypy passed.

Coding removed 25 lines and added 11. Harness removed one and added
20. System production Python increased five lines. The retained private
compatibility forwarding binding uses three physical lines. Package has
13,854 lines, in-degree 12 and out-degree seven. Coding has 44,155
directory lines and 109 internal edges. Its 45,161 attributed lines are
14,306 below fixed main and 30,161 above the target. Full P1–P4 and
native Windows acceptance remain open.

### Fixed and Repository Goal repair Method admission

The [fixed verification policy](../../../../src/loushang/harnesswork/integrations/fixed_verification_goal.py#L262)
now validates the Method identity and fixed plan mode, checks supported
constraints and audit policy, and retains the prepared execution and
cancellation binding against the original Work operation. Coding supplies
the calculator policy, repair prompt, Method compiler and executor profile.

[Repository closeout](../../../../src/loushang/harnesswork/integrations/session_goal.py#L940)
owns the projection and admission of the single supported repair turn.
[Hosted repository preflight](../../../../src/loushang/coding/hosted/_repository_config.py#L65)
uses that same check after verifying the protected inputs and environment.
Execution checks the same shape again when preparing the original local or
delegated Work. Both entry points retain their original rejection messages.
The previous Coding fixed repair execution method and repository turn
projection exited. Existing paths, policy IDs and persisted Work fields
are preserved.

A controlled comparison compiled the same protected Method on both
revisions. The supported repair turn matched field for field. An inspect
turn, a two-turn plan, a constrained turn and an audited turn all failed
the shape check on both revisions.

The same 26 non-live cases passed on fixed baseline `bc685ee65` and
candidate `ed099db32` under the existing host-runtime selector. The
selection covered Hosted preparation and first Work, local origination,
independent verification and failed closeout, cancellation during child
creation and execution, cleanup retry, unsupported fixed Methods,
historical record and signature compatibility, and the core import
boundary. Scoped Ruff, mypy and governed-document checks passed.

Across `c0291be98` and `ed099db32`, Coding removed 58 lines and added
18. HarnessWork removed four lines and added 63. The four production
roots increased by 19 physical lines, with zero additional compatibility
lines. Adapters has 2,819 lines, in-degree four and out-degree three.
Coding has 44,115 directory lines and 109 internal edges. Its 45,121
attributed lines are 14,346 below fixed main and 30,121 above the target.
Full P1–P4 and native Windows acceptance remain open.

### Scoped Hosted application publication

The [AppHost foreground owner](../../../../src/loushang/apphost/integrations/_foreground_application.py)
opens the original foreground application for Hosted Method and Goal.
It prepares the admitted Session roots before enabling scoped clients,
and it uses the original application's publication and shutdown
transaction. The existing ordinary foreground entry still constructs the
same app with its original client mode. Coding retains the Method or Goal
profile, launch facts, admission and application request factory.

[AppHost launch handling](../../../../src/loushang/apphost/integrations/_foreground_launch.py)
projects the original path-free connection description. It prepares the
explicit Session roots in the original order for scoped, stdio and local
routes. The Coding launch types retain their original constructor and
methods. The existing hosted scope validator and identity formats are
shared as before.

The same 27 non-live Linux cases passed at baseline `523c28e37` and
candidate `0929d555e` under the existing host-runtime selector. Existing
tests covered real scoped Method and Goal execution, overlapping roots,
launch and discovery selectors, candidate staleness, idempotent create,
detached Writer transfer and the core import boundary. Three temporary
probes used the real Hosted Method application entry. Successful
publication prepared both roots before enabling clients. Partial root
failure and client publication failure preserved the original exception,
closed the original application once and fenced further access. Scoped
Ruff and mypy passed.

Across `de408c9bf` and `0929d555e`, Coding removed 17 lines and added
12. AppHost removed one line and added 51. System production Python grew
by 45 lines, with zero additional compatibility lines. Hosted has 5,100
lines, in-degree one and out-degree ten. Coding has 44,110 directory lines
and 109 internal edges. Its 45,116 attributed lines are 14,351 below
fixed main and 30,116 above the target. Full P1–P4 and native Windows
acceptance remain open.

### Resource Catalog receipt consumption and projection

At `c8e4afe1b`, the existing [Harness Catalog receipt owner](../../../../src/loushang/harness/resource_catalog/_loader_inputs.py)
takes the original loader receipt, retains the refusal cause, and resolves
the evaluation time for the requested operation. It validates the receipt
before resolving the canonical Product source policy. It uses the existing
source admission and compiler to bind the adapter. The projection route
prepares its bootstrap from that same adapter and receipt.

Session service preparation, installed Package preview and local Plugin
discovery use this path through the
[Coding binding](../../../../src/loushang/coding/resources/catalog.py).
The existing Session startup owner also uses the common receipt binding
when assembling resource inputs and refreshing a graph. Coding supplies
the source policies, Package compiler configuration and nominal admission
error. The three Coding entry signatures and the time source used when
the caller leaves admission time unspecified are preserved.

The selected Linux routes covered initial publication, refresh,
cancellation and failed-publication rollback, native and installed
local discovery, and the core import boundary. The baseline passed
25 of the 27 checks. The candidate passed the same checks after
`6d2bdfee8` updated the existing bootstrap projection assertion to point
at its new source and reran that assertion. The two failures shared with
the baseline concern the obsolete v4 opt-in location and the old named
refresh consumer. A controlled comparison matched 16 observations,
including the three public signatures, one receipt take, omission or
explicit zero of the evaluation time, exact projection inputs, refusal
of missing or consumed receipts and the order of receipt and policy validation.
Scoped Ruff and mypy passed.

Coding removed 47 lines and added 26 for a net reduction of 21.
Harness removed ten lines and added 69. System production Python grew
by 38 lines, with zero additional compatibility lines. Resources has
742 physical lines, in-degree five and out-degree five. Coding has
44,089 directory lines and 109 internal edges. Its 45,095 attributed
lines are 14,372 below fixed main and 30,095 above the target.
Full P1–P4 and native Windows acceptance remain open.

### Prepared Session construction and Tool registration

At `bfdc1d101`, the existing [Harness Session bootstrap owner](../../../../src/loushang/harness/session/bootstrap_construction.py#L1270)
initializes the original prepared Session and stages its exact registrations
under the existing startup resource guard. It resolves the default Tool
profile, Side Question binding, configured compaction callbacks, the
startup Tool executor, and the selected graph in their original order.
Base and capability owners enter the Tool controller before the selected
Worker query registration. Coding supplies its Tool defaults, summary and
extension policies, product evidence and nominal Session constructor.

A controlled comparison invoked the original Coding constructor on both
revisions. Its signature and five ordered traces matched, including
success, default Tool resolution failure, constructor failure, slot-binding
failure, and Worker staging failure. In the last case the original Worker
lease rolled back before Side Question and capability cleanup.

The same 42 cases passed on Linux at baseline `fe5b6dc2f` and candidate
`bfdc1d101`, with the existing host-runtime selector. They covered
Session Tool behavior, Resume bootstrap with original Header
preservation, hosted failed construction with retryable cleanup,
process-hosting disposal, the base package's exact owner admissions,
and the construction and import boundaries. Scoped Ruff, mypy and
governed-document checks passed.

Coding removed 70 lines and added 48 for a net reduction of 22.
Harness added 92 lines and system production Python increased by 70,
with zero additional compatibility lines. Session has 1,988 physical
lines, in-degree nine and out-degree ten. Coding has 44,067 directory
lines and 109 internal edges. Its 45,073 attributed lines are 14,394
below fixed main and 30,073 above the target. Full P1–P4 acceptance and
Windows native validation remain open.

### Windows private-data history and deletion confirmation custody

The [Harness Package private-data owner](../../../../src/loushang/harness/package_product/_private_data_custody.py)
now completes restore confirmation and archive expiry preview inside one
read-only fence and a borrowed state descriptor. It closes the history
reader before releasing the descriptor and fence. The existing expiry
planner owns the read-only Desired snapshot selection. The existing
[Windows deletion transaction](../../../../src/loushang/harness/plugin_management/_private_data_deletion_windows.py)
also requires its original confirmation owner and accepts only the
original receipt check's literal true result. Coding still supplies the
Installation and archive rules, nominal records, domains and public
entry points.

A controlled baseline and final comparison matched all eight restore and
expiry traces across success, reader acquisition failure, read failure, and
authority recheck failure. Five deletion confirmation observations also
matched, including absent ownership, false and non-boolean results, and
a propagated read error. The three compared call signatures matched.

The initial selection produced the same 46 passes and 22 failures before
and after the read custody switch. The 22 failures were all in the older
expiry parent probe setup, which still patches a retired module-level
function. The restore half of that probe passed on both revisions.

The targeted Linux selection passed the same 45 cases on baseline
`cb0422c8f` and on `f6df0268c`, including SDK scope checks,
retained backup and expiry reads, deletion journal sequencing, the
frozen deletion procedures and the core import boundary. At
`e9ecb3e67` the restore verification call also kept the original
fixed Arch target binding. The nine affected restore and SDK cases
and the controlled comparisons passed again. Scoped Ruff, mypy and
governed-document checks passed.

Across the four production commits ending at `e9ecb3e67`, Coding removed
30 lines and added 11 for a net reduction of 19. Harness removed seven
lines and added 37. System production Python grew by 11 lines, with zero
additional compatibility lines. Package has 13,835 physical lines,
in-degree twelve and out-degree seven. Coding has 44,048 directory
lines and 109 internal edges. Its 45,054 attributed lines are 14,413
below fixed main and 30,054 above target. Native Windows validation
and full P1–P4 acceptance remain open.

### CLI Work prompt, plan and log preflight

The [HarnessWork Session host port](../../../../src/loushang/harnesswork/integrations/session.py)
binds the original Work submission for plain prompts and for fixed
MethodPlans. It keeps Work creation lazy, records the first turn's
metadata and attachments through the existing turn binding, and submits
the complete plan as one Work run. HarnessTUI still owns rendering,
subscription and final disposal. Coding supplies its renderer, model
admission, Work profile and public command signatures.

The [HarnessWork CLI owner](../../../../src/loushang/harnesswork/cli.py)
uses the original Work log inspection operation in preflight. The
optional path, run selector, format and original 20-entry limit are
resolved before creating any Session. Coding supplies the CLI argument
profile and error presentation. HarnessWork also binds the admitted CLI
Session to its Work factory while preserving lazy Session identity lookup.

The same 20 focused Linux cases passed on the frozen `8b8976810`
baseline and after the switch. Four additional controlled calls exercised
cancellation and Work failure through both public prompt entry points.
They passed on both revisions with the original Session identity and
subscription, Work creation, submission, unsubscribe and disposal order.
The HarnessTUI import boundary failed on both revisions on the existing
observability imports. Scoped Ruff and governed-document checks passed.

Across `70ba7d2f8`, `0b96796f5` and `815a4fa4e`, Coding removed
68 lines and added 24, for a net reduction of 44. HarnessWork removed
19 lines and added 136. System production Python increased by 73 lines,
with zero additional compatibility lines. CLI has 2,948 physical lines,
in-degree two and out-degree sixteen. Coding has 44,004 directory lines
with 109 internal edges. Its 45,010 attributed lines are 14,457 below
fixed main and 30,010 above the target. Full P1–P4 and Windows native
validation remain open.

### Interactive Goal proposal admission and Hosted review

[HarnessWork's interactive task contract](../../../../src/loushang/harnesswork/goal/tasks.py)
now owns its action vocabulary, action evidence and configured check ID
validation. It uses the existing proposal decoder with the existing Coding
proposal and rejection constructors. The shared
[Session Goal policy](../../../../src/loushang/harnesswork/integrations/session_goal.py)
refreshes the admitted Session inventory before Work selection and when
assessment is idle. The Coding SDK, TUI and Hosted entries use that policy
through `InteractiveGoal`. Coding still supplies its workspace observation,
Method binding, tool policy, prompt and allowance profile.

[AppHost's Hosted attachment](../../../../src/loushang/apphost/integrations/_goal_commands.py)
now projects the existing review basis while it holds the same attachment
lock. Hosted review submissions call the original HarnessWork decision
operation directly. The Coding review entry points forward to these owners.
Review token, changed-file limit, check status and current-owner validation
retain their original inputs and order.

The frozen `729dea71f` comparison matched five entry signatures and
eleven proposal results, including out-of-range check IDs, multiple check
IDs, invalid action targets, evidence mismatch and a mismatched route.
The 30 focused Linux cases passed on the candidate, covering SDK attach
failure and retained cleanup, original tool admission, cancellation,
review revalidation and old journal reads. The frozen baseline passed 29
in the same selection. Its Hosted policy-denial case timed out in the
initial run and passed when rerun by itself. The 19 existing Calculator
and Repository proposal cases also passed on the candidate. Scoped Ruff,
mypy and governed-document checks passed.

Across `3e9574b93` and `fc8954fb1`, Coding removed 87 lines and added
16, for a net reduction of 71. HarnessWork added 84 and AppHost net added
25, for a system production Python increase of 38 lines. The existing
compatibility module keeps its two forwarding entry points and adds no new
contract. Adapters has 2,768 physical lines with in-degree four and
out-degree three. Hosted has 5,080 lines with in-degree one and out-degree
ten. Coding has 43,933 directory lines and 109 internal edges. Its
44,939 attributed lines are 14,528 below fixed main and 29,939 above
target. Full P1–P4 and native Windows validation remain open.

### Embedded Worker Resume obligation

The [Harness Session runtime](../../../../src/loushang/harness/session/agent_product_runtime.py)
checks the original Root subject before and after reading the selected Worker
obligation. The [fenced Package application](../../../../src/loushang/harness/package_product/_application_runtime.py)
keeps workspace admission, owner lookup, the root and GC authority check, and
construction of the frozen C5 reference under the existing selection lock.
The Coding runtime and Package entry retain their signatures and supply the
existing effect-owner type. The later publication check still uses the
original Worker C5 settlement owner and persisted membership.

On baseline `e8d6ce7c3` and the candidate, the same 46 existing Linux
cases passed, including lost enrollment and seal acknowledgements, scope
refusal, publication and no-effect settlement, and rejection of unsealed
membership. Four direct Root calls added at `184a4707b` also passed on
both revisions. They compared the original effect-owner payload and the
ordered checks for success, missing selection, stale Product authority
and a Root subject that changed during the observation. Scoped Ruff,
mypy and governed-document checks passed.

At `8fd17de3e`, Coding removed 14 production lines and added two.
Harness added 32 and removed six. System production Python increased by
14 lines. The two existing entry points continue forwarding and no new
compatibility entry was introduced. Package has 13,829 physical lines,
in-degree twelve and out-degree seven. Coding has 43,921 directory lines
and 109 internal edges. Its 44,927 attributed lines are 14,540 below fixed
main and 29,927 above target. P1–P4 and native Windows acceptance remain open.

The remaining Package has 185 Python files. An AST count covers 1,271
physical lines in its union of function statement spans, including product
callbacks and forwarding bodies. Composition has 1,797 such lines over
20 files, including still-executing startup and Session construction.
This comparison only locates implementation. Package declarations,
compatibility records and storage bindings still need ownership review
before their removal can count toward the target.

### Catalog-backed Session construction

[Harness Session startup custody](../../../../src/loushang/harness/session/bootstrap_construction.py)
now binds the Agent construction callback, prepares the common Session
arguments, and reads the already selected Package evidence before the
nominal Session constructor. The same Catalog adapter retains the existing
workspace, capability and Worker staging, deferred installation and
rollback path. The [Coding startup binding](../../../../src/loushang/coding/composition/bootstrap.py)
supplies its Session class, Profile, workspace implementation and Plugin
policy, and passes the evidence received from Harness to the existing
constructor. SDK, runtime, Hosted and Resume entry points continue through
that startup pipeline.

On the frozen baseline and candidate, the three focused handoff cases at
`a32ff3472` matched the order of workspace argument preparation, Package
evidence lookup and Session construction. The successful construction
disposed its original Session. Injected evidence and constructor failures
left the startup lease registry at its original size. The 19 module-level
bootstrap signatures matched. Scoped Ruff and mypy passed.

The same focused Linux selection passed 24 cases on both revisions.
Four installed-capability cases failed on both at distribution provenance
validation before Session construction because the editable package origin
could not be verified in these checkouts. The passing selection includes
legacy preparation and cleanup, Catalog publication and rollback, tool
profiles, Hosted construction cleanup retry, and the core import boundary.

The shared developer environment's editable installation pointed to a
different worktree. With separate offline editable installs of the
`db9f73ab4` baseline and the `df20f757f` candidate, the actual Package
distribution resolver verified the source root of each installation.
All four previously inaccessible cases passed on both revisions through
the managed non-live Linux route. They cover Always On LSP workspace
binding, on-demand LSP discovery, publication of the three Base and LSP
owner generations, and rollback after failure staging an LSP tool.
The original shared environment remained in place.

Across `22e575b06` and `ef7f3ab00`, Coding removed 159 production
lines and added 90, for a net reduction of 69. Harness removed one and
added 118, so system production Python grew by 48 lines. The batch added
no compatibility entry points. Composition has 4,983 physical lines,
in-degree thirteen and out-degree fourteen, with 1,632 lines in
`bootstrap.py`. Coding has 43,852 directory lines and 109 internal
edges. Its 44,858 attributed lines are 14,609 below fixed main and 29,858
above target. Full P1–P4 and native Windows acceptance remain open.

### Prepared Session registration and construction rollback

The [Harness Session initializer](../../../../src/loushang/harness/session/bootstrap_construction.py)
now holds the existing direct construction guard across initialization,
command and Tool owner generation intake, slot binding and Worker Tool
registration. It takes selected packages and component hosts from their
original preparation objects. The
[Coding Session constructor](../../../../src/loushang/coding/session/agent_session.py)
keeps its public parameters and supplies Product owners, compaction
callbacks and extension policy. Its former callback for expanding
prepared arguments and its separate startup guard exited.

Two controlled Worker Tool registration failures yielded the same order
on frozen baseline `ef04bdf1a` and candidate `69a4d089e`. The original
Worker lease rolled back before Side Question and resource disposal.
An injected rollback error was retained as a note on the original
registration exception and remaining disposal still ran. The probe
was retired after both observations. The existing architecture check
follows the same direct startup guard through its new Harness initializer.
Scoped Ruff and mypy passed.

The two initial comparison runs reached their architecture checks and
started swapping while parsing the full source tree. They were stopped
along with a duplicate isolated check. At `d3c6f0493` targeted
architecture lookups parse only their requested files, while the checks
that scan the full tree still use the same inventory. The updated
construction ownership assertion passed in 1.55 seconds in isolation.
The same parser optimization was applied to the frozen comparison's
test harness for a sequential rerun. The same 14 cases then passed on
both revisions, covering direct Side Question cleanup, Catalog and Tool
publication rollback, Hosted construction cleanup retry, and the existing
architecture boundaries. The public AgentSession constructor signature
matched the frozen baseline.

At `69a4d089e`, Coding removed 47 production lines and added 25.
Harness removed 19 and added 50, so system production Python grew by
nine lines. No new compatibility entry was added. Session has 1,966
physical lines, in-degree nine and out-degree ten. Coding has 43,830
directory lines and 109 internal edges. Its 44,836 attributed lines are
14,631 below fixed main and 29,836 above target. Full P1–P4 and native
Windows acceptance remain open.

### Foreground Goal commands and review custody

The [HarnessWork foreground Goal binding](../../../../src/loushang/harnesswork/integrations/goal_run.py)
now routes the embedded `/goal` command, checks command conflicts before
binding, parses the task contract, and keeps the original Session owner
through creation, execution, review, cancellation and close. It retains
the review identity and short token together until the original owner
accepts the decision. The existing Work scheduler and control receipts
remain the execution authority.

[Coding's embedded command binding](../../../../src/loushang/coding/interaction/goal.py)
supplies the Coding Goal constructor and presentation, including status,
changed paths, cancellation and review messages. Its existing command and
task parsing entry points remain. The previous Coding dispatch, task
parser, review-token handling and Session owner lookup exited together.

Frozen baseline `65c67fe9b` and candidate `ada6c0c98` each passed
16 focused Linux cases. The existing cases exercise real TUI creation,
run, accept, cancellation, retained history and attachment cleanup.
Three controlled probes compare explicit task parsing, command conflicts,
retaining the original failed attachment for close, and keeping the review
token across rejection and retry. The five Coding entry signatures
matched. Scoped Ruff and mypy passed.

Across `826b357fb` and `ada6c0c98`, Coding removed 146 production
lines and added 45, for a net reduction of 101. HarnessWork removed 20
and added 164. System production Python increased by 43 lines. The
existing entry points add no new compatibility contract. Interaction has
637 physical lines, in-degree four and out-degree four. Coding has
43,729 directory lines and 109 internal edges. Its 44,735 attributed
lines are 14,732 below fixed main and 29,735 above the target. Full P1–P4
and native Windows acceptance remain open.

### Selected native canary and temporary Session custody

At `913aaab09`, [AppHost Session Product integration](../../../../src/loushang/apphost/integrations/session_product.py)
joins the original selection journal to the existing Worker probe run and
temporary Resume Session owner. It opens the probe for the admitted
generation, binds the existing completion and failure reports, and reuses
the lease, Session and composition settlement path. The former Coding
`_run_native_canary` orchestration exited. The [installed Coding entry](../../../../src/loushang/apphost/integrations/_coding_explicit_canary.py)
supplies its native Worker policy, control journal, composition binding,
and report contract. The selection journal still covers the whole run.

The same 21 focused Linux tests passed at `20fe6d3cd` and `913aaab09`.
They cover the real native Hosting backend, missing and disabled control,
rollback and re-enable, redacted failure, cancellation and exact process
cleanup, and the existing import boundary. The public coroutine signature and
the three public error, request and report declarations matched. This used the
managed non-live test route on Linux.

Coding removed 36 lines and added 18. AppHost removed three and added 40.
Production Python grew by 19 lines. Harness and HarnessWork sources had
zero change, and no compatibility entry was added. Hosted has 5,062 lines
with in-degree one and out-degree ten. The Coding directory has 43,711
physical lines and 109 directed internal edges. With the existing 1,006
externally attributed lines, Coding has 44,717 lines, 14,750 below fixed
main and 29,717 above target.

The same function statement span count now identifies 10,538 lines across
456 Coding source files, including 1,271 in Package, 1,738 in Composition,
1,533 in Hosted and 1,145 in Adapters. Subtracting every span would leave
34,179 attributable lines. This is an upper bound on reductions from the
counted spans and includes Product execution itself. Further bulk exits
require a contract-by-contract check of each operation's declarations,
imports and bindings, including persisted and public consumers. Full
P1–P4, native Windows acceptance and final attribution remain open.

### Foreground and Continuity application assembly

The [AppHost foreground binding](../../../../src/loushang/apphost/integrations/_foreground_application.py)
now supplies the same Product registry, profile and application construction
to the direct foreground entry and the [Continuity attempt](../../../../src/loushang/apphost/integrations/_continuity_preparation.py).
The attempt creates its original Product factory before admission, loads the
Session catalog before acquiring the durable lease, and uses the shared binding
to publish the runtime over that factory. Direct foreground construction
still loads its catalog before creating the factory. The entry points retain
their respective cleanup ordering. Continuity continues to open the
persisted route with fixed foreground Work disabled.

Coding supplies only the registry identifiers, concrete factory and resolver
selection, managed catalog policy and the original request checks. The three
former Coding application assembly helpers and the four matching Continuity
overrides exited. The existing Product and lease owners remain the only
cleanup authorities.

The Linux comparison covers the frozen baseline `1044ec921` and the
candidate `31886c5d0`. Both passed the same 63 cases with one platform-specific
skip, including real foreground create/turn/resume/close, native Writer
selection, G13 restart, continuity import and the existing G12/G13 architecture
checks. The retained Continuity comparison fixture matched the same 22
observations after the fault injection ports followed the original effects to
AppHost. Those cases cover catalog load and lease acquisition failures,
resolver and child construction faults, retained cleanup debt, retries and
caller cancellation. The fixture bytes and expected outcomes remain fixed.
Ten Coding public declarations match the frozen baseline by source inspection.

Coding removed 93 lines and added 23. AppHost removed 63 and added 85 for a
system production Python reduction of 48 lines. No new compatibility entry was
introduced. Hosted has 4,992 physical lines with in-degree one and out-degree
ten. Coding has 43,641 directory lines, 109 directed edges and 44,647
attributed lines, 14,820 below fixed main and 29,647 above target. Full
P1–P4 acceptance, native Windows evidence and final attribution remain open.

### Interactive Hosted Goal Session admission

[The AppHost Goal attachment](../../../../src/loushang/apphost/integrations/_goal_commands.py)
now checks the current Session, usable model, retained Workspace, persistent
Transcript and execution reservation alongside its existing attachment lock.
Creation, review and command execution use that owner for admission. The
idle view reads the original Goal journal and rechecks the current Session and
tool admission after the history read. The existing command and same-owner
close retry operate on the same attachment.

[Coding supplies task and product bindings](../../../../src/loushang/coding/hosted/session_goal.py)
for the Goal constructor, tool check and read-only journal. Its admission
and idle-view coordination bodies exited. The constructor and three public
method signatures match the prior source.

A controlled comparison against `ce07fc9be` matched ten observations, including
close and busy refusal, title generation, missing model, transient Transcript,
Workspace change, reserved execution and retained history. The tool check that
changed during the history read was consulted after that read in both versions.
The temporary probe was removed after running the comparison.

The same 53 non-live Linux cases passed before and after the change. They
cover real Hosted Goal creation and admission, execution and cancellation,
review, cleanup retry, fixed Goal execution and progress budgets. The final
tool-check handoff also passed the real cold read of a completed Goal journal
when run independently. Scoped Ruff, mypy and governed-document checks passed.

Across `ca259af27` and `faa54d805`, Coding removed 50 lines and added seven.
AppHost added 63 and removed 12, for a production Python increase of eight.
No compatibility entry was added. Hosted has 4,949 lines, in-degree one and
out-degree ten. Coding has 43,598 directory lines, 109 directed internal edges
and 44,604 attributed lines. It is 14,863 below fixed main and 29,604 above the
target. Full P1–P4 and native Windows acceptance remain open.

### Private-data operator documents across POSIX and Windows

[Harness Package CLI](../../../../src/loushang/harness/cli/package_lifecycle.py)
uses one operator profile to read the original restore plan, backup expiry plan
and expiry confirmation. It reuses the bounded JSON input reader and the
existing record types for decoding, fingerprint and Installation checks.
The Windows restore confirmation route still verifies the requested backup
before calling the native client. POSIX still holds the original offline Product
before reading mutation inputs. Native owners continue to control publication,
retention, replay and cleanup.

[The Coding private-data entry](../../../../src/loushang/coding/cli/plugin_private_data.py)
supplies its record types, operator identities and policy revisions. Both native
routes now take the same profile. The separate Coding decode partials,
restore target validation body and repeated operation policy arguments exited.
The installed `main(argv)` signature matches the previous source.

Nine controlled Windows command comparisons against `0af833211` matched the
CLI result, stdout, stderr, and client call and arguments. The comparisons
include restore confirmation and readback, wrong backup ID, altered
fingerprint, duplicate keys, oversized input, expiry confirmation and using
the separately recorded expiry confirmation. Invalid submissions did not
reach the fake client's mutation methods. The probe was removed after verification.

The same six existing Linux cases passed on the frozen baseline and candidate.
Five used controlled Windows dispatch. The real POSIX CLI case used the original
fenced store for deletion preview and confirmation, deletion replay, backup
verification, restore, confirmation and archive expiry. Scoped Ruff, mypy and
governed-document checks passed.

At `7f03d6056`, Coding removed 54 lines and added 12. Harness added 88 lines and
removed 48, for a net system production Python reduction of two. There is no
new compatibility entry. Coding CLI has 2,906 lines, in-degree two and out-degree
sixteen. Coding has 43,556 directory lines, 109 internal edges and 44,562
attributed lines, 14,905 below fixed main and 29,562 above target. Full P1–P4
and native Windows acceptance remain open.

### Selected Worker query authority

The [Harness Package Product authority](../../../../src/loushang/harness/package_product/_worker_product_authority.py)
now binds the existing query facet policy and the original Provider owner
snapshot reader before constructing the current Product Worker authority.
The [Linux operator query](../../../../src/loushang/coding/package/product_worker_session_composition.py)
and the [two-platform deferred graph binding](../../../../src/loushang/harness/session/_worker_provider.py)
both call that owner. The original receipt, request, capability binding,
and permission checks travel together. Coding supplies its existing query
facet policy, decoder and Product error type. The former Coding authority
binding function exited.

Six focused, managed non-live Linux cases passed at both `6c428a3eb` and
`c67421ac8`, covering the detached operator's rejected selection and disposal,
native preparation failure and retained graph handoff. Three direct
before-and-after observations matched the callback order and arguments for
success, policy failure and authority construction failure. Both failures
retained the original exception object. The temporary probe was removed
after comparison. The explicit operator versus default launch architecture
check, scoped Ruff and mypy passed. The public operator coroutine and
authority constructor signatures match. This batch has no native Windows
execution evidence.

At `c67421ac8`, Coding removed 29 lines and added five. Harness added 26
production lines. System production Python increased two lines and no
compatibility entry was added. Package has 13,805 physical lines with in-degree
12 and out-degree seven. Coding has 43,532 directory lines and 109 directed
internal edges. Its 44,538 attributed lines are 14,929 below fixed main and
29,538 above the target. Full P1–P4 acceptance and native Windows verification
remain open.

### Terminal model, reasoning and debug actions

The [HarnessTUI model binding](../../../../src/loushang/harnesstui/selection/binding.py)
now owns the complete optional reasoning transition after terminal model
selection. It consumes the shared model runtime's applied outcome, calls the
original model notification, then resolves the explicit reasoning suffix or
uses the existing palette. Coding supplies its preferences, persistence
warning, reasoning choices and setter, and keeps the public selection entry.
The former Coding sequence and its presentation-text success check exited.

[The HarnessTUI debug action](../../../../src/loushang/harnesstui/conversation/debug_action.py)
now performs the same enable or disable effect for both terminal modes.
The plain host keeps its callback and formats status during the stable write.
The screen host presents status immediately and routes failure to its existing
Product diagnostic callback. The old Coding screen dispatch and error
handling body exited. Coding retains path and provenance formatting, its
diagnostic code, and how it obtains the current Session and directory.

The same 38 focused non-live Linux cases passed before and after the changes
from `2ee398e5c`. These cover model and reasoning selection, persistence,
screen presentation, plain stable debug writes and import boundaries.
Five direct model comparisons matched explicit default, model and reasoning
cancellation, invalid choice and success. Eight direct screen comparisons
matched the enable, read and format effects, failure and status results,
and whether a traceback was presented. The temporary probe was removed.
Three public entry signatures matched. The existing product imports, scoped
Ruff, mypy and governed-document checks passed.

Across `c16018a31`, `b12bbd1de` and `61b920d25`, Coding removed 90 lines
and added 28. HarnessTUI removed 20 and added 146, for a net system
production Python increase of 64 lines. The added shared code carries the
applied-model outcome and common debug effect and reporting interfaces.
No compatibility entry was added. Presentation now has 212 lines and UI
has 1,474. Coding has 43,470 directory lines, 109 directed internal edges,
and 44,476 attributed lines. It is 14,991 lines below fixed main and
29,476 above target. Full P1–P4 and native Windows acceptance remain open.

### Goal Method preparation and admission

[Repository closeout](../../../../src/loushang/harnesswork/integrations/session_goal.py)
now uses the same protected Method preparation and single-repair-turn
projection for the Hosted configuration check and for admitted Repository
Goal Work. The check still follows the existing Hosted environment checks.
Execution still reads the recorded descriptor before constructing the
repair prompt. The [Method runtime](../../../../src/loushang/method/runtime.py)
uses its original selection, compiler and projector for the recorded
descriptor as the sole selection input.

Interactive Task Work now owns the selected Method identity and compiles
the repair prompt against the contract's selection. The same canonical turn
document produces the stored identity. The calculator calls the same
selected-Method runtime with its existing fixed Method. Coding supplies
the original prompts, Product domain and policy bindings. The Coding
repository descriptor loader, interactive identity calculation and three
copies of the Method request binding exited. No new compatibility entry
was added.

The same 62 focused, managed non-live Linux Goal cases passed at
`f7464695e` and `e08641d67`, including real interactive repair, cancel
and continued Session use, Hosted Repository Goal review and retention
retry, repository Method Work and the fixed calculator path. The same
17 Method and architecture cases passed. A type-only correction followed in
`915fb462e`. A direct comparison matched
15 observations byte for byte, including stored Method identities,
plan and step projections, missing or malformed records, rejection of
wrong or multiple steps, and prompt invocation order. The temporary
probe was removed. Scoped Ruff and mypy passed.

Coding removed 95 lines and added 18. HarnessWork added 35 net and Method
added 23 net. Total production Python fell by 19 lines. Adapters has
2,692 lines and Hosted has 4,948. Adapters now reuses the Coding Method
domain binding, increasing its out-degree from three to four. Coding
has 43,393 directory lines and 110 directed internal edges. Including
1,006 existing externally attributed lines, Coding has 44,399 lines,
15,068 below fixed main and 29,399 above the target. Full P1–P4 and
native Windows acceptance remain open.

### Private-data journal state binding and expiry acceptance

[Harness Plugin Management](../../../../src/loushang/harness/plugin_management/_private_data_journal.py)
now binds the Product state root to the existing POSIX JSONL constructors
for deletion, restore, restore confirmation and archive expiry. Each
original Coding journal supplies its filename, decoder, limits and error
text. The constructors still validate the root before initializing the
journal and preserve the original reader and writer lock policies. The
four Coding constructor bodies exited.

[Package Product custody](../../../../src/loushang/harness/package_product/_private_data_custody.py)
now uses one acceptance check for POSIX and Windows archive expiry. Each
route supplies its existing plan and confirmation types. The check still
rejects a mismatched fingerprint before entering either native write scope.
The Coding expiry acceptance body exited. There is no new compatibility
entry or persisted format.

Both `4880678a4` and `5d3bd08a7` passed the same 30 managed non-live Linux
cases. These include the three real POSIX CLI and SDK scenarios, original
journal reads and malformed record precedence, and controlled Windows
archive expiry, including failure while borrowing the restore scope.
The direct comparison matched 25 observations, including all four public
constructor signatures, positional and named calls, rejected state paths,
and expiry refusal before reading the Product. The temporary probe was
removed. Scoped Ruff and mypy passed. This batch has no native Windows run.

Coding removed 70 lines and added 34. Harness added 46 net, for a system
production Python increase of ten lines. Package has 13,769 physical
lines, in-degree 12 and out-degree seven. Coding has 43,357 directory
lines and 110 directed internal edges. With the existing 1,006 lines of
external attribution, Coding has 44,363 lines. It is 15,104 lines below
fixed main and 29,363 above target. Full P1–P4 and native Windows acceptance
remain open.

### SDK Session construction and snapshot handoff

[Harness Session Bootstrap Services](../../../../src/loushang/harness/session/bootstrap_services.py)
now owns the prepared Extension flag read and the ordinary SDK transition
from a guarded Product factory to a constructed Session and its startup
snapshot. A preflight failure releases the original unbound factory. A
failure during the snapshot retains the original Session for the existing
explicit cleanup and retry. Coding supplies its service defaults, Session
constructor and snapshot binding. The original public entry points still
use the same selected Session and return type.

The same 12 focused non-live Linux cases passed at `451026181` and
`069c2a565`. They exercise real bound leases, failures before and after
Session construction, retry of the same owner, cwd-bound services, applied
extension flags, and the startup snapshot. A direct before-and-after
comparison found an observable extension-object lookup difference. The
original read order was restored at `e96a9f02f`, and the affected SDK
cases and the existing architecture assertion passed after this correction.
All 16 direct handoff traces and both public signatures then matched.
Scoped Ruff and mypy passed.

Coding removed 49 lines and added 40. Harness added 43 net, for a net
system production Python increase of 34 lines. The shared services owner keeps guarded diagnostics and Session cleanup
custody together for both SDK entry points.
No compatibility entry was added. Composition has 4,974 physical lines,
in-degree 13 and out-degree 14. Coding has 43,348 directory lines and
110 internal edges. Including 1,006 externally attributed lines, Coding
has 44,354 lines, 15,113 below fixed main and 29,354 above target.

The updated statement-span inventory counts 10,287 physical lines across
456 Coding sources, including 1,731 in Composition, 1,465 in Hosted,
1,217 in Package and 1,101 in Adapters. Even removing every counted
statement span would leave 34,067 attributed lines, including declarations
and bindings still in use. This is an upper bound on reductions from
those spans and includes retained Product execution. Further bulk
reductions require reviewing whole declarations and bindings with their
production and persisted consumers. Full P1–P4 and native Windows
acceptance remain open.

### Terminal package Theme use and SDK readiness

[HarnessTUI Theme binding](../../../../src/loushang/harnesstui/conversation/theme.py)
now selects the exact admitted external Theme, parses its captured content,
applies the two token groups to separate default resolvers, and reports
unavailable selection through the Product callback. The live Coding screen
and disposable Plugin-author journey use that same consumer. Coding keeps
its nominal result and error types, welcome defaults and diagnostic copy.
The prior selection, application and authoring proof bodies exited.

[AI SDK import](../../../../src/loushang/ai/sdk_import.py) now owns the
built-in SDK and adapter identity table and the readiness check shared by
prewarm and import. Provider-scoped overrides and unfamiliar API adapters
still bypass prewarm. The existing HarnessTUI screen waiter still owns the
hint and cancellation. Coding supplies its current model and diagnostic
copy. The former Coding adapter table, selection and module probe exited.

The Linux comparison covered 13 focused cases, including the real screen
and the offline author-to-Product Theme journey. Fifteen direct Theme
observations, three original public signatures and eight SDK selection
observations matched. The shared TUI import checks exposed an existing
allowlist failure in both `2fc3b2c81` and the candidate. A source comparison
confirmed the same four imports from Foundation observability and reasoning
at both checkpoints. Scoped checks passed. The final complete offline
AI test run passed 944 cases with two skipped, including both Provider
and SDK routes. The full AI gate remains below its 90% coverage minimum.
The frozen baseline measured 89.55% and the candidate measured 89.60%
with direct tests for built-in adapter selection and completed SDK loads.
The candidate core coverage was 89.26%. The gate configuration is unchanged.

Coding removed 134 lines and added 29. HarnessTUI added 100 net and AI
added 56 net, for a system production Python increase of 51 lines.
No compatibility entry was added. UI has 1,437 directory lines, Interaction
594 and Authoring 263. Coding has 43,243 directory lines and 110 internal
edges. With 1,006 existing lines of outside attribution, Coding has 44,249
lines, 15,218 below fixed main and 29,249 above target. Full P1–P4 and
native Windows acceptance remain open.

### Resume intent and message Binding wire ownership

[Harness Transcript](../../../../src/loushang/harness/transcript/_resume_records.py)
now owns the two supported intent and message Binding encodings, validation
order, byte limits and versioned intent digest. It projects the selected
legacy ancestry through the existing history scanner and Binding reader.
Coding keeps the original four public record types, fields, version keys and
namespace, along with Product-specific owner bindings and error mapping.

At `f32c9422e`, 105 managed non-live Linux cases passed, including 89 cases
also exercised at `95c69067d` and 16 Worker and Plugin parent cases. The
before-and-after probe matched all four public record signatures, field and
slot layouts, serialized records, intent digests, parent context and eight
rejection observations. Scoped Ruff and mypy passed.

Coding removed 120 lines and added 28. Harness added 163 lines, for a net
system production Python increase of 71 lines. Resume has 2,054 lines,
in-degree six and out-degree five. Coding has 43,151 directory lines and
110 internal edges. The existing 1,006 external lines bring Coding's
attributed total to 44,157, down 15,310 from fixed main and 29,157 above the
15,000-line target. Full P1–P4 and native Windows acceptance remain open.

### Hosted scope identity and client projection validation

The original [AppHost transcript catalog](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)
now chooses the registered workspace or path-bound fingerprint and validates
AppHost envelopes before projecting the public Session identity. Both
regular and managed Coding catalogs use this route. Coding supplies the
existing namespace, path fingerprint binding and Product identity.

The existing [AppHost session projection](../../../../src/loushang/apphost/integrations/_session_projection.py)
validates the snapshot and event records used for live Session publication
and detached history display. Coding retains the original public record
classes, fields, signatures and diagnostic label.

A direct comparison of `ec5e43471` and `b78da9177` matched 25 observations,
including both scope kinds, registered and unregistered identities,
public record signatures, and validation failure messages and order.
The 111 managed non-live Linux cases had identical outcomes by case ID at
both revisions. Each passed 66 cases. Nine original value probes and all 35
original custody probes differed from their frozen fixtures at both revisions.
The cross-process busy-writer and reopen case timed out during both runs
and passed when run separately on the candidate. Scoped Ruff and mypy passed.

Coding removed 44 lines and added 15, while AppHost added 67. Production
Python increased by 38 lines. No compatibility entry was added. Hosted
has 4,919 physical lines, in-degree one and out-degree ten. Coding has
43,122 directory lines and 110 internal edges. With 1,006 lines attributed
externally, Coding totals 44,128, down 15,339 from fixed main and 29,128
above target. Full P1–P4 and native Windows acceptance remain open.

### Worker opt-in and native closure record codecs

[Package Product Worker Candidate](../../../../src/loushang/harness/package_product/product_worker_candidate.py)
now owns opt-in document admission and encoding, native closure encoding and
both constructor validation paths. It reuses the existing record schema and
validation logic. The [Worker Product receipt authority](../../../../src/loushang/harness/package_product/_worker_product_authority.py)
now derives the receipt scope and discovery fingerprint used by selected
Worker policy, recovery and Hosted canary. Coding retains the two public
record types, native profile map, Product label, digest namespaces and public
function signatures.

The same 16 managed non-live Linux cases passed at `85f8e0d13` and
`3cb90681f`. They cover opt-in replay and revocation, failed manifest
publication and retry, and controlled Windows retention and receipt reads.
The candidate also passed the 16 real Wheel Product transaction variants.
A direct comparison matched 39 observations, including both native platform
labels, wire bytes and key order, protocol 4 and 5 pickle bytes, public
signatures, rejection messages, and scope and discovery digests. Scoped Ruff
and mypy passed.

Coding removed 47 lines and added 21. Harness added 59 net, for a system
production Python increase of 33 lines. No compatibility entry was added.
Package has 13,743 physical lines, in-degree 12 and out-degree seven.
Coding has 43,096 directory lines and 110 internal edges. Including 1,006
attributed external lines, Coding totals 44,102, down 15,365 from fixed main
and 29,102 above the target. Full P1–P4 and native Windows acceptance remain
open.

### Standalone external Resource admission

[Harness Session composition](../../../../src/loushang/harness/session/product_composition_assembly.py)
now validates standalone selected Package order, uniqueness, composition
type, Session identity and evaluation time before compiling the captured
declarations. It passes the normalized Session scope to the existing Product
context binding. The [Resource Catalog snapshot owner](../../../../src/loushang/harness/resource_catalog/product_snapshot_source.py)
rechecks the exact captured manifests through the existing Package Product
currentness check. The preview and live catalog keep their existing shared
Coding entry. Coding provides the composition type, policy namespace and
nominal result, and keeps the original public currentness annotation.

The same six managed non-live Linux cases passed at `20b265c59` and
`19821b7e2`. They exercise installed Skill and Theme Wheels, standalone Skill
with the base disabled, conflicting Prompt rejection, two admitted Skills and
preview refusal after workspace replacement. A direct comparison matched 19
observations, including rejection precedence, normalized scope, compilation
and capture failures, currentness refusal and public record signatures.
Scoped Ruff and mypy passed.

Coding removed 22 lines and added seven. Harness added 31 net, for a system
production Python increase of 16 lines. No compatibility entry was added.
Composition has 4,959 physical lines, in-degree 13 and out-degree 14.
Coding has 43,081 directory lines and 110 internal edges. The existing
1,006 externally attributed lines bring the total to 44,087, down 15,380
from fixed main and 29,087 above target. Full P1–P4 and native Windows
acceptance remain open.

### Ordinary terminal startup and Continuity binding

The [existing HarnessTUI screen and plain bindings](../../../../src/loushang/harnesstui/conversation/agent_application.py)
now take the original startup snapshot and retain its Session context.
The screen binding looks up configured Continuity, opens it only if needed,
and supplies its reference to the existing screen runner and release scope.
The plain binding creates the interaction context from the startup snapshot
and supplies that same snapshot to the original app factory. Initial and
rebound screen completion use the same fallback when the Product reports
a lookup failure. Coding supplies the UI, the default Session directory,
and the original completion diagnostic.

At `cb3a17854` and `25236c58c`, the same 88 Coding non-live Linux cases
passed. The candidate also passed seven existing HarnessTUI binding cases
and the TUI and Harness direction check. Five controlled before-and-after
cases matched the configured Continuity and reference-release order on
failure, successful completion lookup, fallback, and cancellation.
Scoped Ruff and mypy passed.

Coding removed 42 lines and added 19. HarnessTUI added 75 net, for a system
production Python increase of 52 lines. No compatibility entry was added.
UI has 1,414 physical lines, in-degree three and out-degree seven. Coding
has 43,058 directory lines and 110 internal edges. The existing 1,006
externally attributed lines give 44,064 Coding lines, 15,403 below fixed main
and 29,064 above target. Full P1–P4 and native Windows acceptance remain open.

### Fixed verification Goal planning and model allowance

[HarnessWork Session planning](../../../../src/loushang/harnesswork/integrations/planning.py)
now owns the fixed verification planning path from resume and progress
admission through existing Work preparation. It reads the original historical
verification and inspection reports, finds the current failed verification
for a proposed repair, and retains the checked inspection executor or the
scoped repair executor for the accepted Work. The fixed verification policy
still prepares the verifier and the Product's repair Method. The shared
batch selector still owns the original choice and confirmation sequence.

The same component now constructs the Work-scoped model allowance from the
admitted Session transport and its existing checkpoint. Coding supplies the
calculator driver and inspection projection, supported Method steps, report
identity, error copy, and allowance policy values. The public Goal and
allowance entry types retain their original signatures. The legacy evidence
keys and report operation kinds remain the original Product inputs.

The same 63 non-live Linux cases passed and one skipped at `0ec87d5a9`,
`2e8234e9f` and `0033a7686`. The check includes the frozen selector trace and
planning input bytes, original report and reply evidence, pending-input and
unsupported Method refusals, model call cancellation, and equivalent
Embedded and application-local results for successful and invalid plans.
Scoped Ruff and mypy passed.

Coding removed 219 lines and added 15. HarnessWork added 226 net, for a
system production Python increase of 22 lines and zero new compatibility
entries. Adapters has 2,488 physical lines, in-degree four and out-degree
four. Coding has 42,854 directory lines and 110 internal edges. The existing
1,006 externally attributed lines bring the total to 43,860, down 15,607
from fixed main and 28,860 above target. Full P1–P4 and native Windows
acceptance remain open.

### Repository Goal profile, frozen budget and cold read

[HarnessWork Session planning](../../../../src/loushang/harnesswork/integrations/planning.py)
now binds an admitted repository task to its original Work tool policy,
initial metadata, detached Transcript read and report projection. The cold
path checks the Product and workspace identity, reads the original Goal
facts, and uses the existing retained-reader cleanup path. Repository
closeout uses the original phase budget and the existing shared selector
before admitting a model planning Work.

The [repository task reader](../../../../src/loushang/harnesswork/integrations/repository_task.py)
now reads budget overrides from the same checked manifest for local and
Hosted Goals. Coding supplies the action vocabulary, prompt, phase limits,
view and cleanup types, and real reader and policy constructors. The trusted
verification and review operations keep their original Work owners.

The candidate passed all 28 selected managed non-live Linux cases. They
cover local review, cold read, resume after a provider failure, frozen
budgets and model inputs, and Hosted verification, review and cleanup
retry. At `8e75d2582`, 20 of the same cases passed and eight invalid-budget
cases failed at an obsolete fixture without a checked manifest reader.
The fixture now uses the original checked reader. All 12 budget cases
passed using the frozen baseline sources and the corrected fixture.
Ruff and scoped mypy passed.

Coding removed 107 lines and added 34, while HarnessWork added 120.
Production Python increased by 47 lines. The existing compatibility
entry count is unchanged. Adapters has 2,415 physical lines, in-degree four
and out-degree four. Coding has 42,781 directory lines and 110 internal
edges. Including 1,006 externally attributed lines, Coding totals 43,787,
down 15,680 from fixed main and 28,787 above target. Full P1–P4 and native
Windows acceptance remain open.

### Cold Goal inspection and private Hosted publication

[HarnessWork Session planning](../../../../src/loushang/harnesswork/integrations/planning.py)
now owns the detached inspection of fixed and planned Goals. It checks the
original Goal header and planning limits, assesses the existing Work facts,
and attaches the planning trace from the original store. Coding provides
the Product profiles and the existing public view. The read introduces no
new data format.

The [AppHost Session owner](../../../../src/loushang/apphost/integrations/session_control.py)
now applies private Goal filtering to ordinary and execution snapshots
and to emitted events. Coding provides the display title and allowlist of
Repository Goal step identifiers. The shared owner suppresses private
messages, drafts, plan and Method identifiers, and unknown step identifiers.
The two public snapshot signatures match the original signatures.

Fourteen direct baseline and candidate observations matched byte for byte.
They include rejected records, retained plan evidence, profile dispatch and
public inspection signatures. Scoped Ruff and mypy passed. In the parallel
non-live Linux runs, each revision passed 11 and skipped one. The baseline
timed out waiting for the Hosted review callback and the candidate timed
out waiting for the cold-read subprocess. Both cases passed in a separate
candidate run.

Coding removed 82 lines and added 24. HarnessWork added 70 net and AppHost
added 54 net. Production Python increased by 66 lines with no new
compatibility entries. Coding has 42,723 directory lines and 110 internal
component edges. The 1,006 previously attributed external lines give
43,729 total, 15,738 below fixed main and 28,729 above target. Full P1–P4,
native Windows and the final ownership review remain open.

### Foreground Session publication and scoped capability admission

[AppService Session opening](../../../../src/loushang/appservice/runtime.py)
now reaches the inherited [AppHost foreground resolver](../../../../src/loushang/apphost/integrations/session_control.py)
for ordinary, execution, Method and Goal publication. The same resolver
admits the exact Session, owns the profile lease, seals the managed
execution projection and settles the original owner if publication fails.
[AppHost request preparation](../../../../src/loushang/apphost/integrations/_foreground_application.py)
checks that the requested Method or Goal matches the offered execution
port. Coding provides the nominal product types, constructors and policy.
The old Coding publication dispatch and capability pairing checks exited.

The 11 selected non-live Linux cases passed on both `36ff97c13` and
`2d16f3072`. The comparison covers real create and resume, legacy and
ambiguous references, cancellation, retained cleanup debt, fixed Method,
one-shot Goal admission and managed tool policy. Five public signatures
and seven rejected capability configurations matched in direct probes.
Scoped Ruff and mypy passed. The G14 architecture route exposed a stale
assertion requiring a direct Coding import of the continuity file store.
AppHost already owned that import at the frozen baseline. After removal
of the obsolete assertion, all four G14 architecture checks passed.

Coding removed 52 lines and added 43. AppHost added 37 net, and the
production source total increased by 28. No compatibility entry was
added. Hosted has 4,888 physical lines, in-degree one and out-degree
ten in Coding. Including the 1,006 previously attributed external lines,
Coding totals 43,720, down 15,747 from fixed main and 28,720 above target.
Full P1–P4, native Windows and the final ownership review remain open.

### Catalog-backed Session startup handoff

[Harness Session startup custody](../../../../src/loushang/harness/session/bootstrap_construction.py)
now hands the prepared Catalog inputs, tool registry, prompt additions and
model-context projection directly to the shared Session constructor. The
same owner checks whether it still owns cleanup if construction raises.
Both legacy and fenced Catalog preparation use the original settings
object and the same diagnostic sink. [Harness Catalog projection](../../../../src/loushang/harness/resource_catalog/bootstrap_projection.py)
normalizes admission reasons. Coding retains its concrete error class,
diagnostic code, placeholder text and Product-specific constructors.
The Coding construction callback and admission diagnostic writer exited.

At `3f29828bd` and `49a6b8638`, 25 of 26 matched non-live Linux cases
passed. They cover original Session startup order, injected evidence and
constructor failures, cleanup, exact tool ownership refusals with
diagnostics, disabled Skills, image filtering and historical Resume.
The same LSP staging rollback case stopped on both revisions before the
injected failure because the shared virtual environment points its
editable installation at another checkout. That rollback case remains
unverified. Direct comparisons matched the public signatures, sorted
reasons and diagnostic payload. Scoped Ruff and mypy passed.

Coding removed 63 lines and added 15. Harness added 17 net, and production
source declined by 31 lines. No compatibility entry was added. Composition
has 4,913 physical lines, with in-degree 13 and out-degree 14 within
Coding. The Coding directory has 42,666 lines and 110 internal edges.
Including the 1,006 previously attributed lines outside the directory,
the total is 43,672, down 15,795 from fixed main and 28,672 above target.
Full P1–P4 verification, native Windows and final attribution remain open.

### Windows Worker backend approval and revocation

The [Harness Package Product backend owner](../../../../src/loushang/harness/package_product/_windows_worker_backend_release.py)
now reviews the exact Windows backend material, checks the supplied review
identity, and writes the approval through its existing guarded journal.
Revocation takes that same write route without reading the released Wheel
or running images. The original generation check, operation identity and
descriptor release order remain with the journal and its Product root.
Coding preserves the public Product class, signatures and decision types.
The Coding-side review and decision assembly exited.

The six targeted approval and revocation cases passed at `5d6eba25b` and
`1126901c7`. The final focused run passed 12 with one native case skipped.
Public API signatures and 86 distinct controlled custody traces matched
directly across those revisions, including refused review, failed write
and retry. The older fixed archive still reported 67 mismatches against
previous package paths and Wheel evidence in the intermediate run. Direct
comparison with the current frozen source matched all 80 legacy cases.
Scoped Ruff and mypy passed. No native Win32 execution is established here.

Coding removed seven lines and added two. Harness added nine net, and
production source increased by four. No compatibility entry was added.
Package has 13,738 physical lines and Coding has 42,661 directory lines.
Including the 1,006 previously attributed external lines, Coding totals
43,667, down 15,800 from fixed main and 28,667 above the target.
Full P1–P4 verification, native Windows and final attribution remain open.

### Offline private-data SDK workspace and Product binding

The [Harness Package Product SDK operation owners](../../../../src/loushang/harness/package_product/_private_data_custody.py)
now validate the original workspace and construct each operation's private
data access. POSIX retains its read-only reader, fenced writer and local
operator identity. Windows retains the separate candidate admission and
its read-only and writable Product paths. Both platforms keep the original
fence and descriptor checks around each operation. Coding provides the
Arch Installation policy, nominal client and record types, and Product
owner bindings. The two Coding-side access builders and constructor
validation bodies exited.

The same 19 non-live Linux cases passed at the frozen source `08c2fa738`
and the candidate. They include controlled Windows restore cancellation
and cleanup, POSIX workspace replacement during Product opening and
retention reads, absent or incomplete fences, and all three persisted
backup, deletion, restore and expiry variants. The direct comparisons
matched 31 public API signatures and field declarations and five
constructor admission outcomes. Scoped Ruff and mypy passed.

Coding removed 71 lines and added 18. Harness added 38 net, for a
production source reduction of 15 lines. Package has 13,685 physical
lines, with in-degree 12 and out-degree seven within Coding. Coding has
42,608 directory lines and 110 internal edges. Adding the existing 1,006
externally attributed lines gives 43,614, down 15,853 from fixed main and
28,614 above the target. Full P1–P4, native Windows and final attribution
remain open.

### Windows private-data preview and snapshot custody

[Harness Package Product](../../../../src/loushang/harness/package_product/_private_data_custody.py)
now validates the read Product and borrows and closes the same restore
history for confirmation verification and backup expiry previews. Coding
retains the original public preview classes, evidence types and plan
projection. The [Windows tree observer](../../../../src/loushang/harness/resources/packages/_private_tree_windows_observation.py)
now passes the observed root directly to the snapshot projector while
holding the original descriptor. It resolves the Product's capture
limits for each call.

The initial change bound those limits at import time and failed five
existing fault cases. Per-call limit resolution restored their frozen
traces. The old expiry preview probe also required an obsolete owner
binding at baseline. Its mocks now reach the actual read-only history
route. The 70 direct traces match the frozen pre-change source and their
existing fixed fixtures, including exact plans, archive and quota
refusals, and scope closure.

All 86 targeted non-live cases passed on the frozen source and the
candidate. New controlled SDK cases cover successful queries and
cancellation during history use, including history and descriptor
closure before Product release. Five public signatures and dataclass
field shapes matched. Scoped Ruff and mypy passed.

Coding removed 41 lines and added 37. Harness added 23 net, for a
production increase of 19 lines. Package has 13,681 physical lines and
Coding has 42,604 directory lines. Including the existing 1,006
externally attributed lines gives 43,610, down 15,857 from fixed main
and 28,610 above target. Full P1–P4, native Windows and final attribution
remain open.

### Hosted first-input binding and shared Resume capability selection

[AppHost detached Session control](../../../../src/loushang/apphost/integrations/session_control.py)
now binds the current settings, workspace policy, Product epoch selection and
continuation to the original Hosted session before running first-input
activation. The existing transition lock still covers subject admission,
the Writer, the history-to-live binding and the first-input commit. Coding
provides the Product selection, Plugin and Session constructors, and original
activation result type. The Coding-side policy reader and continuation and
epoch setup exited.

[Harness Session capability selection](../../../../src/loushang/harness/session/composition_evidence.py)
now supplies the LSP eager decision for both ordinary bootstrap and first
input on Hosted or Embedded Resume. Coding retains the composition choices,
the Architecture Plugin policy and the existing effect-owner types. The
Coding-only LSP deferral helper was removed. Legacy history, a dormant
receipt and an eagerly selected revision retain their prior behavior.

The comparison against `abd7e658e` matched 900 capability observations and
five existing callable signatures. The same 60 Hosted workflow, lookup and
Work custody cases passed on `abd7e658e` and `196f1c4fd`. The 42-case Embedded
Resume coordinator selection passed at baseline and `5b87e45bb`. The final
source also passed the Hosted production first-input case, including refusal
of legacy submission, committing once and reusing the original execution on
repeated submission.

Coding removed 61 lines and added 23. AppHost added 38 net. Harness and
total production source each changed by zero net lines. Compatibility
adaptation cost zero lines. Coding has 42,566 directory lines and 43,572 including the
previously attributed external source. This is 15,895 below fixed main and
28,572 above the target. Full P1–P4, native Windows and final attribution
remain open.

### Hosted Worker readiness and profile binding

[Harness Worker](../../../../src/loushang/harness/worker/_product_attempt_lifecycle.py)
now owns the readiness field checks, its wire projection, and the native
probe's transition to readiness after the exact process report. [AppHost's
Worker join](../../../../src/loushang/apphost/integrations/session_product.py)
projects the admitted status and receipt into the existing non-owning Profile
binding and validates its bounded fields. Coding supplies the nominal
record classes, version and label, and retains the Product activation
policy. The Coding validators, serializer, readiness update and Profile
projection were removed. The existing Worker attempt and AppHost owners
continue to handle failure compensation and resource settlement.

The initial implementation lost three optional defaults when regenerating
the public dataclass constructor. Inheriting the defaults before restoring
the public field annotations fixed the discrepancy. A regression test now
opens the default canary without an attempt and verifies its wire projection.
Direct comparison with `421927cc9` matched 4,860 readiness outcomes, 30
Profile binding outcomes, both signatures, resolved annotations, field
order and an in-process pickle round trip for valid records. The same 45
non-live Linux cases passed on the frozen source and `dbba54e3d`. They covered
join refusal, optional degradation, cancellation, cleanup debt and retry,
rollback and the installed POSIX canary through its local process backend.

Across the production diff, Coding removed 110 lines and added 31, including
12 net lines for retaining the original field annotations. Harness
Worker added 63 net and AppHost added 58 net. The production total increased
by 42 lines. Hosted has 4,792 physical lines and Coding has 42,487 directory
lines. With the existing external attribution, the total is 43,493, down
15,974 from fixed main and 28,493 above the target. Full P1–P4, native
Windows and final attribution remain open.

### Resume factory admission and root Session handoff

[Harness Package Product selection](../../../../src/loushang/harness/package_product/_application_runtime.py)
validates the original application selection before composition resolution
and binds one factory acquisition. The existing application lends the
factory for Resume. A direct Resume opens its original single-Session
selection. In either case [Harness Resume construction](../../../../src/loushang/harness/session/_resume_continuation.py)
acquires the factory only after the Writer check, builds the undelivered
Session, and checks admission again before delivery. A refusal during
handoff disposes that candidate and retains its cleanup authority if disposal
fails. Coding supplies the composition, factory and Session constructors.

[Harness Session startup custody](../../../../src/loushang/harness/session/bootstrap_construction.py)
now publishes the cwd services audit and, when enabled, installs the child
factory and exact selected Tool owners within the existing construction
handoff. Coding supplies the child role registry, Worktree policy, runtime
builder and Tool names. The Coding completion callback and separate Harness
root installer were replaced by the single handoff operation. The five
existing Coding constructor signatures matched the frozen revision.
The six root startup cases passed on the frozen source and the final source,
including child Tool selection, cwd services, and Catalog handoff cleanup.
An intermediate run imported the prior bootstrap module before the old
installer was removed and hit two lazy import failures. The final source
passed the same two cases as part of the six-case rerun. The first Resume
candidate commit and the frozen baseline each passed the same 24 targeted
non-live Linux cases, including original application factory reuse, denied
or revoked admission, cancellation, duplicate publication and retained
cleanup failure. All eight Resume bootstrap cases also passed after
consolidating the candidate construction body. Scoped Ruff and mypy passed.

Coding removed 53 lines and added 40. Harness added 50 net and the production
source total increased by 37. Compatibility adaptation cost zero lines.
Composition has 4,872 physical lines. Coding has 42,474 directory lines and
43,480 including the existing external attribution. The latter is 15,987
below fixed main and 28,480 above the goal. Full P1–P4, native Windows and
final attribution remain open.

### LSP Provider configuration and workspace stop

[Harness LSP Provider](../../../../src/loushang/harness/capabilities/language_server_provider.py)
owns normalization, decoding and encoding for the existing configuration
record. Its session-control and diagnostics facets borrow the same
retained runtime. Coding still defines its public values,
private facet identities, configuration version and admission policy.
The disposer continues to require the original facet set and one exact
owner before closing the runtime.

[Workspace process supervision](../../../../src/loushang/harness/workspace/process/language_server_supervision.py)
checks the requested server and canonical root at its stop entry and
settles the original process through the same supervisor. Coding supplies
the error type, workspace and key. The previous Product configuration and
facet implementations and the separate stop key handoff exited.

The frozen source `da66bbc8d` and the migration passed the same 36
non-live cases for Provider admission and canonical configuration,
deferred launch, queries, refusal, shutdown, cancellation, restart and
diagnostics release. Sixteen Coding Binding and Runtime signatures matched
by AST comparison. The shared editable environment initially refused four
first-party Plugin cases at both revisions because its registered source
was a different checkout. Each frozen revision was then installed offline
with metadata matching its actual import root. All four then passed on
each revision through eager and on-demand Tool calls, exact generation
retirement and retry after injected cleanup failure. Scoped Ruff and mypy
passed.

Coding removed 57 lines and added nine. Harness added 94 net and total
production source increased by 46 lines. Compatibility adaptation cost
zero lines. LSP has 1,956 physical lines. Coding has 42,426 directory lines
and 43,432 including the existing external attribution, 16,035 below
fixed main and 28,432 above the target. Full P1–P4, native Windows and
final attribution remain open.

### Configured Continuity admission and indexed history preview

[Harness Continuity startup](../../../../src/loushang/harness/session/plugin_lifecycle/_continuity_installed_plugins.py)
checks the original source selection before resolving any workspace.
It refuses legacy input on the fenced route and retains legacy process
registration through compatibility reconciliation and installation recovery
on the legacy route. It selects the generation and binds its staging root
and fallback workspace at publication. Coding supplies the route, error,
registration, authority and Product generation constructors.

[Harness indexed Continuity](../../../../src/loushang/harness/session/_continuity_index.py)
now chooses the original runtime reader or the settled direct transcript
reader, requests the bounded recent page when needed, and checks that the
preview still belongs to the selected transcript. Coding keeps its record
decoders and preview budget. The Coding read and fallback callback and the
startup checks that joined these common owners exited.

The same 31 configured startup and fence cases passed on the frozen source
`0a203d67e` and on the startup migration. They cover rejection before writes,
startup registration release, compatibility retry, installed Plugin
publication and restart. The same 13 indexed preview and history-source
cases also passed on the baseline and final code, including stale
authority refusal, bounded fallback, and cancellation with an original
reader still active. Eleven existing Coding entry signatures matched.
Scoped Ruff and mypy passed.

Coding removed 61 lines and added 26. Harness added 36 net and production
source increased by one line. Compatibility adaptation cost zero lines.
Coding has 42,391 directory lines and 43,397 including the existing external
attribution. This is 16,070 below fixed main and 28,397 above the target.
Full P1–P4, native Windows and final attribution remain open.

### Interactive Goal task publication and workspace evidence

Embedded and Hosted commands still enter through Coding's InteractiveGoal.
[HarnessWork Session Goal](../../../../src/loushang/harnesswork/integrations/session_goal.py)
now runs the complete task publication under the original Session admission.
It observes the bounded inventory through Harness Workspace, checks current
authority again, resolves the Method and its identity, builds the allowance
on the retained transport, and commits the original task contract. The
snapshot refresh also reads through the same HarnessWork owner during Work
selection and review. Coding supplies the task profile, prompts, Method turn
binding and allowance error vocabulary.

[HarnessWork planning](../../../../src/loushang/harnesswork/integrations/planning.py)
uses the existing Work tool policy to match each requested workspace write
to the original subject and effects. The Coding tool-policy implementation,
inventory callback and Method/allowance publication callbacks exited. The
old workspace-inventory import still resolves.

The five Coding entry signatures matched the baseline `5235a8c75`.
The frozen baseline and the first migration run passed the same 25
Embedded and Hosted cases. At `1cfe621da`, the two inventory cases, Hosted
publication recheck and three current runtime architecture cases passed.
The inventory close test now intercepts the real HarnessWork operation.
One overlapping intermediate run hit the 35-second deadline in the
review-required cold projection case. Both cold-projection variants
passed on a targeted run at `1cfe621da`, covering preservation of the
original journals and refusal of stale or corrupt evidence. Scoped Ruff
and mypy passed.

Coding removed 69 lines and added 14. HarnessWork added 46 net, Harness
proper had zero net change, and total production source fell by nine.
The inventory import accounts for three compatibility lines. Coding
adapters have 2,324 physical lines, with internal in-degree and out-degree
both four. Coding totals 42,336 directory lines and 43,342 with the
previously attributed external source. This is 16,125 below fixed main and
28,342 above the target. Full P1–P4, native Windows and final attribution
remain open.

### Root Session Catalog startup and refresh authority

[Harness Session startup custody](../../../../src/loushang/harness/session/bootstrap_construction.py)
holds the original Session manager, host boot identity, and manifest limits.
The fenced Catalog intake, workspace bind, deferred capability, root child
factory and refresh consume that scope. Workspace binding uses the same
Session and audit sink. Refresh configures skill discovery from the current
workspace authority before rechecking the admitted Package selection. Tool
defaults use the same staged Base that supplies the workspace assembly.

Coding still supplies the Profile, approval and execution policy, exact
Plugin IDs, and domain constructors. Its forwarded Catalog state and
limits exited. The duplicate Harness refresh handoff was removed. The
construction ordering keeps workspace arguments and Package evidence ahead
of the Session constructor, and rollback releases the prior startup lease.

The same 24 cases passed on the frozen baseline `35e431477` and candidate
`ff636e6f8`. They covered the legacy route, fenced Base publication and
refusal, child Tool selection, image conversion, Resume, refresh
cancellation, publish failure, and current workspace authority. Nineteen
Coding bootstrap signatures matched. Scoped Ruff and mypy passed.

Coding removed 26 lines and added ten. Harness removed 74 and added 56.
Total production source decreased by 34 lines, with zero compatibility
adaptation lines. Coding composition has 4,847 physical lines and Coding
has 42,320 directory lines with 110 directed internal edges. Including the
1,006 previously attributed external lines gives 43,326, down 16,141 from
fixed main and 28,326 above target. Full P1–P4, native Windows and final
attribution remain open.

### Windows Worker persisted history and cutover review

[Harness Package Product](../../../../src/loushang/harness/package_product/_windows_worker_history.py)
runs pre-cutover reads, published-marker reads, and cutover review through
one persisted-history binding. It acquires the existing runtime-quiescence
and GC guards, opens the pinned Product state root for each read, and
rechecks old sources between the two cutover reads. The existing Worker
record family still decodes the checkpoint, six bases, and marker. Coding
supplies those nominal types and retains the three read or review entries.
Its two nested read adapters and their marker selection and cast exited.

The frozen source `35296f751` and the migration passed the same 179 local
cases. The two existing native Windows cases were skipped. The two added
controlled cutover cases passed on both revisions. They verify that an
unchanged checkpoint allows the second pinned read, and a changed
checkpoint rejects before that read and releases the original guards.
The old-first persisted reader fixture preserves read order, error shape,
and authority checks. The three Coding entry signatures matched. Scoped
Ruff and mypy passed.

Coding removed 20 lines and added 11. Harness removed 78 and added 53.
Total production source fell by 34 lines, with zero net compatibility
adaptation. `coding.package` has 13,672 physical lines and retains internal
in-degree 12 and out-degree 7. Coding has 42,311 directory lines and
43,317 attributed lines after including the previously audited external
source. This is 16,150 below fixed main and 28,317 above target. Full
P1–P4, native Windows and final attribution remain open.

### Hosted writable publication and interactive Goal attachment

[AppHost writable candidate custody](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)
uses one admitted workspace for resource binding, settings, tool policy
and publication while the original Writer is held. The construction
continues to publish the selected model and thinking level before the
live binding is returned. Coding supplies the workspace binder, Session
constructor and Product runtime selection.

[AppHost live presentation](../../../../src/loushang/apphost/integrations/_session_projection.py)
binds or reuses the Session's resource access and installs the one Goal
attachment. [AppHost Goal operations](../../../../src/loushang/apphost/integrations/_goal_commands.py)
now create, observe and review the attached task directly through its
existing Goal command lock and HarnessWork owner. Coding retains its
interactive Goal type, error selection and history reader. The previous
writable-publication callbacks, live resource cache implementation and
Goal entry wrappers exited. Close still stops Goal work before disposing
the original Session.

The frozen baseline `00398bdb6` and candidate `f72b740f3` each passed
the same 14 cases. These covered canonical create and Resume, resource
visibility, Hosted publication authority, injected Goal construction
failure, closing during admission, and releasing and reacquiring the
original Writer after adapter failure. The shared editable test
environment initially refused the Plugin dependency at both revisions
because its registered source differed from the imported checkout. The
paired offline installations used their actual source roots, and the
same reconnect case passed. Eight Hosted signature groups matched.
Scoped Ruff and mypy passed.

Coding removed 98 lines and added 25. AppHost removed 48 and added 124.
Harness proper and compatibility adapters had no net change. Total
production source grew by three lines. Coding Hosted has 4,719 physical
lines, with internal in-degree one and out-degree ten. Coding has 42,238
directory lines and 43,244 including the 1,006 previously attributed
external lines. This is 16,223 below fixed main and 28,244 above target.
Full P1–P4, native Windows and final attribution remain open.

### Windows private-data history lifecycle and expiry binding

[Harness Plugin Management](../../../../src/loushang/harness/plugin_management/_private_data_journal.py)
owns the common close and use-after-close checks for owned Windows deletion
and restore histories. [Windows expiry](../../../../src/loushang/harness/plugin_management/_private_data_expiry_windows.py)
still borrows the original restore lifetime. It now checks the bound Product
and exact restore owner and resolves the Product state root before expiry
operations. [Harness Package Product](../../../../src/loushang/harness/package_product/_private_data_custody.py)
performs Windows deletion confirmation admission and derives the existing
read-only restore state root. Coding retains the Arch Installation rules,
record constructors, wire formats and public entries.

Coding's duplicate confirmation and expiry checks, restore state-root
calculation and test-only filesystem forwards exited. The deletion test
and tree probe now invoke the existing Harness operations directly.
The frozen source `e68b188f0` and candidate `156dded70` passed the same 24
targeted tests and 145 fixed behavior probes. They covered closed owners,
replayed receipts and expiry, refusal of stale evidence, and tree mutation
and cleanup. Eight constructor, field-layout and method signature groups
matched. Scoped Ruff and mypy passed. The evidence uses controlled Windows
ports on Linux.

Coding removed 45 lines and added three. Harness removed 22 and added 45.
Total production source fell by 19 lines. No new compatibility adapter
was required. Coding Package has 13,630 physical lines, with internal
in-degree 12 and out-degree seven. Coding has 42,196 directory lines and
43,202 attributed lines with the earlier external attribution. This is
16,265 below fixed main and 28,202 above target. Full P1–P4, native Windows
and final attribution remain open.

### Plugin startup ledger and Session lease custody

Harness Plugin Management declares the startup ledger fields and assembles
the existing ledgers while the original startup authority is held. Coding
supplies its layout and owner-generation evidence reader. Harness Session
membership uses the same startup record and releases its process startup
lease. The existing Session lease declares the release state and uses the
original membership and retirement operations. Coding keeps the public types
and product-specific admission.
[Plugin Management assembly](../../../../src/loushang/harness/plugin_management/assembly.py)
[Session membership](../../../../src/loushang/harness/session/plugin_lifecycle/_membership.py)
[Session lease](../../../../src/loushang/harness/session/plugin_lifecycle/_session_lease.py)

The same 12 managed non-live Linux cases passed before the move at
`6e838c6b5` and at `548770d7e`. They covered interrupted installation, refusal
after the startup fence, concurrent Session leases, owner unlock failure,
startup recovery, and last-lease retirement. Coding removed 47 lines and
added six. Harness removed 52 and added 62. Production code fell by 31
lines. No new compatibility adapter was added.

### Ordinary Product workspace selection and Session factory custody

Ordinary Session startup and Resume continue through the existing application
selection lock. Package Product bootstrap now invokes the layout resolver
with the admitted workspace and historical origin, takes the scope from that
layout, and uses its bound Source catalogs and installed version reader to
check or reopen the selected owner. Coding binds the resolver, Source policy,
version reader and public Product types.
[Package Product bootstrap](../../../../src/loushang/harness/package_product/_plugin_bootstrap.py)

Package Product runtime declares the fields for its borrowed and one-use
factory paths. The one-use path keeps the lock and issued flag in the
original factory and releases the native binding before closing the
selection. The borrowed path leaves selection closure with the application.
The concrete Coding types retain their original constructor signatures,
annotations and slotted storage.
[Package Product runtime](../../../../src/loushang/harness/package_product/product_local_wheel_runtime.py)

Both `548770d7e` and `1fa312b2d` passed the two ordinary entry cases for fresh
B startup and retry after an interrupted first enable. A second run covered
46 existing legacy workspace, first-fence and Resume cases. The baseline
passed all 46. The candidate passed 45 in the grouped run and the remaining
observation case on its isolated rerun after the grouped subprocess reached
its 60-second timeout. A paired factory probe matched constructor and field
metadata, duplicate issue refusal, unbound cleanup, missing-release cleanup
and borrowed versus transferred release order. Scoped Ruff and mypy passed.

Coding removed 18 lines and added ten. Harness removed 12 and added 33,
for 13 additional production lines. No new compatibility adapter was added.
Coding Package has 13,622 physical lines, in-degree 12 and out-degree seven.
Coding has 42,147 directory lines and 43,153 attributed lines with the
existing external attribution, down 16,314 from fixed main and 28,153 above
target. Full P1–P4, native Windows and final ownership review remain open.

### Explicit Hosted Product construction and canary rollback custody

AppHost now supplies the same Product factory to catalog registration,
runtime binding and failure cleanup. The existing lifecycle declares its
own admission lock, settlement task, generation and rollback state. Coding
supplies its explicit activation, registration policy, public types and
stable error codes.
[AppHost construction and settlement](../../../../src/loushang/apphost/_ownership.py)

The canary binds its rollback control to the journal that admitted the
attempt. It appends through the same durable journal operation and returns
the generation from the resulting record. Coding supplies the path, journal
codec and nominal latch constructor.
[AppHost Session Product integration](../../../../src/loushang/apphost/integrations/session_product.py)

Both `11e0df2ea` and `a02a64e4c` passed 16 explicit composition cases and six
selected canary cases on Linux. These cover refusal, cancellation, rollback
ordering, cleanup retry and persisted generation. A paired probe also
matched public signatures, construction failure and cancellation cleanup,
and exact rollback log bytes with fixed operation IDs. Scoped Ruff and
mypy passed.

Coding removed 58 lines and added 19. AppHost removed eight and added 52.
Production source grew by five lines. No new compatibility adapter was
added. Coding Hosted has 4,680 physical lines, in-degree one and out-degree
ten. Coding has 42,108 directory lines and 43,114 attributed lines with
the existing external attribution. This is 16,353 below fixed main and
28,114 above target. Full P1–P4, native Windows and final ownership review
remain open.

### Hosted canonical transcript identity and history maintenance

AppHost's canonical catalog constructs candidate projections for both
original Hosted and managed shared-store transcripts. It takes the format
and nominal record type from the Product and derives deletion paths from
the same naming policy used for creation. The original identity check,
maintenance owner and catalog lock still govern deletion. Coding retains its
public deletion entry and the deployed identity and transcript formats.
[Canonical transcript catalog](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)

The detached source binds the bounded reader in AppHost when refreshing
history through the original Writer. Initial preview, handoff and refresh
use the same Coding display constructor. The previous display is still
closed after publishing the refreshed one.
[Coding history bindings](../../../../src/loushang/coding/hosted/catalog.py)

The baseline `561dd274e` and `04ca7cfcb` passed the same 56 Linux tests for
Hosted and Managed Catalogs and Hosted bootstrap. The named deletion case
passed again at `8e98c112b` after retaining the public method identity. All
31 paired value observations matched, including public signatures,
canonical transcript bytes, and errors. The archived probe still expects
success for two private-hook cases that already fail on the baseline.
Scoped Ruff and mypy passed.

Coding removed 32 lines and added 11. AppHost removed six and added 34.
Production source grew by seven lines. The retained public deletion
forward takes three lines. Coding Hosted has 4,659 physical lines, in-degree
one and out-degree ten. Coding has 42,087 directory and 43,093 attributed
lines with the existing external attribution. This is 16,374 below fixed main
and 28,093 above target. Full P1–P4, native Windows and final ownership review
remain open.

### Goal assembly and delegated family initialization

HarnessWork now assembles the Work writer, transcript source, verification
executor and Goal policy directly for owned, attached and staged Sessions.
It supplies the original Session and cancellation callback to verification
and retains the original construction and cleanup scopes. Coding declares
the work and journal profiles, concrete factories and planning policy. Its
owned startup uses the same file tools and command name that the execution
profile later admits.
[Session Goal assembly](../../../../src/loushang/harnesswork/integrations/session_goal.py)

HarnessWork also initializes the delegated family from the admitted parent
and execution profile. It supplies the original child Session directory,
workspace, approval resolver and limits to the existing factory. The
Product still supplies its child SDK, prompt and policy. The original shared
and Coding constructor signatures are preserved.
[Goal delegation](../../../../src/loushang/harnesswork/integrations/delegation.py)

Both the baseline and initial migration passed 60 targeted Linux cases.
The frozen final source at `da0170a78` passed 52 cases covering attachment
cleanup, entry equivalence, old records and delegation traces, plus all
eight real Repository Goal delegation cases in a separate run. The baseline
group of eight had six passes, a verification output parse failure and a
cancel-create timeout. A candidate run made during edits mixed code
revisions and was superseded by the frozen run. Scoped Ruff, mypy and the
public signature comparison passed.

Coding removed 57 lines and added 31. HarnessWork removed 44 and added 80.
Production source grew by ten lines. No new compatibility adapter was added.
Coding Adapters has 2,298 physical lines and internal in-degree and out-degree
of four each. Coding has 42,061 directory lines and 43,067 attributed lines
with the existing external attribution. This is 16,400 below fixed main and
28,067 above target. Full P1–P4, native Windows and final ownership review
remain open.

### Fenced Product resource preview compilation

Harness Resource Catalog binds the admitted Preview Session identity to
both Base and external data compilation. It takes the installation key
from the exact selected Base manifest, reads host facts only when Base is
enabled, and obtains the Catalog receipt from the original workspace loader.
Coding supplies the concrete compilers, loader, trust policy and diagnostics.
The existing before and after Desired State reads and epoch checks still
bound the complete observation.
[Resource Catalog preview](../../../../src/loushang/harness/resource_catalog/bootstrap_projection.py)

The existing Package Product preview owner provides the epoch, policy,
manifest reader, GC gate and candidate flag as its shared record fields.
Coding retains its nominal preview class and constructor contract, including
the original field order, slots, annotations and defaults.
[Package Product preview owner](../../../../src/loushang/harness/package_product/_application_runtime.py)

Both `d08ef5c91` and `638a20707` passed the same 11 non-live Linux cases.
The cases cover frozen observation order and wire values, disabled Base,
external resource conflicts and recovery, an absent fence, and workspace
replacement after epoch open. The paired constructor probe and scoped
Ruff and mypy also passed.

Coding removed 28 lines and added eight. Harness removed 25 and added 57.
Production source grew by 12 lines. No new compatibility adapter was added.
Coding Package has 13,602 physical lines, in-degree 12 and out-degree seven.
Coding has 42,041 directory lines and 43,047 attributed lines with the
existing external attribution. This is 16,420 below fixed main and 28,047
above target. Full P1–P4, native Windows and final ownership review remain
open.

### Pinned workspace records for Product management clients

Harness Workspace declares the original directory, Product layout and
filesystem identity fields for the Plugin read and command SDKs, the
offline POSIX and Windows backup SDKs, and Package Repair. Package Repair
uses the same workspace check before and after opening its original
application. Each entry keeps its own admission order and error code.
Coding keeps its concrete layout annotations, public types and actor policy.
[Workspace binding](../../../../src/loushang/harness/workspace/paths.py)
[Package Repair](../../../../src/loushang/harness/package_product/_application_runtime.py)

The fenced management query owns scoped operation explanation, including
workspace admission, partial handoff observation and the final repair
hint projection. Coding supplies the error type, fence check, management
owner factory and hint policy. The intermediate explanation forward exited.
[Operation explanation](../../../../src/loushang/harness/package_product/_application_runtime.py)

Eleven Linux cases passed at the baseline and after the shared workspace
change. The final source also passed three targeted cases for explanation,
workspace replacement and recovery of the original CLI operation. The six
public client types matched in constructor signatures, resolved annotations,
field order and available slots. Scoped Ruff and mypy passed.

Coding removed 28 lines and added nine. Harness removed 48 and added 64.
Production source fell by three lines. No new compatibility adapter was
added. Coding Package has 13,598 lines and Plugin Manager has 1,683.
Coding has 42,022 directory lines and 43,028 attributed lines with the
existing external attribution. This is 16,439 below fixed main and 28,028
above target. Full P1–P4, native Windows and final ownership review remain
open.

### CLI Desired replay and Package removal authority

The original Harness workspace CLI binding now owns fenced Desired replay.
It checks the supplied workspace guard and fence in their existing order,
opens the original fenced management ports, and replays as the actor
declared by its normal CLI Profile. Package removal derives its authority
from the same profile factory. Coding retains the Product identity, actor,
policy revision, errors and original entry. SDK, TUI and RPC still use
their own actor profiles.
[Workspace CLI binding](../../../../src/loushang/harness/cli/plugin_management.py)
[Harness Coding workspace binding](../../../../src/loushang/harness/cli/_coding_plugin_management.py)

Six Linux cases passed at both `482095321` and `1a5122baf`. They cover CLI,
SDK, TUI and RPC recovery, Package removal with an external data resource
retained, and startup claim cleanup. Five controlled replay traces matched
the public signature, authority values, guard and port-opening order,
and failures. Scoped Ruff and mypy passed.

Coding removed 27 lines and added 18. Harness removed 23 and added 34,
for two additional production lines. No new compatibility adapter was
added. Coding has 42,013 directory and 43,019 attributed lines with the
existing external attribution. This is 16,448 below fixed main and 28,019
above target. Full P1–P4, native Windows and final ownership review remain
open.

### Explicit Resume permission confirmation

Harness Session now validates the ingress when the caller builds an explicit
permission expansion request. It checks the Embedded Root, original actor,
and exclusivity of the Embedded and Hosted subject inputs. It asks the original
Hosted subject owner to verify its scope. When borrowing a confirmation it
rechecks the bound attempt, subject, current Policy and execution scope, then
reconstructs the exact Approval request with the original action ID. Coding
supplies the Product identifiers, concrete types and error labels. The regular
Embedded and Hosted first-input routes continue through their own subject
admission.
[Harness request and confirmation](../../../../src/loushang/harness/session/_resume_continuation.py)
[Coding entry](../../../../src/loushang/coding/resume/permission_confirmation.py)

The baseline `164d2285e` passed 55 Linux permission and first-input cases.
The candidate `819b77c01` passed the same cases, one import-boundary check and
the separate Hosted AppService first-input case. The comparison matched three
public signatures and ten V1/V2 request outcomes, including request arguments,
fingerprints, preserved explicit action IDs, and refused inputs. Automatically
generated action IDs matched in format. Scoped Ruff and mypy passed.

Coding removed 68 lines and added 40. Harness removed 11 and added 65, for
26 additional production lines in the source accounting script. Existing
public entry points forward Product inputs to the shared owner. The batch
introduced no persistent format or compatibility entry. Coding Resume has
2,033 lines, in-degree six and out-degree five. Coding has 41,985 directory
lines and 42,991 attributed lines including the previously audited 1,006
external lines. This is 16,476 below fixed main and 27,991 above target.
Full P1–P4, native Windows and final ownership review remain open.

### Terminal commands and retained Session cleanup

The plain, screen and Resume terminal surfaces build the same Coding
controller. The existing HarnessTUI controller binding now dispatches Product
commands before the Session command catalog, leaves attached inputs on the
existing route, and rejects a guarded local command result after its source
Session is replaced. Escape still aborts the turn and clears the queue before
command cleanup. HarnessTUI releases the shell command on the captured Session
even if Goal cancellation fails. HarnessWork uses the same retained
foreground Goal binding for command execution and cancellation. Coding
supplies the command names, messages, handlers, and workspace Plugin Profile.
[Conversation controller](../../../../src/loushang/harnesstui/conversation/controller.py)
[Foreground Goal](../../../../src/loushang/harnesswork/integrations/goal_run.py)
[Coding terminal binding](../../../../src/loushang/coding/ui/product_binding.py)

The same 57 Linux cases passed on `00870f2f9` and `ca92e5539`. Coverage includes
success, attachment refusal, workspace and Session changes, retained Goal
cancellation, shell abort after a cancellation error, and both deferred LSP
activation paths with interactive input and Escape. The initial shared
environment rejected two deferred LSP cases at baseline because its editable
distribution named a different checkout. Matching offline editable
distributions and isolated dependency paths resolved both failures. The
exported controller function signatures and names matched. Scoped Ruff and
mypy passed.

Coding removed 38 lines and added 24. HarnessTUI and HarnessWork added 63
and seven lines respectively. The core Harness directory did not grow.
Production source grew by 56 lines, with no additional compatibility entry
or persistent format. Coding UI has 1,400 lines, in-degree three and
out-degree seven. Coding has 41,971 directory lines and 42,977 attributed
lines, including the previously audited 1,006 external lines. This is
16,490 below fixed main and 27,977 above target. Full P1–P4, native Windows
and final ownership review remain open.

### Private-data CLI and backup kind admission

The original Harness private-data CLI now decides the platform, invokes the
POSIX application opener with the admitted layout and workspace, and binds
restore, expiry, and deletion owners inside that Product fence. The Windows
branch calls the already admitted client and existing action dispatcher.
Coding supplies the Arch Installation selector, actor policy, record profile,
and original factories. The POSIX and Windows action forwarding functions
exited. Harness Package Product validates the selected backup kind for writers
after the original GC read guard releases. The read-only Windows backup client
uses that same kind validation at its existing admission point.
[Harness operator](../../../../src/loushang/harness/cli/package_lifecycle.py)
[Backup topology](../../../../src/loushang/harness/package_product/_backup_topology.py)
[Coding CLI](../../../../src/loushang/coding/cli/plugin_private_data.py)

The baseline `3b0df1451` and runtime candidate `c4cff9535` each passed
17 private-data CLI cases and 79 frozen topology cases. The CLI covers separately
confirmed deletion and restore, cross-process replay, expiry, and stale
workspace and partial-epoch refusal. The frozen topology cases check lock
order, kind refusal, and serialized observations, including controlled
Windows inputs on Linux. The subsequent cutover layout typing correction
preserved executable behavior. Scoped Ruff and mypy passed.

Coding removed 53 lines and added 31. Harness removed 14 lines and added 36.
The production total is unchanged. No compatibility entry or persistent
format was added. Coding CLI has 2,881 lines, in-degree two and out-degree
16. Package has 13,606 lines, in-degree 12 and out-degree seven. Coding has
41,949 directory lines and 42,955 attributed lines, including the previously
audited 1,006 external lines. This is 16,512 below fixed main and 27,955
above target. Full P1–P4, native Windows and final ownership review remain
open.

### POSIX SDK backup retention and read custody

The POSIX SDK status entry opens the original read-only epoch through the
Harness archive read source. The source reads the retained archive and
expiry evidence and rechecks the workspace around the Installation status
projection. The CLI management forwarding scope exited. The existing Harness
read custody now admits the Installation layout, acquires the read-only
epoch, checks the Product state and transfers custody to the reader. Coding
binds its original Installation roots, archive policy, record types and SDK
entry signatures.
[Backup source and read custody](../../../../src/loushang/harness/package_product/_private_data_custody.py)
[Coding SDK](../../../../src/loushang/harness/package_product/_coding_posix_private_sdk.py)

The baseline and candidate each passed 94 targeted Linux cases covering
partial state, missing read locks, workspace replacement, interrupted deletion
and frozen topology observations. Three long CLI replay variants were
deselected for this batch. The baseline also passed the added status assertion
on a current workspace before replacement. At `7bbc90ec0`, the final targeted
rerun passed both the status and workspace-replacement case and the interrupted
deletion case. The Coding SDK factory and read-owner open signatures match.
Scoped Ruff and mypy passed.

Coding removed 12 lines and added three. Harness removed 48 lines and added
51, so production source fell by six lines. Package has 13,597 physical lines,
in-degree 12 and out-degree seven. Coding has 41,940 directory lines and
42,946 attributed lines including 1,006 externally attributed lines. This is
16,521 below fixed main and 27,946 above target. Full P1–P4, native Windows
and final ownership review remain open.

### Hosted candidate dispatch and Product selection close

The Hosted factory supplies Coding's Session recipes, workspace policy and
Product selection to the existing AppHost candidate construction owner.
AppHost now retains the selection, fences new candidates before closing it,
and retries closure of the same selection after a failure. Its writable path
calls the canonical candidate directly so Writer transfer and failed Session
cleanup remain with the original candidate. Its Resume path binds workspace
services inside the transferred source's existing construction scope.
The Coding writable dispatch wrapper exited. Custom factory precedence and
the existing legacy fallback admission are preserved.
[AppHost construction and lifetime](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)
[Coding Session recipes](../../../../src/loushang/coding/hosted/session.py)

The baseline and candidate each passed 19 targeted Linux cases covering
detached history, Resume activation, explicit factory refusal, existing
workspace settings, retained cleanup after failed construction, and fencing
across a failed and retried factory close. Public constructor, create and close
signatures matched. Scoped Ruff and mypy passed.

Coding removed 30 lines and added 25. AppHost removed 13 and added 35, for
17 additional production lines. Coding Hosted has 4,654 lines, in-degree
one and out-degree ten. Coding has 41,935 directory lines and 42,941 attributed
lines including 1,006 external lines. This is 16,526 below fixed main and
27,941 above target. Full P1–P4, native Windows and final ownership review
remain open.

### Frozen calculator verifier in HarnessWork

HarnessWork's fixed verification integration now owns the complete
standalone calculator verifier. Coding's calculator profile, planning reply
decoder and inspection route use the same HarnessWork module directly.
The verifier's 278 lines moved byte for byte, preserving SHA-256
`4a17c03e938263f58a6f88528388dce8b51ecedcbe9f20fc3b294bc96ae28be8`.
Existing Goal blobs and prepared-input digests therefore still match. The old
module name resolves through the existing Coding SDK alias loader. The old
physical script still launches the frozen file for persisted Work commands
invoked with isolated Python. Coding keeps the requirements, prompts, Method
selection and tool policy.
[HarnessWork verifier](../../../../src/loushang/harnesswork/integrations/_calculator_verifier.py)
[Retained script entry](../../../../src/loushang/coding/adapters/_goal_driver.py)

The baseline and candidate each passed 13 targeted Linux tests and skipped
two host-runtime cases under the existing selector. The comparison included
isolated Python replay, bounded language refusal and cold Work source
reopening. Five baseline, owner-path and legacy-path command comparisons
matched exit status, stdout and stderr byte for byte for a passing source, the
original failing fixture, a driver digest mismatch, disallowed syntax and malformed
JSON. The old and new module entry names also matched. Scoped Ruff and mypy
passed.

Coding removed the 278-line verifier and kept eight lines for the script
entry and one line for the SDK alias. Coding fell by 269 lines, HarnessWork
gained 278, and production source grew by nine compatibility lines. Coding
Adapters has 2,028 lines, in-degree four and out-degree four. Coding has
41,666 directory lines and 42,672 attributed lines including 1,006 external
lines. This is 16,795 below fixed main and 27,672 above target. Full P1–P4,
native Windows and final ownership review remain open.

### Fixed calculator inspection evidence

The model-planning Goal's read-only Work calls the existing HarnessWork fixed
verification integration to validate the admitted source and test bytes and
project the selected function snippets, cases and digests. The integration
uses the same frozen verifier as the isolated command. Coding binds the
profile, operation and report identity. The former Coding module still
exports the callable for compatibility.
[Coding production binding](../../../../src/loushang/coding/adapters/_goal_planning.py)
[HarnessWork fixed verification](../../../../src/loushang/harnesswork/integrations/fixed_verification_goal.py)

The baseline and candidate each passed 11 focused Linux tests through the
existing Work shell, covering planning admission, cancellation, detached
reopening, journal cleanup and replay of the frozen command. Seven direct
comparisons against the baseline implementation matched the report bytes or
the exception type, message and cause type. Those cases cover each target,
both targets, an empty selection, an unknown target, source refusal before
test decoding, and malformed test data. The verifier digest and the
inspection callable's signature matched. Scoped Ruff and mypy passed.

The old inspection body exited Coding. Coding removed 22 lines and added
seven, including three for the compatibility import. HarnessWork added 22,
for seven additional production lines. Coding Adapters has 2,013 lines,
in-degree four and out-degree four. Coding has 41,651 directory lines and
42,657 attributed lines including the previously accounted 1,006 external
lines. This is 16,810 below fixed main and 27,657 above target. Full P1–P4,
native Windows and final ownership review remain open.

### Explicit native Worker probe protocol

The installed Coding canary still admits a Product selection and opens its
original AppHost attempt. The Harness Worker attempt now launches the Harness
child directly and uses the same nonce encoder as the child to check the
response. Hosting retains process launch, output bounds, exit validation and
cleanup. Coding still supplies the selection policy, receipt and report types,
and keeps a nine-line forwarding entry for the historical module.
[Harness Worker attempt](../../../../src/loushang/harness/worker/_product_attempt_lifecycle.py)
[Harness probe child](../../../../src/loushang/harness/_worker_probe_child.py)
[Installed canary design](../apphost/installed-explicit-canary-g10.md)

The baseline and candidate each passed 30 focused Linux tests with an offline
editable install of the task checkout. The installed command exercised native
POSIX start, exit and close. The other cases covered refusal before launch,
cancellation and exact cleanup, a waiting rollback, generation changes, and
retained control history. Both candidate module names matched the baseline
exit code, stdout and stderr in twelve process comparisons across valid and
invalid arguments. Scoped Ruff, mypy and governed-document checks passed.
The Windows native route was not run in this batch.

Coding removed 22 lines and added two. Harness added 32 and removed four,
for eight additional production lines. Hosted has 4,634 physical lines,
in-degree one and out-degree ten. Coding has 41,631 directory lines and
42,637 attributed lines including the previously accounted 1,006 external
lines. This is 16,830 below fixed main and 27,637 above target. Full P1–P4,
native Windows and final ownership review remain open.

### Managed child failure boundary and legacy launchd admission

The installed Coding managed-process entry calls the AppHost process boundary
to render bounded stderr after the original bootstrap settles its descriptor
and child owners. The lower-level managed entry still exposes exceptions to
its callers. Hosting's launchd observer now owns the marker check, native
observation, and refusal of a still-registered job. Coding supplies the
existing marker, launchd label derivation and Product error type. AppHost
continues to own the separate legacy continuity import.
[Managed child process boundary](../../../../src/loushang/apphost/managed/bootstrap.py)
[Hosting launchd observation](../../../../src/loushang/hosting/service_launchd.py)

At baseline `54e6e51ff` and candidate `e868d7ac1`, the same focused Linux
selection passed 20 cases and skipped three under the existing host-runtime
selector. Both revisions failed the same three trace cases and the same
legacy continuity fixture setup. A local diagnostic unwrapped the trace
failure and located the fixture's plain object at the existing exact
`ManagedMuxServiceBindingV1` admission check. The legacy continuity fixture
failed the managed-private ancestry check under the group-writable workspace
root. Nine direct comparisons matched dispatch arguments, return code,
stdout, stderr, launchd lookup order and exception cause on both versions.
Scoped Ruff and mypy passed. Native launchd was not exercised.

Coding removed 20 lines and added 18, including the compatibility imports.
AppHost gained 18 and Hosting gained 21, raising production source by 37
lines. The original Coding failure translation and job observation bodies
exited. Hosted has 4,632 physical lines, in-degree one and out-degree ten.
Coding has 41,629 directory lines and 42,635 attributed lines including the
previously accounted 1,006 external lines. This is 16,832 below fixed main and
27,635 above target. Full P1–P4, native platforms and final ownership review
remain open.

### Scope check against the 15,000-line target

At `6a6712169`, the package metrics script counts 41,621 physical Python
lines and 110 distinct directed internal imports in Coding. Including the
existing 1,006 lines of external attribution gives 42,627 lines. The following
statement counts cover the union of AST spans in function bodies and exclude
leading docstrings. They include Product policy and forwarding, so they
locate written execution. A deletion estimate requires caller and contract evidence.

| Component | Physical lines | Function-body statement span |
| --- | ---: | ---: |
| Package | 13,597 | 1,088 |
| Hosted | 4,632 | 1,231 |
| Plugin Manager | 1,669 | 294 |
| Adapters | 2,013 | 522 |
| Composition | 4,847 | 1,649 |
| Session | 1,940 | 699 |

Package, Hosted, Plugin Manager and Adapters total 21,911 lines. Even the
hypothetical exit of these four entire components would leave 20,716
attributed lines, 5,716 above target. With Composition and Session included,
the six total 28,698. A plan limited to these six could retain only 1,071 of
their lines if every other attributed line stayed fixed. These arithmetic
bounds assume removal even of product and compatibility code. A separate audit must establish
the movable subset.

Use the C07 dispositions to distinguish existing shared Worker execution
from the remaining Product records and contracts. For a wider cut, compare
whole flows that can also retire imports, declarations and internal forwarding.
Compare startup and Session assembly, CLI execution and Resume ownership
alongside the four priority components. Reassess the attributable scope only
after identifying specific retained contracts and their costs. The target
and P1–P4 acceptance remain open.

### Resume history proof under the original Writer

The Native TUI history entry now asks Harness Transcript to check that a
detached refresh extends the displayed header and selected history. At first
input handoff, the original Writer verifies the committed attempt and input,
then checks the displayed file, Session, leaf, ancestry and lookup identity.
The projection runs inside the same synchronous operation scope. Coding still
supplies the Product history and lookup types and the terminal presentation.
[Native TUI product binding](../../../../src/loushang/coding/interaction/resume_history.py)
[Transcript proof](../../../../src/loushang/harness/transcript/_resume_continuation.py)

The baseline and candidate each passed 33 focused Linux tests covering
read-only history, first input delivery, refusal, cancellation, recovery,
Writer release and persisted model outcome. Twelve direct comparisons matched
header and branch refusal, Writer commit refusal, each displayed identity
mismatch, and the order of commit verification, projection and scope release.
Three existing import-boundary checks, scoped Ruff and mypy passed.

Coding removed 21 lines and added 13 at its existing binding. Harness added 41
lines, for 33 additional production lines. The original UI-owned comparisons
and Writer scope exited. No compatibility adapter was added. Interaction has
586 physical lines, in-degree four and out-degree four. Coding has 42,627
attributed lines, 16,840 below fixed main and 27,627 above target. Full P1–P4,
native platforms and final attribution remain open.

### Early console routing and Wheel preflight

The installed Coding console and module entry use the Harness Product host
for the early terminal check, command dispatch result and screen handoff.
The Harness parser supplies the same raw Wheel mutation check to standalone
AppHost routing and ordinary CLI preflight. Coding binds the exact direct
screen forms, its command routes and screen runner. The exact version
shortcut and injected runner remain on the Console facade.
[Early Product host](../../../../src/loushang/harness/host/product_host.py)
[Raw CLI parser](../../../../src/loushang/harness/cli/parser.py)

The baseline and candidate each passed 104 focused Linux tests. They cover
cold imports, console version output, an explicitly injected runner, AppHost
precedence, first-frame handoff and terminal restore after failure. A local
comparison also matched nine dispatch sequences and 81 pairs of raw
arguments. The installed version and AppHost help commands ran from the
editable task checkout. Scoped Ruff and mypy passed.

Coding removed 41 lines and added 39, including the former scanner import
name. Harness removed one and added 52, for 49 additional production lines.
CLI now has 2,879 lines, in-degree two and out-degree sixteen. Coding has
41,619 directory lines, 110 directed internal edges and 42,625 attributed
lines. The reduction from fixed main is 16,842 against a remaining gap of
27,625. The four production roots together have grown from 675,208 to
683,730 lines since fixed main. Full P1–P4, native platforms and final
attribution remain open.

### Inert Worker Wheel compilation and shared data-author validation

The public Plugin SDK and author CLI still enter through their Coding
recipes. Harness Plugin Authoring now checks exact dependency pins, verifies
the executable format and compiles the Worker manifest, reservation and
declaration into the existing deterministic Wheel writer. Coding supplies
the platform and tag policy, query ABI, exact pin count and size budgets.
Skill, Prompt and Theme builders share the Harness author Path and Wheel
identity checks, with the original Markdown and Theme validators.
[Worker Wheel authoring](../../../../src/loushang/harness/plugin_authoring/worker_wheel.py)
[Resource author validation](../../../../src/loushang/harness/plugin_authoring/resource_item.py)

The baseline and candidate each passed 14 SDK and author CLI tests. The
candidate passed another 18 Linux cases covering the installed-disabled
Worker path, explicit selection, dependency and declaration rejection,
and the author SDK import boundary. Thirty-nine direct comparisons with
the previous source matched, including nine byte-identical Wheels and
validation exception types, messages and causes. Windows-format Wheels
were authored offline on Linux. Scoped Ruff and mypy passed.

The two attributed Plugin recipes removed 155 lines and added 32. Harness
added 184, for 61 additional production lines. The public entry points keep
their original signatures and module paths. The four attributed author
recipe files now total 598 lines, and the existing mixed CLI and SDK spans
remain 259 and 26 respectively. With 41,619 directory lines and 883 external
lines, Coding has 42,502 attributed lines. That is 16,965 below fixed main
and 27,502 above target. Package remains at 13,597 physical lines and Coding
retains 110 directed internal edges. Full P1–P4 and native platform execution
remain open.

### Data Wheel verification and author source creation

The public Plugin CLI and Coding local discovery share the existing author
validator entry. Harness Plugin Authoring now owns bounded source capture,
digest, Wheel shape checks and Resource declaration verification. It reuses
the Resource Item codec and the existing bounded Wheel inspector. Coding
supplies the filename and budget policy, Markdown Resource kinds and the
installation command. Harness also creates the new scaffold directory and
writes its declared Resource file. The Product recipe supplies the template
and build and smoke commands.
[Author Wheel validation](../../../../src/loushang/harness/plugin_authoring/data_wheel_validation.py)
[Resource authoring](../../../../src/loushang/harness/plugin_authoring/resource_item.py)

The baseline and candidate each passed 21 focused SDK, CLI and local
discovery cases. The Theme scaffold passed a further Linux test through
Product admission, selection and screen consumption. Thirty-four direct
comparisons matched JSON reports, scaffold bytes and modes, invalid inputs,
and refusal to replace an existing directory. Scoped Ruff and mypy passed.

The existing Package boundary check found prior imports of a generic
dataclass decorator from the Package kernel. The decorator now lives in
Foundation. The original kernel lookup exports the same callable. The LSP,
base Product assembly and Worker history use the neutral entry directly.
The existing boundary check passed after the switch. Thirteen LSP and
composition cases passed, and 19 record classes retained their nominal
module, signature, annotations and slots.
[Generic record helper](../../../../src/loushang/foundation/dataclass_records.py)

The author recipes fell by 111 externally attributed lines and Coding
directory source fell by eight. Harness gained 169 and Foundation gained
22, for 72 additional production lines. The four attributed author recipe
modules account for 487 lines, and mixed CLI and SDK spans account for
259 and 26. The 41,611 directory lines and 772 externally attributed lines
give 42,383 total, 17,084 below fixed main and 27,383 above target. Coding
retains 110 directed internal edges. Full P1–P4 and native platform execution
remain open.

### Public Plugin Wheel author commands

The public `loushang-plugin` console now binds Skill, Prompt, Theme and
Worker author commands to Harness Plugin Authoring. The shared command owner
registers arguments, calls the original scaffold and Wheel builders with
captured bytes, hashes the published artifact, and emits the validation
report. Coding supplies command help, default Resource names and Worker tags,
and the install and validation command settings.
[Product console bindings](../../../../src/loushang/plugin/__main__.py)
[Harness author CLI](../../../../src/loushang/harness/plugin_authoring/cli.py)

The baseline and candidate each passed 14 focused Linux cases covering
public SDK authoring, native-format Worker artifacts and Theme screen
consumption. Five final checks passed for standalone validation, SDK
exports and the author SDK dependency boundary. Twenty-three direct
comparisons matched console help, argument errors, full scaffold and build
routes, refusal to replace artifacts and standalone validation. Successful
flows matched exit status, stdout, stderr, file mode and artifact bytes.
Scoped Ruff and mypy passed. Windows-format authoring used offline bytes on
Linux.

The Coding portion of the mixed public CLI removed 245 lines and added 64.
Harness added 232, for 51 additional production lines. The other Product
entry points use their existing paths. The four attributed author recipes
have 487 lines, the mixed CLI has 78 and the mixed SDK has 26. With 41,611
directory lines and 591 external lines, Coding has 42,202 attributed lines.
That is 17,265 below fixed main and 27,202 above target. Coding retains 110
directed internal edges. Full P1–P4 and native platform execution remain open.

### Data Wheel publication and declaration matching

Harness Plugin Authoring now packages the compiled Skill, Prompt and Theme
artifacts with their Resource body and runs the bounded Wheel inspector for
the author CLI and Coding local discovery. Author verification and Package
Product install use the same declaration-to-reservation match. The original
profiles still supply the accepted Resource kinds, byte budgets and install
scope. The author CLI reports the digest of the bytes passed to the existing
exclusive-create writer. Its public SDK entry points retain their signatures.
[Author validation](../../../../src/loushang/harness/plugin_authoring/data_wheel_validation.py)
[Package Product admission](../../../../src/loushang/harness/package_product/product_local_wheel_runtime.py)

The baseline and candidate each passed 16 focused Linux cases covering
author verification, installation, refusal, quarantine cleanup and update
recovery. A further six cases at the final source revision passed for the
public Skill, Prompt, Theme and Worker commands and the two existing
architecture boundaries. Thirty-six direct build comparisons and eight
validation report comparisons matched. Scoped Ruff and mypy passed.
Windows-format Worker authoring ran offline on Linux.

The two Coding recipe files fell by 17 lines. The mixed public CLI added
two binding lines and Harness added 28 net lines. Production Python grew by
13 lines. The four Coding recipe files total 470 lines and the CLI and SDK
spans total 80 and 26. With 41,611 directory lines and 576 external lines,
Coding has 42,187 attributed lines, 17,280 below fixed main and 27,187
above target. The Coding import graph retains 110 internal edges. Full
P1–P4 and native platform execution remain open.

### Workspace capability startup and language-server configuration

Both ordinary and Resume Session construction now ask Harness Session to
read one transcript snapshot and use it for workspace capability admission
and the restore decision. The original workspace and no-tools policy gates
run before the admitted Plugin preparations. Harness workspace discovery
binds both LSP phases. Eager preparation uses the definitions captured at
startup. Deferred preparation rereads the configuration paths and builds
its configuration when the admitted generation starts. Coding supplies
Plugin IDs, mount policy, the receipt reader, and the configuration type.
[Session admission](../../../../src/loushang/harness/session/bootstrap_construction.py)
[Language-server discovery](../../../../src/loushang/harness/workspace/process/language_server_discovery.py)

The baseline `87c544e50` and candidate `662d9701b` each passed the same
17 focused Linux cases for eager and deferred LSP, tool refusal, startup
rollback, fenced selection and Resume. Three additional cases passed for
the existing architecture boundary and deferred LSP close and retry.
Direct comparisons matched 144 workspace and history selections and four
LSP configuration traces. Scoped Ruff and mypy passed.

Coding removed 23 lines and added ten. Harness removed one and added 56,
for 42 additional production lines. The previous Coding decision and
configuration closures exited without a compatibility adapter. Composition
now has 4,832 lines, in-degree 13 and out-degree 14. Coding has 41,598 directory
lines and 576 external lines, for 42,174 attributed lines. That is 17,293 below
fixed main and 27,174 above target. All 110 internal dependency edges remain.
Full P1–P4 and native platform execution remain open.

### Plain and screen conversation hotkey help

Both Coding `/hotkeys` surfaces now ask the HarnessTUI conversation
information owner to resolve settings and render key labels and input
availability. The screen reads the current Session and input capabilities
each time the help opens. The plain terminal keeps its Session binding.
Coding supplies its existing input policy and retains the public formatter
at its original module and signature.
[HarnessTUI conversation information](../../../../src/loushang/harnesstui/conversation/info.py)

The baseline `81c35af5d` and candidate `9a7b28cb6` each passed the same
five local formatter, plain-terminal and screen tests. The one-way boundary
test passed. The approved-layer inventory reported the same four findings
before and after in the untouched Agent application observability and
selection reasoning imports. A direct comparison matched 168 combinations
of key maps, running-submit policies, capabilities and platform settings.
A live binding probe preserved Session, settings and capability read order.
Scoped Ruff and mypy passed.

Coding removed 116 lines and added 15, including the preserved formatter
binding. HarnessTUI added 118 lines, for 17 additional production lines.
Coding UI now has 1,299 physical lines, in-degree three and out-degree seven.
Coding has 41,497 directory lines and 576 external lines, for 42,073 attributed
lines. That is 17,394 below fixed main and 27,073 above target. The 110
directed internal edges are unchanged. Full P1–P4 and native platform
execution remain open.

### Model reasoning selection and terminal status projection

Harness Session model selection now reads available reasoning levels,
resolves the provider effort label, applies the original Session setter, and
recognizes the optional reasoning suffix in a model command. HarnessTUI's
existing selection binding builds the reasoning surface and projects the
current level to the status line. The Coding model command continues to
supply its model preference persistence operation. The six original Coding
functions retain their import paths, call signatures, and resolvable hints.
[Session model selection](../../../../src/loushang/harness/session/model_selection.py)
[Terminal selection](../../../../src/loushang/harnesstui/selection/binding.py)

The baseline `3338386d0` and candidate `1115a9798` each passed the same 13
focused cases for screen selection, terminal status, model persistence,
failure and cancellation. The neutral HarnessTUI boundary, scoped Ruff
and mypy passed. The 180 query comparisons matched the original parsing.
The approved-layer inventory retired the two direct Foundation reasoning
import findings. Its two existing Agent application observability findings
remain.

Coding removed 98 lines and added 22. Harness added 51 net lines and
HarnessTUI added 53 net lines, for 28 additional production lines. Coding
Interaction has 558 lines, in-degree four and out-degree four. Presentation
has 164 lines, in-degree two and out-degree two. The 110 internal edges
remain. Coding has 41,421 directory lines and 576 external lines, for
41,997 attributed lines. That is 17,470 below fixed main and 26,997 above
target. Full P1–P4 and native platform execution remain open.

### Terminal settings usage and status line

The existing Harness Session inspector now exposes cumulative branch token
usage independently of its full Session report. The HarnessTUI screen
surface binding connects that inspection route to the settings page and
uses the original context-only read for the status line. One settings
snapshot resolves one active Session, including when the runtime rebinds
during the read. Older structural adapters retain their inspector-based
totals. Coding supplies its settings content, and its private inspector
lookup and second Session resolution exited.
[Session inspection projection](../../../../src/loushang/harness/session/inspection_projection.py)
[Screen surface binding](../../../../src/loushang/harnesstui/conversation/agent_surfaces.py)

At baseline `c25b7f661`, 26 focused Linux cases passed. The candidate
`7ec15945d` passed 29 cases, including the same 26, a rebind-during-read
regression, a direct totals comparison with the original Session report,
and the existing HarnessTUI neutrality boundary. Scoped Ruff and mypy passed.

Coding removed 16 lines and added two. Harness gained 34 and HarnessTUI
gained 14, for 34 additional production lines. Coding UI has 1,285 lines,
in-degree three and out-degree seven. Coding has 41,407 directory lines
and 576 external lines for 41,983 attributed lines. That is 17,484 below
fixed main and 26,983 above target. The 110 internal dependency edges
remain. Full P1–P4 and native platform execution remain open.

### Hosted and local Mux terminal presentation

The existing HarnessTUI Mux shell now binds both foreground subprocess
presentation and borrowed local or managed connections. The foreground
binding uses the selected Mux id, execution and discovery ports, the
standard transcript theme and the existing twenty-second shell close
budget. The borrowed connection keeps shell-only exit behavior. AppHost
retains the original process, startup deadline, and settlement owner.
Coding supplies workspace scopes and launch policy. Its two shell factories
and its local terminal runner closure exited.
[Mux Shell binding](../../../../src/loushang/harnesstui/mux/shell.py)
[Local terminal entry](../../../../src/loushang/harnesstui/mux/terminal.py)

The baseline `d05b1ede9` and candidate `f7e81859c` each passed the same
32 focused cases covering admission, late response fencing, cancellation,
and cleanup retries. The installed Linux foreground console passed a real
terminal run that reached readiness and ended its application through
`/exit`. The HarnessTUI neutrality boundary, scoped Ruff and mypy passed.

Coding removed 57 lines and added 12. HarnessTUI added 61 net lines, for
16 additional production lines. Coding CLI has 2,834 lines, in-degree two
and out-degree sixteen. Coding has 41,362 directory lines and 576 external
lines, for 41,938 attributed lines. That is 17,529 below fixed main and
26,938 above target. All 110 internal edges remain. Full P1–P4 and the
remaining native platform routes remain open.

### Runtime provenance and terminal debug reports

Harness Diagnostics now renders the runtime source report, its component
inventory, and the terminal debug status. It retains the existing problem
store priority, debug file fallback, and shell quoting for the export command.
Coding supplies the product identity fields, bundled renderer contribution,
and diagnostics export destination. The CLI and both terminal presentations
use their original entry points. The terminal interaction log context now
enters through Harness Diagnostics and preserves the original surrounding
sinks and context restoration.
[Runtime provenance](../../../../src/loushang/harness/diagnostics/runtime_provenance.py)
[Session observability](../../../../src/loushang/harness/diagnostics/observability_runtime.py)

The baseline `7cfbd7d6c` passed 21 focused cases. The candidate
`0d957df17` passed the same cases and both existing HarnessTUI architecture
checks. The approved-layer inventory has no remaining findings from the
terminal context or reasoning moves. Fifty-two direct comparisons matched
the original report strings, including missing data, shell quoting, and
debug-file fallback. A nested log scope restored the parent after failure.
Scoped Ruff and mypy passed.

Coding removed 118 lines and added 24. Harness gained 148 and HarnessTUI
gained two, for 56 additional production lines. Coding Diagnostics has
139 lines, in-degree three and out-degree one. Coding has 41,268 directory
lines and 576 external lines, for 41,844 attributed lines. That is 17,623
below fixed main and 26,844 above target. The 110 internal dependency edges
remain. Full P1–P4 and the remaining native platform routes remain open.

### Arch and LSP Consumer and Tool registration custody

Harness Capability Graph now validates the exact requirement for the
Arch and LSP Consumer views. The existing Harness Tool pack owner
initializes and retains their single-bind registration state with the
admission, authority gate and scope it already uses to stage and retire
the generation. Harness import graph Provider configuration now
normalizes and serializes the Arch input fields through its existing
codec. Coding retains the nominal records, capabilities, Tool factories,
errors, and quota policy.
[Capability Consumer view](../../../../src/loushang/harness/capabilities/graph_runtime.py)
[Tool pack owner](../../../../src/loushang/harness/session/tool_owner_binding.py)

At baseline `37ed7d0df`, 30 focused Linux cases passed. The migration
passed the same 30 and two existing architecture checks. Coverage includes
publication, the Arch-only route, Workspace-backed LSP Tools, partial
staging rollback, and reverse generation retirement. Seven constructor
signatures and dataclass field shapes, four rejection messages and the
Arch configuration round-trip matched. Scoped Ruff and mypy passed.

Coding removed 68 lines and added 23. Harness gained 34 net lines, for
11 fewer production lines. Coding Arch has 676 lines, in-degree four and
out-degree two. LSP has 1,929 lines, in-degree six and out-degree one.
Coding has 41,223 directory lines and 576 external lines, for 41,799
attributed lines. That is 17,668 below fixed main and 26,799 above target.
The 110 internal dependency edges remain. Full P1–P4 and the remaining
native platform routes remain open.

### Inert composition plan validation and CLI preview

Harness Session composition evidence now normalizes and projects both the
Plugin request and the composition plan. It validates the complete chain,
order, unique Plugin and capability requests, and the inherited version.
The same canonical document supplies the fingerprint and requested-plan
view used by the CLI preview. Coding retains the three set choices, Plugin
and capability identities, digest domain, prompt revision, and nominal
records. Stored Session headers and startup receipts use their existing
format and fingerprints.
[Session composition evidence](../../../../src/loushang/harness/session/composition_evidence.py)

At baseline `6212ee0cf`, all 22 selected Linux cases passed. The candidate
`fbc05b7a4` passed the same 22 cases and two existing architecture checks.
The cases include current preview, settings drift refusal, Session creation,
historical receipt reading, and Resume choice refusal. Direct comparison
matched 414 constructor observations and all three canonical fingerprints,
preview projections and previous record pickle loads. The two nominal
constructor signatures, field metadata and slots matched. Ruff and mypy passed.

Coding removed 106 lines and added 16. Harness gained 151 net lines, for
61 additional production lines. Composition has 4,750 lines, in-degree 13
and out-degree 14. CLI has 2,826 lines, in-degree two and out-degree sixteen.
Coding has 41,133 directory lines and 576 external lines, for 41,709
attributed lines. That is 17,758 below fixed main and 26,709 above target.
The 110 internal dependency edges remain. Full P1–P4 and remaining native
platform routes remain open.

### Skill, Prompt and Theme Wheel authoring

The public SDK and `loushang-plugin` use Harness Plugin Authoring for the
data Wheel build sequence. A profile validates the identity and document,
derives the Resource locator, invokes the existing SDK package compiler, and
passes the declarations and body to the existing archive writer. SDK and CLI
publication share the filename and exclusive-create writer. Coding supplies
the three locator shapes, name limits, Theme validator, and Resource
declaration factories. The six public signatures are preserved.
[Harness Resource Wheel authoring](../../../../src/loushang/harness/plugin_authoring/resource_item.py)
[Coding author profiles and SDK bindings](../../../../src/loushang/plugin/_coding_data_skill_wheel.py)

The baseline `f924b5cf8` passed 44 focused Linux cases. With implementation
`26787c0fe` and the wrong-locator fixture in `1d656647c`, the same 44 and
two public SDK architecture checks passed. These covered build and inert
validation, refusal, CLI install, Prompt model input, Theme consumption,
and recovery of an interrupted update. The two skipped cases were the
host-runtime Worker and native Windows Worker smoke tests. Ninety-three
SDK observations matched directly, covering signatures, artifact bytes,
file modes and refusal messages. All three simulated write interruptions
closed the file, retained the same partial bytes and refused a retry that
would overwrite the output. Scoped Ruff and mypy passed.

The external Coding implementation removed 81 lines and added 50,
including the profile bindings. Harness added 52 net lines. Production
Python gained 21 lines overall and no public entry point was added.
The external attribution fell to 545 lines and the Coding directory
contains 41,133, for 41,678 attributed lines in total. This is 17,789
below fixed main and 26,678 above the target. The 110 internal Coding
dependency edges and the remaining P1–P4 and native acceptance work carry
forward.

### Resume Plugin effects from selected startup evidence

Embedded and Hosted first input now use Harness Session to select the
inert Plugin effect owners under the original Session's state scope. The
selection uses the existing historical on-demand mount check and reads the
remaining capability requests from the canonical composition plan. Coding
supplies the mount policy, historical Plugin ID and Approval state location.
The original Plugin and Worker journals still settle the attempt before
input publication.
[Harness Session composition evidence](../../../../src/loushang/harness/session/composition_evidence.py)
[Coding first-input binding](../../../../src/loushang/coding/resume/first_input.py)

At `369b41c30` and `845b2b010`, the same 27 focused Linux cases passed.
They cover Root and Hosted first input, changed admission and epoch,
cancellation, a lost acknowledgement, and exact Plugin parent settlement.
The 1,728 paired direct observations matched decisions, reference tuples,
failure messages and settings and history read order across tool modes and
composition sets. Scoped Ruff and mypy passed.

Coding removed 42 lines and added 29, including the retained bindings.
Harness added 62 lines, for 49 additional production lines. Resume has
2,020 physical lines, in-degree six and out-degree five. Coding has 41,120
directory lines plus 545 externally attributed lines, or 41,665 in total.
That is 17,802 below fixed main and 26,665 above target. The import graph
has 110 directed internal edges. Full P1–P4 and native acceptance remain open.

### Canonical composition headers and current startup receipts

Harness Session now owns canonical choice admission and the composition
header published by direct Session creation, ordinary Runtime creation and
the Hosted Catalog. The same evidence component resolves pinned plans and
checks current startup receipts against their fingerprints. Coding retains
its canonical plan registry, wire identifiers and existing entry points.
The historical reader still decodes retired set IDs without consulting the
current registry.
[Harness Session evidence](../../../../src/loushang/harness/session/composition_evidence.py)
[Coding provenance binding](../../../../src/loushang/coding/composition/provenance.py)

Baseline `5f2d2aabd` and candidate `7f7a79cd9` passed the same 17 focused
Linux cases. These cover header persistence, fork, historical reads,
concurrent preparation, refusal of forged plans and refusal before input
when startup evidence belongs to a different composition. A further 165
paired observations matched the four entry signatures, canonical object
identity, serialized evidence, exception text and exception causes.
Scoped Ruff and mypy passed.

Coding removed 36 lines and added 13 including its existing bindings.
Harness gained 54 lines, for 31 additional production lines. Composition
now has 4,727 lines. Coding has 41,097 directory and 545 externally
attributed lines, for 41,642 total. This is 17,825 below fixed main and
26,642 above target. Full P1–P4 and native acceptance remain open.

### Transcript header runtime and capability profiles

Harness Transcript now builds and reads the Runtime and capability profile
pair used by Session creation, read-only Resume and restored Writers.
It uses the existing snapshot codec and Product identity checks. The SDK
Session factory and Hosted Catalog inherit this path through the same
header callbacks. Coding supplies the profiles, metadata keys, excluded
side-question slot and display classification. Restore validates the
historical Product identity before the separate current runtime admission.
[Harness Transcript profile runtime](../../../../src/loushang/harness/transcript/runtime_profile.py)
[Coding Session header binding](../../../../src/loushang/coding/session/manager.py)

At `a203fe899` and `86fcc7de5`, the same 18 focused Linux cases passed.
These cover legacy header reading, changed capability profiles, Hosted
preview and restore, and custody after a failed restore cleanup. A further
452 paired observations matched serialized header bytes, returned evidence
and errors, including missing, malformed and foreign Product metadata.
The three entry signatures matched. Scoped Ruff and mypy passed.

Coding removed 30 lines and added 11. Harness added 44 net lines, for
25 additional production lines. Session has 1,922 physical lines and
Resume has 2,019. Coding totals 41,078 directory lines plus 545 externally
attributed lines, or 41,623 in total. That is 17,844 below fixed main and
26,623 above target. Full P1–P4 and native acceptance remain open.

### Package startup Catalog preflight

The existing Harness Package startup profile now checks the supplied Catalog
assembly type before service preparation. After composition resolution, it
matches the admitted invocation's composition, Resource policy and sandbox
mode, then checks the custom assembly against the standard source policy.
These checks run before host probing, Package selection and Plugin preparation.
Coding still selects the canonical invocation and source policies.
[Harness Package startup profile](../../../../src/loushang/harness/session/bootstrap_construction.py)
[Coding Session startup](../../../../src/loushang/coding/composition/bootstrap.py)

Baseline `d000a64d1` passed 12 focused Linux cases. With the implementation in
`e0723fbec` and request type import in `b4dd105b7`, the same 12 and one
additional test that reaches real custom Catalog assembly passed. These
cover legacy conflict refusal, unbound Package lease release and ordinary
Package activation. All 108 paired preflight outcomes matched, including
the order and messages of 83 refusals. Scoped Ruff and mypy passed.

Coding removed 39 lines and added 11. Harness gained 45 lines, for a net
increase of 17 production lines. Composition has 4,699 lines. Coding
has 41,050 directory lines and 545 externally attributed lines, or 41,595
total. This is 17,872 below fixed main and 26,595 above target. Full P1–P4
and native acceptance remain open.

### LSP layered configuration and project override admission

The CLI and Session bootstrap now use Harness Workspace to derive the LSP
configuration paths from the active settings roots. Discovery uses the
same component to require a trusted command and refuse a project-provided
process environment. This applies to both eager startup and on-demand
reload. Coding supplies the default locations, installed-server presets
and refusal text. The existing loader still controls merge precedence,
inheritance of the trusted environment and when executable probes run.
[Harness LSP discovery](../../../../src/loushang/harness/workspace/process/language_server_discovery.py)
[Coding LSP authoring defaults](../../../../src/loushang/coding/lsp/discovery.py)

Baseline `9d22f4442` and candidate `5a3cd8673` passed the same 22 Linux
cases covering discovery, CLI, path layout and on-demand startup.
The 128 direct comparisons matched paths, admission records, Catalog
fingerprints and executable probe inputs. `1e4160f93` adds the type
annotation for the unchanged absent-global-config sentinel. Scoped Ruff
and mypy passed.

Coding removed 24 lines and added 17. Harness gained 28 net lines, for
21 additional production lines. LSP has 1,922 physical lines. Coding
has 41,043 directory lines and 545 externally attributed lines, or
41,588 total. This is 17,879 below fixed main and 26,588 above target.
Full P1–P4 and native acceptance remain open.

### Incremental Linux recheck and remaining source budget

The production source for this recheck is `77740273a`. The prior Linux
checkpoint at `972cb4bad` measured 48,234 attributed Coding lines. Since
then Coding has lost 6,185 directory lines and 461 externally attributed
lines. The repository accounting script reports 437,165 Harness lines and
684,334 lines across the four production roots. These are increases of
5,946 and 3,779 respectively from the earlier checkpoint, and 17,489 and
9,126 from fixed main `5d88cb405`. The current import graph has 110
directed internal Coding edges.
[Source accounting script](../../../../scripts/dev/harness_reduction_report.py)

The archived JUnit entries supplied 166 exact node IDs for the original
matrix. An interrupted combined run left no report. Recheck batches retain
their own reports and use the original non-live and host-runtime selectors.
All 166 archived nodes were reconciled by test identity and outcome. The
production, Worker and contract reports match the earlier 162 passes and
four host-runtime skips. The three supplemental reports contain another
ten passes.

| Area | Current evidence |
| --- | --- |
| P1 Worker | Ten controlled admission, start-gate and Resume settlement cases passed. The installed ordinary Worker route, exact orphan recovery and two history V2 variants stayed skipped. |
| P2 startup and Session | Capability profile, deferred LSP startup and retryable close, and Resume preview disposal passed. Three additional Catalog refresh cases passed for cancellation, publication failure and preflight candidate release. |
| P3 Hosted | All 20 managed application, 16 hosted Method, 17 hosted Goal and 35 hosted repository Goal cases passed. These include V1 CWD and V1 HOME reconnect, Continuity, real Session tools with verification and review, bounded stop, failed preparation retirement, cancellation, cross-await revocation, and retry of the original owner without repeating the operation. Three separate Linux AppHost canary cases passed, including the installed POSIX process backend, Session directory isolation and cancellation cleanup. |
| P4 entry points and persisted data | Fourteen earlier contract cases passed, including disabled-only acceptance replay, unaccepted-source refusal and five architecture checks. All 23 Workflow, Prompt, Channel, Package repair SDK and public SDK cases passed. Four additional Linux cutover cases passed for reviewed local Skill adoption and replay. |

The native AppHost canary evidence applies to its explicit probe entry.
Ordinary Worker host-runtime and native Windows/macOS acceptance remain
open, as do the full P1–P4 requirements.

The 41,043 Coding directory lines contain 8,685 lines within the union of
function-body spans after omitting leading docstrings. This syntactic count
includes Product logic and forwarding. Even removing all of those spans
would leave 32,903 attributed lines. Reaching the target also requires
whole sets of declarations, imports and compatibility bindings to exit.
Package, Hosted, Plugin Manager and Adapters total 21,911 lines. Removing
those four directories in full would still leave 19,677 attributed lines.
Composition and Session contribute another 6,621 lines. A reduction confined
to these six directories could retain only 1,944 lines across them at the
target. Each proposed exit still requires ownership and consumer evidence.

The existing `loushang-package-cutover` entry still reaches the POSIX
reviewed local adoption and replay owner. Package modules starting with
`legacy_` contain 1,706 lines, including current Product bindings for
durable acceptance and replay. The supported entry's live callers and
persisted records determine the deletion budget for those modules.
[Current cutover entry](../../../../src/loushang/coding/cli/package_cutover.py)
[Harness reviewed adoption and replay](../../../../src/loushang/harness/package_product/_legacy_local_migration.py)

The cutover CLI and six Coding modules for the local adoption entry,
acceptance, installation, binding catalog, review and Skill admission total
659 physical lines. That count includes Product inputs and forwarding. The
four Linux cases exercised the public prepare and adopt flags, rejected a
wrong review ID, interrupted after acceptance and after installation, and
replayed the same receipt in a new process after the original Source was
removed. They also checked that replay preserved the fence bytes and that
the default command left existing files intact. Removing the old input
format from this route would change an exercised Product contract.
[Public cutover regression](../../../../tests/coding/test_package_cutover_cli.py)

### Resume bootstrap composition admission

The embedded and hosted Resume construction paths share Session bootstrap
admission. Under the original Writer's synchronous operation scope, Harness
now reads the definitely committed Plan, verifies the current canonical
composition against the recorded set and fingerprint, then invokes the
Product admission callback. Coding supplies the composition type and
resolver. Transcript continues to prove the committed intent and Plan.
[Shared bootstrap admission](../../../../src/loushang/harness/session/_resume_continuation.py)
[Coding bootstrap binding](../../../../src/loushang/coding/composition/bootstrap.py)

The baseline passed 83 Linux nodes. The candidate reran 55 of those nodes
covering Writer history and lock acquisition, wrong composition, revocation
before and after construction, cancellation, publication and cleanup retry.
All 55 matched the baseline outcomes. Ten direct observations also matched
outcomes, error messages and the order of Writer access, admission and scope
release. A follow-up static resolver fix in `bdf53f3d1` matched all ten
observations and all eight bootstrap nodes. Ruff and mypy passed for the
three changed files with imported mypy diagnostics suppressed. The broader
mypy invocation also reported diagnostics in untouched Agent and Coding
dependencies.

Commit `a64bd39a9` removed 20 lines from the Coding Writer and added two
Product bindings. Harness gained seven net lines, for eleven fewer
production lines. There is no added compatibility adapter or parallel
verification path. Coding has 41,025 directory lines and 545 external
lines, or 41,570 attributed lines. This is 17,897 below fixed main and
26,570 above the target. Full P1–P4 and native acceptance remain open.

### Remaining source outside imports and function statements

At production source `bdf53f3d1`, the 456 Coding Python files have 41,025
physical lines. AST import spans cover 9,907 lines. Function-body statement
spans cover 8,471 lines after omitting leading docstrings. These spans
count each covered line once within a file and overlap on 311 lines.
They use statement starts and ends, so a gap between two statements
can remain outside the count. The table uses this counting rule for all
six components.

| Component | Files | Physical | Function statements | Imports | Both | Outside both |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Package | 185 | 13,597 | 1,088 | 3,725 | 83 | 8,867 |
| Composition | 20 | 4,701 | 1,513 | 970 | 18 | 2,236 |
| Hosted | 48 | 4,632 | 1,231 | 1,062 | 55 | 2,394 |
| Adapters | 25 | 2,013 | 522 | 448 | 18 | 1,061 |
| Session | 5 | 1,902 | 675 | 419 | 8 | 816 |
| Plugin Manager | 16 | 1,669 | 294 | 399 | 7 | 983 |

Even the hypothetical removal of every counted import and function statement
would leave 22,958 directory lines. Adding 545 externally attributed lines
would leave 23,503, still 8,503 above the target. Those remaining lines
include declarations, signatures, comments and whitespace. The calculation
does not establish a retention minimum. It identifies the limits of a
migration confined to execution bodies and imports.

The POSIX Worker review family offers a bounded check of declaration costs.
The registered orphan review and the gated orphan review redeclare ten and
three fields respectively with the same annotations, defaults and relative
order as their existing Harness bases. Four other registered fields and
three gated fields use Coding-specific types. The eight opt-in fields have
matching annotations and defaults, with different declaration order.
The public review value probe observes nominal identity, constructor
metadata, and pickle round trips. Retain the inspected types and field order
while evaluating reuse of the existing compatible-record helper. A broader
record consolidation needs the same evidence for each family before
counting any source as removable.
[Registered review](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py)
[Gated review](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py)
[Opt-in](../../../../src/loushang/harness/package_product/_worker_product_authority.py)
[Fixed review value probe](../../../../tests/coding/probe_worker_registered_recovery_values.py)

A same-name base-class scan located 130 Coding/Harness class pairs with 311
overlapping field names. Only 36 pairs contain exact annotation and default
matches, covering 82 entries, of which 46 are in Package. This is a
syntactic screen. It also finds typed Product overrides, and it does not
resolve inheritance or prove safe removal. An isolated import of the two
POSIX orphan review prototypes used the existing compatible-record helper.
The registered review's API reflection, permissive-value behavior, and
pickle round-trip observations matched the same three baseline cases.
An expanded prototype also moved the opt-in field declarations to the
existing base in the published constructor order. Representative gated
review and opt-in values matched baseline signatures, resolved constructor
annotations, dataclass fields, slots, repr, positional match data, and
protocol-4 pickle bytes. The opt-in dictionary and decode round trip
matched as well. The isolated import evidence covers selected values.
The checked-in implementation and production source counts are unchanged.

A separate token scan found ten Package files, totaling 316 lines, whose
module names occur nowhere else in production outside the retained legacy
name table. All ten have test references. For example, Windows reservation
settlement and base history publication expose thin, callable operations
over the existing Harness owners. The name scan alone does not remove
the compatibility obligation. It gives no evidence that the Harness
execution bodies are duplicated in Coding.
[Compatibility name table](../../../../src/loushang/coding/package/_legacy_names.py)
[Reserved settlement](../../../../src/loushang/harness/package_product/_windows_worker_recovery.py)
[Windows base history owner](../../../../src/loushang/harness/package_product/_windows_worker_history.py)

### Dedicated Linux ordinary Worker gate

The production source remains `bdf53f3d1`. Running the existing installed
Product host-runtime lane on Linux x86-64 passed all four cases. The public
ordinary Session used installed Worker bytes and exercised registered
history, checkpoint interruption, and independent-process crash recovery.
Separate cases covered disable and update fencing of a pinned Product and
the first installed Worker turn through Hosted Session. This run used the
lane's non-live selector and its dedicated native-runtime configuration.
[Existing Worker workflow](../../../../.github/workflows/hosting-quality.yml)
[Installed Worker cases](../../../../tests/coding/test_package_worker_candidate_wheel.py)

The archived 166-node Linux comparison remains recorded with its four
scope skips. On the same source, all three dedicated Linux host-runtime
recovery nodes passed. They cover exact pre-effect orphan recovery and
active V2 history reopen both with mixed pre-V2 history and with active V2
history. The successful ordinary Session case and these three recovery
nodes provide supplemental host-runtime evidence for all four archived
skips. Windows/macOS native routes and full P1–P4 acceptance remain open.

### Worker review and opt-in declarations

In `5a751aa4d`, the existing Worker History and Package Product owners
now supply the shared fields for POSIX registered orphan review, gated
orphan review and opt-in values. The original Coding classes retain
their type names, Product-typed fields, validation policy and wire schema
bindings. The exclusive recovery, history and journal operations
continue to go through their existing owners.
[Registered review](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py)
[Gated review](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py)
[Opt-in](../../../../src/loushang/harness/package_product/_worker_product_authority.py)

On Linux, the same 197 targeted nodes had 196 passes and one existing
failure against a historical internal API reflection fixture on both
revisions. The failed fixture predates the bound Harness recovery methods
and the moved activation state access owner. Its expected specification
and the current reflected results were left in place. A direct comparison
matched registered review API and values, gated review and opt-in
constructor reflection, nominal value behavior, protocol-4 pickle bytes,
and the opt-in dictionary and decode result. Scoped Ruff and mypy passed.

Coding removed 31 lines and added eight, for 23 net fewer. Harness gained
three lines and production source declined by 20. The existing compatible
record helper was reused and no new adapter was added. Coding has 41,002
directory lines and 545 external lines, or 41,547 attributed lines.
It is 17,920 below fixed main and 26,547 above target. The native Linux
evidence above is for the preceding production source. Full P1–P4 and
Windows/macOS acceptance remain open.

### Workspace execution, sandbox and file-operation declarations

The effective workspace selection, sandbox scope and file-operation admission
owners in Harness now define the shared fields on their existing classes.
The three Coding records keep their Product names and constructor
annotations through the existing compatible-record helper. Coding provides
the Git workspace root policy and its diagnostics. Session assembly uses
the original workspace authority, sandbox binder and file-operation owner.
[Authority owner](../../../../src/loushang/harness/authorization/execution_profile.py)
[Sandbox owner](../../../../src/loushang/harness/sandbox/authorization.py)
[File-operation owner](../../../../src/loushang/harness/workspace/operations.py)

The 21 focused Linux nodes matched the baseline. They cover Session setup
with an approval resolver, always-on LSP in the workspace sandbox,
actor-bound child approval, live permission selection, read-only scope,
and file admission. The three original types matched constructor signatures,
resolved annotations, field order, slots and matching arguments. The
read-only sandbox value matched its original state and protocol-4 pickle.
Scoped Ruff and mypy passed.

Commit `56a7e6313` removed 28 Coding lines and added 13, for 15 net fewer.
Harness gained three lines, and production source declined by 12. The
13 added Coding lines preserve the existing records and runtime annotation
imports. The Coding directory now has 40,987 lines. With 545 externally
attributed lines, Coding has 41,532 lines, down 17,935 from the fixed
baseline and 26,532 above target. Full P1–P4 and native acceptance remain open.

### Hosted Workspace handoff to the transcript owner

In `f921838b1`, the ordinary AppHost candidate and the restored Resume
Writer attach the admitted Workspace through the same Product Transcript
owner. Workspace membership and the initial view still come from the
registry. Transcript now owns the live default-directory lookup and anchor
fallback, the fixed Package root and the original legacy Plugin source.
The Resume Writer verifies the Plan's directory against the initial
workspace selection before attaching the view. Coding keeps the
original Workspace class and Product catalog selection.
[Hosted Workspace facts](../../../../src/loushang/harness/workspace/hosted.py)
[Transcript routing](../../../../src/loushang/harness/transcript/product_session.py)
[AppHost attachment](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)

The same 25 Linux nodes passed before and after the change. They include
ordinary creation, detached history and resumed Writer ownership, resource
admission, logical Workspace rebinding after directory loss, exact cleanup
retry, legacy transcript preservation, and stale Resume source refusal.
Direct comparisons matched the Workspace type, constructor, pickle bytes,
live default reads, directory fallback and fixed Package and legacy
locations. Scoped Ruff and mypy passed.

Coding removed 34 lines and added seven, for 27 net fewer. Harness gained
38 lines and AppHost lost 15, for four fewer production lines. The seven
added Coding lines retain the original Workspace binding and its explicit
handoff input. Coding has 40,960 directory lines and 545 attributed
external lines, or 41,505 total. This is 17,962 below fixed main and 26,505
above target. The graph retains 110 internal Coding edges. Full P1–P4 and
native acceptance remain open.

### Live Resume input lookup and historical model outcome

The active Session now delegates query validation, bounded evidence
selection and typed result construction to the original Harness Transcript
Writer. The same operation can check a retained staged input against the
underlying store. Historical observation delegates the nominal input check,
record limit, binding refusal and selected-path correlation to the existing
Transcript record codec. It only correlates the first main invocation for
the exact V1 input. Coding supplies the input digest namespace, Product
identity and original nominal classes. AppHost retains the active versus
detached selection, read authorization and transport binding.
[Writer input lookup](../../../../src/loushang/harness/transcript/_resume_continuation.py)
[Historical outcome reader](../../../../src/loushang/harness/transcript/_resume_records.py)
[Coding input contracts](../../../../src/loushang/harness/transcript/_coding_resume_input_lookup.py)

The same 26 non-live Linux cases passed before and after `ac5abfd97`.
They include lookup after restart, duplicate input, digest mismatch,
cancelled and failed model outcomes, Hosted binding, and stale history
candidate refusal. Direct observations matched public signatures, class
annotations, field order, slots and pickle bytes. Invalid query and
history types, invalid and unknown binding status, and the record limit
at 65,536 and 65,537 also matched. Scoped Ruff and mypy passed.

The Coding portion removed 31 lines and added 18 for nominal compatibility,
imports and delegation, for 13 net fewer. Harness added 70 net lines,
including the shared query and result fields, typed observation inputs
and result binding. Production Python gained 57 lines overall. Coding
has 40,947 directory lines and 545 externally attributed lines, or
41,492 total. This is 17,975 below fixed main and 26,492 above target.
The graph retains 110 internal Coding edges. Full P1–P4, the remaining
native platform routes and the final ownership review remain open.

### Native canary attempt and receipt assembly

The installed Coding canary supplies its request and report types, control
journal factory, Product composition and profile. AppHost's existing canary
selection owner validates the request, opens the control journal, and
allocates a Worker probe run only while the selection admits it. The
attempt factory binds the exact opened ephemeral Session. Harness Worker
uses the configured Product and that Session's identity to create the
probe policy and receipt. The Session catalog and receipt take the locator
revision from the same probe configuration. The shared Worker owner keeps
process probe settlement and reporting, using the original Hosting adapter.
[Installed Coding entry](../../../../src/loushang/apphost/integrations/_coding_explicit_canary.py)
[AppHost native canary selection](../../../../src/loushang/apphost/integrations/session_product.py)
[Harness Worker probe](../../../../src/loushang/harness/worker/_product_attempt_lifecycle.py)

The same 26 non-live Linux canary and composition cases passed at
`6e806102b` and after the handoff in `4a9a49704` and `53a48a3f4`.
Nine existing G10 implementation and design checks also passed on the
candidate. This included the installed CLI with the native POSIX backend,
disabled selection, rollback, cancellation cleanup, and isolation from
user Session roots. Six pairs of fixed probe policies and receipt
fingerprints matched. Scoped Ruff and mypy passed. This is native Linux
evidence for the canary entry.

Coding removed 90 lines and added eight for the shared attempt and run
binding, for 82 net fewer. Harness gained 62 and AppHost gained 31,
for 11 more production lines overall. Hosted has 4,549 lines, and Coding
has 40,865 directory lines plus 545 externally attributed lines for
41,410 total. This is 18,057 below fixed main and 26,410 above target.
The graph retains 110 internal Coding edges. Full P1–P4, remaining
native platforms and the final ownership review remain open.

### Resume history screen verification and recovery

HarnessTUI's existing history action host now owns the displayed history,
one observed input identity, the preparation scope, and the retained
recovery result. It selects the display records for a verified branch or a
read-only tail and asks the original Transcript Writer to verify the
committed input before switching to the live Session. A failed first input
refreshes the original Root read entry, verifies the displayed branch,
and uses the Transcript model outcome observation before restoring the
screen. The same action host owns cleanup and refuses another input after
a recovery boundary. Coding supplies its nominal history and input types,
Resume preparer, presentation Profile, and live action host.
[Shared history action host](../../../../src/loushang/harnesstui/conversation/agent_application.py)
[Original Writer contract](../../../../src/loushang/harness/session/_resume_continuation.py)
[Coding history screen entry](../../../../src/loushang/coding/interaction/resume_history.py)

The same 11 non-live Linux cases passed at the baseline and at the final
source. They cover read-only tail, the first durable input and its model
result, denial, revocation, cancellation, stale target, event rebind
failure and ambiguous transport. Two existing architecture checks passed.
The intermediate source `243912197` dropped the retained result and failed
three existing recovery assertions. `d0694922d` put the result back on the
shared action host and restored all three cases. Scoped Ruff and mypy
passed.

Coding removed 100 lines and added 12 for the existing product binding,
for 88 net fewer. Harness Session added seven lines to its Writer contract.
HarnessTUI added 99 net lines and production source increased by 18 overall.
Interaction has 470 physical lines, with in-degree four and out-degree four.
Coding has 40,777 directory lines and 545 external lines, or 41,322 total.
This is 18,145 below fixed main and 26,322 above target. The internal Coding
graph retains 110 edges. Full P1–P4, remaining native platform evidence,
and the final ownership review remain open.

### Hosted read-only history evidence and Writer refresh

AppHost's existing canonical catalog now validates a model outcome query
before obtaining a revision-fenced history snapshot and calling the
Transcript observer. The shared history display validates the exact
Product, history type and Session identity before projecting records.
When a detached model or thinking-level update appends a record, the
original Resume source uses its bound reader to verify that the display
matches the retained Writer, replaces the display and closes the old one.
Transcript supplies the source-bearing history contract used by the
catalog and detached control. Coding retains its public methods, history
type, codec, preview budget and presentation constructor.
[Canonical history catalog](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)
[Detached display](../../../../src/loushang/apphost/integrations/_session_projection.py)
[Hosted product binding](../../../../src/loushang/coding/hosted/catalog.py)

The same 25 non-live Linux nodes passed before and after the handoff in
`d9171d4a4` and the annotation correction in `23c2c834c`. They cover
legacy and owned candidates, detached display without Writer acquisition,
model outcome preview, stale revision refusal, original Writer retention,
display replacement and close, and create idempotency. The catalog probe
matched its public types, signatures and annotations byte for byte.
Scoped Ruff and mypy passed. The annotation correction uses the existing
Harness Workspace type for detached control.

Coding removed 22 lines and added 11 binding lines, reducing Hosted to
4,538 lines. AppHost gained 19 lines and Harness gained five, for 13
additional production lines overall. Coding has 40,766 directory lines
plus 545 external lines, or 41,311 total. This is 18,156 below fixed main
and 26,311 above target. The internal Coding graph retains 110 edges.
Full P1–P4, native platforms and the final ownership review remain open.

### Foreground launch configuration and scoped application publication

The existing AppHost startup component now selects the installed request's
workspace catalog and shutdown owner, checks managed launch and Mux binding
before constructing the canonical catalog, and validates managed Product
ownership and the foreground resolver before publication. Goal and Method
run through one scoped startup operation that constructs the catalog,
allocates the generation, opens the application and publishes client scopes
through the existing Session-root preparation callback. Coding supplies its
catalog and request types, Profile and execution selectors, model and tools.
[AppHost foreground preparation](../../../../src/loushang/apphost/integrations/_foreground_application.py)
[AppHost resolver](../../../../src/loushang/apphost/integrations/session_control.py)
[Coding product launch binding](../../../../src/loushang/coding/hosted/application.py)

The same 12 non-live Linux nodes passed before and after `4d1f05e27`.
They cover unopened startup and close, native Writer policy selection,
managed Profile, scope and owner refusals, refusal before admission or store
acquisition, real scoped Method and Goal execution, and retirement retry
after preparation failure. The Darwin and Windows cases simulate bootstrap
selection on Linux. The five affected public call or constructor
declarations match the baseline. Scoped Ruff and mypy passed.

Coding removed 65 lines and added 38 for Product bindings, for 27 net fewer.
AppHost added 102 net lines, including the typed launch and catalog inputs,
and production Python grew by 75. Harness proper has no source in this batch.
Hosted has 4,511 lines. Coding has 40,739 directory lines and 545 external
lines, or 41,284 total. This is 18,183 below fixed main and 26,284 above
target. The internal Coding graph retains 110 edges. Full P1–P4, native
platforms and final ownership review remain open.

### Shared Hosted launch record fields

The original AppHost foreground input now declares shared stored request
fields in constructor order. The continuity attempt uses the existing
request shape as a shared immutable record. Both local launch entries
reuse AppHost's common launch fields. Coding retains the original nominal
classes, Product application types, profile defaults, operation-ID factory
and admission hooks. The managed foreground launch policy uses the original
local application launch contract.
[Foreground request fields](../../../../src/loushang/apphost/integrations/_foreground_application.py)
[Continuity request fields](../../../../src/loushang/apphost/integrations/_continuity_preparation.py)
[Local launch fields](../../../../src/loushang/apphost/local_application.py)

The same 13 non-live Linux cases passed before and after `e9d833e6e` and
`175b83b25`. Four additional managed local checks passed for construction
without writes, lazy factory selection, exact launch type refusal, and scope
and endpoint validation. Direct checks matched all four public constructor
signatures, raw annotations, dataclass fields and order, slots, matching
arguments, field defaults, and resolved annotation values. The local
launch repr and protocol-4 pickle bytes matched. Inherited annotations
change the iteration order of the foreground request's resolved
`get_type_hints()` keys. Scoped Ruff and mypy passed.

Coding removed 47 lines and added 26 for the original nominal records and
annotation imports, a net reduction of 21. AppHost gained three net lines
and production Python fell by 18 overall. Hosted has 4,490 lines. Coding
has 40,718 directory lines and 545 external lines, for 41,263 total. This
is 18,204 below fixed main and 26,263 above target. The internal Coding
graph retains 110 edges. Full P1–P4, native platforms and final ownership
review remain open.

### Optional Agent CLI arguments and preflight routing

Harness CLI now declares the typed arguments for its installed Method,
Work and Plugin operations alongside its existing grammar. It projects the
Method and Work launch intent, builds the profile parser in the requested
positional order, and detects removed aliases before the positional
delimiter. Coding supplies the invocation Profile, accepted composition
choices, reserved options and diagnostic text. The original Coding
argument class still exposes the same nominal fields.
[Agent CLI operation arguments](../../../../src/loushang/harness/cli/agent_args.py)
[Launch selection](../../../../src/loushang/harness/cli/launch.py)
[Profile parser](../../../../src/loushang/harness/cli/parser.py)
[Coding grammar binding](../../../../src/loushang/coding/cli/args.py)

The same 63 non-live Linux argument and startup cases passed before and
after `2b226f89b`. They include removed options, prompt input, management
route precedence, early screen selection and cold entry. Four more CLI
cases passed for fixed Method and Work log JSON output, Plugin preview
refusal without writes and explicit prompt preservation. Direct
comparisons matched the constructor, raw and resolved annotations,
field order, pickle bytes, help, usage, parsed values and launch plans.
Scoped Ruff and mypy passed.

Coding removed 83 lines and added 28 for grammar and nominal bindings,
for 55 net fewer. Harness gained 91 lines and production Python gained
36 overall. CLI has 2,771 physical lines with in-degree two and
out-degree 16. Coding has 40,663 directory lines and 545 externally
attributed lines, or 41,208 total. This is 18,259 below fixed main and
26,208 above target. There are 110 internal Coding edges. Full P1–P4,
remaining native platforms and final ownership review remain open.

### Cold console dispatch and first-screen preparation

Harness Product Host owns the installed console's exact version shortcut,
cold application selection, deferred runner acquisition and process
interrupt exit. Harness CLI checks removed options within its quiet
terminal admission scope. The existing HarnessTUI first-screen owner uses
a supplied application and host binding or loads the original Product CLI
after the first frame. It acquires the TUI runner when attaching the live
interface. Coding supplies the version identity, explicit entry routes,
concrete screen and lazy Product loaders.
[Shared console entry](../../../../src/loushang/harness/host/product_host.py)
[Shared first-screen preparation](../../../../src/loushang/harnesstui/conversation/startup_host.py)
[Coding console binding](../../../../src/loushang/coding/cli/__main__.py)

The same 102 non-live Linux cases passed before and after `95df81c6c`
and the coroutine annotation correction `d3c66122e`. They cover the exact
interactive shortcut, explicitly injected runners, root-option refusal,
loading before application import, the original binding's handoff,
cancellation, failure and terminal restore. Module version and help output
matched byte for byte with an isolated settings directory. Scoped Ruff and
mypy passed.

Coding removed 62 lines and added 32 for the original console and screen
bindings, for 30 net fewer. Harness added 46 lines and HarnessTUI added 28,
for 44 additional production lines. CLI has 2,741 lines with in-degree two
and out-degree 16. Coding has 40,633 directory lines plus 545 external lines,
or 41,178 total. This is 18,289 below fixed main and 26,178 above target.
There are 110 internal Coding edges. Full P1–P4, remaining native platforms
and final ownership review remain open.

### Workspace language-server session assembly and retirement

The Workspace language-server component now owns the Session graph it
assembles, including the resolved workspace, diagnostics, original
Supervisor and semantic query Tool adapter. Stop uses the original
Supervisor's definition and workspace checks. Context exit and Provider
runtime closure both dispose through that same Supervisor. Coding retains
its server definitions, error policy, Tool shape, result types and
original binding and runtime entries.
[Workspace session owner](../../../../src/loushang/harness/workspace/process/language_server_supervision.py)
[Workspace LSP binding](../../../../src/loushang/harness/workspace/process/_lsp_binding.py)
[Workspace runtime binding](../../../../src/loushang/harness/workspace/process/_lsp_runtime.py)

The same 43 non-live Linux cases passed before and after `de6759b93`.
They cover a real Workspace process launcher, Provider publication and
rejection, queries and diagnostics, concurrent startup and retirement,
cancellation, deferred Plugin shutdown retry and historical eager or
dormant Session reopen. Direct comparison matched both public constructors,
method signatures, resolved annotations and runtime slots. Scoped Ruff and
mypy passed.

Coding removed 39 lines and added 13 for the original nominal binding and
Product stop policy, for 26 net fewer. Harness added 44 net lines and
production Python grew by 18. LSP has 1,896 lines, with in-degree six and
out-degree one. Coding has 40,607 directory and 545 external lines, for
41,152 attributed lines. This is 18,315 below fixed main and 26,152 above
target. There are 110 internal Coding edges. Full P1–P4, native platforms
and final ownership review remain open.

### Dormant language-server tools and deferred Session slots

Harness projects dormant Plugin Tool metadata through its existing Tool
projection. Harness Session owns admission of the deferred slot, including
uniqueness, declaration identity and retention for cleanup. The dormant
Tool and workspace status bindings remain idle until demand. Coding
provides the original Product error messages and capability identity. The
LSP Provider and deferred publication use the shared capability assembly.
LSP now imports the Coding root for Product identity, removing its import
of Composition. LSP in-degree is six and out-degree is one. The Coding
graph has 110 internal component edges.
[Session slot owner](../../../../src/loushang/harness/session/agent_product.py)
[Tool projection](../../../../src/loushang/harness/session/tool_owner_binding.py)
[Coding LSP publication](../../../../src/loushang/coding/lsp/_deferred_generation.py)

The same 17 non-live Linux cases passed on both sides of `e8643dd06`.
They cover Provider publication, deferred demand, successful retirement,
failed Tool staging and rollback, activation input, and an installed
Workspace path executing LSP Tools. The before and after probes match for
dormant metadata and status, public signatures, published capabilities and
facets, slot admission errors, and cleanup retention. Scoped Ruff and mypy
passed.

Coding removed 51 lines and added 27, including the Product identity,
policy messages and the existing public entry. The largest removal is in
the deferred LSP path, which no longer maintains its own dormant Tool
projection or status binding. Harness added 51 net lines and production
source grew by 27. LSP has 1,877 lines. Coding has 40,583 directory plus
545 external lines, for 41,128 attributed lines. This is 18,339 fewer than
fixed main, with 26,128 still to remove to reach the target. Full P1–P4,
remaining native platforms and final ownership review remain open.

### Foreground transcript admission and hosted Writer policy

The explicit foreground launch now asks AppHost to validate selection flags,
issue a generation and select the canonical catalog before any Session opens.
AppHost uses the existing Harness Transcript ownership flag validator and
selects detached history for the admitted native Writer route. Coding still
supplies the platform support decision, Product scope and catalog types, and
optional runtime factory. The same AppHost owned transcript policy is used
by explicit and managed scopes. It leaves discovery with the canonical
header and rejects generic forks that lack a hosted clone identity. Coding
supplies the original error type.
[Foreground admission](../../../../src/loushang/apphost/integrations/_foreground_application.py)
[Owned transcript policy](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)
[Coding launch](../../../../src/loushang/coding/hosted/bootstrap.py)

The same 34 current Linux cases passed before and after `811abd0ee`.
They cover platform selection, a real native Writer held by another process,
retry after close, retained cleanup owners, catalog fencing, old headers,
detached history with the original Writer factory and both local discovery
scopes. The public Catalog reflections match byte for byte against
`2546727c9`. The public launch signature also matches. Scoped Ruff and
mypy passed. The archived Catalog fixture probes produced 44 failures on
the unmodified baseline, including older source IDs, methods and custody
events. These archival expectations remain unresolved.

Coding removed 25 lines and added 10 for the Product bindings. AppHost
added 48 lines and production source grew by 33. Hosted has 4,475 lines,
in-degree one and out-degree ten. The Coding graph has 110 edges. Coding
has 40,568 directory lines and 545 external lines, for 41,113 attributed
lines. This is 18,354 below fixed main and 26,113 above target. Full P1–P4,
remaining native platforms and final ownership review remain open.

### Base Plugin contribution selection

The existing Harness Session composition compiler now projects the selected
base contributions for checked-in publication, exact managed replay and
fenced Store selection. One projection determines owner ordering, the
platform-specific Tool pack, the sorted Tool names, and the persisted
contribution revision suffix. Coding supplies the contribution identifiers,
the Tool profile and the four selection flags. Public prepare and compile
entries retain their original signatures.
[Harness base selection](../../../../src/loushang/harness/session/product_composition_assembly.py)
[Coding base profile](../../../../src/loushang/coding/composition/base_plugin.py)

The same 16 non-live Linux cases passed on `ba5f94bb5` and `9ddec37c3`.
They cover publication, managed disable and replay, selected Store state,
Session reopen, refusal of changed storage and cleanup after failed
publication. After the typed port correction in `bde34b344`, eleven
focused cases passed again. Scoped Ruff and mypy passed. The before and
final probe output matches for all 16 flag combinations on three simulated
host environments and four entry signatures.

Coding removed 34 lines and added 12 for the Product binding. Harness
added 25 net lines, for a system increase of three. Composition has 4,678
lines, with in-degree 12 and out-degree 14. The internal Coding graph
has 110 edges. The Coding total is 41,091 attributed lines, including
40,546 directory lines and 545 external lines. This is 18,376 below fixed
main and 26,091 above target. Native platform and full P1–P4 acceptance
remain open.

### One admitted Package selection for Catalog startup

Ordinary and resumed Session startup use the same Harness Package selection
for managed legacy preparation and the fenced Store projection. The
selection retains the exact admitted base Plugin ID, supplied materializer,
supplied Catalog and legacy disable evidence. Session startup decides whether
to prepare a managed lifecycle or bind the fenced projection. When it
captures the Store manifest, the same owner supplies that manifest's
installation key to the existing compiler. Coding supplies the compilation
and Capability profile ports. The separate Coding fenced route binder,
repeated route flags and installation-key forwarding function have exited.
[Harness Session startup](../../../../src/loushang/harness/session/bootstrap_construction.py)
[Coding startup ports](../../../../src/loushang/coding/composition/bootstrap.py)

The same ten non-live Linux cases passed before and after `f5e9d258c`.
They cover legacy argument and evidence order, constructor and evidence
failure cleanup, the shared native lease for base and Capability Plugins,
historical Session reopen with the same selected revision, removed or
disabled base, external data admission with a disabled base, and strict
Hosted rejection. The existing durable fence architecture assertion
also passed. All eight public signature declarations in Coding bootstrap
match the baseline. Scoped Ruff and mypy passed.

Coding removed 85 lines and added 41, for a net reduction of 44. Harness
added 46 net lines and production source grew by two overall. Composition
has 4,634 lines, with in-degree 12 and out-degree 14. Coding has 110 internal
edges, 40,502 directory lines and 545 external lines, for 41,047 attributed
lines. This is 18,420 below fixed main and 26,047 above target. Native
platform and full P1–P4 acceptance remain open.

### Plugin RPC workspace scope and historical import retirement

The existing Harness RPC routing component now binds the Session workspace
witness and all five management routes to one scope. Snapshot, preview,
explanation, Desired State and Package repair use its original directory
guard. Coding supplies the witness identity and the concrete Product
factories. The JSONL host uses the canonical Coding profile and the shared
route implementations.
[Harness RPC routing](../../../../src/loushang/harness/host/rpc/routing.py)
[Coding RPC profile](../../../../src/loushang/coding/plugin_manager/rpc_scope.py)

The migration removed the historical import
`loushang.coding.plugin_management_rpc_scope` and the five Coding method
forwarders. Current source and tests import
`loushang.coding.plugin_manager.rpc_scope` directly. A clean Python process
rejects the retired import before and after resolving the canonical one.
The canonical scope resolves all five operations to Harness. Its inherited
return annotations are generic, with the concrete Product types specified
by the Coding subclass.

The same 19 non-live Linux cases passed before the migration and after
`2b5f30c21`, covering cross-transport Desired State, pending repair,
workspace replacement refusal and all five RPC command contracts. A
separate controlled comparison on the initial route transfer matched 155
observations over 40 calls, including witness revocation and rebinding.
Scoped Ruff and mypy passed.

Coding removed 40 lines and added 23. Harness added 55 net lines, and the
system added 38 lines overall. Coding has 40,485 directory lines and 545
external lines, for 41,030 attributed lines. This is 18,437 below fixed
main and 26,030 above target. Plugin Manager has 1,652 lines, with
in-degree five and out-degree five. Native platform and full P1–P4
acceptance remain open.

### Retired POSIX Worker history forwarding entries

Coding removed the three forwarding modules for Worker V2 preparation,
Package GC references and no-effect closure, along with their historical
root imports. None had a production caller at `962a74703`. The five
preparation bindings were the same bound methods of the existing Product
History owner. The GC entries were direct aliases of the two existing
Harness references. The no-effect test now selects the same Coding
Product ID at the Harness predicate that the live history and recovery
owners already use. No Session, CLI or SDK command route has changed.
[Product history commands](../../../../src/loushang/harness/package_product/_linux_worker_history.py)
[Remaining Worker ownership](c07-worker-current-dispositions.md)

All 19 current behavior cases passed on both sides, including interrupted
preparation and rollback, exact-byte refusal, history publication and
recovery. Five additional checks passed on the final source, covering the
GC join, the Product no-effect restriction, the original preparation
wire bytes and two architecture inventories. Both architecture inventories
failed at baseline on stale dependency entries. The archived wire fixture
also had a baseline collection failure because it named the preparation
type's earlier retired serialization path. The fixture now resolves the
already-deployed record identity and retains its expected wire bytes.
Clean-process import inspection confirms all six forwarding paths are
gone and the original command owner and preparation record resolve.

Coding and the system both lost 79 physical lines. Package has 13,495
lines, with in-degree 12 and out-degree seven. Coding has 110 internal
edges, 40,406 directory lines and 545 external lines, for 40,951 attributed
lines. This is 18,516 below fixed main and 25,951 above target. Native
platform and full P1–P4 acceptance remain open.

### Retired Windows Worker history and crash forwarding entries

Coding removed four test-only modules and their historical root imports.
The tests now call the same existing Windows Product recovery program for
Supervisor and C5 settlement, the existing History command owner for
publishing and reading the six stream bases, and the existing persisted
History owner for cutover review. The same typed cutover record is passed to
review. The retired modules defined no persistent record classes.
[Windows crash owner](../../../../src/loushang/harness/package_product/_windows_worker_recovery.py)
[Windows history owner](../../../../src/loushang/harness/package_product/_windows_worker_history.py)
[Worker dispositions](c07-worker-current-dispositions.md)

The seven controlled Linux behavioral cases and two existing architecture
checks matched before and after `0dda448ae`. Three native Windows cases
collected and remained skipped on Linux. Controlled tests cover Supervisor
settlement and retries, lock ordering, history joins, and exact source
revalidation during cutover review. A separate forwarding comparison
matched the owner, arguments and result for all five former entry calls.
All eight retired import paths fail in a clean process. Scoped Ruff passed.

Coding and system production source both decreased by 129 physical lines.
Package has 13,366 lines with in-degree 12 and out-degree seven. Coding
has 110 internal edges, 40,277 directory lines and 545 external lines,
for 40,822 attributed lines. This is 18,645 below fixed main and
25,822 above target. Full P1–P4 and native acceptance remain open.

### Retired Arch private-data forwarding entries

The Linux deletion preview now has regression coverage through the existing
Coding SDK and its Harness read lease. The snapshot checks use the existing
Installation roots and snapshot codec. Windows recovery and archive probes
call the existing expiry transaction and archive IO. Coding removed the old
preview class, archive capture function, and expiry recovery forwarding
module, including its historical root import. The SDK and CLI retain their
original entries. The target and archive snapshot records retain their
qualified identities, signatures and fields.
[Read custody](../../../../src/loushang/harness/package_product/_private_data_custody.py)
[Windows expiry recovery](../../../../src/loushang/harness/plugin_management/_private_data_expiry_windows.py)

The 32 cases for the affected entries passed on the baseline and on the
candidate. Forty focused cases passed on the candidate, including missing
read locks and the controlled Windows CLI. The broad CLI sweep was stopped
after the baseline cases. Scoped Ruff passed. A clean process verifies the
removed imports and symbols and matches the retained record declarations.

Coding and system production source both decreased by 108 physical lines in
`52ab1f95d`. Harness added zero lines. Package has 13,258 lines with in-degree
12 and out-degree seven. Coding has 110 internal edges and
40,169 directory lines and 545 external lines, for 40,714 attributed lines.
This is 18,753 below fixed main and 25,714 above target. Full P1–P4 acceptance
and native Windows execution remain open.

### Hosted Resume and Linux Worker history forwarding retirement

Hosted foreground startup already selects the canonical read-first Catalog
for owned transcripts. The detached-Resume regression now instantiates that
same Catalog. It checks that opening history leaves the Writer closed, that
activation receives the original Writer factory, and that a subsequent
Writer update invalidates the former display. The old forwarding Catalog
and the local history-deletion override have exited. The canonical Catalog
still owns the lock, admission and transcript deletion.
[Hosted selection](../../../../src/loushang/coding/hosted/bootstrap.py)
[Canonical Catalog](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)

The Linux history checks call the existing Harness command object for
seal, preflight, commit and retirement. Coding keeps the configured
history profile and record contracts. Three forwarding modules and their
historical root imports have exited. The removed modules contained no
persisted record codecs. Exception classes now resolve from the surviving
preflight module, so pickle references to their retired modules are also
retired.
[Linux history commands](../../../../src/loushang/harness/package_product/_linux_worker_history.py)

The same 20 Hosted and 31 Linux Worker regression cases passed before and
after. The two Worker skips matched the baseline. The extended run had 332
passing cases and two archived publication mismatches. Both mismatches
reproduced with the same output on fixed pre-change source because the fixture
names the older preparation-intent module. The existing ownership checks,
scoped Ruff and the removed-import inspection passed. After restoring
the helper imports used by the archived history proof and recovery probes,
all twelve affected archival cases passed.

Coding and system production source both decreased by 151 physical lines
across `80b1a50c1` and `100072657`. Harness and AppHost added zero lines.
Package is 13,186 lines with in-degree 12 and out-degree seven. Hosted is
4,396 lines with in-degree one and out-degree ten. Coding has 110 internal
edges and 40,018 directory lines plus 545 external lines, for 40,563
attributed lines. This is 18,904 below fixed main and 25,563 above target.
Full P1–P4 acceptance and native-platform execution remain open.

### Windows Worker stage retirement command family

The Windows Worker recovery inventory now obtains one retirement proof
family from the existing Harness retirement commands. The complete,
partial, crash and settled-unlaunched paths share the same Product
binding. The crash review and automatic crash recovery use the same crash
command as the inventory. The original command implementations own
admission, historical proof checks, pinned handles, deletion and retry.
Coding supplies the review schemas, receipt type and error policy.
[Harness recovery inventory](../../../../src/loushang/harness/package_product/_windows_worker_recovery.py)
[Harness retirement commands](../../../../src/loushang/harness/package_product/_windows_worker_retirement.py)
[Coding retirement profile](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py)

The three special retirement forwarding modules and their historical root
imports have exited. The two special error classes now resolve from the
remaining retirement module. The archived fixture changes only those
qualified names. Runtime identity checks confirm the four commands share
the original receipt type and that both crash consumers reach the same
command. The original on-disk review and receipt formats remain in use.

The same 114 cases pass before and after the change, including the
controlled native-IO traces, persisted retirement proof, uncertain delete
acknowledgement and recovery admission. Four Windows-native cases collect
and skip on Linux. Scoped Ruff, mypy and the two existing architecture
checks pass.

Coding removed 123 production lines and added 44. Harness removed seven
net lines. No new compatibility adapters were added. The system net change
was minus 86 lines in `27233badb`. Package has 13,107 lines, in-degree 12
and out-degree seven. Coding has 110 internal edges and 39,939 directory
lines plus 545 external lines, for 40,484 attributed lines. This is
18,983 below fixed main and 25,484 above the target. Full P1–P4 acceptance
remains open.

### Bound Windows target preview and fenced Package CLI routes

The existing Harness target reader now binds the Windows Product before
resolving Installation paths and then holds the same offline read fence.
The production deletion confirmation plan uses that reader directly.
Coding supplies the Arch shape, bound root inspection, input limits and
snapshot schema. The old Coding preview class has exited. The native
regressions call the bound target reader directly.
[Harness target reader](../../../../src/loushang/harness/package_product/_private_data_custody.py)
[Coding Arch target profile](../../../../src/loushang/harness/package_product/_coding_windows_private_target.py)

The fenced Coding CLI passes one unchanged Product profile to the Harness
install, update and removal routes. The old forwarding functions, their
output and operation-ID aliases, and the historical root module import
have exited. The active CLI flags, operation inputs and record codecs
continue to use the existing owner.
[Harness CLI routes](../../../../src/loushang/harness/cli/package_lifecycle.py)
[Coding CLI route profile](../../../../src/loushang/coding/cli/application.py)

All 108 controlled preview and archive cases and both real CLI regressions
pass before and after these changes. A separate six-case comparison matches
the plan, snapshot, error and fence release traces for accepted targets,
foreign Installation or Product inputs, and read failure. The three native
Windows cases collect and skip on Linux. Scoped Ruff, mypy and the
removed-import check pass.

Coding removed 87 production lines and added two. Harness source is net
zero and the system is down 85 lines across `2102cd62d` and `c3ff8f720`.
No compatibility adapter was added. Package has 13,022 lines, in-degree 12
and out-degree seven. The Coding graph has 110 internal edges. Coding has
39,854 directory lines and 545 externally attributed lines, for 40,399
attributed lines. This is 19,068 below fixed main and 25,399 above target.
Full P1–P4 acceptance remains open.

### Deferred Worker graph preparation inputs

The ordinary Session startup still selects platform-specific Worker
policy and receipt inputs. The existing Harness Session graph input
owner now retains those inputs directly and calls the bound deferred
preparation after admitting the graph. Linux and Windows use the same
pending input type. Windows still checks C5 recovery before native
preparation. Coding retains the error policy, platform preparation
function and nominal receipt, Launch and Resume inputs. The two Coding
pending host classes and the unused ordinary bootstrap re-exports have
exited. The ordinary bootstrap entry and native journal formats remain.
[Harness graph input owner](../../../../src/loushang/harness/session/_worker_provider.py)
[Coding Worker startup](../../../../src/loushang/coding/package/product_worker_session_composition.py)

The same nine test cases pass before and after. They cover Worker graph
handoff, cancellation, native failure cleanup, an actual selected Wheel
transaction, refusal before transcript materialization, and the existing
architecture boundaries. The native Windows case remains skipped.
Twelve controlled cases match the original deferred inputs, return
values, faults and platform recovery ordering. Scoped Ruff, mypy and
signature inspection pass.

Coding removed 91 production lines and added 12. Harness removed four
net lines, for a system net reduction of 83 in `8cb01eead`. No compatibility
adapter was added. Package has 12,943 lines, in-degree 12 and out-degree
seven. Coding has 110 internal edges and 39,775 directory
lines and 545 external lines, for 40,320 attributed lines. This is 19,147
below fixed main and 25,320 above target. Full P1–P4 acceptance remains open.

### Worker native release and reserved settlement command retirement

The Linux installed release reader and the release review, install and
repair regressions now use the same Harness custody object and Coding
release configuration. The old native-install module previously cloned that
configuration with an equivalent installed-version lookup. Windows native
reservation acceptance now calls the Harness no-effect settlement command
directly. It supplies the same reserved review class, Product inspection
owner and error policy. The reserved settlement exception now lives with
the Coding review. Both forwarding modules and both historical root
imports have exited. Release manifests, receipts and provisioning records
continue to use the original formats.
[Linux release custody](../../../../src/loushang/harness/package_product/_linux_worker_native_release.py)
[Windows reservation settlement](../../../../src/loushang/harness/package_product/_windows_worker_recovery.py)

Before and after, the same 131 cases pass, including the archived Linux
release traces and the Windows reservation record checks. Seven controlled
Windows command comparisons also match the review, offline lock, pinned
root, refusal and compare-and-swap traces. The existing architecture
checks, scoped Ruff and mypy pass. The Windows-native retirement route
collects and skips on Linux.

Coding removed 95 production lines and added five. Harness added zero,
and the system is down 90 lines in `f2428d78a`. No compatibility adapter
was added. Package has 12,853 lines, in-degree 12 and out-degree seven.
Coding has 110 internal edges and 39,685 directory lines plus 545 external
lines, for 40,230 attributed lines. This is 19,237 below fixed main and
25,230 above target. Full P1–P4 acceptance remains open.

### Hosted Session default Product runtime selection

AppHost now calls the admitted Product runtime selector directly for a
writable Hosted Session. The existing Writer construction owner supplies
the settings from the opened workspace services, before resolving the model
and publishing the Session. Explicit factories use the same existing
admission and failure paths. Coding keeps the Session type, runtime profile
and its selected Product policy.
[AppHost candidate construction](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)
[Coding Hosted binding](../../../../src/loushang/coding/hosted/session.py)

The legacy managed child fixture now uses the existing AppHost launch
admission directly. The macOS continuity fixture uses the existing
AppHost receipt-import operation. The two Coding forwarding entries have
exited, including the former `create_coding_managed_launch` export.
The managed launch type is imported from AppHost and the attempt
constructor from Coding Hosted product bootstrap. The historical
`loushang.coding.managed_bootstrap` module alias has been retired. Pickles
that reference the retired module no longer load. New launch values
use the AppHost type identity.
Existing wire formats, stores and receipt formats continue to use their
original owners.
[AppHost launch and receipt import](../../../../src/loushang/apphost/local_application.py)

The same 27 regression cases passed at `dc20f3d35` and `f7c7b0c0b`.
They cover the writable Session, invalid Product selection, retained
cleanup after construction failure, managed startup and reconnect, and
receipt import followed by restart in the controlled test environment.
The receipt test used the existing private workspace fixture in both
revisions because the registry rejects the group-writable workspace
ancestor on this machine. Public Hosted Session factory signatures match.

One Linux detached legacy child case also passed in both revisions using a
temporary private workspace and a 75-second listener timeout for local
diagnosis. With the original 15-second listener timeout, both runs timed
out before the child connected. The checked-in timeout is unchanged.
The receipt test does not exercise native macOS launchd.

Coding removed 54 production lines and added two. AppHost added five net
lines, Harness source was net zero and the system is down 47 lines in
`f7c7b0c0b`. No compatibility adapter was added. Hosted has 4,344 lines,
with in-degree one and out-degree ten. Coding has 110 internal edges
and 39,633 directory lines plus 545 external lines, for 40,178 attributed
lines. This is 19,289 below fixed main and 25,178 above target.
Full P1–P4 acceptance remains open.

### Configured Continuity Plugin startup custody

The Coding CLI and TUI still call the configured Continuity entry. That
entry passes the existing Plugin management startup owner to Harness.
Harness claims and releases the process registration on the original
branches, reconciles compatibility before reading the selection again,
and carries the same workspace layout into Package materializer and
security journal construction. The existing installed lifecycle takes
over before asynchronous recovery and publication. Coding supplies its
workspace layout type, materializer type, approval policy, and error codes.
[Harness startup and installed lifecycle](../../../../src/loushang/harness/session/plugin_lifecycle/_continuity_installed_plugins.py)
[Coding configured entry](../../../../src/loushang/coding/composition/continuity.py)

The Coding startup hold and release forwards, default materializer and
lifecycle wrappers, and obsolete directory preparation wrappers have
exited. The configured entry and retry signatures, historical module
identity, and durable record schemas are preserved.

The same 44 targeted cases passed in `4103a8a7b` and `ae3f0fb4c`.
They cover registration before compatibility and materialization, fenced
refusal, recovery after failed startup, configured Plugin restart and
tombstone replay, CLI Resume cleanup, and cancellation during Plugin
binding. Scoped Ruff and mypy passed. This is Linux evidence.

Coding removed 89 production lines and added seven. Harness removed 45
and added 43. No compatibility adapter was added. The system is down 84
lines in `ae3f0fb4c`. Composition has 4,567 lines and degrees 12 in and
14 out. Plugin management has 1,637 lines and degrees five in and five
out. Both degree pairs match the baseline with all import classes included.
Coding now has 39,551 directory lines plus 545
externally attributed lines, for 40,096 attributed lines. This is 19,371
below fixed main and 25,096 above target. Full P1–P4 acceptance remains open.

### Hosted Transcript candidate transfer

Ordinary and managed directories now construct the same AppHost candidate
for writable and detached history opens. AppHost owns claim, borrowed
open, and the existing cleanup transitions. Both detached source checks
use the Harness canonical revision reader. Coding supplies the exact
Product binding types, error type, byte budget, and compatibility identity.
Its private candidate, claim, borrowed-open types and revision wrapper
have exited. Public Product binding types, transcript identity formats,
and historical module routes are preserved.
[AppHost candidate and history transfer](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)
[Coding catalog binding](../../../../src/loushang/coding/hosted/catalog.py)

All 58 ordinary, owned, and managed catalog regressions passed before
and after. Across the 132 selected checks, the final outcome is 87 passed
and the same 45 pre-existing failures in the archived probes and G11
inventory. The two probe expectations affected by intentional private
class moves were checked again against the original value fixtures.
A separate direct comparison matched 31 value observations and six ordered
ownership traces at the current baseline. Trace comparison used the existing
source normalization and paired the created IDs for the equivalent
temporary workspace inputs. Scoped Ruff and mypy passed. Runtime evidence
is from Linux.

Coding removed 51 production lines and added 13. AppHost added nine net
lines. Harness production and compatibility adapter cost were net zero.
The system is down 29 lines in `e2fb34b73`. Hosted has 4,306 lines and
degrees one in and ten out. All Python import classes collapsed to the 27
Coding groups give 110 internal edges. The Coding directory has 39,513
physical Python lines plus 545 externally attributed lines, for 40,058.
That is 19,409 below fixed main and 25,058 above target. Full P1–P4
acceptance remains open.

### Fenced Package and Plugin management entry points

The Coding CLI, command and read SDKs, Package lifecycle routes, and
operation explanation bind the existing fenced Product application directly.
Harness binds its scoped command and query ports under the caller's
workspace guard. For CLI Desired State recovery it resolves the workspace
layout, checks the fence, and replays only the original CLI authority.
Coding still supplies its scope, actor, policy, and backup retention reader.
[Harness management entry](../../../../src/loushang/harness/cli/plugin_management.py)
[Coding CLI identity and repair binding](../../../../src/loushang/harness/cli/_coding_plugin_management.py)
[Fenced Product application](../../../../src/loushang/harness/package_product/_application_runtime.py)

Seven old forwards for management-port construction, operation explanation,
handoff and Desired evidence, and CLI repair have exited. The existing
fence callable remains available from both historical module routes for
stored Python references. CLI options, public SDK client entry points and
persisted Package and Plugin records still use their existing formats.

The same 13 targeted cases passed before and after on Linux, including
cross-entry Desired State commands, interrupted repair, workspace
replacement, read-only operation listing, and backup retention and
tampering. Ruff, mypy, public entry signature comparison, and a pickle
round trip for the retained fence callable passed.

Coding removed 187 production lines and added 21. Harness added six net
lines, with no new compatibility adapter. The system is down 160 lines in
`1b553333a`. Package has 12,712 lines, in-degree 12 and out-degree seven.
Coding has 39,347 directory lines plus 545 attributed outside the directory,
for 39,892, which is 19,575 below fixed main and 24,892 above target. The
27 Coding groups still have 110 internal import edges. Full P1–P4 acceptance
remains open.

### Direct Session Product factory ownership

The existing fenced Product selection now constructs the one-Session
selection, transfers the factory with its owner, and settles either owner
when startup refuses it. Ordinary direct startup and Hosted fallback call
that operation through the existing Writer guard. Detached Resume uses it
only when there is no admitted application selection; when an application
selection exists, Resume borrows its factory. Worker admission still requires
its original application owner on the Resume route. Coding supplies the
nominal factory type, platform selection, and session settings. The old
private Coding selection method and separate shared transfer step have
exited.
[Harness factory selection](../../../../src/loushang/harness/package_product/_application_runtime.py)
[Coding Writer admission](../../../../src/loushang/coding/composition/bootstrap.py)

The same 13 targeted cases passed before and after on Linux, covering
ordinary startup, Hosted legacy settings and retryable cleanup, and
Resume success, application-owner revocation and cancellation. Eight
controlled traces match factory selection, lease transfer, legacy close,
failure cleanup order and the original error notes. Scoped Ruff and mypy
passed. There is no new native Windows evidence.

Coding removed 23 lines and added six. Harness added six net lines and no
compatibility adapter was added. The system is down 11 lines in
`e11a64129`. Composition has 4,547 lines, in-degree 12 and out-degree 14.
Package has 12,715 lines, in-degree 12 and out-degree seven. The Coding
directory has 39,330 physical Python lines plus 545 externally attributed
lines, for 39,875. That is 19,592 below fixed main and 24,875 above target.
There are 110 internal component import edges. Full P1–P4 acceptance
remains open.

### Session Catalog startup selection

Session startup construction binds Catalog preparation to the admitted
Package selection and its Worker. The same Harness custody supplies the
already prepared built-in, capability, legacy Catalog, and fenced Product
assemblies during the workspace handoff. Coding passes product selection
and Profile inputs directly. The two startup binding wrappers and four
Coding callbacks for reading prepared state have exited.
[Harness Session startup construction](../../../../src/loushang/harness/session/bootstrap_construction.py)
[Coding startup inputs](../../../../src/loushang/coding/composition/bootstrap.py)

The same 11 Linux cases passed on the frozen baseline and migrated
implementation, covering resource policy refusal, Plugin failure cleanup,
Catalog publication, owner commit rollback, handoff ordering, and resumed
continuation. The frozen baseline's fenced evidence case used its own
editable installation to validate distribution origin. Scoped Ruff and
mypy passed.

In `470924642`, Coding removed 36 production Python lines and added 34.
Harness added five net lines, for a system increase of three. The change
added no compatibility adapter. Composition has 4,545 lines, with in-degree
12 and out-degree 14. The 27 Coding groups retain 110 internal import
edges. Coding has 39,328 directory lines and 545 attributed outside it,
for 39,873 lines. This is 19,594 below fixed main and 24,873 above target.
Full P1–P4 acceptance, native platform evidence, and the final attribution
audit remain open.

### Goal planning response evidence

The calculator, repository and interactive Session planning policies now
construct the existing HarnessWork PlanningWork directly. It captures the
reply from the original Session, writes its bytes, and publishes the report
through the existing evidence codec. Live and cold replay use the same
configured response proof and provider-attempt limit. Coding supplies the
parser, error vocabulary, artifact writer and evidence codec. Its planning
executor subclass, live replay method and two proof wrappers have exited.
The previous private helper call signatures remain available through bound
methods and a configured constructor.
[HarnessWork capture and replay](../../../../src/loushang/harnesswork/integrations/planning.py)
[Coding planning profile](../../../../src/loushang/coding/adapters/_goal_planning_shared.py)

The primary Linux suite matched case by case, with 82 passes and one
host-runtime verifier skip on each revision. It covered planning admission
and cancellation, rejected and interrupted replies, retained original
response proof, and repository retry and historical replay.
The same five interactive Goal cases passed on Linux before and after,
covering actual tool execution, review, cancellation and parent Session
retention. Scoped Ruff and mypy passed. Two existing architecture checks passed.
The core runtime import check still reports eight violations on both the
frozen baseline and migrated source. All new imports target the standard
library or allowed Harness and HarnessWork layers.

In `1f8af516a`, Coding removed 61 production Python lines and added 15,
including the retained helper bindings. HarnessWork added 52 net lines.
The system gained six lines. Adapters now has 1,967 lines with in-degree
four and out-degree four. Coding has 39,282 directory lines and 545 more
attributed outside the directory, for 39,827, which is 19,640 below fixed
main and 24,827 above target. The 27 Coding groups still have 110 internal
edges. Full P1–P4 acceptance and the final attribution audit remain open.

### Fenced Package repair operator entry points

The synchronous Coding SDK now delegates to the existing Harness fenced
repair client for its event-loop boundary and operation lifetime. CLI and
TUI send the workspace and admitted action directly to the shared operator,
which opens the existing workspace-bound client after parsing. RPC uses
the shared asynchronous client binding directly. Coding supplies its
workspace layout, Product runtime opener, exact result type and SDK
signatures. The Coding terminal wrapper and its historical private import
alias have exited.
[Harness operator](../../../../src/loushang/harness/cli/package_lifecycle.py)
[Harness fenced repair client](../../../../src/loushang/harness/package_product/_application_runtime.py)
[Coding SDK binding](../../../../src/loushang/harness/package_product/_coding_product_state.py)

The same 22 Linux cases passed before and after. Existing recovery cases
covered interruption after Desired publication, exact-operation rejection,
start-up recovery, SDK, CLI and RPC settlement, and RPC workspace retargeting.
The TUI case dispatches through the production controller and verifies the
same settlement evidence. No new native platform route was tested.
The documented SDK module path, open function, client and result
constructors, and synchronous and asynchronous methods matched the
frozen baseline signatures. The final SDK revision passed all four
workspace and cleanup cases. Scoped Ruff and mypy passed.

Across `f69fa0c8c` and `d7cab6a33`, Coding removed 57 production
Python lines and added 20. Harness added 12 net lines, for a system
reduction of 25. The five-line concrete synchronous SDK method delegates
to Harness and retains the public signature. Package has 12,673 lines,
in-degree 12 and out-degree seven. Coding has 39,245 directory lines and
545 attributed outside the directory, for 39,790, which is 19,677 below
fixed main and 24,790 above target. There are 110 internal Coding edges.
Full P1–P4 acceptance and final attribution review remain open.

### Worker Resume C5 settlement from the admitted intent

Embedded Resume checks the original Worker C5 settlement through Harness.
The existing settlement binding receives the admitted native-effect intent
and locates its exact Worker obligation before checking the original
coordinator. Coding supplies exact v2 admission and preserves the Product
recovery error mapping. The old Coding owner-record, enrollment, and seal
forwards had only test callers. The tests now invoke the same coordinator
operations used by the POSIX and Windows Worker preparation routes.
[Harness Worker C5 settlement](../../../../src/loushang/harness/worker/product_activation.py)
[Harness Worker Resume settlement binding](../../../../src/loushang/harness/session/_worker_provider.py)

The same 38 Linux cases passed at the frozen baseline `3e211f682` and
after the change. They cover exact C5 membership, parent mismatch,
lost durable acknowledgements, no-effect and published settlement,
embedded Resume and canonical continuation across cancellation and
retriable cleanup. Scoped Ruff and mypy passed. The Windows-native
Worker route still requires platform evidence.

In `add138154`, Coding removed 52 production Python lines and added two.
Harness gained one net line, for a system reduction of 49. No compatibility
adapter was added. Package has 12,623 lines, in-degree 12 and out-degree
seven. Coding has 39,195 directory lines and 545 attributed outside the
directory, for 39,740, which is 19,727 below fixed main and 24,740 above
target. The 27 Coding groups retain 110 internal edges. Full P1–P4
acceptance and the final attribution review remain open.

### Hosted Resume activation input custody

AppHost's existing deferred Session binding now retains the admission-time
workspace policy, user-choice eligibility, model transport, output capture
factory and Product selection. It combines those inputs with its existing
approval owner and resource view when it publishes the original Session
after the first committed Resume input. It loads workspace model previews
through the existing Harness model resolver. Coding supplies its
continuation, Plugin-selection and presentation recipes. Its duplicate
activation input forwarding, live-presentation closure and thin model
loader have exited. Constructor and activation signatures match the
baseline. Scoped Ruff and mypy passed.
[AppHost deferred binding](../../../../src/loushang/apphost/integrations/session_control.py)
[Coding Resume profile](../../../../src/loushang/coding/hosted/resume.py)

The same 26 targeted cases passed at `01e3e56d2` and after the change.
They cover first-input activation without replay, detached history and
Writer transfer, scoped rejection, model preview, and managed reconnect.
Runtime evidence is from Linux, including controlled cross-platform
selection. No new native platform evidence was collected.

In `12ae798b7`, Coding removed 24 production Python lines and added
five. AppHost gained 15 net lines, for a system reduction of four. No
compatibility adapter was added. Hosted has 4,287 lines, in-degree one and
out-degree ten. Coding has 39,176 directory lines plus 545 attributed
externally, for 39,721. That is 19,746 below fixed main and 24,721 above
target. The 27 Coding groups retain 110 internal edges. Full P1–P4
acceptance and the final attribution review remain open.

### Continuity portable import and native history authority

The Harness staged Session bridge now validates the Product byte limit and
serves the portable activation entry itself. It uses the existing private
staging and prepared activation lifetime. Coding supplies its limit,
staging label and settlement label. The existing indexed Session provider
also selects the exact native provider in the bound composition before
resolving a current history reference. The Coding history entry delegates
that selection directly.

The same 37 Linux cases passed at `1a116c1db` and after the change.
The one environment-dependent case skipped on both revisions because
secure directory-relative staging is available. The explicit bootstrap
refusal with that capability disabled passed. Existing controlled probes
matched the frozen handoff observations for success, cancellation, failed
preparation and retryable cleanup. Public constructor, prepare and history
signatures matched, as did four invalid constructor limit observations.
Scoped Ruff and mypy passed.
[Harness Continuity Session bridge](../../../../src/loushang/harness/session/_continuity_index.py)
[Coding Continuity profile](../../../../src/loushang/coding/composition/continuity.py)

In `cc3b158b5`, Coding removed 38 production Python lines and added eight.
Harness gained 35 net lines, for five more lines system-wide. There is no
added compatibility adapter. Session has 1,849 lines, in-degree nine and
out-degree ten. Coding has 39,146 directory lines and 545 attributed
elsewhere, for 39,691. This is 19,776 below fixed main and 24,691 above
the target. The 27 Coding groups retain 110 internal edges. Full P1–P4
acceptance and final attribution remain open.

### Windows Worker backend release owner across operator and Session routes

The Windows operator now gives the existing Harness CLI one installed
backend owner for both release review and installation. That owner uses the
same material inspection exercised by installation. The Harness receipt
and opt-in owners use the same installed-source reader, and the crash
recovery profile binds its read directly. Coding supplies the concrete
backend, review, error and approval types. The existing public SDK
functions and persisted record types remain available.
[Installed backend owner](../../../../src/loushang/harness/package_product/_windows_worker_backend_release.py)
[Windows operator](../../../../src/loushang/harness/cli/worker_candidate.py)
[Coding Product binding](../../../../src/loushang/coding/cli/package_worker_windows_candidate.py)

The same 217 cases passed on the frozen baseline and migrated sources,
including both newly added CLI cases for exact and stale installation
review. One native Windows case skipped in both runs. The 67 cases from
the older archived fixture reported the same existing failures on both
revisions. Direct comparison against the current baseline matched all
80 backend custody observations and 16 API and value observations without
updating that archive. Scoped Ruff and mypy passed. Runtime evidence came
from controlled Windows ports on Linux.

Commit `046e812bb` removed 21 Coding production Python lines and added
seven. Harness removed nine net lines, for a system reduction of 23.
No compatibility adapter was added. Package has 12,613 lines, in-degree
12 and out-degree seven. CLI has 2,714 lines, in-degree two and out-degree
16. Coding has 39,132 directory lines and 545 attributed elsewhere, for
39,677. This is 19,790 below fixed main and 24,677 above target. The graph
retains 110 internal Coding edges. Full P1–P4 acceptance and final
attribution remain open.

### Resume Plan proof shared by the cache and original Writer

The existing Harness Session planner now performs owner-input comparison
for both cached Plans and Writer acquisition. Transcript takes the same
typed proof, validates the original inputs, reads the exact selected
history within the Product budget, and reconstructs the Plan before
acquiring the Writer. The original Transcript code still owns the Writer,
its locks, cleanup and acquisition-time history recheck. Coding supplies
its Plan and input record types, history reader and budget, and historical
Header policy. The separate Coding Writer validation closures exited.
[Shared Session Plan proof](../../../../src/loushang/harness/session/_resume_continuation.py)
[Original Transcript Writer acquisition](../../../../src/loushang/harness/transcript/_resume_continuation.py)
[Coding Writer binding](../../../../src/loushang/coding/session/manager.py)

The same 32 Linux cases passed at `9c57ec5f4` and at the final
implementation. They exercise stale history, Resource edits and owner-input
changes, background cancellation and cleanup, legacy Writer identity and
Hosted handoff. The nine public Plan declarations and the Coding Writer
signature match the baseline. Scoped Ruff and mypy passed.

Across `d6a281a41` and `f6d9b1b22`, Coding removed 43 production
Python lines and added 13. Harness gained 51 net lines, for 21 more lines
system-wide. The increase includes the typed proof between Harness
Session and Transcript, through which both consumers use one set of
validation rules. No compatibility adapter was added. Coding has 39,102
directory lines and 545 attributed elsewhere, for 39,647, which is
19,820 below fixed main and 24,647 above target. The 27 Coding groups
retain 110 internal edges. Full P1–P4 acceptance and final attribution
remain open.

### Installed Product opening shared by Session and Package operators

At `a3c28a111`, the existing Harness Package bootstrap reads the deployed
runtime version and opens the fenced Product using the configured protocol
epoch. Ordinary Session selection, the interrupted fresh-startup check,
and the Coding operator binding all call this operation. The isolated
authoring workspace uses the same version reader when the caller leaves
the version unspecified. Coding supplies the distribution, concrete
application factory, and native candidate policy.
[Harness Package bootstrap](../../../../src/loushang/harness/package_product/_plugin_bootstrap.py)
[Coding operator binding](../../../../src/loushang/coding/package/product_runtime.py)

The installed-open probe matches the fixed baseline for the ordinary,
Linux Worker and Windows Worker options, version lookup and opener
failures, and admission refusal. It checks call order, forwarded options,
returned owner identity and the public Product open signature. Scoped
Ruff and mypy passed. The same 47 cases passed at the baseline and on the
committed implementation. They cover the offline GC operator, fenced
first use, refusal and recovery, repair API admission, Worker operator
selection, and authoring workspaces. The native Windows Worker operator
case skipped on Linux in both runs.

Coding removed nine production Python lines and added seven. Harness
removed 11 and added 24, for a combined increase of 11. The existing
Coding operator binding now calls the shared owner, and no compatibility
entry point was added. Package has 12,611 lines, in-degree 12 and
out-degree seven. Coding has 39,100 directory lines and 545 attributed
elsewhere, or 39,645 lines. This is 19,822 below the fixed main baseline
and 24,645 above the target. The graph retains 110 internal edges. Full
P1–P4 acceptance, native evidence and final attribution remain open.

### Plugin startup and Session lease ownership

At `989cb2e87`, Coding binds the existing Session membership path resolver
directly to the Harness Package startup owner. Coding's local forwards for
the two lease tables, their two locks, the startup and Session lease
paths, and the managed Plugin Session-owner lock were removed. The
existing recovery, concurrency and cold-import tests access the owners
that use those locks and tables. The startup path namespaces and the
public lifecycle declarations have the same values and signatures.
[Package startup owner](../../../../src/loushang/harness/package_product/_legacy_runtime.py)
[Session lease owner](../../../../src/loushang/harness/session/plugin_lifecycle/_owner_lease.py)
[Coding lifecycle binding](../../../../src/loushang/harness/session/plugin_lifecycle/_coding_lifecycle.py)

The same ten lease cases passed at the baseline and on the implementation,
including last-owner release, concurrent replacement, unlock failure,
startup orphan proof and failed startup cleanup. The same seven SDK facade
cases passed on both revisions, including concurrent bootstrap, cold
imports and historical pickle identities. Scoped Ruff and mypy passed.

Coding removed 26 production Python lines and added one. Harness production
source was unchanged. The existing tests added four net lines to observe
the original owners. Composition has 4,542 lines, in-degree 12 and
out-degree 14. Plugin Manager has 1,609 lines, in-degree five and out-degree
five. The Coding directory has 39,075 lines and 545 attributed elsewhere,
or 39,620 attributed lines. This is 19,847 below fixed main and 24,620 above
target. The 110 internal edges, full P1–P4 acceptance and final attribution
carry forward.

### Hosted execution service binding for Prompt, Method and Goal

At `87498bd4f`, the three Coding Hosted profiles ask the existing AppService
execution binding to resolve the service instance identity and construct
the validated binding. Coding still supplies each execution port selector,
limits and the optional Method or Goal port. The independent generation
of instance identifiers in the three Product factories exited.
[AppService execution binding](../../../../src/loushang/appservice/execution_service.py)
[Coding Prompt binding](../../../../src/loushang/coding/hosted/execution.py)
[Coding Method binding](../../../../src/loushang/coding/hosted/method.py)
[Coding Goal binding](../../../../src/loushang/coding/hosted/goal.py)

Fifteen direct profile observations and the three public signatures match
the fixed pre-change results. The observations exercise caller-supplied,
implicit and invalid identities, limits and port admission. Eight Linux
Hosted behavior cases passed before and after. The existing G11 test had
one failing consumer inventory on the baseline. Updates to that check
acknowledge the prior AppHost catalog move and its current lazy execution
loaders. All eight cases in the existing G11 file now pass. Scoped Ruff
and mypy passed.
[G11 architecture check](../../../../tests/architecture/test_hosted_application_g11.py)

Coding removed 13 production lines and added nine. AppService added 18,
for a system production increase of 14. The existing architecture check
added ten net test lines. No compatibility entry point
was added. Hosted has 4,283 lines, in-degree one and out-degree ten.
Coding has 39,071 directory lines and 545 attributed elsewhere, or 39,616
attributed lines. The reduction from fixed main is 19,851, leaving 24,616
above target. The import graph retains 110 edges. Full P1–P4 acceptance
and final attribution remain open.

### CLI Runtime admission for embedded Resume

At `9be5c3422`, the Harness CLI Runtime coordinator selects the ordinary
Runtime, checks the original interactive Approval owner and the concrete
Runtime type, then calls the existing Session Resume configuration before
publishing discovery. The Runtime keeps lazy composition and Resource
inputs as before. Delegated Runtime creation bypasses this admission.
Coding supplies the concrete Runtime loader, composition resolver and
Product error text. The former Coding coordinator exited.
[CLI Runtime coordinator](../../../../src/loushang/harness/cli/application.py)
[Session Resume configuration](../../../../src/loushang/harness/session/agent_product_runtime.py)
[Coding CLI profile](../../../../src/loushang/coding/cli/application.py)

Thirteen targeted Linux cases had identical pass results at the frozen
baseline and in an isolated candidate import run. The loaded modules were
compared byte for byte against the candidate commit. These cases include
original Approval identity, owner and Root replacement, refusal after
view revocation, and delegated Runtime resource options. The separate
checkout passed the dormant Worker imports and cold entry checks. Its
historical CLI identity check reached the original subprocess timeout in
the grouped run and passed on the isolated rerun with the same timeout.
Scoped Ruff and mypy passed.

Coding removed 23 production lines and added 14. Harness removed three
and added 34, for a combined production increase of 22. No compatibility
entry point was added. CLI has 2,705 lines, in-degree two and out-degree
16. Coding totals 39,062 lines in the directory and 545 attributed
elsewhere, or 39,607 lines. The difference from fixed main is 19,860,
leaving 24,607 above target. The import graph retains 110 edges. Full
P1–P4 acceptance and final attribution remain open.

### One receipt hook for Session startup and Resume

At `e2328093e`, the Harness Session startup, Worker preflight and Resume
publication paths all use the existing receipt hook directly. Coding binds
the selected plan, catalog snapshot and current owners through that hook to
the shared composition evidence reader. The extra private Coding receipt
method was removed. The existing stale-receipt injection now patches the
hook called by publication.
[Harness Session receipt calls](../../../../src/loushang/harness/session/_resume_continuation.py)
[Shared composition evidence reader](../../../../src/loushang/harness/session/composition_evidence.py)
[Coding receipt binding](../../../../src/loushang/coding/session/agent_session.py)

Four Linux cases matched at `72bd2097a` and on the candidate. They cover
detached receipt reads without reading or writing history, concurrent
startup publication, committed evidence and rejection when the receipt
changes. Seven additional startup cases passed at `72bd2097a`. The
remaining on-demand LSP activation initially rejected the editable
installation from the original checkout. It passed in the candidate
worktree with offline editable metadata for that worktree. Scoped Ruff
and mypy passed. The Darwin test now calls the same receipt hook and awaits
native execution.

Coding removed ten production lines and added one. Harness and the other
production roots have no delta for this batch. Session has 1,820 lines,
in-degree nine and out-degree ten. Coding has 39,053 directory lines and
545 attributed elsewhere, or 39,598 lines. This is 19,869 below fixed main
and 24,598 above target. The graph retains 110 internal edges. Full P1–P4
acceptance and final attribution remain open.

### Base Tool and Command pack identity sources

At `624e8fe26`, the Base Tool owner derives the admitted identities from
the same Coding Workspace profile used to compile and stage the pack.
Workspace's existing Windows tool-name mapping now serves both the
profile and the admission list. The Base Command owner derives its
identities from the same standard Session catalog it registers. The
retained Base manifests still supply the exact declared identities that
admission compares against these catalogs. The duplicate Coding Tool and
Command identity lists exited.
[Base owner binding](../../../../src/loushang/coding/composition/base_owners.py)
[Workspace selection](../../../../src/loushang/harness/tools/workspace/selection.py)
[Session Command catalog](../../../../src/loushang/harness/session/commands/catalog.py)

The same 14 cases passed at `92612d080` and on the candidate. They cover
the shipped declaration, all four base owners, controlled Windows Tool
staging, suppressed Tool and prompt contributions, refusal of a hidden
base, and actual Product Session registration and startup handoff. A
separate probe matched all three pack identity lists against the
unchanged declaration and matched the Linux, macOS, Windows and other
platform selections. Scoped Ruff and mypy passed. Platform selection
and registration evidence was collected on Linux.

Coding removed 32 production lines and added 19. Harness removed four
and added five, for a system production reduction of 12. Composition has
4,528 lines with in-degree 12 and out-degree 14. Resources has 741 lines
with in-degree and out-degree five. Coding has 39,040 directory lines
and 545 attributed elsewhere, or 39,585 lines. This is 19,882 below
fixed main and 24,585 above target. The graph retains 110 internal
edges. Full P1–P4 acceptance and final attribution remain open.

### Required Base Plugin requests for published, managed and selected Store sources

At `4be09fb2b`, the existing Harness Base policy takes the Product composition
plan directly for all three sources. It selects the exact Base request and
requires a mandatory data-only Resource before each source proceeds at its
existing admission step. Coding supplies its plan type, reserved Plugin ID and
existing error contract. The private Coding type and request validators exited.
[Harness Base policy](../../../../src/loushang/harness/session/product_composition_assembly.py)
[Coding Base binding](../../../../src/loushang/coding/composition/base_plugin.py)

The same nine Linux cases passed at `a3dde0bb3` and after the switch. They cover
published manifest and owner admission, omitted contributions, refusal of an
unrequested Base, disabled managed state and its historical receipt, and
selected Store evidence through the fenced Session and diagnostic preview. A
separate comparison matched eleven refusal observations and all three public
signatures. It included optional or capability-shaped requests, invalid
inputs and competing errors. Scoped Ruff and mypy passed.

Coding removed 33 production lines and added 13. Harness removed eight and
added 31, for a system production increase of three lines. There is no new
compatibility entry point or persistent record. Composition has 4,508 lines
with in-degree 12 and out-degree 14. Coding has 39,020 directory lines and
545 attributed elsewhere, or 39,565 lines. This is 19,902 below fixed main
and 24,565 above target. The Coding graph retains the same 110 internal
edges. Full P1–P4 acceptance and final attribution remain open.

### Linux native Worker verification on the current startup owners

The existing Linux installed-Worker route at `e395443fe` ran seven
host-runtime cases. Six passed. These cover pinned Product disable and
update fencing, the first Hosted installed-Worker Session, pre-effect
registration crash recovery, and active V2 history recovery with and
without a pre-V2 history cutover during setup.

The ordinary public installed-Worker case completed its initial Session and
history/checkpoint phases. The independent crash-recovery child then reached
`session-created` and exceeded the existing 90-second deadline before
`runtime-prepared`. The interval includes preparation of the candidate Session
Graph, Worker preflight and startup evidence. The test did not reach its
ordinary crash, reclaim and prior-boot checks. This failure has not yet been
attributed to a specific change or wait. The earlier native success on
`bdf53f3d1` remains evidence for that source revision.

A single-case rerun is executing at `1c181b639` using the same non-live
selector, native configuration and deadline. Linux P1 acceptance remains
open.
[Installed Worker test and stage markers](../../../../tests/coding/test_package_worker_candidate_wheel.py)
[Session readiness and startup publication](../../../../src/loushang/harness/session/_resume_continuation.py)

### Goal creation and planning Profile selection

At `d7746d526`, the existing HarnessWork Session lifetime selects the default
or supplied planning Profile for opening and attaching a Goal. The lifetime
also selects the corresponding Work limit, metadata, and requirements before
creation, at the same points where it checks the durable command and selects
metadata for replay. Coding supplies its default policy factories, limits and
requirements and retains the original `CodingGoal.create` entry.
[Shared Goal Session lifetime](../../../../src/loushang/harnesswork/integrations/session_goal.py)
[Coding Goal profile](../../../../src/loushang/coding/adapters/goal.py)

Eleven Linux cases passed on both revisions, covering the existing public
signatures, bounded model planning, Repository Goal epoch and replay,
current Session attachment and hosted creation at the journal boundary.
Both runs skipped the existing case marked for host runtime. In a separate
probe, fixed Goal creation and repeat submission used the same retained
receipt and did not regenerate metadata. The captured durable requests
matched after normalizing the two execution-time blob timestamps. Scoped
Ruff and mypy passed.

Coding removed 40 production lines and added 22. HarnessWork removed 16 and
added 31, for a system production reduction of three lines. Adapters has
1,949 lines with in-degree four and out-degree four. Coding has 39,002
directory lines and 545 attributed elsewhere, or 39,547 lines. This is 19,920
below fixed main and 24,547 above target. The Coding graph retains the same
110 internal edges. Full P1–P4 acceptance and final attribution remain open.

### Standalone Plugin preview admission and workspace projection

At `fc49bb7a1`, the Harness CLI management dispatcher checks the standalone
preview options beside the discovery, explanation and repair checks. Its
preview operation binds the original workspace query, selects the Composition,
and publishes a guarded read-only document. Coding supplies the query factory,
Composition rules and existing error contract. Its private CLI preview
coordinator exited.
[Harness CLI dispatch and preview](../../../../src/loushang/harness/cli/application.py)
[Coding CLI product binding](../../../../src/loushang/coding/cli/application.py)

Sixteen Linux cases passed on both revisions. They cover combined-write
refusal, workspace replacement before and after client binding, the unfenced
read-only route, a fenced Session and its preview, default and explicit
Composition selection, and settings drift before output. The three P3 cases
now enter through the public CLI dispatch. Scoped Ruff and mypy passed.

Coding removed 37 production lines and added eight. Harness removed ten and
added 28, for a system production reduction of 11 lines. There is no new
compatibility entry point or stored state. CLI has 2,676 lines with in-degree
two and out-degree 16. Coding has 38,973 directory lines and 545 attributed
elsewhere, or 39,518 lines. This is 19,949 below fixed main and 24,518 above
target. The Coding graph retains the same 110 internal edges.

The remaining Package inventory has 12,611 physical lines. AST source spans
include 973 lines of function statements and 3,421 lines of imports, with
72 lines of overlap. Among the remaining 8,289 lines, 1,712 occur in 181
top-level classes with dataclass or record decorators, excluding function
and import spans. Across the whole Coding directory, 3,409 of the 21,920
lines outside these spans are in such classes. Ownership and retirement decisions for these declarations depend on their
production consumers and their public and stored contracts.
Full P1–P4 acceptance and final attribution remain open.

### Shared Resume history and activation Plan record schemas

At `0a1688370`, Harness Session owns the common fields of the selected
history snapshot, bounded tail page, activation Plan and its two kinds of
owner reference. The reference identity and generation checks now run in the
same Session component that bounds the references and verifies the Plan for
a Writer. The original Coding record types remain the compatibility entry
points and specialize the Product history, binding, intent and Composition
comparison fields.
[Harness Session record schemas](../../../../src/loushang/harness/session/_resume_continuation.py)
[Coding history bindings](../../../../src/loushang/harness/session/_coding_resume_history.py)
[Coding Plan bindings](../../../../src/loushang/coding/resume/activation_plan.py)

Forty-four Linux cases passed at `9d265e892` and on the candidate. They
cover historical Header and source reads, selected ancestry and Plan
fingerprints, stale inputs, independent planning cancellation, and the
read-only view before Writer acquisition. The same five deterministic
record samples matched nominal type names, constructor signatures, field
annotations, positional matching and pickle bytes. Six invalid references
produced the same original errors. Scoped Ruff and mypy passed.

Coding removed 54 production lines and added 16. Harness added 84, for a
system increase of 46 lines. The added shared records keep the wire-neutral
fields and validation together with the original reader and planner. The
specialized Coding declarations preserve the already used concrete record
types and their signatures. Resume has 1,962 lines with in-degree six and
out-degree five. Coding has 38,935 directory lines and 545 attributed
elsewhere, or 39,480 lines. This is 19,987 below fixed main and 24,480 above
target. Coding retains the same 110 internal dependency edges. Full P1–P4
acceptance and final attribution remain open.

### Isolated retry of ordinary Worker crash recovery

The isolated Linux native retry at `1c181b639` completed the same-boot
independent crash and reclaim. The subsequent prior-boot child reported
`runtime-prepared` and exceeded the original 90-second limit before it
reported the Worker Tool result. The two failures therefore cover different
points of the ordinary Session path. The successful standalone recovery
cases from the first run remain recorded with their original source. The
ordinary installed-Worker case still has an unresolved failure.

At `7ea0d0ebb`, the existing native test captures Python stacks at
30-second intervals in its independent ordinary Worker child. The parent
retains the original 90-second deadline, expected crash exit, transcript
result assertion, and native cleanup assertions. A further isolated run is
using this diagnostic. Linux P1 acceptance remains open.
[Installed Worker test and subprocess diagnostics](../../../../tests/coding/test_package_worker_candidate_wheel.py)

### One Resource Catalog binding for receipt consumption and projection

At `3ef58d0e0`, Harness Resource Catalog owns the common binding for a
consumed loader receipt, a prepared Session receipt, and a read-only
projection. Session startup and refresh, fenced preview, and native Plugin
discovery use the same bound source policy, configured Package compiler,
admission clock rules and error factory. The existing adapter still prepares
and publishes its selected generation. Coding supplies its source policy,
trust and default profile through one binding and retains the exported
receipt-consumption function. The previous Coding binding and projection
wrappers and the test-only authority predicate exited.
[Harness receipt binding](../../../../src/loushang/harness/resource_catalog/_loader_inputs.py)
[Coding Catalog profile](../../../../src/loushang/coding/resources/catalog.py)

The focused Linux comparison matched 71 outcomes, including 65 passing
cases and six pre-existing architecture failures. The passing cases cover
retained receipt ownership, live startup and refresh, legacy and fenced
discovery, cancellation, and rollback after failed publication. The
architecture failures concern older importer inventories and a moved
resource consumer reference. The exported Coding signature and the three
direct rejection observations matched. Scoped Ruff and mypy passed.

Coding removed 101 production lines and added 23. Harness removed 123
and added 143, for a production reduction of 58 lines. One existing test
uses the original direct-Session authority policy without the former
Coding forwarding predicate. Resources has 663 lines with in-degree and
out-degree five. Coding has 38,857 directory lines and 545 attributed
elsewhere, or 39,402 lines. This is 20,065 below fixed main and 24,402 above
target. The Coding graph retains the same 110 internal edges. Full P1–P4
acceptance and final attribution remain open.

### Existing Resource Catalog architecture checks after ownership convergence

At `fc29e0d14`, the existing RCP2/RCP5 checks recognize the current
Catalog receipt, fenced preview, Session construction and Tool owner
importers. The refresh assertion recognizes the typed Skill Discovery
consumer and tracks refresh preparation through its current Harness
Session owner. The allowed positions for the transitional v4 opt-in now
also accommodate its absence from Session. The prior typed status consumer
and refresh wiring remain accepted by the corresponding assertions. The
check catalog, test selection and workflow triggers retain their previous
scope.

The two original architecture files passed all 18 cases after the
alignment, including the six cases reported in the receipt-binding
baseline. The 53 non-architecture cases from that receipt-binding
comparison passed on both production revisions. This change affects only
the test expectation paths, and the latest candidate still has 39,402
attributed Coding lines. Full P1–P4 acceptance remains open.
[Existing RCP2 checks](../../../../tests/architecture/test_resource_catalog_rcp2_components.py)
[Existing RCP5 checks](../../../../tests/architecture/test_resource_catalog_rcp5_contract.py)

### Package selection and GC status from one committed-set observation

The diagnostic native run at `7ea0d0ebb` exceeded the unchanged 90-second
deadline after its same-boot child reported `runtime-prepared`. The
30-second stack was decoding the full committed-set journal in the selected
Worker manifest check. The 60-second stack was reopening the fenced epoch
while verifying the installed native release during deferred Worker
preparation. These are sampled execution paths. The full native latency
and any additional costs remain under verification.

At `2fbf7a7ef`, Package desired-state projection and selected-root
revalidation take the committed record and requested root's GC tombstone
status from one validated journal snapshot. The original committed-set
journal owns the read and still uses the exclusive repairing path or the
existing read-only path as requested. This removes a second journal lock
and complete replay in each writable selection. All records are decoded
and checked on every observation.
[Committed-set observation](../../../../src/loushang/harness/resources/packages/plugin_lifecycle/committed_sets.py)
[Product selected-root and revision consumers](../../../../src/loushang/harness/plugin_management/package_product.py)

Twelve matching Linux cases passed on `2faad6c4c` and `2fbf7a7ef`,
covering the committed-set journal, durable and read-only tails, Product
publication, blocked GC, and reopening a selected Product through the
standard Session path. The wildcard cross-runtime parameter sweep was
interrupted on both sides after the common cases completed. On a controlled
24-record journal, each observation used one replay instead of two. In
seven repetitions the median for five observations was 1.10 seconds,
compared with 2.10 on the split read. The same probe compared tombstoned and missing roots and
verified that only the repairing route truncated its partial tail. Scoped
Ruff and mypy passed.

Harness production gained one line. Coding remains at 39,402 attributed
lines and 110 internal edges. The native case is running at `2fbf7a7ef`
with the existing deadline, diagnostic samples and assertions. Native P1
and the remaining P1–P4 acceptance stay open.

### Exact Plugin dependency grants belong to Package materialization

At `ec8b4886e`, the existing Harness Package materializer owns the
resolver that observes declared source roots and issues the dependency grant
for each exact source identity. Materialization still uses the same resolver
port and assembles the same dependency lock with installed distribution
evidence. Coding declares the LSP and optional Arch source roots, reserved
IDs, rejection codes, distribution and editable-install policy. The original
Coding resolver name and constructor remain the Product binding.
[Harness Package materializer](../../../../src/loushang/harness/resources/packages/materializer.py)
[Coding grant policy](../../../../src/loushang/coding/composition/dependency_grants.py)

The same nine focused Linux tests passed before and after the change.
A direct comparison through the historical Coding import matched both
signatures and all 20 observations for exact roots, foreign roots, absent
Arch policy, unreserved IDs and invalid configured roots. The publication
test still checks that the foreign reserved source fails before publication.

Coding removed 17 production lines and added four. Harness removed 35 and
added 34, for a system reduction of 14 lines. Coding has 38,844 directory
lines and 545 attributed elsewhere, totaling 39,389. This is 20,078 below
fixed main and 24,389 above the target.

### Native ordinary Worker recovery after single-replay selection

The isolated Linux run at `2fbf7a7ef` exhausted the unchanged
90-second deadline in the same-boot child after the `session-created`
marker. The 30-second sample was validating a desired Plugin transition
while replaying the Plugin Management ledger for the selected manifest.
The 60-second sample was validating the selected Worker declaration in
deferred Provider authority preparation. Both samples show work on the
startup route. The child did not report `runtime-prepared` or exercise
ordinary crash cleanup. This result leaves P1 native acceptance open.
[Native installed-Worker test](../../../../tests/coding/test_package_worker_candidate_wheel.py)

### AppHost binds the inputs for Hosted Session candidates

At `df7178657`, the existing AppHost candidate constructor owns the
model, service-opening function, allowed and active Tool inputs, and
workspace Tool policy that are used for both writable creation and
detached Resume. It computes the initial choice Tool eligibility with the
existing selection helper before creating its runtime selection. Coding
supplies its choice Tool name, Product runtime factory, and bindings for
new and resumed Sessions. History-only delivery still avoids opening
workspace services. The existing constructor retains the fence and
cleanup retry for its runtime selection.
[AppHost candidate construction](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)
[Coding factory binding](../../../../src/loushang/coding/hosted/session.py)

The baseline passed 37 Hosted cases and skipped one Windows case on Linux.
The candidate passed 34 with the same skip while GUI validation was running.
Three cases reached existing deadlines during Session shutdown, separate
process catalog access, and managed model selection. All three passed in
a serial rerun with the original assertions and budgets. Public factory,
open and close signatures and eager Tool selection observations matched.
Scoped Ruff and mypy passed.

Coding removed 17 production lines and added 11. AppHost removed 14 and
added 28, for a system increase of eight lines. Hosted has 4,277 lines and
Coding has 38,838 directory lines plus 545 attributed elsewhere, for
39,383 in total. The reduction from fixed main is 20,084 lines, with
24,383 remaining to reach the target. Full P1–P4 acceptance remains open.

### Restore dependency boundaries before integration

The first PR runs exposed import-boundary and old test attachment failures.
The shared Approval issuer now receives the Capability facts it checks
through a narrow type. The enablement projection receives the existing
settings reconciler through its publication port. Offline authoring owns the
disposable proof registration and releases the original Session before
unregistering the adapter. These changes remove the three cycles detected
by the existing Harness component graph check. Goal work reuses the
Harness Session transport adapter. Coding binds its Method choice so Goal
work remains independent of the Method runtime.

AppService's existing snapshot component closes the paired subscriptions
with its buffer. The client continues to own when the attachment is closed.
Existing tests follow the moved lease, Hosted runtime selection, AppHost
and CLI binding paths. Their selectors and the workflow configuration
retain their scope.

The fixed Foundation boundary passed with all six Linux checks, with 18
Windows native cases skipped in that targeted run. The architecture
comparison passed 217 checks, then the two remaining exact AppHost
inventory checks passed on the updated sources. The modified Python ports
passed scoped Ruff and mypy. Coding has 38,846 directory lines and 545
attributed elsewhere, totaling 39,391. This is 20,076 fewer than the fixed
main baseline and 24,391 above the target.
