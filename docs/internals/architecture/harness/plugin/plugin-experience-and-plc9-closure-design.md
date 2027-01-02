# Plugin Experience And PLC9 Closure: Candidate Architecture

This document is a chronological design and delivery ledger. Its earlier
status statements predate later Product gates. For current kind, platform,
entry-route, and default-route support, use the
[Plugin support matrix](plugin-support-matrix.md), then verify against current
source and exact-head tests.

## Status And Authority

- Design status: accepted by the Plugin scope owner on 2026-09-26 for staged
  implementation. This acceptance establishes direction and phase boundaries;
  each public Resource gate and default-route decision still requires its own
  Product evidence and owner decision.
- Implementation status: partial local candidate. The public Coding data Skill
  and Prompt wheel recipes, Product-backed Session use, Harness management
  read boundary, a sanitized management-only explanation projection, and author
  examples are implemented in the delivery branch. A2 Package operations also
  have a strict, non-repairing read and a separate sanitized explanation by
  operation ID. A POSIX Product selected-root capture now has an internal
  strict read-only path across the GC gate, Desired State, Package crosswalk,
  committed set, Store settlement, and physical Store bytes. Coding can now
  reconstruct its current fenced Source policy without publication and run an
  internal snapshot-only data Resource preview through Product compilation and
  the disposable Catalog projection over Product snapshot, native, and embedded
  sources. A guarded `--preview-current-plugins` CLI route invokes the shared
  typed read port before service initialization and emits path-free JSON. An
  optional `preview_current_plugins` RPC command uses the same projection from
  Coding's active workspace; generic Harness RPC Hosts do not select it.
  Coding's query binding captures persisted global/project `disabled_skills`
  through the Product settings codec without creating configuration locks,
  includes a digest of the effective disabled-Skill setting only, and marks a
  change in that setting observed on read-back.
  The result reports Product conflicts, selected Skill/Prompt/Theme Catalog
  descriptors, and explicit gaps for invocation options and executable
  preflight. This is a
  partial candidate, not a claim about an actual Session Catalog generation.
  A cross-owner operation projector now correlates A2, A1, and the settled
  Package Product handoff receipt through strict read-only owner queries. The
  fenced Coding CLI and optional Coding Session RPC expose this partial evidence
  by exact A2 operation ID. A separate local Coding read SDK exposes the same
  partial preview and operation explanation projections without command
  authority. A first-B disabled-only migration review binds scoped legacy
  settings to the immutable snapshot and refuses old Plugin state or configured
  Sources. The offline CLI can commit that fence and display a stable review ID;
  an explicit command accepts only that ID, persists a one-way Product receipt,
  and installs the three builtins with reviewed disables preserved. The ordinary
  cutover command replays an existing acceptance after restart. A real
  `coding-standard` and `coding-architecture` Sessions with `coding.base`
  disabled now start from the Product Kernel and still bind the selected LSP
  and Arch Capabilities. Independently selected external Skill/Prompt Resources
  also reach those Sessions and persisted Prompt Model Input; the read-only
  preview follows that data route and reports conflicts. Acceptance
  refuses previously mutated Product Desired State and non-builtin disable IDs.
  A separate local Coding management command SDK now routes explicit-version
  enable/disable/remove through the fenced Product management owner, with
  replayable operation IDs and workspace identity checks. The SDK, optional
  Coding JSONL RPC, and guarded CLI route now each offer an exact pending A1
  Desired State repair operation under their own actor and policy authority.
  Unknown and terminal reads do not submit. Real fenced Product crash tests
  cover commit-before-terminal recovery; cross-actor repair is refused. RPC
  keeps Product/scope checks at the transport edge, and the generic RPC Host
  does not register these commands by default. The Coding Screen and plain TUI
  now offer local `/plugins` partial composition preview and `/plugins list`
  management-owner read projection. Their fenced `/plugins enable|disable|remove`
  commands use a separate TUI actor, Desired State CAS, and a deterministic
  operation ID; `/plugins repair` replays only that actor's pending A1 command.
  Real fenced Product regressions cover actor separation, new-Session
  selection, and repair after a commit-before-terminal interruption; the
  pending operation ID is visible in `/plugins list`. `/plugins explain ID`
  renders the existing partial A2/A1/handoff read model locally without
  submitting a command or opening a model turn.
  The optional `plugin_management_snapshot_v1` JSONL RPC route now opens only
  the fenced Product management query for the active workspace. It checks the
  requested Product/scope and typed result before returning Desired State,
  operations, unknown dimensions, and per-Installation backup retention. A real
  Coding Product RPC case refuses a foreign scope; the Product query refuses
  an unfenced workspace. An Arch backup case observes `retained`, then
  `unknown` after archive tamper, through the RPC query. The route is read-only
  and absent from generic Hosts.
  A separate optional Coding Session RPC command can now select one of the
  ten existing POSIX A2 phase actions plus an exact committed-handoff recovery
  action. It keeps Product/scope checks at
  the transport edge, redacts exceptions, and returns only typed pathless
  fields. Real Session RPC regressions exercise the ten phase actions through
  separate Product runtimes, refusing wrong phases without lifecycle writes
  before committing the applicable repair; staging and published-set reads
  preserve their distinct checkpoints.
  The local TUI now offers the same explicit A2 action set through a separate
  `/plugins repair-package ACTION OPERATION_ID` route. A real Session TUI
  regression refuses a wrong action without lifecycle writes, then commits a
  retryable Wheel without sending a model prompt. Real Session TUI regressions
  exercise the ten phase actions, including staging and published-set inspection
  and repair, and refuse wrong phases before Product mutation.
  General A2 repair policy and later transaction phases, full preview, wider UI
  conformance, and the remaining PLC9 closures are not complete.
  A2 has a durable rebind-decision journal primitive and strict read-only
  cleanup and resolution-attempt facts. A Product-layer read-only Source
  observer joins those facts with the original failed operation and pinned
  Wheel bytes. The POSIX Product now persists the original admission-to-lease
  binding before transaction effects and has an internal guarded execution
  route that commits a selected cross-runtime decision. An internal guarded
  recovery can interrupt a prior claim in `classified` or `acquiring` only
  when its lease has exited and no artifact, resolution, cleanup, or physical
  quarantine effects exist. A separate internal Product mutation path now
  settles selected `acquired`, `inspecting`, and `extracted` roots before restarting from
  `classified`.
  A real Coding Product regression now reaches this route and commits a fresh
  Wheel under a third runtime. Selected `resolving_closure` nodes and a
  root-only `closure_verified` plan now have internal recovery paths.
  A selected `transaction_pinned` attempt now has a same-attempt Product
  execution route and committed-handoff recovery across runtime restart, with
  real Coding Product crash regressions. Narrow POSIX operator repair covers
  pinned, staged, and published checkpoints; general repair policy and recovery
  from later transaction phases remain open.
  A narrow Coding Screen Theme candidate now has a bounded v1 JSON
  token contract, public author recipe in this branch, exact Product Store and
  Resource-owner admission, selected Catalog descriptor, explicit
  `theme: plugin:<name>` setting, visible screen style, and new-Session disable
  fallback. A focused Product regression now builds that Wheel through the
  installed `loushang-plugin` command before installation, then proves the
  selected Session and visible TUI result. Hosted Mux, live Theme refresh,
  broader Product/platform evidence,
  and a separate Product owner rollout decision remain open.
  The full POSIX external-data Wheel regression file passed all 78 cases on
  2026-09-27, covering the existing data admission, rebind, management,
  Skill/Prompt/Theme consumption, and negative paths in that file. This does
  not accept general dependency-bearing Plugins or additional platforms.
  The Harness Plugin management and public authoring suites separately passed
  158 and 156 cases on 2026-09-27; the focused Coding management CLI/UI/GC/repair
  suites passed 46 cases with five Windows-native cases skipped on Linux.
  Harness Ruff and mypy passed, including 764 typed source files. These checks
  establish local regression health for those boundaries, not the open native
  or production recovery gates.
  The explicit offline POSIX root-GC list now projects dependency holders
  across committed Package sets. It releases a holder only from a verified
  root-GC success and labels a fully released dependency an orphan candidate.
  The Product read resolves its exact dependency Store target or reports a
  conflict. The POSIX Product owner now persists an exact deletion start,
  invokes the role-specific Store only after reference rechecks, and records
  success or terminal Store debt. A configured Product regression proves
  single-holder deletion, refusal with a live holder or active runtime, and
  recovery after a Store effect without an attempt result. The dependency
  deletion Store is now an explicit Product port, so reference
  accounting and durable starts remain independent of POSIX materialization.
  This does not make
  dependency-bearing Wheels available to ordinary Coding users. Their update
  route still refuses with `package_route_unavailable`. New POSIX dependency
  refs use content identity while old operation-bound records remain readable.
  A configured two-Plugin Product regression now proves one physical dependency
  tree stays retained until both root deletion results exist, then its exact
  Product GC removes the tree. The Windows Store adapter now mirrors the
  content-ref and alias code path and has candidate verified root-member read
  through a non-repairing read-only Store owner, plus exact-root adoption
  authorization. Its cutover can reopen the selected fence without old Source;
  a narrow Product epoch owner now retains that fence with native lease
  quiescence and pinned state/Source roots. Candidate ACL admission now checks
  the control, state, and Source directories against an exact protected
  current-user/SYSTEM DACL and creates children with that descriptor. An
  explicit native control-root preparation function creates only a missing
  private root and refuses an insecure existing one. Coding's Product state
  opener now accepts this owner, with a native test against the real Coding
  layout. The owner now issues a runtime lease after current-fence admission,
  and its transaction guard keeps one native coordination lock through nested
  admission and Product effects. Windows journal locks currently serialize
  these transactions. A B-to-B cutover coordinator now reads quiescence under
  that same lock and refuses an active lease. A separate Windows pre-fence
  owner now binds Coding's legacy Session, management writer, and Continuity
  bootstrap startup to the control lock and supplies a
  first-B active-registration snapshot. A Windows pre-B snapshot candidate now
  maps all nine restore domains from pinned private roots, publishes a private
  authenticated bundle and evidence index, and can feed native offline restore.
  The Windows Product wrapper binds that owner to first-B pre-fence quiescence
  and snapshot admission before fence publication; native tests cover replay,
  tamper refusal, restore compatibility, and the Product boundary. Coding's
  Source configuration projection now has a native private, settings-locked
  Windows path. Its first-B API maps the real fresh Coding layout into that
  Product owner; native cases cover a complete first fence and active old
  process refusal with retry. The same Coding native case now opens Product
  state and admits a live runtime lease after the new fence. Its default
  Windows API also refuses old Plugin state before fencing unless an explicit
  snapshot admission is supplied. Existing roots
  with nonconforming ACLs are refused rather than repaired in place. The
  existing `--backup-status` CLI
  read now selects the Windows snapshot verifier and rejects tampered payload
  evidence. The unflagged first-B Coding write CLI fails before fence publication
  on Windows. A `--windows-candidate` CLI route now exercises fresh first-B
  cutover and exact replay in native tests. Its admission switch remains false
  for operator commands pending native acceptance. An explicitly selected
  Windows Product candidate now has rooted local Source reads, private built-in
  Wheel publication, Session lease transfer, Product Store composition, and a
  Coding bootstrap/selected-manifest
  native test. A candidate offline Windows Product GC owner and native
  removal-to-exact-root-deletion test now exist. A second Windows Product
  candidate test installs a configured dependency Wheel through the Product
  lifecycle, removes its Installation, refuses dependency deletion while the
  root still holds it, deletes the root, refuses deletion under a live Session
  lease, and then deletes and replays the exact dependency settlement. It is
  included in the Windows shell workflow and passes local collection, Ruff,
  and mypy; native execution remains pending. The workflow's report upload now
  retains the runtime-lifecycle XML alongside the Windows shell XML reports.
  This changes evidence retention only. Default Session selection,
  write and GC commands stay closed pending
  native execution evidence. Its rollout and old-workspace ACL transition
  remain open. The new native tests and Windows Product GC composition have no
  accepted evidence yet. The offline Coding GC CLI refuses Windows commands
  before opening a Product owner; its `--windows-candidate` implementation is
  test-only until the native acceptance gate changes. The Windows shell workflow
  now collects a candidate CLI case that removes a real built-in Installation,
  rejects a foreign candidate ID, deletes that exact Product root, and reads the
  terminal status. It also retries the durable reservation through a fresh CLI
  owner and expects the same terminal receipt. That case has no retained native
  result yet. General Coding
  admission also remains open.
  A narrow POSIX offline terminal-dependency-debt route now binds an exact
  operator review to the Product's current orphan target and terminal attempt,
  then uses a separately authorized repair journal before any Store effect.
  Real configured Product regressions prove persistent collision refusal and
  a separately reviewed next repair,
  crash recovery after physical deletion, same-key replay without another
  Store call, ordinary retry inertia, and refusal when holder-root deletion
  proof is lost. The CLI exposes explicit review, repair, and independent
  repair status. A fresh subprocess reopens the configured Product and
  completes repair through the CLI command handler. The installed Coding GC
  entry point now opens one explicitly flagged Linux Worker candidate Product,
  deletes its dependency-bearing root, and reopens genuine terminal dependency
  debt created by an injected Store refusal. Fresh CLI processes inspect,
  review, repair, replay, and confirm success; the one-case retained JUnit
  report is `installed-gc-worker-dependency-20260930.xml` outside Git under
  `/home/dev/lsspace/.artifacts/plugin-plc9/`. The complete installed GC CLI
  file then passed both its original root-deletion case and this repair case
  with zero skips; its verified report is `installed-gc-cli-final-20260930.xml`
  in the same artifact directory. The deployed command also rejects a wrong
  settlement review and an unreviewed repair; ordinary retry retains the
  original terminal attempt after reviewed repair. The ordinary Coding Session
  Worker route stays dark. Windows Product execution and broader repair policy
  acceptance remain open.
  A local 2026-09-28 POSIX GC gate passed four real Coding root/CLI cases and
  four configured Product dependency cases, with zero skipped cases in either
  verified JUnit report. The reports are retained outside Git under
  `/home/dev/lsspace/.artifacts/plugin-plc9/` as `product-gc-posix-20260928.xml`
  and `dependency-gc-posix-20260928.xml`. These prove the exercised POSIX
  runtime and recovery paths; they do not admit dependency-bearing Wheels to
  ordinary Coding or establish Windows GC execution.
  Harness already models exact dependency Source, version, and digest in
  `PackageProductLocalWheelDependencyV1`. The policy now retains multiple
  exact versions of one project and deterministically selects the highest
  Product-pinned version satisfying a requirement; semantically duplicate
  versions are refused. Local policy tests and the existing POSIX Product
  dependency installation, update, and GC regressions pass. Coding now has a
  POSIX, append-only dependency Source catalog under its fenced Product root.
  It captures exact local bytes into a separate private directory, rejects
  duplicate semantic versions, and reconstructs the bindings on Product
  reopen and read-only preview. Focused real Product tests cover two versions,
  intact builtin selection, controlled-byte drift, symlink input, and corrupt
  journal refusal. The Source catalog now applies Harness's bounded, complete
  Wheel archive, WHEEL/METADATA, and RECORD verifier to immutable bytes before
  binding and again on Product reopen. A malformed archive, mismatched metadata
  version, and unrecorded member refuse before any dependency binding; all six
  Coding Source Product cases and all 30 Harness Wheel verifier cases passed.
  This custody still does not authorize a Plugin root to consume the closure,
  and Product transaction admission must recheck platform compatibility. The data
  Resource and Worker candidate admission profiles still refuse dependency
  closures. An explicit Product Plugin profile and dependency admission must
  precede positive installed Coding CLI GC acceptance; lower-level owner and
  Source tests alone do not establish that gate. A dependency-bearing profile
  needs an exact Product consumer that actually uses the selected dependency
  bytes; the current data Skill, Prompt, and Theme consumers read their own
  Resource documents and do not provide that contract. Before opening any
  profile, Product must verify its exact root and complete selected closure,
  reject unadmitted executable or Plugin authority, and recheck platform tags
  and pinned bytes before commit and reopen. Acceptance then needs real Coding
  install/update, consumer use, remove, and exact dependency GC journeys with
  shared-holder and changed-Source negatives. Each Resource or Worker profile
  remains a separate decision.
  The explicit Linux Worker canary now completes a contained native launch,
  Capability descriptor query, and one read-only facet call through a selected
  Product receipt. The selected-Session Product receipt factory now opens the
  installed native release from a fixed Product state root instead of taking
  a caller-selected reader or digest. A separate Product-root approval journal
  now gates install, repair, and every native closure read; revocation stales
  receipts, and reapproving identical bytes changes the closure revision.
  The `loushang-worker-native` operator command now reviews the complete
  native Wheel, requires an exact review ID for approval, and exposes explicit
  install and revoke actions. Its real Product handler and fresh-process
  workspace command journeys pass. Deployment actor policy and wider rollout
  remain open.
  The Windows Worker candidate Source now also feeds an explicitly selected
  Product Package policy, while a fresh ordinary Product opener omits it.
  Its native transaction and changed-byte refusal tests are collected in the
  Windows workflow but still await a retained native result; no Windows
  Worker Session or general admission follows from this policy read.
  The original Windows LPAC bridge accepted a pathless, caller-supplied
  `containment_launcher_sha256`. The candidate Product receipt owner now builds
  that plan from the privately installed, approved release and passes its
  backend expectation to Hosting for a second read at capture. Production
  admission still requires a native Session/reboot recovery journey and a
  Product route that holds current authority through the first effect.
  The Windows Product state owner can now inventory all retained LPAC attempt
  journals through its pinned private root and original file locks. It reports
  unsettled phases and refuses corrupt histories, orphaned names, and changed
  roots. Rooted and fresh-process selected Product inventory cases await
  Windows CI.
  Inventory does not settle native profile or Job debt and grants no launch.
  Its Product provisioning binding now requires the Session-derived scope used
  by a real Worker receipt; the former project-scoped synthetic fixture is
  refused. The Windows-native result for that binding still awaits CI.
  A Windows-private, append-only opt-in journal now reuses the strict Product
  decision replay rules and pins reads and writes to the Product state-root
  descriptor. A Product-bound owner exposes no-create current reads and
  revocation under the GC gate; its native candidate test exercises these
  operations and inert journal replay through the selected Product root. This
  is authored and collected but has no Windows-native result yet. There is no
  Product `allow` entry until an approved installed Windows native release
  exists; journal bytes alone cannot issue a Worker receipt or launch it. The
  candidate Product owner now derives `allow` from the current enabled Desired
  selection, committed-set/GC crosswalk, and rechecked private backend release.
  Its Windows-native journey is collected but unverified. A separate
  Product-bound Windows receipt owner now derives policy from the selected
  Session, opt-in decision, and rechecked native closure, then writes a private
  append-only receipt journal and rechecks witnesses after revocation. That
  candidate journey includes fresh-process historical receipt lookup and is
  collected, without a retained Windows-native result.
  The Product receipt owner can now derive a Windows LPAC attempt plan from
  that same approved release and selected Worker digest. The plan carries a
  bounded backend expectation through the Worker bridge to Hosting, which
  rechecks Python images and installed package members before material attach.
  The Product LPAC attempt now leaves all ancestors of its payload stage
  untouched by Package-SID ACL grants: both the Product state and control roots
  require exact owner-only ACLs. The payload stage itself receives the bounded
  runtime grant. A native launch must still prove that Windows path traversal
  succeeds with those Product roots unchanged; failure remains closed.
  Portable bridge/refusal tests pass; the native Product-to-Hosting journey
  and Worker launch remain unverified.
  The separate Windows native-release approval history now has the same strict
  decision replay as Linux, a pinned private journal, and a Product-bound
  no-create read and revoke owner. Its native test uses synthetic approval bytes
  solely to prove persistence, replay, wrong-scope refusal, and cross-process
  revocation. A separate Product-bound approve action now requires the exact
  review ID and recomputes the installed Hosting backend review before writing
  the decision. The Windows candidate workflow includes a positive
  review/approve/revoke journey, still without a native result. This decision
  is inert until the reviewed release is privately installed and rechecked
  at receipt and capture. A Product-private, one-shot Wheel store now retains
  the exact approved bytes with ACL, no-follow, stage recovery, and GC/root
  pinning. Each installed-release read recomputes the current Product review
  and requires the current approval generation. The Windows candidate native
  workflow includes install/read/revoke refusal but has no retained result yet.
  An inert Windows backend-candidate inspector now verifies the complete
  Loushang Wheel RECORD and binds every packaged member with supplied Python
  executable and runtime-DLL digests. It accepted a clean locally built Wheel
  with the complete packaged member set. The image digests in this check
  were synthetic. The separate Product review, approval, custody, and capture
  paths now derive and recheck the actual running material, but require native
  evidence before the release can support production admission.
  Hosting now has a Windows-only no-follow image reader for the current Python
  executable and loaded runtime DLL. Its native identity and named-stream
  refusal cases are included in the Windows Hosting workflow, but have no
  retained native result. A separate Hosting check compares the fixed LPAC
  source-module set from the candidate Wheel with the modules actually loaded
  from the current Loushang package; its native positive and changed-digest
  cases are also in that workflow. A read-only Windows Product review now
  rejoins current Product GC authority, the complete installed package member
  scan, fixed LPAC module origins, and both running Python image digests into
  an exact review ID. The Windows candidate workflow builds the current Wheel
  from a fresh source archive before selecting that review in the real fenced
  Product transaction. The archive step avoids stale `build/lib` members; a
  local clean build matched its source members byte-for-byte at that checkpoint.
  The final source state still needs a new build. It has no native result yet.
  The private installation, approval reader, and Product
  receipt issuer above still need Windows-native evidence. The Host capture
  recheck is authored but not yet proven by a native Product launch.
  The Linux Product opt-in owner derives one default-dark `allow` decision
  from current enabled Desired selection, the exact candidate binding and GC
  crosswalk, and the approved installed native release. It refuses disabled or
  missing native inputs. The explicit `loushang-worker-native candidate-allow`
  and `candidate-revoke` actions expose this decision to an operator; they do
  not route an ordinary Session to the Worker.
  Coding's Capability authority issues that facet grant and decoder from a
  typed Capability owner policy after rechecking the current Product launch
  material and owner snapshot; unapproved facets and changed owner policy
  refuse. The contained Product canary now stages a facet proxy and publishes
  it through the Capability graph Binder's synchronous visibility gate. A
  Consumer lease runs the actual query; graph disposal retires the gate before
  Worker cleanup. Receipt revocation through that proxy fences the attempt.
  The first Coding-owned read-only query contract is now `coding.worker.query`
  v1, with the `query` facet, a fixed text decoder, and an exact `coding` owner
  policy for the selected `worker.query` Provider. It is distinct from the
  first-party `coding.lsp` contract, whose `semantic`, `tool-runtime`, and
  `diagnostics` facets the Worker does not implement. A separate inert Worker
  Provider binding, explicit owner admission, and typed Session request
  preserve the selected Product receipt through graph publication. The
  Product Session pins the host Consumer requirement before preparation and
  permits only that exact facet capture. In the installed Linux protocol case,
  Coding's Consumer queried the live Worker through the Product Session and
  received the bounded decoded result; the owner-change refusal and cleanup
  then passed. This is an explicit selected candidate path, not an ordinary
  Session route or LSP replacement. The native graph-failure, selected-payload
  revocation, and Provider-expiry variants now pass too. Operator activation
  and the default-route decision are separate gates. The
  installed Linux Product test uses the real Coding Worker Host and a Product
  composition function that rejects changed Provider owner and Worker attempt
  facts. Its positive path now publishes and retires the live Worker through
  a real `AgentProductSession`; a separate Session test proves failed-graph
  rollback. A real installed Linux graph-failure case also proves Session
  abort, facet retirement, attempt shutdown, and a durable stopped record.
  The explicit Linux operator query command now binds an existing persisted
  Coding transcript, current opt-in, and approved installed native release.
  It consumes only a bounded symbol through the selected Product Session,
  rechecks the receipt before returning decoded text, and retires the graph
  and supervised Worker. It does not create a transcript, invoke a model, or
  route ordinary Coding turns. The retained cross-process evidence appears
  below; default routing remains a separate decision.
  A reopened Coding Product can enumerate exact Worker payload debts; Package
  GC write paths refuse while any attempt stage remains. Exact debt repair now
  requires a durable `stopped` or `process_settled` Supervisor attempt. A
  separate empty pre-marker stage repair requires no Supervisor claim, an
  exact reviewed inode, and offline Product quiescence; a nonempty unclaimed
  stage retains the GC block until a separate bounded review and exact
  unclaimed-stage repair completes. Complete settled-stage, empty pre-marker,
  and bounded nonempty pre-marker repairs persist exact intents before deletion
  and replay completed results. Complete-stage recovery rechecks the permitted
  partial deletion sequence against the Product-fixed Supervisor record;
  nonempty pre-marker recovery rechecks its single-path manifest. Partially
  written markers and multi-path stages remain closed. Prior-host
  process settlement still lacks a general proof.
  An offline recovery review now correlates a verified attempt stage with the
  Product-fixed Supervisor journal. Only `stopped` or `process_settled`
  reports a recorded process wait; missing or corrupt journal evidence does
  not authorize cleanup.
  Materialization now retains a payload when its Supervisor attempt is
  `failed`, `fenced`, or still active without process settlement, even if its
  in-process context exits; a terminal launch request is stale before another
  use.
  A successful Hosting cleanup after failure appends `process_settled` while
  the capability remains fenced. Journal retries refuse an earlier failed or
  fenced attempt until that settlement is durable.
  Hosting also distinguishes a failed Session start whose complete rollback
  left no cleanup debt; only the exact Hosting Worker adapter may settle that
  failed claim. A real installed Linux Product preparation refusal now proves
  the settled claim and payload cleanup after a Store change between checks.
  The current local H6.2 native gate passed 38 cases with zero skips,
  failures, or errors on 2026-09-29. Its independently verified report is
  retained at
  `/home/dev/lsspace/.artifacts/plugin-plc9/h6-posix-native-full-20260929.xml`.
  An independent Linux Product crash now leaves an exact orphan runtime lease,
  gated Supervisor attempt, and private payload stage. Fresh
  `loushang-worker-native` processes, using the persistent workspace resolver,
  review and repair the orphan lease, review and settle the gated attempt, then
  remove the exact stage; stale review and plan IDs refuse. The Product
  observer can close without repairing a foreign orphan. An ordinary Coding
  Product Session still does not select that Worker
  request; default routing, an actual reboot drill, and Windows Worker
  containment/recovery remain open.
  The complete non-live Hosting suite passed 382 cases with 48 platform skips
  on 2026-09-29 after the explicit Worker and Product changes. This is local
  Hosting regression evidence, not third-party Worker rollout evidence.
  The Harness gate after the explicit Worker Session request passed Ruff,
  mypy, and 5,519 tests with 102 platform skips on 2026-09-28.
  After the Worker journal dependency and cross-process CAS fixes, the complete
  non-live Harness rerun passed 5,534 tests with 104 platform skips and zero
  failures on 2026-09-29. Its JUnit report was independently verified at
  `/home/dev/lsspace/.artifacts/plugin-plc9/harness-nonlive-recheck-20260929.xml`;
  the two previously failing architecture contracts and the CAS race are
  present in that report.
  The expanded H6.2 Linux native gate subsequently passed 31 cases with zero
  skips and a verified report after the real Session and rollback cases were
  added; an earlier run had one intermittent repaired-release launch failure
  whose underlying cause was not captured.
  The exact current CI-selected H6.2 Linux native node set was rerun on
  2026-10-01 without host-runtime skips. All 56 cases passed with zero skips,
  failures, or errors; the repository XML verifier accepted
  `/home/dev/lsspace/.artifacts/plugin-plc9/h6-native-exact-20261001.xml`.
  This verifies the explicit Linux native path, not ordinary Session routing,
  broader third-party Worker admission, or Windows production execution.
  An explicit first-B installed-local path now installs an accepted legacy
  data Skill, Prompt, or Theme Wheel, carries an accepted old enabled selection
  through the B management owner, and loads it in a real Product-backed Session.
  Source disappearance and replay preserve the settled operation; an operator
  disable wins in the next Session. Other old Resource kinds and executable
  Plugins remain closed. An internal Product callback now checks 1–16 old local
  data Plugins against the immutable snapshot while the POSIX cutover still holds
  exclusive quiescence and before it creates the B namespace or publishes the
  first fence. Real Skill, Prompt, and Theme cutovers succeed through separate
  typed commands; wrong-type and executable Sources are refused with the old
  lock and desired bytes intact. The explicit
  offline CLI now prepares that review, accepts its exact ID, and composes
  Source binding, Product install, enablement, and builtin bootstrap. It
  replays after interrupted acceptance or install and after the original
  Source disappears once its Wheel is bound. The ordinary cutover now reads
  every accepted Skill's Source binding, settled handoffs, and Desired history after
  completion, returning the existing fence without writing state. Pending
  migration still requires the explicit adoption command.
- Scope: authoring, inert composition preview, management explanation, and
  Resource authoring rollout over the existing Plugin Architecture V2.
- Delivery owner: the existing [PLC0--PLC9 plan](plugin-lifecycle-coding-pluginization-plan.md)
  remains the sole coordinating plan. This proposal supplies bounded decisions
  and exit criteria for a possible revision to its unfinished PLC9 work.

The accepted [Plugin Architecture V2](architecture.md), its exact-owner
contracts, and source/tests remain authoritative. This candidate does not
replace them, accept a default-route change, authorize a third-party Worker, or
declare a Resource usable because its declaration codec accepts it. The
[Plugin hub](README.md) records the current delivery state.

## Problem And Current Evidence

The runtime now has a strict manifest and declaration IR, immutable package
revisions, Product selection, exact-owner admission, Resource Catalog and
Capability Mount generations, durable desired state, retirement, and a public
data-oriented author SDK. Coding has an explicit fenced Product route for local
data-only Skill wheels. Its read-only Plugin list reports available management
facts, and real CLI/Session regressions prove two independent Skill packages
can coexist, update, retire, and preserve old Session revision evidence.
These are delivered boundaries, not work to reimplement:

- [P0/P1 Coding management and external Skill vertical](plc9-default-management-resource-vertical-design.md);
- [P2 independent Skill composition](plc9-p2-multi-data-skill-composition-design.md);
- [Capability Graph projection](../capability-dependency-and-mount-lifecycle.md#diagnostics-and-observation);
- [public author API and validation](plugin-authoring-guide.md).

At the start of this candidate, three user journeys required work; the status
section above records which parts now have local evidence:

1. A user can list installed Plugins, but cannot yet obtain one complete,
   read-only explanation of the installed new-Session composition, including
   Product admission, losing candidates, Resource conflicts, Capability
   closure, model-visible contribution, and restart impact. The current CLI
   may render a generic composition failure even when Product has exact
   conflict identities.
2. An ordinary author can compile a data Skill package, but manually writes
   generated artifacts and arranges the final package. The developer CLI only
   validates an existing directory or explicitly executes conformance. The
   author needs a short, reproducible path from source files to a validated
   artifact without acquiring runtime authority.
3. The Resource Item IR recognizes `asset`, `method`, `prompt`, `skill`,
   `source`, and `theme`, while the public `resource` facade exposes only
   `skill()`. Prompt and Theme have Catalog projection paths; Method still has
   a separate `MethodLoader` consumption path; Asset and Source lack a shared
   Product use contract. Syntax support is not end-to-end Product support.

PLC9 itself remains open. Its unfinished management/RPC projection, legacy
enablement migration, general Worker authoring/admission, Windows GC and
platform closure, and production private-data/backup
bindings must not be hidden by an easier SDK or a green data-only example.

## Decision: One Pipeline, Three Distinct Experiences

```text
native Resource -> native source discovery -------------------------+
                                                                  |
author source files -> explicit offline build -> plugin.json + IR  |
  -> inert validation -> Package/Product admission and selection --+
  -> owner-bound Resource / Tool / Capability generations
  -> Session capture + Model Input evidence
  -> read-only explanation; separately authorized retirement/repair
```

The three experiences share identities and evidence, not authority:

| Experience | Owner and permitted work | Explicit limit |
| --- | --- | --- |
| Authoring | The public `loushang.plugin` SDK compiles immutable intent into canonical files; optional author-invoked tooling writes files and reports diagnostics. | No install, Approval, Package Store, registry, Graph, Session, or live binding authority. |
| Management | Product adapters call the existing management application and Package Product operations; read models join owner facts. | A1 desired-state operations do not impersonate A2 acquisition/publication or domain cleanup. |
| Runtime | Product composes; Package, Resource, Tool, Capability, Approval, Sandbox, and Process owners admit, publish, execute, and retire their exact state. | No ambient Plugin context, second effective clock, universal hot reload, or cross-owner transaction. |

The Product Kernel, Agent loop, authorization, Approval coordination, Sandbox,
Graph Binder, and owner cleanup remain outside ordinary Plugin replacement.
Native Resources need no Plugin Instance merely to be discovered.

### Management binding boundary

Harness owns the management application ports, query-only command guard,
empty-owner read projection, configured Source inspection and read-model
assembly. A Product supplies a small profile containing Product identity,
installation scope, scope identity, workspace root, revision namespace and
current Source strings. This is a typed, immutable fact snapshot. Product
behavior that cannot be represented as facts enters through narrow owner ports
(for example, settings validation, Product selection, and compatibility
migration), rather than a callback bag or string-keyed strategy configuration.
The Product adapter still owns settings validation, private state layout,
legacy compatibility migration, Package Product selection, startup leases and
stable Product error codes. A query binding must not expose command submission
even if its underlying owner has a write method; opening it must not create
state or repair a partial journal. This split is now implemented for the
Coding CLI read binding and Source projection. A generic profile cannot decide
which Product consumer will use a declared Resource.

## Read-Only Composition Preview And Explanation

### Two distinct questions

`inspect` answers **what the package declares**. It is inert and may read a
bounded local candidate before install, but identifies the captured bytes and
digest rather than trusting a mutable path or version label. It grants no
admission authority; installation revalidates the exact artifact against the
then-current Product scope and policy. The first `preview_current` answers
**what an already installed, selected data-only composition would contribute
to a new Session for a specified Product and scope**. It uses current Product
policy and captured owner facts; it never evaluates a Python Definition,
consumes an Approval, creates a Worker, acquires a live owner generation,
repairs a journal, or changes desired state. An executable contribution whose
final plan requires authorized preflight is labeled
`requires_authorized_preflight`.

A later candidate-overlay preview requires a transport-neutral intent with an
operation (`install`, `update`, or `enable`), installation key, captured
artifact digest, predecessor revision, and proposed desired state. It must
model replacement of the same Plugin identity, disabled updates, and two
packages contributing the same Resource name. Until that intent and its
stale/conflict semantics are accepted, the Product cannot claim a proposed
local package would be selected.

`explain` answers **what was actually selected, captured, and retired**. It
joins the current `PluginManagementReadModelProjector`, Product selection
trace, Package Product result, Resource Catalog decision, Capability Graph
Projector, and Session capture by exact identities. None of these projections
may become a second writer or infer another owner's missing fact as success.

The local `PluginManagementExplanationProjector` now reports only the
management owner's observed selection, convergence, revision vector, and
missing owner evidence. It removes Source paths and never labels Desired State
as Product consumption. It is an internal input to the cross-owner explain
operation, not that operation or a public CLI/RPC schema.

The Product adapter may present these as commands or UI views, but the query
types and owner provenance are transport-neutral. The proposed query operations
are:

```text
inspect(local_package)
preview_current(product_id, scope_id)
explain_installation(installation_key)
explain_operation(package_operation_id)
explain_session(session_id)
```

These are **proposed transport operations**, not a frozen public query schema.
Coding now has the partial `--preview-current-plugins` JSON route for fenced
workspaces and an optional `preview_current_plugins` JSONL RPC command when
the Coding Product binds the port. The CLI parses the explicit flag before
service initialization and preserves `--prompt=--preview-current-plugins` and
`--` positional prompt text. Both transports serialize the same exact typed
Harness result; RPC binds the current Session workspace at query time and does
not claim that the active Session adopts the previewed new-Session projection.
Existing `--list-plugins`, `loushang-plugin
validate`, and operator-only Package GC commands remain valid. A future
machine-readable output uses a separately versioned schema and does not
silently change existing CLI JSON or TSV fields. An A2 failure before A1
handoff is addressable by Package operation identity, even with no installed
Plugin row.

The management CLI bindings now use a Harness immutable Product identity
profile and separate typed read or command owner strategies. Configured Source
facts use a different snapshot profile built by Coding from its settings owner;
the CLI identity profile does not carry workspace paths or Source strings.
Harness owns the fenced/legacy/empty query route, read-only write denial,
command-owner sequencing, and failure cleanup. Coding
supplies workspace layout, Source settings, startup lease operations,
enablement-compatibility publication, fenced or legacy owner adapters, and
admission policy. Harness never interprets Coding settings or opens a Product
owner without the corresponding strategy. Coding treats a missing optional
settings owner as an empty Source list; a supplied owner with an invalid
settings interface or Source snapshot fails closed instead of appearing empty.

The reusable Harness entrypoints are
`PluginManagementCliProfile`, `PluginManagementCliReadOwnerStrategy`,
`PluginManagementCliCommandOwnerStrategy`,
`bind_plugin_management_cli_read()`, and
`bind_plugin_management_cli_commands()` in
[`loushang.harness.cli.plugin_management`](../../../../../src/loushang/harness/cli/plugin_management.py).
A Product supplies its ID, installation scope, scope ID, CLI actor, and policy
revision in the immutable profile. Its read strategy supplies existing fenced,
legacy, or Source projections without creating Product state. Its command
strategy owns fenced/legacy port opening, any startup lease, and compatibility
publication. The strategy returns Product-owned application ports; it never
moves settings, Package admission, or Desired State writes into Harness.
[`Coding's adapter`](../../../../../src/loushang/harness/cli/_coding_plugin_management.py)
is one implementation of these protocols, not a required Product layout.

The local A2 operation explanation reads the Package lifecycle journal without
creating locks or repairing an incomplete tail. It reports phase, disposition,
failure code, owner revision, and safe operator action while excluding the
Source locator and requested package. It is deliberately independent of A1
management rows. The local cross-owner operation projector derives A1's
deterministic `package:<digest>` command ID from the exact A2 operation ID and request
fingerprint using the same Product handoff rule, then checks Product, scope,
and Plugin identity. It reports `package_only`, `management_only`,
`same_identity`, or `identity_conflict` as observed. A strict, non-repairing
handoff reader correlates the receipt by A2 operation ID. The projector removes
the handoff evidence gap only for a settled receipt whose exact A2 fingerprint,
derived A1 command ID and fingerprint, installation identity, action, command
idempotency key, target Package revision, A1 owner revision, and Desired State
inventory revision agree. Missing, incomplete, or conflicting receipts retain
the gap. Coding fenced Product regressions query a real successful install, an
interrupted then recovered update, a forged A1 command, and a rejected install
with no A1 operation or receipt. The queries create no new workspace files.
Selection, Session capture, and cross-owner atomic snapshot remain separate
gaps. The joined projector
feeds `--explain-plugin-operation <A2 operation ID>` on the fenced Coding CLI
and the optional `explain_plugin_operation` Coding Session RPC command. Both
use the same typed Harness request and projection. The read path opens the
Product lease before accessing the three owners and returns versioned path-free
JSON; the CLI does not initialize a Session. It reports unknown and partial
evidence without converting them to success. The RPC route checks the current
Session workspace and Product/scope, and its real Product regression verifies
the receipt join without changing files. `CodingPluginManagementReadClientV1`
opens from a local workspace and offers `preview_current()` and
`explain_operation()` over the same typed Harness projections. Its real Product
and absent-workspace regressions assert no file changes. The opened read client
now pins the workspace directory identity and checks it before and after each
of its four query methods. A real fenced Product negative first showed that a
stale client could silently read through a replacement path; the fixed test
refuses that case, and a second Product negative replaces the directory during
a management query and refuses its result. Both negatives passed. The direct
`snapshot()` path now also passes its identity guard into the fenced Product owner:
a regression replaced the workspace before owner open and restored it before
the SDK's after-check. It returned before the fix, then refused before reading
after the fix. That case and the two existing replacement cases passed three
focused Product tests with zero skips; the verified JUnit report is retained
outside Git as `management-read-sdk-workspace-guard-20260930.xml`. A real
fenced Product RPC and management-query journey also passed one case after
the fix, with a verified `management-read-sdk-normal-product-20260930.xml` report.
The `management_snapshot()` adapter now passes the client's original workspace
identity into the CLI read binding. That binding checks it after path resolution
and identity capture, before selecting a fenced or legacy owner, and rechecks
it at each owner-selection boundary. A Product negative swaps the workspace
at identity capture and restores it inside a foreign query: it returned before
the fix and now refuses before that query. Four focused SDK replacement cases
and five CLI read-binding cases passed with independently verified JUnit reports
`management-read-sdk-bind-20260930.xml` and
`management-cli-bind-20260930.xml` outside Git. The same SDK case also passed a
normal fenced Product management query before the replacement; its one-case
rerun is retained as `management-read-sdk-bind-normal-20260930.xml`. The full Coding suite started
before these SDK changes and is only a pre-fix baseline; a later post-fix rerun
was intentionally interrupted after 371 passing cases when this additional
binding defect was found, so it is not an accepted full report.
The opened read client now also passes its original workspace guard to the
current-preview and operation-explanation binders. Preview checks it around
settings capture and inside the Product epoch owner before Source reads;
explanation passes it through the existing fenced Product owner and rechecks
before returning. Both Product negatives first returned a valid-looking result
after a bind-time replacement and restore, then refused before the foreign
query after the fix. A separate preview negative swaps the directory just
after epoch opening and proves Product Source was not read. Each method also
passes its normal fenced Product query. The combined seven-case SDK regression
and the epoch-open negative passed without skips; independently verified JUnit
reports are retained outside Git as `management-read-sdk-all-20260930.xml` and
`management-read-sdk-preview-epoch-20260930.xml`.
These checks do not make separate Product-owner reads an atomic snapshot. The
read SDK is deliberately separate from the public `loushang.plugin` author SDK.
The optional Coding JSONL RPC management routes now bind to the workspace
identity captured by the fenced Product factory when it admits a Session.
The Session retains a read-only witness; `RpcHost` checks it on initial bind,
on each command, and after an explicit Session rebind. Management snapshot,
preview, explanation, Desired State commands, and Package repair share this
scope guard. A real Product regression first showed that a dynamic cwd could
read a foreign fenced workspace after path replacement, including replacement
before Host construction. It now refuses foreign read, command, and repair,
while an explicit rebind to a genuine foreign Session succeeds. Twelve focused
Coding/Harness RPC cases passed on 2026-10-01 with zero skips or failures;
their JUnit report `rpc-product-witness-all-20261001.xml` was independently
verified. Complete post-change Coding regression and supported-platform
evidence remain separate gates.

The one-shot Coding CLI preview, operation explanation, and pending Desired
repair now capture the original workspace identity before dispatch and pass
its guard into the read-only Product owner or repair owner. A real CLI
regression replaced the workspace after initial resolution but before each
operation: all three formerly returned a result from the replacement path
and now refuse with `coding_management_workspace_changed` before Product
access. A fourth negative replaces the directory between initial resolution
and read-client binding; the CLI pins the initial inode and refuses it too.
The four negative cases and the unfenced no-write case pass; two positive
fenced Product CLI journeys for preview/explanation and repair also pass.
The complete management CLI file passed 51 cases with five platform
skips on 2026-10-01. These are focused route results, not a post-change
Coding-wide regression.
The Coding TUI now
routes `/plugins`, `/plugins list`, and `/plugins explain` through those local
Product read projections. Its enable, disable, remove, and own-operation repair
commands use the separate Product-scoped command client; Package repair remains
an explicitly selected Product action. UI controller tests cover local dispatch,
attachment refusal, and no agent prompt, while real Coding Product tests cover
the installed Plugin paths. This establishes the local Coding TUI binding;
one real fenced Product journey now changes `coding.base` through CLI, TUI,
command SDK, and optional Session RPC in sequence. It observes a strictly
advancing shared Desired State revision, refuses a stale SDK CAS and SDK repair
of TUI/RPC operations, and verifies a fresh Session sees the final selection.
That focused case passed on 2026-09-30. Broader cross-entry command-authority
conformance and the remaining management repair classes remain open. One real
fenced Product/Session fixture
compares CLI, RPC, and read SDK operation explanations after removing only
correlation and observation timestamps; the same fixture compares RPC and SDK
current previews under one fixed Product evaluation time. Admission fingerprints
include that evaluation time and may legitimately differ between live queries.
This is query conformance, not command-authority conformance.

The local `CodingPluginManagementCommandClientV1` is a separate command client:
it opens only an existing fenced Product, exposes the common management query,
and submits enable/disable/remove through a Product-scoped Harness Desired
State command adapter. The caller supplies an expected inventory revision and
operation ID; the owner journal decides replay and stale-version refusal. The
client can read an operation by ID without repair or mutation. It can separately
resume only its own pending A1 enable/disable/remove operation by reading the
original owner event and submitting exactly the same command. Unknown and
terminal operations are inert, and different Product, scope, actor, policy,
or Package install/update operations are refused. It neither
retries a conflict nor imports Package acquisition into an A1
command. A Product regression covers each action, same-ID replay, stale CAS,
an unfenced workspace without writes, rejection after workspace directory
replacement, and recovery after a simulated commit-before-terminal crash.
The client now rechecks the pinned workspace directory identity after binding
the Product management ports and before returning them to a command. A real
fenced Product negative first showed a replacement during that binding did not
refuse the command; after the fix it refuses with
`coding_management_workspace_changed` and leaves the Desired revision intact.
The same-workspace CLI/TUI/SDK/RPC command journey still passes. This narrows
the binding window but does not make workspace path checks an atomic Product
transaction guard.
Install/update still require the Package Product lifecycle; A2 repair actions
need separate owner commands and evidence. The guarded CLI
`--repair-plugin-desired-operation <operation ID>` uses the same narrow A1
replay helper under its own actor; its real Product regression covers recovery,
unknown and terminal no-write reads, conflicting CLI flags, and foreign actor
refusal.

A local A2 mechanism candidate now joins the Package owner's exact
`retryable_failure` attempt to Product transaction execution under one admitted
runtime epoch. It refuses stale attempt epochs, changed Source identity,
different runtime-admission identity, direct materializer entrypoints, and
failures whose operator action is not `retry`. The candidate stops at the
same runtime epoch. The durable v2 Package request fingerprint includes its
runtime-admission request ID, while a new one-shot CLI runtime receives a new
ID. Cross-epoch retry needs a separate owner-approved rebind/recovery contract
and pinned Source/cleanup evidence before an operator command can truthfully
claim to repair A2. A focused regression proves that a newly admitted runtime
currently refuses to retry an old A2 attempt before transaction effects. The
Product router identifies that exact case with `package_retry_rebind_required`;
changed Source and stale attempt evidence retain a generic contract refusal.

The cross-epoch contract preserves the original v2 ingress and its fingerprint
as immutable history. The Package journal now has a separate v1 rebind-decision
record: it names the exact A2 operation and failed attempt CAS, a new admission
request ID, and digest references for Source proof, cleanup evidence, and lease
state. It preserves the failed status and original request, rejects a conflicting
decision, and accepts exact replay without appending. Strict reads reject a
tampered decision identity. While a decision is pending, the old retry method
refuses to resume the attempt. An internal owner primitive now consumes only
the exact durable decision and its record CAS to claim the next attempt once;
reopen and exact replay do not append. A separate supersession record names
the prior decision, changes the proposed admission under an exact pending CAS,
and makes the old decision ineligible to resume. An ordinary second pending
decision remains invalid. These journal primitives do not verify the referenced proofs or
authorize execution. A Product owner must first verify the
original pinned Source and cleanup state under the new epoch guard. Product
execution consumes the decision through a versioned route request bound to
the new admitted receipt. It must not forge the old admission ID into a new
receipt or rewrite the original request.
The in-memory rebound route DTO now preserves that split. Transaction and
handoff adapters accept its explicit original ingress, selected decision, and
proposed admission, and reject a decision that does not precede the exact
resumed attempt. Product transaction execution stays closed by default until
an execution authority is injected by a guarded Product route. The local
Wheel Product injects a one-use, process-local authority for the complete
route and status claimed under its epoch guard. Its internal runtime method
rechecks Source, leases, and cleanup before resuming and executing the selected
decision.
A real Coding Product regression rejects changed pinned Source bytes before
claiming the attempt, then executes a valid data Wheel to a committed state
across two runtimes. The resulting external Plugin remains disabled until
separately enabled by Product management. A narrow POSIX Coding
`repair-retryable` CLI action now prepares and executes this path under one
live Product admission, with a nonzero exit code unless it commits. A real
Coding Product CLI regression refuses Source drift after Product open without
writing a proposal, recovers a crash after decision selection, then commits
under a new CLI runtime. No RPC route is
open. A third runtime can explicitly interrupt a previously claimed
`classified` or `acquiring` attempt only after proving the prior lease exited
and no attempt effects exist, then prepare a new decision and commit the Wheel.
Real Product and owner regressions cover both effect-free phases, a still-active
old lease, and quarantine residue. Selected `acquired`, `inspecting`, and `extracted` root
claims now have a separate cleanup-bound restart path. Selected
`resolving_closure` claims have a per-node cleanup-bound restart path. Later
phases remain open before a general operator repair command can open. The
Product crash fixture also stops after a Store staging receipt is durable but
before the `transaction_pinned -> staging` phase change. A later runtime
refuses pinned adoption while preserving the receipt and Package status. A
read-only POSIX Product checkpoint now verifies the exact plan, acquired pin,
staging receipts, native Store settlements, and physical trees, and reports
missing plan nodes. It rejects an unjournaled Store settlement. The root-only
crash fixture reads this checkpoint after restart. A Product guarded query now
joins it to selected Source bytes and exited admission leases; the same fixture
refuses Source drift without changing Package or staging evidence. A new
admission selection and missing-node recovery contract still must precede
continuation. The committed handoff finalizer independently checks the Product
proposal binding.
Startup handoff recovery can reconstruct this route after a rebound attempt committed
but crashed before opening its handoff, including under a third admission in
the same Store epoch; missing proposal evidence refuses activation. A native
Store regression exercises this recovery with a test-scoped execution
authority. It does not establish an operator execution route or later-phase
resumed-attempt crash recovery.

Effectful recovery uses an explicit restart boundary.
The current v1 `resume_rebind` inherits the failed attempt's phase, which is
safe only while a new attempt can still acquire from that phase without old
evidence. An `acquired` or later attempt already has evidence tied to its old
attempt epoch and physical quarantine identity; a newly claimed attempt cannot
reuse that receipt or silently continue at `acquired`. Product recovery must
first prove the selected admission leases exited, account for every durable
artifact and resolution fact, and settle exact cleanup targets with the
cleanup owner under the admitted epoch guard. A versioned restart decision
must then bind that settled cleanup, pinned Source, and lease evidence to an
exact failed-attempt CAS and explicitly start the next attempt at `classified`
for fresh acquisition. If a pin, staging set, publication, or handoff effect
exists, its own owner must first prove retention or reversal; an empty
quarantine directory is insufficient. The operator route remains closed until
crash/replay and negative tests cover every edge of that sequence.
The Package journal now has an internal v1 restart request and append-only
record for failed `acquiring` through `closure_verified` attempts. It binds
Source, cleanup, and lease proof references to the failed attempt's phase and
both CAS revisions, changes only the failed status back to `classified`, and
preserves the original request and history. Exact replay does not append;
changed references, stale CAS, a pending rebind, and a tampered record refuse.
An existing rebind decision can then claim the next attempt at `classified`;
its Source and cleanup references must match the restart record, including on
supersession and strict replay.
The journal does not prove those references. The internal Product owner now
verifies them for selected `acquired`, `inspecting`, and `extracted` root
claims, selected `resolving_closure` node sets, and a selected
`closure_verified` plan. The bounded `repair-acquired`, `repair-resolving`,
and `repair-verified` operator actions below cover those exact cases. General
later-phase recovery and operator policy remain open; the separate pinned,
staging, and published paths below have their own proof and settlement rules.

For staging recovery, a lifecycle phase alone cannot serve as a checkpoint:
the Store may settle a node and the staging journal may append its receipt
before Package advances from `transaction_pinned`. The read-only POSIX owner
checkpoint now joins the exact attempt, closure plan, acquired pin, every
recorded staging request, native Store settlement, and physical tree. It
accounts for missing plan nodes and rejects extra or mismatched receipts. Its
read is momentary and grants no execution authority. A complete verified
receipt set may use the existing candidate-free staging resume only after a
new admission is durably selected and the former lease has exited. A partial
set must reacquire the verified closure candidate from durable quarantine and
plan evidence before staging the missing nodes; receipt presence alone cannot
authorize that path. The checkpoint
identity and its CAS/replay rules must precede an A2 operator repair command.
The proposed next record is a distinct staging-adoption decision: it binds the
checkpoint ID, Source proof, pin receipt, current lease snapshot, new admission,
and exact Package operation/attempt CAS. Product writes the full admission
proposal before Package selects that decision; a later runtime may supersede it
only after proving the selected lease exited and revalidating the checkpoint.
Its execution route accepts a complete checkpoint and invokes candidate-free
staging resume, commit, and the existing handoff owners. It does not reinterpret
the earlier pinned-adoption v1 record as permission to resume staged effects.
The Package journal now has the inert staging-adoption request and append-only
CAS record. It preserves the same attempt and binds the checkpoint ID plus the
previous selected admission decision; replay, supersession, stale CAS, and
tamper checks are covered locally. The checkpoint ID excludes selection-only
attempt revisions, so a CAS does not change the identity of unchanged staged
bytes; the exact revision remains a separate decision precondition. The POSIX
Product owner now writes a full admission proposal before selecting the
staging decision, rechecks Source, lease, and physical checkpoint afterward,
and can replay the same selection without another journal append. Its lease
reader verifies every selected staging proposal and refuses a later admission
while the prior selected lease remains live. The separate Product execution
route consumes a one-use permit under the same epoch guard. For a complete
checkpoint it calls candidate-free staging resume. For a partial checkpoint it
reacquires the exact verified closure without a resolver or new Source effect,
reruns Product candidate admission, and lets the staging owner validate and
skip existing receipts before materializing missing nodes. The partial path
rechecks the physical checkpoint after candidate reacquisition and before any
new Store effect; a Product test corrupts the staging journal in that window
and observes refusal without a root settlement. Both paths then
commit and hand off.
Real Coding Product tests cover the stage crash, same-runtime selection replay,
successful commit, and a second crash after commit before handoff followed by
new-runtime recovery. Existing Product routes reject the selected staging
record. A real POSIX Product crash before the first staging effect covers the
zero-receipt partial path. A separate Harness Product fixture with a configured
local dependency now crashes after the dependency receipt, verifies the native
Store settlement and missing root, then uses Product Source/lease/checkpoint
owners, a durable staging proposal, the Product router/transaction, and handoff
to complete the original attempt. It refuses a live original lease and changed
dependency Source before selecting the proposal, and the dependency Store
settlement is not repeated. The Source and lease readers now admit an original
`transaction_pinned` attempt with no rebind history only under those exact
checks. A narrow POSIX Coding `loushang-package-repair` command now exposes
`inspect-staging` and single-invocation `repair-staging` through the fenced
Product runtime. The inspect action activates Product recovery and opens a
runtime lease but writes no selection for the inspected Package operation; it
is not a strict read-only management query. Repair prepares and executes under
the same live lease, and the CLI exits nonzero unless the Product returns a
committed disposition. A real Coding Product crash test runs the command after
a staged root receipt,
refuses changed Source without modifying Package or staging journals, recovers
from a CLI crash after selection, and commits on the next invocation. This
multi-node fixture uses a controlled lease snapshot, and a separate Linux
Product factory regression now exercises the same partial checkpoint through
two real Agent Sessions, epoch leases, Product runtime activation, Source and
lease preflight, the guarded staging adoption route, native Store settlements,
and Desired State handoff.
That regression refuses a live old lease, tampered dependency Store bytes, and
changed dependency Source before selection, then commits the missing root
without restaging the dependency.
For the later `set_published` edge, the Package owner now has a strict
read-only checkpoint that rejoins the complete, non-tombstoned published set,
all staged Store settlements, and an acquired retention pin. A guarded Coding Product
query joins that checkpoint to current Source bytes and an exited prior lease.
A real Product regression crashes after set publication, reopens under a new
runtime, reads this proof without lifecycle writes, and refuses Source drift.
The exact published checkpoint can now be selected through a new admission
and one-use Product commit permit. A second reopen supersedes an unexecuted
selection, while the old pinned route is refused. The explicit POSIX Coding
`inspect-published` and `repair-published` CLI actions exercise this recovery
through a fresh Product runtime; `repair-staging` refuses the published phase
without lifecycle mutation. A crash after the CLI records its published-set
selection leaves the operation in `set_published`; the next CLI invocation
reopens that selection and commits. Real Session RPC and TUI regressions also inspect,
refuse the wrong action without lifecycle mutation, and commit the published
set through fresh Product runtimes.
General A2 operator policy and Windows Product evidence remain open. This
dependency Product is a configured Harness fixture. Coding's current external
data Wheel admission intentionally requires one closure candidate and still
rejects dependencies.
The POSIX Coding repair CLI also exposes four explicit abandoned-claim actions:
`repair-unstarted`, `repair-acquired`, `repair-resolving`, and
`repair-verified`. Each invokes the matching Product cleanup/restart owner,
then prepares and executes a new exact rebind decision in the same runtime.
The unstarted Product owner checks selected Source bytes before interrupting
the old attempt. Four real Coding Product CLI regressions refuse changed
Source after Product open without lifecycle mutation, then commit the data
Wheel with Desired State installed and disabled. A crash after the old claim
becomes retryable can resume through `repair-retryable`. These four actions do
not authorize pinned or later transaction recovery, general A2 operator policy,
RPC/UI/SDK repair, or Windows Product repair.
For an exact `transaction_pinned` attempt before staging, the same CLI exposes
`repair-pinned` through the Product pinned-adoption owner. A real Coding Product
CLI regression refuses the wrong action and post-open Source drift without
lifecycle mutation, then commits the Wheel while keeping it disabled. A staged
prefix still uses `repair-staging`; a published set uses `repair-published`.
The selected pinned-adoption Product test proves activation can settle a
committed operation whose handoff finalizer crashed before opening the handoff.
The two handoff recovery owners now have selected-operation primitives. Product
activation admits `recover_handoff_exact` under one epoch guard, runs both
selected recoveries, and requires the requested operation's terminal handoff
state without activating ordinary all-operation recovery. Coding's separate
`repair-handoff` management action exposes that path before runtime activation.
A real Coding Product crash regression passed startup, explicit SDK, CLI, RPC,
and local TUI recovery; the SDK route refused an unrelated operation ID without
changing the pending handoff bytes, then settled the correct operation. RPC
has its own explicit transport action allowlist and validates the no-decision
terminal result; Coding SDK, CLI, and TUI use Coding's action registry.
General later-phase A2 repair still requires evidence.
The local Coding management SDK now binds the exact workspace identity and
returns typed pathless results for the same eleven inspect/repair actions. The
CLI and TUI now enumerate those actions from the SDK's single Coding Product
action registry, while RPC passes its requested action to that same validated
client. This keeps exposed action names aligned without granting a new repair
phase. The CLI delegates to this Product-scoped client service. A real Product
SDK case
refuses a mismatched action without writing the lifecycle, then commits a
retryable Wheel; replacement and invalid-operation cases refuse before Product
open. The SDK now rechecks that identity immediately after Product owner open,
before creating a repair runtime. A real fenced Product negative injects a
replacement at that boundary; the Product factory already refused the changed
workspace, and the SDK now reports its own exact
`package_repair_workspace_changed` code. All three local SDK boundary cases
passed on 2026-09-30. All seven CLI Product cases pass through the shared
service. The optional Coding RPC and local TUI adapters select this same
bounded Product service; generic Hosts do not register those routes. This does
not expose A2 repair in the public author SDK or grant a general repair policy.
The Windows Store adapters now have the same strict read interface and native
test cases, but no retained Windows run has accepted those cases and no Windows
Product checkpoint is composed. This remains a platform gate.
The Product cleanup reader now strictly loads the transaction pin, staging,
committed-set, and handoff journals without creating or repairing them. Any
pin history for the failed attempt or later staging/publication/handoff fact
for the operation blocks this recovery, even when quarantine is empty. A
pinned or published attempt still needs its own owner's settlement.
For a selected active `acquired`, `inspecting`, or `extracted` claim, the
Product can make three independent read-only observations: the later admission
has replaced every
selected lease, the original root Source bytes still match Product policy, and
the current physical quarantine root matches its durable acquisition sink.
The cleanup observation also scans the whole Store against known committed
roots and refuses pin history, later artifact/resolution effects, or cleanup
history. In `inspecting`, strict artifact evidence allows the optional root
verification record written before the phase transition; `extracted` requires
that exact record. The Product binding joins the exact attempt and resolution
identities in one admitted epoch query.
This query grants no mutation authority.
An internal Product mutation owner separately rechecks those facts, interrupts
the exact root attempt, records its inode-bound cleanup tombstone before
removing the physical root, settles the cleanup, and appends the versioned
restart at `classified`. Owner regressions cover a live prior lease, changed
Source, crash after interruption before tombstone, crash after physical removal
before completion, completed-cleanup restart, exact replay, and a fresh rebind
decision. The Product binding guards that owner call. A real Coding Product
regression reopens a third runtime for all three phases, observes the root, refuses Source
drift without a Package or cleanup write, performs the restart, and commits a
fresh Wheel after a new decision. The separate `resolving_closure` path below
handles selected dependency nodes. Fenced Coding repair SDK and CLI/RPC/UI
actions now route these phases through their exact Product owner checks; this
does not authorize a different Product or an unrecognized Package phase.
For `resolving_closure`, the cleanup reader now has a separate read-only node
account. It joins the selected dependency records to each node's exact durable
artifact prefix: no Source yet, Source only, acquired, or verified. A completed
plan requires every selected node to have acquisition and verification evidence.
The reader verifies recorded acquisition sinks, rejects an unselected artifact
node or a physical slot without Source evidence, and accounts for every direct
quarantine Store entry. After an exact Package interruption, a separate read
reconstructs each node's original inode-bound target and tombstone. It refuses
foreign cleanup history and a moved target, and can replay a pending tombstone
after physical removal or a completed tombstone beside another live node.
The Product binding joins the active node account with pinned Source bytes
and the complete live-lease snapshot under one admitted epoch query. The
mutation owner rechecks those facts, interrupts by dual CAS, records each
node's inode-bound tombstone before deletion, and restarts from `classified`
only after every target and the whole Store settle. Owner regressions cover
selection-only, Source-only, acquired and verified dependency prefixes,
physical removal before cleanup completion, partial multi-node cleanup,
foreign tombstones, a moved target, and a replaced Source-only slot between
preflight and interruption. A real Coding Product test reopens a third runtime,
rejects Source drift, and commits a new Wheel after recovering a root-only
resolving claim. The same real Product route now recovers a selected dependency
with durable acquisition evidence after refusing changed dependency Source.
Re-execution reaches `closure_verified` and correctly rejects that Wheel:
Coding's `local-data-only` policy forbids dependencies. Transaction-pin and
later recovery are covered by the separate paths below. A trusted
dependency-bearing Coding Product path remains open.
For a selected `closure_verified` claim, the Product now requires exactly one
verified plan whose node set, Source envelope, acquisition receipt, Wheel
evidence, digest, size, and extraction tree match the durable node records.
It rejects an absent or mismatched plan before cleanup. Its separate guarded
route interrupts, clears the exact nodes, and restarts at `classified`; owner
regressions prove root and dependency plan recovery, root-plan replay, and
mismatch refusal. A real Coding
Product regression proves root-only recovery, Source-drift refusal, and a fresh
commit. A trusted dependency Product path remains open; the bounded
`repair-verified` Coding command now uses this guarded owner path.
For `transaction_pinned`, a new read-only Product query proves the selected
claim, exact current and original verified plans, the configured recovery
identity, one still-acquired retention pin, matching graph targets and
classification, exited leases, pinned Source bytes, complete quarantine
slots, and absence of staging, publication, or handoff facts. The real Coding
Product path refuses changed Source and a released pin without changing the
lifecycle. This observation grants no pin release or restart authority;
the separate same-attempt admission decision and crash/replay route below
supply the bounded `repair-pinned` action.
The pin owner permits an earlier acquired pin only when the next plan has the
same exact target evidence. A fresh acquisition changes the receipt fingerprint
and physical sink identity; a real Coding Product restart experiment reached
that refusal, and a pin-owner regression now fixes it as an expected guard.
The A2 pinned mutation therefore keeps the verified attempt and its pin
intact. Its separate same-attempt admission-adoption record binds the exited
old lease, new admission, current Source, verified plan, acquired pin, and
absence of staging or later effects under exact CAS. The guarded Product route
calls the existing pinned-closure reacquisition with the unchanged attempt
epoch. A cleanup-bound restart at `classified` is not
valid for this pin state without a separate pin-owner release/replacement
protocol.
The Package owner now has an inert same-attempt pinned-adoption CAS record:
it preserves the verified phase, operation revision, attempt epoch, and
original request while binding a new admission ID to Source, closure-plan,
acquired-pin, and lease-snapshot references. Exact replay and decision
supersession have strict journal validation. Once selected, the existing
Product routes refuse the old admission before transaction execution. The
Product now writes the exact admission receipt to a separate proposal journal
before Package CAS, rechecks exited prior leases, pinned Source bytes, the
verified plan and acquired pin under the admitted mutation guard, and can
replay the selected proposal in a reopened Coding Product. Orphan proposals
remain inert. A second Product owner can supersede the selected proposal only
after the prior proposed lease exits; a still-live lease is refused. The
internal pinned route requires the exact selected admission and a one-use
Product permit. A real Coding Product test commits the original verified
attempt after adoption, another supersedes a selected but unstarted proposal
after runtime exit, and a third recovers a crash after commit but before
handoff settlement under a later admission. Source drift and released pins
refuse without changing the lifecycle. These internal routes do not authorize
an operator repair command by themselves; Coding's fenced repair client now
selects the exact `repair-pinned` Product action, with the later staging and
published phases using their separate owner paths.
Replay must recover after interruption before the rebind, after the rebind,
and after the attempt resumes, without executing an old or different Source.
If the newly admitted runtime dies after a decision but before execution,
the Product now has a durable proposed-admission binding and a read-only proof
that every admission selected by the Package decision chain has exited before
another lease can be considered. Orphan proposals without a Package decision
have no selection authority. The
journal has an explicit supersession CAS. Product mutation-side composition
checks Source, cleanup, old and proposed leases and appends the new proposal
before that CAS. A pending decision never silently moves to a third lease.
Changed Source, scope, owner, cleanup debt, active old lease, stale attempt, or
unadmitted new epoch must refuse before transaction effects. These are
preconditions of the current bounded Coding A2 repair actions; durable
decision recording alone is not a successful recovery result.
The local Wheel Source and Product policy now have a read-only root preflight:
they reopen the exact no-follow path under a byte cap, verify its pinned digest,
and recheck the original classification authority. This proves only the root
bytes observed at that moment. The cleanup owner now offers a strict, read-only
operation-level tombstone query that observes all known cleanup debt without
creating or repairing its journal. An empty tombstone result does not prove that
the physical quarantine Store has no residual attempts. The POSIX quarantine
Store now also observes exact old attempt slots with descriptor-relative,
no-follow reads and returns pathless store and attempt identities. It refuses
a completed tombstone identity moved to another direct Store entry. The artifact
evidence journal now has a strict read of one attempt's receipts. A Product
reader combines those receipts, resolution selections and plans, cleanup
tombstones, and the known physical attempt slots under the admitted epoch
guard; pending cleanup or a known residual attempt refuses. A final
descriptor-relative Store observation rejects unattributed files, links,
and other operations' uncommitted attempts. A real Coding Product regression
showed that committed builtin operations retain quarantine attempt roots, so
the observation now allows only exact private directories backed by both a
committed Package status and its bounded-acquisition receipt. Their names and
physical identities must match the receipt's pinned sink identity and enter
the cleanup proof digest. A real Product negative replaces one committed
attempt directory with a same-named directory and proves the rebind refuses
before writing a proposal. The Product rechecks this momentary observation
while preparing a durable decision. The result
is not a durable cleanup certificate. The Coding command composition rechecks
it before selecting an exact Product decision. The resolution journal
also has a strict, read-only snapshot of one attempt's resolution basis,
selections, and verified closure plan. An attempt interrupted before verification
can have selections but no plan; the Product preflight must check those exact
selections and pinned Source bytes. The local Wheel Product policy now has a
read-only check for the selected dependencies against its current authority
revision, exact versions and digests, and one aggregate byte cap. A Product-layer observation now
loads the failed A2 request and complete attempt-resolution evidence directly
from strict owner reads, then binds the Source proof digest to the failed
operation revision and all observed basis/selection/plan references. A late
selection changes that digest. The POSIX Product runtime now injects this
reader and runs its read through the existing epoch-guarded admission query;
inactive bindings and generic Products without this reader refuse. The
observation alone has no execution authority and is rechecked against the
current attempt before a durable rebind. A guarded Product preflight can now
join Source, lease, and complete-Store cleanup observations, rejecting mismatched
attempt identities. The underlying owner reads remain separate and do not
form an atomic authorization decision. The Product decision composition below
rechecks them under the epoch guard; later-phase resumed-attempt crash recovery
is covered only for the explicitly exercised phases below.
The Source and cleanup proof digests anchor to the failed operation revision,
which remains fixed while a pending rebind decision or explicit supersession
advances the attempt revision. A replay can therefore compare current owner
evidence to the exact durable decision while still using the latest attempt
revision for the next CAS. Changed Source, resolution, cleanup, or Store facts
change or invalidate those proofs.
An internal Product decision owner now joins the three observations, checks
the current admission, writes the inert proposed-admission binding, and then
records the exact Package decision or explicit supersession CAS. It rechecks
the pending decision and owner facts after the write. An earlier proposed lease
that is still live prevents supersession before either journal changes. This
owner is now composed only inside the POSIX local-Wheel Product binding. Its
prepare method runs under a fresh admitted Product mutation guard and is
selected by the Coding repair SDK/CLI/RPC/UI bindings. A pending decision with changed evidence
must remain closed until a new admitted runtime can supersede it. The
guard-level and owner-level regressions pass. A real Coding Product test now
opens two sequential runtimes, leaves a retryable failed operation from the
first, prepares and replays the decision under the second runtime's admitted
guard, and executes the selected decision to commitment while accounting for
retained committed builtin attempts. A three-runtime variant proves explicit
recovery of an unstarted claim and a fresh decision before commitment.
The bounded operator route also covers staging and complete published-set
recovery. Product CLI regressions exercise phase inspection, source-drift and
wrong-action refusal, interruption after decision selection, exact replay,
and commitment for both. RPC and TUI regressions exercise the same Product
bindings. Six focused Coding Product cases for `repair-acquired`,
`repair-resolving`, `repair-verified`, `repair-pinned`, `repair-staging`, and
`repair-published` passed on 2026-09-28. Ten additional reopened Product
cases for the RPC/UI acquired, resolving, verified, and pinned actions, plus
RPC staging and published-set crash recovery, passed on 2026-09-28. These
cases exercise the transport bindings through the Product owner. The full
recovery phase matrix and Windows execution remain open.
The transaction will reverify Source bytes before using them.

The original v2 Package request persists only the runtime-admission request ID.
The POSIX local-Wheel Product now writes a separate original-admission binding
after Package acceptance and before Plugin transaction effects. It records the
admission receipt and lease ID, replays the same admission without appending,
and refuses a changed admission or corrupt binding journal before effects. A
crash between Package acceptance and binding leaves an accepted request with
no relation; replay under the same admitted runtime can fill it. Cross-epoch
repair must refuse an older v2 attempt that lacks this relation. The lease
registry now supplies a Product read-only observation under the admitted epoch
guard. It checks that the exact original binding matches the failed request,
the old lease is absent from the complete live set, and the new runtime lease
is present under the same Store fence and root. It returns the owner snapshot ID
and revision without writing Package state. Product combines and rechecks this
observation with Source and cleanup evidence under a guarded rebind decision.
The physical cleanup observation remains a momentary read; it is rechecked
before the selected decision resumes. No operator command or later-phase
recovery authority follows from that proof.

The optional `submit_plugin_desired_v1`, `plugin_desired_operation_v1`, and
`repair_plugin_desired_v1` JSONL
RPC routes are available only when Coding injects its fenced Product client.
The submit request carries Product and workspace scope, Plugin ID, action,
expected Desired inventory revision and operation ID. The response is the
typed management operation, including a terminal stale-CAS failure when
appropriate; it does not turn a failed owner command into a successful
selection. The RPC route checks returned operation identity, refuses
cross-scope data and install operation payloads with Source identity, and
redacts Product exceptions. Generic Harness RPC Hosts
without that Product binding expose neither write command. A real Product
Session regression covers scope refusal, disable, same-ID replay, stale CAS,
operation lookup, the resulting Desired State, and the default-dark generic
Host route. A separate commit-before-terminal crash regression verifies exact
RPC-owned replay and cross-scope refusal. The repair result distinguishes an
unknown operation, an already terminal operation, and an observed pending
operation that was re-submitted; it does not claim the caller caused a terminal
state when another owner could have completed it concurrently.

### Evidence and consistency contract

Each answer identifies Product, scope, request, snapshot time, relevant owner
revisions, candidate Plugin/revision, selected contribution identities, exact
owner decision, and a finite status such as `selected`, `rejected`, `blocked`,
`unknown`, `draining`, or `restart_required`. It includes the responsible owner
and a stable diagnostic code. Raw credentials, private paths, arbitrary
configuration, Resource bodies, and model prompt text are excluded by default.
An authorized Session view can refer to persisted Model Input evidence; a
preflight view cannot claim that a declaration reached a model.

An assembled read is not a cross-owner atomic snapshot. It reports observed
per-owner facts and revisions, with provenance and any skew or missing owner
evidence. An optional bounded recheck can detect revision drift observed
during assembly, but equal revision vectors cannot prove cross-owner causal
consistency; content-addressed owners may also return to the same revision.
The result therefore never claims a globally `consistent` snapshot unless a
separately accepted owner capture contract supplies that guarantee. Drift or
missing evidence produces typed `stale_snapshot` or `partial_evidence` fields.
No query retries with writes, repairs pending tails, or presents a missing
owner fact as `active`. A Package A2 failure before management handoff remains
an A2/Package fact linked by exact operation identity; it is not inserted into
an A1 journal.

Read-only behavior covers adapter construction, binding acquisition, normal
queries, and failure paths. Query bindings must open existing evidence without
ledger tail repair, Product activation, or an A2 recovery call. Absent
workspaces, incomplete tails, and unadmitted epochs return explicit unknown or
error states without changing files or executing Plugin code. If an existing
owner has no truly inert reader, this view waits for one rather than using its
activating runtime constructor.

`preview_current` exposes the *new-Session* impact of the captured installed
composition; proposed-selection impact remains behind the candidate-overlay
gate above. Explain separately shows existing Session pins, pending Resource refresh,
and `restart_required` where the owner cannot refresh a sealed Provider or
dependency. A graceful disable affects future composition; emergency revoke
uses the existing stronger authority path. A read-only query can suggest the
next operator action but cannot take that action.

The internal Coding data preview currently covers the exact fenced Product
policy, selected Store roots, Product data Resource admissions, and a disposable
Catalog projection over Product snapshot, native, and embedded Resources under
the standard Coding loader profile. Its `partial_evidence` status remains
mandatory because it has not captured the actual Session invocation options or
an actual Catalog generation. The reported compiled Plugin IDs cover this
data Resource route and do not claim final Capability Provider selection. An
exact read-only capture of persisted global/project disabled-Skill settings
controls the CLI/RPC projection; session-local overrides remain an invocation
gap. A symlinked settings file is refused without reading the redirect. An
executable Provider is labeled `requires_authorized_preflight` only when it is
enabled in Desired State and requested by the composition set. A Product
composition conflict is returned with the responsible owner, stable
code, and conflicting admission fingerprints before any Catalog projection.
When `coding.base` is explicitly disabled, the preview uses the same independent
external Skill/Prompt Product composition as a new Coding Session. It reports
those selected Resources and their conflicts without including the disabled base
Plugin. With no selected external data Plugin, it projects the native and
embedded Catalog under the base-disabled source policy. A removed base Plugin
returns `product_requested_base_not_installed`, matching new-Session refusal.
The `coding-minimal` set does not request `coding.base`; this data-preview
route reports `coding_base_not_requested` as a blocked Product composition
when the base Plugin is enabled, rather than presenting an empty Catalog as a
successful selection.

## Author SDK: Simplify The Path, Preserve The Contract

### Four levels

| Level | Author input | Proposed experience | Publication gate |
| --- | --- | --- | --- |
| L0 native content | A file in a documented native discovery root for that Product and Resource kind | Place the file; verify through the kind's actual consumer or supported diagnostic. No Plugin manifest or SDK. Native Method invocation remains on its existing surface, not an implied Coding TUI/RPC route. | Existing native source and Product consumer semantics. |
| L1 data Plugin | Explicit Plugin identity plus owner-typed Resource declarations | Scaffold, build deterministically into a Product-compatible artifact, validate inertly, inspect the artifact, then use the existing Product installation route. Preview applies only to already installed composition at first. | Exact Resource owner and Product artifact/use proof for each kind. |
| L2 trusted in-process Provider | Existing `capability_provider`, required contract/facets/authorities/factory/disposer | Provide a template and local conformance recipe; preserve the stable PLC8 API and explicit host-equivalent trust. | Exact owner admission and verified Definition execution. |
| L3 Worker Provider | Versioned owner protocol and generated Worker client/server | Defer public authoring until PLC9 general admission and containment are accepted. | Platform evidence, narrow IPC, cleanup and recovery. |

The low-level `package()` stays a pure compiler of immutable specs. The local
candidate `write_package_tree()` creates a new author directory, rejects file
collisions and escaping paths before writing, and runs inert validation. A
separate, public deterministic artifact recipe must produce a wheel that the
actual Product accepts. Its
first profile is exactly the current Coding external data Skill envelope:
simple Plugin/distribution identity and version, one document-backed Skill,
no actions, no dependencies, only allowed wheel members and layout, and the
current 2 MiB compressed-wheel transport and 1 MiB extracted-tree budgets. A
generic SDK-valid package is not therefore a
Product-compatible wheel; build diagnostics must distinguish the two gates.
The wheel packager does not install or activate anything, and Product
installation revalidates the final wheel. A future higher-level command that
computes a Skill action's script digest does so from explicit source bytes at
build time and freezes those bytes in canonical output; runtime declaration
parsing never infers a digest from the mutable source tree. Existing
package/compiler and validation APIs remain supported; additions follow the
accepted SDK compatibility and engine-range policy.

The L0 guide must give one verified path per Product and kind. For the current
resource loader, a Product-selected project root uses `skills/**/SKILL.md`,
`prompts/*.md`, and `themes/*.json`; `AGENTS.md` is a separate instruction
convention. The guide should show the supported Coding Skill inspection and
Session use, and describe Prompt/Theme consumption only where the Product
currently has a concrete consumer. `methods/**/SKILL.md` belongs to the
current Method loader and its invocation surface; `methods/**/METHOD.md` is
not scanned by that loader today. Neither a Coding TUI nor RPC Method command
is implied. Native L0
diagnostics must name the selected root, consumer, and unsupported surface.

One short external example should exercise the complete data-only route using
the *public* recipe rather than a private test packager: source files ->
generated manifest/IR -> inert validation -> Product-compatible local wheel ->
explicit fenced Product installation -> new Coding Session -> exact Catalog
and Model Input evidence -> update/disable/remove explanation. The example
must use an identity accepted by the current Product envelope; a broader
generic SDK identity must fail the Product compatibility check with a clear
reason. This is a Product acceptance fixture, not an alternative installer.
Author documentation presents the L0 path first and moves to L1 only when
independent enablement, versioning, or removal is needed.

The local candidate now includes the
[Coding data Skill example](../../../../../examples/plugins/coding_data_skill/README.md).
Its public Skill wheel output was exercised through fresh Product cutover, CLI
install/enable/list/update/disable/uninstall, a new Session Skill Catalog view,
and persisted Model Input. A separate public Prompt wheel was exercised through
Product install/enable, coexistence with an external Skill, Prompt invocation,
and persisted Model Input. A candidate Theme wheel now has its own author CLI,
Product admission, selected Catalog descriptor, and Coding Screen consumer;
Method, Asset, and Source remain outside this Product profile. The Theme
candidate requires its separate rollout decision and does not claim Model
Input visibility. The author CLI now marks Product admission and use as
`not_checked` in both generic validation and Coding wheel build output;
neither an inert `valid` result nor a generated profile claims Product use.
On 2026-09-30 an offline build of the current universal distribution included
all 1,549 source Python modules and verified every Wheel RECORD entry. In a
fresh virtual environment without the editable source install, its installed
CLI fenced a new Product workspace, built a data Skill Wheel, installed and
enabled it, and reopened `review` as an effective
`product_selected_snapshot` Skill. The same installed CLI built, installed,
and enabled separate Prompt and Theme Wheels. Its read-only Product preview
listed all three external Resources and explicitly reported partial evidence
for exact Session Catalog generation, invocation options, and authorized
Capability preflight. Disabling only the Prompt removed its `review` descriptor
from a reopened preview while the same-name Skill and Theme remained selected;
the Prompt was then re-enabled. The installed read-only Coding SDK reopened the
same workspace and returned all three enabled Installations with no management
skew and the same partial Resource preview. The retained local report is at
`/home/dev/lsspace/.artifacts/plugin-plc9/installed-wheel-smoke-20260930.json`.
This installed-Wheel smoke proves the named packaging and Product selection
steps; the separate scripted-Model and Screen Product regressions remain the
Prompt Model Input and Theme rendering evidence. It does not establish
Windows-native behavior or broaden Worker admission.

## Resource Authoring: Publish Helpers Only With Product Use Proof

All Resource kinds compile through the same `resource_item` IR and one Catalog.
An owner-typed helper supplies mechanical schema, media type, locator kind, and
directory defaults; it does not choose Product activation policy or mint a
Resource load handle. Stable public identity and requested effects remain
explicit. A generic `resource.file()` must not flatten kind-specific validation
or claim that every item is model-invocable.

| Kind | Current evidence | Candidate author experience and gate |
| --- | --- | --- |
| Skill | Public `resource.skill()` and external data-only wheel/Session use are implemented. | Keep native `SKILL.md` as the default. Improve deterministic packaging and validation; managed actions retain separate exact Approval and containment. |
| Prompt | IR, native discovery, Catalog descriptor projection, `coding.base` contribution, and a local candidate external Product wheel/Session path exist. | The local `resource.prompt()` and wheel helpers remain candidates until final review. Product external artifact allowlist, selection/admission policy, exact Resource-owner admission, prompt assembly, persisted Model Input, duplicate-name rejection, and disable recovery now have real external package tests. |
| Theme | IR, native discovery, Catalog projection, and a local candidate external Coding Product wheel/Screen path exist. | The candidate `resource.theme()` and wheel recipe are limited to one bounded style-only JSON document. Product external artifact verification, `resources.theme` owner admission, Catalog selection, explicit `plugin:<name>` setting, visible Coding Screen style, malformed JSON refusal, duplicate Theme refusal, and new-Session disable fallback have real Product tests. Product owner rollout, Hosted Mux consumption, platform evidence, and refresh/restart policy remain separate gates. Theme is never model-visible. |
| Method | IR accepts a Markdown file, while `MethodLoader` still has a separate consumption path. | Keep current native Method workflow. Design the Method-owner/Catalog consumption seam and prove Product invocation and Work evidence before publishing `resource.method()`. A valid declaration alone cannot satisfy this gate. |
| Asset / Source | IR and Catalog candidate kinds exist, but no common Product consumer or model-use rule follows from that fact. | Keep owner-specific or package-local data paths until one concrete Product consumer defines media, load, visibility, and lifecycle semantics. Do not promise universal invocation. |
| Context and executable Extension | Native context conventions and Extension ownership differ from data `resource_item` kinds. | Preserve their respective owners; do not squeeze them into the L1 Resource helper set. |

The Coding Screen now reads only a selected Product snapshot Theme descriptor
with a Store revision reference from its Session Resource bundle. The current
screen receives that immutable content at startup when Product settings name
`plugin:<theme-name>`; disabled or absent selection falls back to Coding
defaults. Invalid selected content fails closed. The v1 document accepts a
bounded set of welcome, transcript, and Markdown style tokens, named or hex
colors, and boolean font flags; it does not accept markup, arbitrary text,
ANSI, actions, or file paths. A new Session and screen are required to observe
an enable/disable change. Hosted Mux still supplies its own defaults and does
not consume this Theme candidate.
The read-only Product preview now lists a selected Theme descriptor and removes
it after disable. A duplicate external Theme returns the same Product
composition conflict as a new Session. This is Catalog selection evidence;
the separate Screen test proves visual consumption under an explicit setting.

For each new public helper, acceptance requires a complete path: canonical
build and inert validation; Product-specific external artifact rules and
selection policy; exact Resource-owner admission; Catalog selection with
conflict/disabled diagnostics; an exact-generation Product consumer;
refresh/restart behavior; retirement; and, only when model-visible, persisted
Model Input provenance and replay. An IR-valid declaration, SDK-valid package,
Product-admitted package, Catalog-selected Resource, and actually consumed
Resource are distinct states. Negative cases must report the failed boundary
instead of presenting installation success as Product availability.

## PLC9 Closure And Sequencing

The existing PLC9 plan keeps its authority. This candidate groups the
remaining work by dependency without reopening delivered P0/P1/P2 behavior:

Progress reports use the five closure blocks below as a fixed scope. A block
is complete only when its stated Product journey and negative cases have
passing evidence on every required platform. Code written, declarations that
validate, test collection progress, and a partial-platform pass are not
completion percentages. The cross-cutting full regression, post-development
three-view review, and Git delivery gates are reported separately and must
all pass before the overall goal can close. The accepted decision to omit
pre-B workspace migration removes that migration work only; fresh B and
already-fenced B behavior, including no-write refusal of unfenced inputs,
remain in block 5.

| Closure block | Current evidence boundary (2026-10-06) | Remaining acceptance |
| --- | --- | --- |
| 1. Read-only visibility | Product-scoped preview and explanation paths have implementation and focused evidence. | Final integrated regression. |
| 2. Data Resource authoring | Skill, Prompt, and Theme authoring and their selected Product consumers have focused evidence. | Final integrated regression; no implied Method, Asset, or Source opening. |
| 3. Management transport | CLI, RPC, UI, and management SDK paths and repair actions have focused evidence. | Final integrated regression of the shared Product authority. |
| 4. Executable topology | Explicit Linux installed-Worker query and negative canaries pass, including ordinary Python SDK Sessions; default routing remains closed. Windows public Session direct, hosted, and both crash/reopen paths passed 4/4 in native CI run `37502903364` on head `8c3d6b87`; normal/partial-stage GC and crash GC passed separately 1/1 each, with verified zero-skip reports. The complete run passed. Local receipt-history commits still need an exact-head rerun. | Durable history retention, general third-party admission, current-head native Windows evidence and platform closure. |
| 5. Storage and B workspace | Sole Desired State selection and Product GC/private-data paths have focused evidence; Windows writeback code exists. | Native Windows production and recovery evidence plus final integrated regression. |

The 2026-10-07 Linux Worker continuation adds a Product-owned, digest-chained
history checkpoint candidate and a separate scope- and Store-bound committed
tip anchor. Real Product tests cover first-head interruption and recovery,
one-record rotation, append-before-head refusal and repair, stale-source tail
rollback, and head-before-anchor refusal followed by idempotent settlement.
The full non-live Worker candidate file passed 35 cases with 12 selected
host-runtime skips; exact import boundaries passed 165 cases. These results
strengthen block 4's recovery evidence but do not retire source histories,
enforce old-ID tombstones in writers, open general third-party Worker routing,
or replace the remaining native Windows and final integrated gates.

The post-development Astra architecture and integrity reviews found two
recoverable P1 defects. Ordinary explicit Linux Worker Sessions now renew a
bounded Capability owner admission only after rereading the same selected
candidate, owner policy, base graph, receipt, and native authority; a real
Product test covers delayed first use, a second renewal, and changed selected
bytes fencing the facet. The hosted first-Session Product case and the
unchanged low-level expiry refusal also passed separately. Windows Arch
restore now permits an unchanged target
Installation to resume its original publication after unrelated Desired State
transitions while rejecting a transition for the target Installation. The
portable journal and preview suite passed 6 cases; the Windows native
interrupted-restore case includes that unrelated transition but still awaits
its mandatory native CI report. The Astra author-experience review also found
that native Resource paths, native Theme consumption, and Worker candidate
installation preconditions needed clearer documentation; the author guide now
states those boundaries explicitly. None of these local results authorizes the
default Worker route or Windows production promotion.
Three focused Astra rereviews of those fixes found no remaining P0/P1 in the
reviewed architecture, restore-integrity, or author-experience surfaces. These
were source reviews, not substitute test or native Windows evidence. The
Worker protocol/example tutorial remains a P2 authoring improvement while
third-party Worker admission stays a developer candidate.
The explicit Python SDK routing status contract passed its two focused CLI
Product cases after the status value was narrowed to
`python_sdk_explicit_linux`.

This ledger records evidence boundaries, not weighted effort estimates. New
failures change the affected block's evidence status; they do not retroactively
change the denominator. The 2026-10-02 full Architecture run recorded 652
passing and two failing cases. Both failures were exact Coding-to-Worker
consumer inventories missing the new Windows receipt owner and journal; their
focused rerun passed after the inventories were updated. The October 3
Architecture rerun passed all 654 cases after replacing a stale count of
`self._admit()` calls with checks of the exact handoff recovery guard and
admission order. At that checkpoint, complete Coding regression remained
pending. Partial suite counters are not completion measures for any block.

1. **Read-only author and operator visibility.** Freeze an owner-revisioned
   preview/explain schema, preserve the current list and A1/A2 split, and
   demonstrate a data-only Skill through actual commands. Render actionable
   conflicts and unknown evidence. No default Package route switch follows.
2. **Data Resource authoring.** Add explicit build/scaffold support and the
   external Prompt then Theme verticals, each with its own Product acceptance
   evidence. Method, Asset, and Source stay separate candidate decisions until
   their consumer contracts exist.
3. **Management transport closure.** Route CLI/RPC/UI/management SDK through
   the existing application/Package Product owners, with compatible query
   versions, repair actions, and Product-scoped authorization. The public
   *author* SDK must not turn into a management authority. This step does not
   remove legacy enablement vetoes.
4. **Executable topology closure.** Retain explicit, default-dark Coding
   Worker canaries. General third-party authoring/admission needs separate
   owner protocol, provenance, required containment, Linux/Windows evidence,
   recovery, and Product opt-in. `remote_service` remains a separate candidate
   contract, never a local Worker with a URL. The
   [third-party Worker admission candidate](plugin-lifecycle-plc9c-third-party-admission.md)
   records the exact Product-selected Wheel and native evidence gates; it does
   not open the route.
5. **Storage and B-workspace closure.** Carry the accepted POSIX version and
   shared-dependency GC contract through Windows execution and production
   private-data and backup-owner bindings. Under the Product owner's accepted
   pre-B compatibility boundary, refuse unfenced old inputs without writing;
   support fresh and already-fenced B workspaces. Move every admitted Product
   selection to the sole Desired State writer, then remove legacy
   `manifest.enabled`/`source.enabled` peer vetoes for those B paths. Verify
   this order through real fresh and B-fenced Product entries. Offline root GC
   and private-data confirmation evidence do not imply those closures. Deletion
   remains distinct from disable, retirement, and removal.

   A production private-data deletion owner must identify data by Installation
   and recheck that ownership at commit. Persistent Product-backed
   `coding.arch.default` Sessions now prepare a private root under an exact
   `PluginInstallationKeyV1` digest and a nested Session digest. The Product
   runtime must have selected that Installation, and its selected builtin
   Source must still belong to the same fenced workspace authority. A real
   Product Session writes its cache there and reuses the path after resume;
   a foreign workspace scope is refused before directory creation. Existing
   legacy and ephemeral Session caches retain their Session ownership and
   retention. This establishes a genuine Installation-owned write path but
   does not itself provide deletion authorization or backup retention. The
   confirmation journal's authorization read now uses
   an existing shared lock, creates no lock for absent evidence, and refuses a
   partial tail without repairing it; its separate writer can recover that
   tail. A workspace cutover
   snapshot likewise cannot stand in for per-Installation backup retention
   evidence.

   A POSIX read-only Coding Arch deletion preview now binds the exact
   workspace Product owner, takes the same offline runtime quiescence and GC
   guard as Product root GC, rejects active Session leases, and fingerprints
   the Installation subtree with bounded file-content reads. Its serializable
   snapshot records exact member identities and content hashes. A new
   append-only start/rename/completion journal is pinned to the fenced Product
   state root and refuses conflicting or malformed history. It refuses foreign
   scope and unsafe members without changing data. A POSIX Coding Arch
   data-domain owner now rechecks a separately journaled confirmation and
   Desired State absence under the offline Product fence. It atomically moves
   the exact Installation tree to an inode-bound tombstone, records that move
   before removing members, and writes a durable receipt after physical
   deletion. Real Product tests cover active-session refusal, remove-before-
   delete, exact-scope deletion, restart replay, interruptions after rename
   and before receipt, and refusal when tombstone content changes. The generic
   coordinator accepts the domain-owned receipt on repeat delivery after the
   current preview becomes absent; stale plans without matching receipts
   remain refused. The local `loushang-plugin-private-data` command now binds
   that Product owner for Linux `coding.arch.default` only. Its separate
   `preview`, `confirm`, and `delete` invocations require an exact saved plan,
   a manually accepted fingerprint, and the journaled confirmation; the
   confirmation actor is the local effective UID. Product tests exercise the
   actual command across fresh processes and reject unsupported Plugin types.
   A separate POSIX Arch backup owner now copies the exact bounded Installation
   tree to a private immutable archive, verifies its manifest and file content
   on reopen, and supplies `retained` or `unknown` to the Product management
   read model. CLI `backup`, `backup-status`, and exact-ID `backup-verify` use
   that owner; a real Product test shows retention survives source deletion.
   CLI `preview` and the read-only CLI/SDK actions (`backup-verify`,
   `restore-preview`, `restore-confirm-verify`, and `backup-expiry-preview`)
   now use a narrow fenced Arch reader. It opens the epoch without repair,
   requires existing coordination and GC locks, reads Desired State and
   private journals strictly, and never constructs the writable Product
   application or runs management recovery. The deletion preview retains an
   unfinished same-Installation plan. Missing locks or partial journal tails
   refuse without creating or repairing owner state.
   Fresh CLI processes reopen both status and the exact archive after source
   deletion and refuse changed bytes. Tampered archive bytes or
   unsafe directory permissions downgrade status to `unknown`. Backup creation
   requires Product Desired State history for the exact Installation. New and
   interrupted backup file writes now refuse a zero-progress write instead of
   spinning; the resumed stage remains available for an exact retry. This is
   retention evidence only. An internal POSIX Arch restore owner now requires
   an exact verified archive, a removed Product Desired State, a completed
   deletion receipt for that archive's original target, and offline runtime
   quiescence. It stages the copied bytes privately, resumes an interrupted
   stage, publishes without replacing existing data, and accepts exact replay.
   A private start/completion journal now binds the backup to the latest exact
   deletion receipt and survives both copy interruption and publication before
   completion. A real Product delete/reopen/restore test covers tampered
   archives, foreign stage debt, both interruption windows, corrupt journal
   tails, changed existing data, and missing deletion evidence. The Linux
   operator CLI now offers `restore-preview` and `restore` with an exact
   accepted plan fingerprint; the Product owner rechecks the plan under its
   offline fence and permits exact CLI replay after publication. A separate
   private confirmation journal now records an explicit post-restore check of
   the verified archive, completed deletion/restore, and exact restored tree.
   Linux CLI `restore-confirm` and `restore-confirm-verify` issue and reopen
   that Arch Installation confirmation. A real Product test refuses confirmation
   before restore completion, changed data, changed archive permissions, and a
   corrupt confirmation tail; a fresh CLI process reopens the exact ID. This
   does not issue the migration `restoreTestReceipt` for a pre-B workspace
   snapshot. An internal POSIX backup-expiry preview now requires that same
   completed restore and independent confirmation under offline Product
   quiescence, then binds the current Desired State revision, exact archive tree,
   verified backup receipt, and restored target into an exact plan.
   Product tests refuse preview before completion and after archive, restored
   tree, or confirmation corruption. The Linux `backup-expiry-preview` CLI
   reopens the same plan across processes and refuses a changed restored tree.
   The Linux CLI now separately accepts that exact plan fingerprint and executes
   an Installation-owned archive expiry under offline Product quiescence. A
   private journal retains operator confirmation, `started` and `renamed`
   checkpoints, and a terminal receipt. The owner renames only the verified
   archive into an exact private tombstone, deletes snapshot-matched members
   through directory descriptors, and resumes either interruption window.
   Product tests cover interrupted rename recording, interrupted removal,
   `expiry_pending` projection, completed `expired` projection with independent
   receipt, and restart replay. Fresh CLI processes cover preview, explicit
   confirmation, execution, status, and replay. Private-data mutation RPC/UI
   routes, other private-data types, Windows, and broader retention policy
   remain open.
   In particular, the Arch backup owner requires offline Product runtime
   quiescence. A Coding JSONL RPC Host keeps an active Session runtime lease,
   so binding backup retention directly to that Host would produce a route
   that refuses its normal caller. A future mutation RPC needs a separate
   offline operator host with the same Product fence and a real end-to-end
   admission case; the existing CLI is the working backup path.
   Coding now also exposes an offline, Product-scoped Arch backup management
   client with typed `retain`, `verify`, and `status` results. It opens only an
   existing fenced workspace and delegates to the same backup owners as the
   CLI and Product management read model. The opened SDK client now pins the
   workspace directory identity and checks it before and immediately after
   Product owner opening, before any backup mutation. A real fenced Product
   negative first demonstrated that a stale client could read after the path
   was replaced; the fixed regression refuses both prior replacement and a
   replacement injected after owner opening without publishing a backup.
   The read-only `status()` also checks identity after its Product snapshot; a
   real Product negative first returned a result after a mid-read replacement
   and now refuses that result. These checks do not make a later backup
   operation atomic with workspace path changes; the Product backup owner
   still supplies its own offline fence.
   A real Product test verifies SDK
   retain, CLI exact replay, SDK verify, retained then unknown status after
   archive tamper, unfenced-workspace refusal, and the backup owner's refusal
   while a Product Session runtime lease is active. The same offline client
   now exposes typed restore preview/execution, completed-restore confirmation
   and verification, and separately confirmed backup-expiry preview/execution
   through the existing Product owners. One real Product journey restores and
   expires through SDK calls, then reopens the exact effects and terminal
   receipt through fresh CLI processes; the CLI-only journey remains covered.
   The complete CLI/SDK file passed five cases with zero skips or failures on
   2026-09-29, and its JUnit report was independently verified. A non-fenced
   workspace refuses the new reads without creating a Product root. These
   methods require offline Product quiescence; they do not make a live Session
   RPC route available or authorize private-data deletion.
   The 2026-09-28 non-live Harness gate passed Ruff, mypy, and 5,523 tests with
   102 skips after this client was added. Its focused real Product cases also
   passed independently; neither gate supplies Windows-native backup evidence.
   The existing Product management snapshot already includes typed
   per-Installation backup retention; `/plugins list` now displays that status
   only when the record matches the listed Installation. This is read-only
   visibility and does not grant backup expiry or deletion authority.
   Neither Package remove nor root GC may infer backup expiry.

The enablement migration journal now refuses first `finalized` without a
bound finalization authority that verifies the exact receipt and external
backup/restore/version-window evidence. Coding has not bound that production
authority. The current `restoreTestReceipt` field has no production issuer or
reader; the offline-restore mechanism and a retained pre-B snapshot do not by
themselves prove a restore drill for a particular migration. The compatibility
window therefore remains the current Product state; populated evidence strings
alone cannot close it. The Coding lifecycle regression exercises this Product
binding with populated evidence and confirms refusal leaves the migration
journal unchanged in `compatibility_window`.

A 2026-09-29 local feasibility drill built the archived pre-B source tag in
two independent offline directories with a fixed source-date epoch. Both Wheels
matched byte for byte; the historical CLI loaded from the Wheel and wrote the
legacy scoped `disabled_plugins` setting in an isolated workspace. This is a
test fixture for developing the restore path. The tag is a manual archive,
uses the same `0.1.0` package version as current source, and is not an approved
Product release or a sufficient downgrade/version-window policy. No migration
finalization authority or `restoreTestReceipt` is issued from this drill.
On 2026-09-30 the Plugin scope owner confirmed that no controlled old release
artifact is currently available and directed migration `finalization` to stay
closed. The compatibility window therefore remains the Product state while
other PLC9 work proceeds; the manual archive tag is not promoted to release
evidence by this decision. Here, "closed" means Coding must not transition an
old-workspace migration from `compatibility_window` to `finalized` or claim
production migration acceptance. It does not disable fresh-workspace Plugin
installation, typed Resource consumption, or the remaining PLC9 development.

On 2026-10-01 the Product owner made that scope decision: pre-B workspace
compatibility is excluded from this delivery. Migration `finalization`, the
old-release restore drill, and downgrade-window proof below are retained as
historical design material, not current PLC9 acceptance gates. Fresh and
already-fenced B workspaces still need one Desired State writer and real
Session verification; an unfenced pre-B workspace must refuse without writes.
The current boundary and refusal evidence are recorded under
"Accepted pre-B compatibility boundary" below.

The historical production finalization contract would bind one migration to
one completed restore drill before Coding supplied that authority:

1. A Coding Product owner reads the exact migration record in
   `compatibility_window`, including its Installation key, accepted journal
   revision, legacy-input fingerprint, and committed Desired State transition.
   It reopens the current B fence and verifies the genesis pre-B snapshot
   through the native snapshot evidence owner. A retained snapshot or a
   successful materialization alone cannot issue a drill result.
2. Under the Product offline quiescence fence, the owner runs the existing
   `PackageOfflineRestoreOwner` with an isolated restore namespace, the exact
   snapshot evidence, the native materializer, and a platform-approved legacy
   runtime activation owner. The legacy executable must come from a Product
   controlled, version- and digest-pinned release or backup artifact; neither
   a caller-supplied command nor executable bytes found inside the restored
   workspace can establish that provenance. The Product owner must retain and
   recheck this artifact identity across issue and finalization. It requires
   a matching materialization receipt,
   an activation receipt proving the old runtime cannot reach B, a successful
   bounded verification of the restored legacy state, and completed
   deactivation/process settlement. Unknown activation or cleanup remains
   debt; it cannot be converted to a passed drill.
3. A Product-private, append-only receipt binds the migration ID and accepted
   revision, Installation scope, B fence, snapshot receipt and evidence IDs,
   restore request, materialization and activation receipts, verification
   outcome, settlement evidence, and issuer revision. Exact replay returns the
   same receipt; a different migration, snapshot, namespace, or outcome is a
   conflict. Its reader reopens the native snapshot and migration history
   before finalization and refuses changed, missing, partial, or foreign
   evidence.
4. The bound finalization authority accepts only that exact passed receipt,
   independently verified backup retention, a tested roll-forward procedure,
   and a runtime/version window that rejects unsafe downgrade. The window must
   bind an immutable runtime release identity and Product protocol epoch as
   well as the package version, because distinct pre-B and B code revisions
   can both report `0.1.0`; a semantic-version comparison alone is insufficient.
   Coding holds
   the Product offline fence before entering migration finalization; the
   authority compares the journal's supplied locked migration record with the
   verified receipt and does not reopen that same journal from inside its
   callback. It rechecks external facts under the already held Product fence
   before the journal append. A failed check leaves `compatibility_window`
   durable and unchanged. Linux and
   Windows each require native end-to-end evidence for their own issuer;
   neither platform inherits approval from the other's contract tests.

The historical regression acceptance would include a real Product restore and old-runtime
verification, reopen in a fresh process, exact replay, changed snapshot bytes,
wrong Installation or migration ID, failed/uncertain activation, incomplete
settlement, stale B fence, partial receipt tail, and finalization refusal with
no migration-journal write. This gate is inactive under the accepted B-only scope.
The Linux and Windows legacy-runtime activation owners now offer a separate
`deactivate_required()` operation. It refuses a missing activation marker for
the exact receipt before claiming cleanup, while the original `deactivate()`
remains idempotent for rollback. A Linux native test starts the isolated old
runtime, reopens its owner, completes required deactivation, then proves a
second required call refuses. The Windows native case is included in the
Windows shell workflow but awaits a retained Windows run. This is a
settlement building block, not a durable restore-test receipt or a Coding
finalization authority.

The 2026-09-30 full non-live Harness regression of the current worktree passed
5,533 cases with 107 skips. It includes the Linux settlement changes below,
but does not supply a native Windows result, a live route decision, or an
approved old release.

The Linux owner now also has an explicit durable `settle_required()` path for
one activation. It fsyncs the exact activation marker as a settlement intent
before termination, verifies that the recorded process pair and original
process group are absent, removes the active marker, and publishes a canonical
settlement receipt. A read-only reopen requires the matching intent and
receipt, no active marker, the original process scope absent (or a changed
boot), and the same current-B root identity. Native regressions cover an
interruption before termination and another after marker removal but before
receipt publication; exact retry completes both. Corrupt receipt bytes and a
premature read are refused. A fresh Python process also reopens the completed
receipt after the original owner exits, then rejects the same receipt after
its canonical bytes change. The activation marker now binds the caller's PID
namespace identity as well as the boot and native process identities; same-boot
settlement from another PID namespace is refused rather than treating hidden
processes as absent. The reader and interrupted retry also recheck the exact
legacy command and sandbox profile; a changed owner cannot finish or reuse the
receipt. The older `deactivate_required()` entrypoint now writes the same
durable intent before termination and completes through `settle_required()`.
It still refuses a first call without an active marker and checks the same
owner and PID namespace before touching a marker whose process pair has
already exited.
Changed-boot cleanup never signals a possibly reused numeric PID. This closes
those Linux owner crash windows, but does not verify the restored legacy state,
pin an approved old release, or issue the Product migration
`restoreTestReceipt`.

The dark Windows AppContainer owner now writes a canonical, fsynced start
reservation before creating a runtime directory, AppContainer profile, ACL
grant, Job, or process. A matching active marker retains that reservation;
an interrupted pre-marker start instead blocks replay and optional cleanup
from claiming success. A proven synchronous rollback removes only its exact
reservation, while failed cleanup leaves it as explicit debt. This does not
yet repair that debt after a host crash. A read-only review requires the exact
request, materialization, controlled restored tree, current B root, and
pre-marker reservation, and refuses an active or settled runtime without
creating a missing lock. It supplies a future Product repair input, not a
cleanup receipt.
The owner also has a parallel durable settlement intent and receipt. It checks
the original process creation identity and Job
active-process count before cleanup, refuses an active Job whose original
process can no longer be verified, removes the AppContainer grants and runtime
directory, and writes the settlement receipt only after cleanup. Exact retry
can resume after an interrupted receipt write; a read-only reopen requires the
same activation, command/profile, current-B root, absent original process, and
empty or disappeared Job. The activation lock now opens through the pinned
Windows root without following a reparse point; a settlement read never
creates or initializes a missing lock. Initial activation refuses a
pre-existing named Job or AppContainer profile and never deletes a profile it
did not create during rollback. It also refuses an outstanding settlement
intent. A failed start now waits for its Job to become empty before revoking
grants or deleting the owned profile; an unproven Job leaves cleanup debt.
The AppContainer launch now supplies both security capabilities and the Job
list in its process-creation attributes, matching the existing Hosting Win32
pattern. A successful creation is therefore assigned to the kill-on-close Job
before the host can crash between creation and a separate assignment call.
The offline-restore launch now calls `CreateProcessW` with those attributes,
matching Hosting's AppContainer path and Microsoft's documented AppContainer
launch sequence; it no longer passes a null primary token to
`CreateProcessAsUserW`. The Windows-native activation and Job-failure tests
still need a retained run before this is production evidence.
The owner still checks Job membership before resuming the suspended process.
If Windows refuses the Job-list creation attribute, launch fails before a
child exists; it never falls back to a later assignment call.
If the membership check fails, it terminates and waits for the exact child.
Failure to prove exit retains the start reservation, grants, and profile as
cleanup debt.
ACL publication is tracked before each native write, so even a write that
publishes an ACE and then fails is included in rollback. A failed revoke
keeps the start reservation and refuses to report clean activation failure.
Replay validation and reopened cleanup use short-lived Job observation handles,
so they do not keep an original host's kill-on-close Job alive after returning.
The older
required-deactivation entrypoint
now creates the same durable intent before termination and completes through
`settle_required()`; it still refuses a first call without an active marker.
It checks the exact command/profile and current-B root before termination.
Retained Windows-native tests exercise
interruption, retry, changed-profile refusal, receipt tamper, and an abrupt
activation-host exit followed by settlement from a fresh process; the Linux
host only collects them as skipped. This is an owner mechanism awaiting a
native Windows report and a real old-release drill. A host crash before the
activation marker is written still needs native debt-repair and cleanup proof;
the settlement path starts from an active marker. The start reservation is
written before profile creation, so it alone cannot prove whether a surviving
profile was created by this attempt; repair must not delete a same-name profile
on that evidence alone. Atomic Job admission resolves the process-escape
window, not that profile-ownership question.
It is not a Product
`restoreTestReceipt` issuer and does not open migration finalization.

The first-B disabled-only review is a replayable decision input for step 5. It
reads the frozen settings projection under the first Product fence, binds both
scoped disable entries and the full snapshot receipt into a versioned review
identity, and rejects any configured Source or old Plugin state. The explicit
offline adoption command binds the review ID to a durable acceptance receipt
before Product bootstrap, then seeds the three builtins through Package Product
operations; interrupted calls replay the receipt. Default cutover still refuses
implicit adoption. This is a disabled-only POSIX slice, not full old-workspace
migration: configured Sources, old Plugin state, downgrade compatibility,
sole-writer selection, and Windows evidence remain separate gates.

For a POSIX workspace whose only old Plugin input is scoped
`disabled_plugins`, the offline operator sequence is:

1. Run `loushang-package-cutover --workspace PATH --prepare-legacy-disabled-review`.
   This commits the first-B fence and returns the frozen review ID. Known old
   Sources and Plugin state are rejected before that fence; the final snapshot
   review is repeated after it.
2. Reopen the same review with `--review-legacy-disabled-only` if needed. This
   action reads the first-B snapshot without changing settings or Product state.
3. Run `--adopt-legacy-disabled-review REVIEW_ID` with the reviewed ID. The
   Product writes a one-way acceptance before any builtin installation; repeat
   the same command after interruption. A different ID and a previously
   mutated Product Desired State are refused.

This migration route currently accepts only disables for the three checked-in
Coding builtins. Other Plugin IDs need a separate Source and migration decision.
For an existing first-B fence containing an installed local Plugin, the offline
`--review-legacy-local-plugin PLUGIN_ID` command can now return an exact,
snapshot-bound review. It reacquires the live original Source in a disposable
private directory under a read-only Product epoch, verifies its old lock and
desired selection against the immutable snapshot, and leaves Product Source and
Desired State absent. Changed original bytes refuse the review. An internal
Coding owner can durably accept the exact review after checking that this
Installation has no B Desired history; wrong IDs, changed Source, corrupt
receipts, and symlink replacement refuse. A read-only Product owner can reopen
the accepted receipt without creating state and must match a fresh review.
The explicit `--prepare-legacy-local-skill-review PLUGIN_ID` command selects
the pre-fence Skill admission callback, commits first-B only for its narrow
snapshot shape, and returns the exact review. The paired
`--adopt-legacy-local-skill-review PLUGIN_ID REVIEW_ID` command persists the
accepted review, binds its Wheel, installs and enables the old Skill according
to old Desired State, then seeds the three checked-in Coding Plugins. The
same reviewed shape now accepts scoped `disabled_plugins` entries only for
those three builtins. The exact review identity includes the entries; Product
adoption leaves each listed builtin disabled and replays from the frozen
snapshot. Real CLI journeys cover a project-scoped LSP disable and a
global-scoped `coding.base` disable alongside the old Skill. A foreign Plugin
disable refuses before the first fence. Both mixed journeys open a real
Product-backed Session and load the migrated Skill. The same explicit journey
also accepts installed old builtin Desired intent beside a local data Skill.
The builtin intent is visible in and bound to the review ID; an old disabled
`coding.arch.default` remains disabled in B Desired State after real Product
adoption. The ordinary cutover's read-only settled check recognizes that
reviewed builtin intent, and a fresh CLI process reopens the completed
adoption. A reviewed old LSP or Arch builtin removal now writes an `absent` Product
Desired State tombstone through management before builtin bootstrap; a fresh
CLI process reopens that state without resurrecting the Plugin. Old
Foreign removed IDs, unselected Sources, and extra old
journals remain outside this slice. The complete legacy inventory and
cutover CLI regression files passed all 70 cases on 2026-09-27, including the
then-current Base-removal refusal and mixed builtin-intent journeys.
Product Session selection now distinguishes a durable `absent` tombstone from
a never-seen Capability Installation. The former omits Arch while preserving
the base and migrated Skill in a real `coding-architecture` Session; the
latter still fails with `product_requested_capability_not_installed`. Both
base-enabled and base-disabled Catalog branches have focused Product tests.
Two explicitly adopted old Skills share one reviewed Arch removal command;
the default cutover refuses after only the first adoption and succeeds after
both, with exactly one Product Desired State tombstone.
An old workspace with only builtin Desired State history and no local data
Plugin now has a separate Linux migration path. The explicit
`--prepare-legacy-builtin-review` command checks the complete old snapshot
before the first fence; `--review-legacy-builtin-only` reopens the frozen
Desired journal and scoped settings without reading changed old live state.
The hash-bound review lists installed builtin intent and explicit Base/LSP/Arch
removals. Foreign removals refuse before the fence.
`--adopt-legacy-builtin-review` persists one Product acceptance before Desired
mutation, writes a reviewed absent tombstone or bootstraps current builtins,
and replays after interruption, including after a partial base commit. A
fresh CLI process then completes ordinary cutover; real Product-backed
`coding-architecture` Sessions omit an old disabled or removed Arch and mount
an old enabled Arch. A later
operator disable of `coding.base` remains selected on default reopen. This
same bounded builtin-only path now carries an old `coding.base` removal as an
`absent` Product tombstone. A fresh CLI process reopens it, and a real Product
Session starts through the no-base branch while current Capability roots remain
available. The base tombstone is never treated as a never-seen Installation.
This path also refuses a symlink replacement of its accepted Product receipt. It
binds a scoped old disable beside old installed-enabled intent; clearing the
live old setting after adoption does not reenable Arch in the next Product
Session. The builtin-only gate now also admits the exact old management
Service journals without a Package binding lock, when every operation is
settled and no retirement record exists. A real Service-written disabled
Arch and removed Base replay into Product Desired State; missing operations,
changed lock sentinels, and retirement records refuse before the fence.
After the fence, the review still reopens the frozen journal when the old live
operation file has changed.
This is sole Desired selection evidence for that bounded shape, not
for every supported old workspace. The path does not broaden the disabled-only
settings path or authorize other old Plugin kinds; full Windows old-workspace
adoption remains open.
The frozen Source projection classifier now validates settings paths with the
native path flavor, accepting Windows absolute paths while refusing relative
and parent-traversal paths. Its native Windows positive and negative cases are
included in the Windows shell workflow but await a retained Windows run; this
does not admit the old-workspace migration CLI on Windows.
The first-B legacy snapshot reader now accepts the fenced Windows Product owner
and selects the native authenticated snapshot store for read-only domain and
member evidence. A Windows Product test binds the legacy state observation to
the current fence, reads the captured Source projection, and classifies an
empty fresh-workspace Installation inventory through that owner. A second
native Product test now carries a first-B snapshot through isolated Windows
materialization, AppContainer activation, and required deactivation while
checking the B root stays intact. It is included in the Windows shell workflow
but awaits a retained native result; it does not issue a production restore-test
receipt or run a provenance-pinned old Loushang verifier. The real Coding
Windows first-B test now makes the same restore and required-cleanup journey
through Coding's fenced Product and verifies the restored Source projection,
unchanged B fence bytes, and retained current B root. It also awaits the native
report and does not supply a finalization receipt. The CI scope selector now
routes standalone Coding Package Windows and migration changes to the
`windows-shell` workflow; all 49 change-gate unit tests pass. A separate native
test exercises read-only inventory and review of a frozen disabled
built-in Desired State journal, including a changed live old journal after the
fence. That test now also exercises a narrow Windows Product receipt: the
exact reviewed ID is accepted once through a private, native
descriptor-rooted no-replace publish. The native test interrupts publication
after the complete stage is written: read-only acceptance status refuses to
report that stage as absent, while the exact write retry finishes it. Another
exact retry reopens the accepted record. The
Windows path requires an untouched Product Desired revision before this first
acceptance, whether the journal is absent or empty. An explicit internal
adoption candidate now reopens the accepted
review through the Windows Product owner and replays built-in selections into
the sole Product Desired ledger; its native test expects the old disabled Arch
to remain disabled while Base and LSP are enabled, then captures Base through
a Product runtime, refuses Arch as unselected, and replays the same adoption
after Product reopen. An operator Product disable of Base between those replays
must remain in force, proving the old review does not become a second Desired
State writer. The Windows CLI now has a builtin-only prepare/review/adopt
candidate behind the still-disabled route gate and an explicit hidden
`--windows-candidate` flag. A native case checks the initial refusal, exact
review replay, invalid or empty review-ID refusal, adoption retry, and Product
Desired selection. The candidate also treats empty unsupported old-action
values as requested actions, so they cannot fall through to fresh bootstrap.
The ordinary old-workspace CLI remains closed; these cases await a retained
native run.
Nonempty local Installation inventory, an admitted operator Windows migration
command, and the general Windows old-workspace write route remain separate
gates.
The complete Linux old-Installation inventory regression passed 32 cases on
2026-09-29 after the common first-B reader admitted the Windows fenced owner;
this does not supply native Windows evidence.
The complete inventory and cutover CLI files passed 75 cases after this
path was added; the subsequent enabled-Arch and receipt-replacement changes
passed five focused builtin-only cases and a separate focused absent case;
the later scoped-setting case passed with all six focused builtin-only cases.
An old local lock whose Plugin is already absent in Desired State now has a
bounded Linux adoption route. The read-only old journal projection preserves
the exact transition history; admission proves each current lock head was
installed from that lock and later removed, refusing a missing install or a
changed Source digest before the first fence. For a snapshot with no active
local Installation or configured Source, `--prepare-legacy-removed-review`
commits the fence and returns a hash-bound review. The paired
`--review-legacy-removed-only` reopens frozen inputs, and
`--adopt-legacy-removed-review REVIEW_ID` durably accepts them before writing
Product absent tombstones and bootstrapping builtin choices. Default cutover
refuses an unaccepted removed local lock and replays an accepted one. Focused
Product CLI tests cover an interrupted acceptance, fresh process, changed old
live state, symlinked acceptance, two pre-fence history negatives, and replay
after the first tombstone of two removed local Plugins. This
route requires the exact old snapshot shape. It now admits a removed local head
that was reinstalled before its final removal: the review binds the last
install/remove epoch to the lock head, while the old ledger verifies the full
earlier history. A changed final reinstall digest is refused before the first
fence. A removed local head that was updated before its final removal now uses
review version 2. The old Desired journal's staged update transition must
carry a contiguous predecessor and final Package Revision matching the lock
head; the V2 review names the last install, final update, and remove operation.
The V1 review bytes and acceptance IDs remain unchanged for histories without
a final update. A changed update head is refused before the first fence; the
accepted V2 review replays through the CLI into a Product absent tombstone.
Two removed locals, one with a final update and one without, also share a V2
review; the accepted Product tombstones replay after interruption between them.
The removed-only path now also admits the exact old management Service shape
for a disabled install, update, and remove. It freezes the Desired and
management operation journals plus their lock files and the two retirement
lock files. The Harness management decoder checks complete operation records,
duplicate JSON keys, and a contiguous revision chain without reopening or
repairing the old source. Coding cross-checks every settled operation against
the frozen Desired transitions, requires every Desired transition to have an
operation, requires the final update to match the lock head, and binds the
operation journal digest into the V2 review. Unsettled
operations, a changed lock sentinel, or a different update head are refused
before the first fence. The real Service-written Product
journey and its negatives passed focused cutover CLI cases, including the
older V1 and journal-only V2 paths. The same exact Service shape now admits
active local Skill, Prompt, and Theme heads updated while disabled and then
enabled. Both the pre-fence admission and frozen first-B inventory cross-check
the operation journal, Desired transitions, and lock sentinels. Missing
management operations and changed locks refuse before the fence. A changed
old live operation file after the fence does not change the frozen review. A
Product Session consumes the migrated Skill. A mixed real Service
history with one updated active Skill and one updated removed Skill also
replays through the required removed-first adoption order; the Product Session
shows only the active Skill. The Harness retirement-intent and retirement-set
decoders now replay frozen bytes without opening the old journals. For an
active local Skill updated while enabled, Coding requires exact Desired,
operation, intent, and set correspondence plus a nonempty owner-target plan
whose every outcome succeeded. A real Service-written update that returned
`restart_required` then crosses the first fence, adopts into Product, and
loads its Skill in a Product Session. Collecting or retiring sets, an empty
plan, failed outcomes, changed retirement bytes, and missing evidence refuse
before the fence. After the fence, changing the old live retirement files
does not change the review. The removed-only path now also accepts the exact
old Service shape with an enabled update followed by removal when every old
retirement intent has a nonempty plan and all owner outcomes are settled. It
binds the frozen retirement bytes into the first-fence receipt and replays an
absent Product tombstone. The same exact old Service shape now also accepts
an enabled local Skill removed directly after installation, with no update:
the V2 review binds its final install head and complete management journal.
A mixed active-and-removed Service history with either settled retirement
shape adopts in removed-first order and loads only the active Skill in a
Product Session. Collecting sets, failed outcomes, changed frozen set bytes,
and missing evidence refuse before the first fence. Windows old-workspace
migration remains open. The complete Linux cutover CLI file
passed 95 cases before the direct-removal extension on 2026-09-28; the 11
focused removed/mixed Service cases passed after that extension. The related
Harness intent, set, and staged-update files passed 39 cases. These results
do not establish Windows or full old-workspace migration.
The Harness Instance owner now has a read-only frozen-capture decoder that
replays an old `instance-runtime.jsonl` byte string against frozen Desired,
retirement-intent, and retirement-set snapshots. It uses the live ledger's
event replay and source consistency rules without opening or repairing the
old file. Native Harness tests cover an active direct-host lease, a fully
retired Instance, incomplete and duplicate-key captures, invalid UTF-8, and
Desired source mismatch; the complete Instance Runtime file passed 17 cases.
For a removed-only local Skill, Coding now admits one exact additional old
Service shape: the Instance runtime file and lock, an empty security-acceptance
lock, and the complete retirement journals. The first-fence and frozen
first-B reads both require every Instance to have completed graceful
retirement with no open family. The Product absent tombstone replays after
explicit review acceptance, even if the old live runtime bytes change after
the fence. Open leases, corrupt runtime bytes, a changed lock, and a security
acceptance journal refuse before the fence. The 16 focused removed/mixed
Service cases passed with this slice; the inventory regression had one stale
Base-removal refusal expectation, now corrected and passing, while its other
31 cases passed. The same exact fully retired Instance shape now admits an
active local Skill whose old enabled revision was retired by an update while
the new revision remains selected. Admission verifies the frozen runtime
before the first fence; first-B inventory checks it again before adoption.
After explicit acceptance, a real Product Session loads the new Skill even
when the old live Instance bytes have changed. Open leases, corrupt runtime
bytes, a changed lock, and a security acceptance journal refuse before the
fence. All 12 enabled-update cases and 13 adjacent local Skill pre-fence
inventory cases passed. A mixed active-and-removed local Skill workspace with
one fully retired old Instance also passes removed-first adoption and loads
only the active Skill in a Product Session after the old live Instance file
changes. For a removed local head with an exact binding lock, the immutable
first-B snapshot may retain the old `installed` and `plugin-revisions`
directories. They remain inert in the old root and private restore bundle;
the new Product Store neither imports nor deletes them. The V1/V2 removed
review names their top-level roots in `retainedStoreRoots` and binds that list
to its review ID. Real Product cutover cases preserve old Revision and checkout
bytes, while a symlink in the old Store is refused before the fence. The
three Store cases and three V1 install/remove review cases passed. Active
current-revision Instances, continuity sidecars, broader Store/GC retention
policy, exact owner-reference closure, production backup ownership, and
Windows old-workspace migration remain open.
An ACTIVE current-revision Instance is not equivalent to a retired one: its
direct-host family remains open by contract, and the Instance ledger forbids
releasing that family while the Instance is ACTIVE. The POSIX first fence
excludes registered old processes, but the registration owner cannot discover
older binaries that bypass registration. Admission of this shape therefore
requires a separately proved deployment launch-coverage and downgrade-refusal
gate, plus an explicit Product handoff rule for the frozen direct-host reference;
quiescence alone must not silently erase it. A real legacy Skill review test
keeps an ACTIVE current Instance and confirms refusal before the first fence.
The complete POSIX cutover CLI regression passed all 115 cases on 2026-09-28
after the retired-Instance and retained old-Store slices. This verifies the
explicitly admitted migration shapes; sole Desired State selection for all
legacy workspaces and Windows adoption remain open.
A mixed set of active local data Plugins and already removed local heads uses the active
Plugin's typed `--prepare-legacy-local-*-review` command for first-fence
admission. That admission verifies every removed head's install-then-remove
history alongside every active Resource Wheel. The operator then reopens the
frozen removed-set review, accepts it before any active local adoption, and
adopts each active Plugin through its typed command. Active acceptance and
ordinary cutover both require the removed-set Product receipt and replay its
tombstones before treating the whole workspace as settled. Product tests cover
both unconfigured and scoped configured active Sources, a refused active-first
adoption, and an unproven mixed removal rejected before the first fence. A
real Product-backed Coding Session loads the surviving Skill and omits the
removed Skill; after an operator Product disable, ordinary cutover replay
preserves that later choice and the next Session omits both Skills.
The same exact-history removal review can preserve an old Base tombstone beside
an already removed local Plugin. The active local data review also binds a
removed Base beside its accepted Skill, and a fresh CLI process reopens the
whole adoption. A real Product Session selects the Skill with no Base while
retaining the current Capability roots. For an active Skill plus a removed local
head, the removed-set and active reviews now share one Base tombstone operation
under the first fence; configured and unconfigured Source journeys both settle
with exactly one Base transition. These are explicit Linux migration
shapes; an unreviewed removal remains refused before the first fence.
The complete `tests/coding/test_package_cutover_cli.py` regression passed all
60 cases on 2026-09-28 after these Base and mixed-removal additions. This is
Linux cutover CLI evidence, not Windows migration or sole-writer rollout.
After admitting the final reinstall/removal epoch, the same complete suite
passed 62 cases on 2026-09-28; the new positive covers first-B review,
acceptance, and Product absent replay, while the changed final head is refused
before fencing. After the final-update V2 and mixed-head replay additions, the
complete cutover CLI suite passed 65 cases on 2026-09-28. A focused Harness
management test also exercised the pure captured-operation decoder with valid,
truncated, duplicate-key, and discontinuous-revision records.
The local-data path also supports configured `plugin_sources` entries that
name any subset of the 1–16 installed local Skill directories across global
and project settings.
The Source path and scope are bound to each review ID; an
accepted Product receipt is prepared before clearing that scoped setting and
settled before the Skill is published. Settings drift is refused, and an
interrupted clear is replayable. A restored old Source blocks default reopen.
Project and global scopes both open a Product-backed Session and load the
Skill after consumption. Two-Skill journeys cover separate scopes, two paths
in one scope, and a configured/unconfigured mix. They refuse a changed second
path, an unreceipted manual removal, and a damaged first consumption receipt;
the second same-scope clear replays after an interrupted settlement. For
multiple old Skills, each Plugin receives its
own reviewed acceptance and Product install; default cutover requires all of
them to settle. A real two-Skill Session loads both after the first original
Source disappears. An operator disable of LSP between adoptions remains the
current Desired State. The base-enabled Session
composition now consults Product Desired State before capturing requested
LSP/Arch roots and rechecks those selections at Session publication and
Resource refresh; a disabled LSP is omitted rather than treated as a missing
Product root. A later Product management enable makes LSP available to the
next Session even while the frozen legacy settings field still lists it as
disabled; an `always` mount makes its Tools visible, and the migrated Skill
remains selected. The Product Session branch now passes no legacy
`disabled_plugins` input to the old Plugin assembly; the legacy branch keeps
that input through the migration window. Adoption is replayable after
an interrupted acceptance or install; after binding, a restart
can replay without the original Source. The default cutover does not infer this
acceptance. Once the explicit journey has settled, the ordinary cutover
reopens it through read-only first-B, Source, handoff, and Desired evidence;
an incomplete journey is refused, and later operator disablement remains in
force. The Product owner binds the accepted Wheel's
exact bytes to the B Source catalog. Product policy reopen joins the binding
to the frozen first-B acceptance and retained Wheel digest, so the captured
Wheel remains verifiable even if the original Source later disappears;
unaccepted bindings fail closed. A cached Coding Product owner detects a newly
bound legacy Source and reopens its policy before serving a new Session. An
internal Coding install owner now sends an
accepted data-only Wheel through the real Product Package transaction with a
stable operation ID, verifies the settled Desired handoff, and replays its
receipt after the original Source disappears. The Product candidate gate checks
the legacy Wheel's exact wrapped distribution and permits only one bounded
Skill, Prompt, or Theme data declaration matching its accepted owner;
executable members fail before installation. The initial B selection is
`installed_disabled` even when the
old selection was enabled. A separate internal owner verifies the settled
install transition and accepted old enabled selection before submitting one B
management enable. An accepted old disabled Skill stays disabled. The owner
replays the exact enable, refuses an intervening operator disable, and exposes
the enabled Skill through Product Store selection and real Session Resource
loaders with `coding.base` both disabled and enabled. The Capability composition
derives exact owner trust classes from its selected candidates. The read-only
Product preview shows the Skill with base disabled and enabled. The next
Session and preview omit it after operator disable. A mixed Product Session selects that
migrated Skill beside a newly authored data Skill. Disabling only the migrated
Skill leaves the other selected in the next Session.
The native cutover now accepts an optional Product snapshot admission callback
after capturing and validating immutable old inputs, while still holding
exclusive quiescence, and before creating the B namespace or first fence.
Coding's callback currently admits 1–16 installed local Skills. Before the
first fence it reacquires and checks every original Source against its old
binding; each bounded Wheel must contain a single document-backed data Skill.
The global and project `plugin_sources` lists may contain any subset of the
1–16 old Skills, including multiple paths in one scope. Every configured path
must be the exact canonical directory recorded by its old Installation, and
duplicates are refused. Each configured review identity includes its scope;
accepted adoption durably records intent, clears only that scoped setting,
and records completion before Product publication. The next adoption joins
the frozen path order to settled receipts under the settings transaction and
removes only its own path; an unconfigured adoption checks that same list.
A retry consumes a prepared record without overwriting changed Source paths,
while default cutover requires every settled record and absence of those old
Sources. Real Product Session loading
and interrupted replay verify this path. The gate still refuses other old
Resource kinds, executable members, additional or mismatched configured
Sources, and ambiguous Installations. Broader old state and its operator acceptance
journey still need Product decisions. Complete workspace selection and
default-route promotion remain open.
The old local Wheel inspector now distinguishes exact single Skill, Prompt,
and Theme candidates and rejects extra members. The new
Prompt acceptance v2 binds its Resource kind into the receipt identity,
refuses a Skill passed through the Prompt choice, and reopens against frozen
first-B evidence after the original Source disappears; existing Skill v1
receipts keep their exact wire shape. The old Skill CLI still refuses a legacy
Prompt. The separate Prompt prepare command admits a type-selected Prompt
before the first fence and verifies every other old local data Plugin;
selecting Prompt for a Skill or Skill for a Prompt refuses the fence.
The Source binding now carries a Prompt v2 Resource kind, verifies it against
the accepted receipt on append and replay, and projects a distinct trust class;
Skill v1 records retain their exact wire shape. Product precommit, selected
Root, and Coding composition enforce that class as `resources.prompt`. The
internal Product path installs and enables the accepted Wheel after the old
Source disappears, loads its Prompt into a real Session, and reconstructs the
persisted Model Input after transcript reload. Exact install and enable replay,
operator disablement, wrong type at the first and later fence checks, and
changed controlled Wheel bytes have negative or replay evidence. The explicit
Prompt prepare and adopt CLI commands complete the operator route, and the
ordinary cutover only reopens after every typed adoption is settled. A real
two-Plugin Product Session loads one Skill and one Prompt after either adoption
order, including removal of the first original Source. A shared canonical name
is admitted across Skill and Prompt kinds while duplicates within one kind
still refuse. The bounded mixed set allows at most 16 old local data Plugins.
Two distinct old Prompts pass separate explicit adoptions and are consumed by
one Product Session; duplicate Prompt names refuse before the first fence.
An old disabled Prompt remains absent after adoption; a later Product
management enable makes a new Session expand it, and ordinary cutover plus
Product reopen retain that selection after the original Source is removed.
Old Theme now has its own v3 acceptance and binding, explicit typed CLI
adoption, Product-selected Session Theme, visible welcome-panel rendering, and
disable fallback. An old disabled Theme stays unselected until a Product
management enable makes a new Session render it; ordinary cutover and Product
reopen retain that selection despite the frozen old disabled intent. Changed
controlled Wheel bytes refuse Product reopen. Invalid Theme JSON and duplicate
Theme names refuse before the first fence; a mixed Skill/Theme set settles
through separate reviews.
The old Theme route also accepts the exact Theme Source listed in project
`plugin_sources`: its typed review binds the project scope, adoption clears
that path before Product publication, and a real Product Session renders the
selected Theme after the original Source directory is removed. Both the
configured and unconfigured Theme journeys passed without skips or failures
on 2026-09-29, with an independently checked JUnit report. This covers this
explicitly reviewed Theme shape; an extra or foreign configured Theme Source
refuses before the first B fence. It does not admit arbitrary old Source
settings.
Default adoption remains closed.
The full `tests/coding/test_package_cutover_cli.py` POSIX regression file
passed all 35 cases on 2026-09-27 after the shared data adoption call site
and its fault-injection target were aligned. This validates those explicit
cutover paths; it does not establish general old-workspace migration or
default-route promotion.
The new v1 data-Wheel author manifest uses exact fields and rejects an
`enabled` field at Package candidate admission; it cannot introduce a second
enablement writer through that route. Generic preflight now treats an exact
Product selection of a published revision as authoritative: neither its
`manifest.enabled` default nor its `source.enabled` availability can veto it.
This applies to every trusted Host caller of generic preflight, not only B
Product callers. Revocation must change Product selection, Source trust, or
Approval; Source availability still governs acquisition and update. Legacy
resolution retains its separate compatibility behavior. The accepted pre-B
compatibility boundary removes old-workspace migration from this gate;
legacy-route removal remains tied to the separate default-route decision.
For the already Product-selected Coding data path, the selected-root capture
now projects effective enablement from Product Desired State. It preserves the
verified manifest bytes and digest but does not let an old unversioned
`manifest.enabled:false` veto a later Product management enable. A real old
Prompt migration leaves that original field false, is absent while Product
Desired State is disabled, then becomes usable in a new Product-backed Session
after management enable. The same old field remains false in an adopted Skill
that a real Session loads, and in an adopted Theme that a new Session renders
only after Product management enable. The stable-manifest control cases also
passed. Generic preflight requires an exact Product selection and refuses a
published Plugin that is absent from it; a disabled manifest or Source flag
alone no longer vetoes a selected published revision. These three Resource
paths are bounded sole-Desired evidence, not a removal of legacy routes for
all workspaces.
The Product composition boundary also compares the projected name, version,
metadata, manifest digest, and contribution index with the freshly verified
selected manifest before preflight; only effective enablement may differ from
the old artifact field. All three old-manifest Product Session journeys passed
after this lineage check. Reviewed old `plugin_sources` entries are path lists
consumed by adoption; they have no separate persisted Source `enabled` bit.
When `coding.base` is disabled, external data Skill and Prompt Plugins now
compile from their own Product Store selections and Resource owners. A real
Session consumes both, persists selected Prompt text in Model Input, and omits
only the Plugin subsequently disabled in Desired State. Duplicate Prompt
identities still fail before publication. Capability Provider composition and
data Resource composition keep separate exact owners under the same Product
runtime binding; a change in either selected Store root requires a new Session.

Default-route promotion is a separate Product decision after supported-platform
tests prove fresh and already-fenced B workspaces, sole Desired State selection, real
author artifacts, failure/repair, and old Session pins. No candidate Resource
helper, preview command, or management transport silently enables it.

### Accepted pre-B compatibility boundary

Historical boundary, superseded for ordinary startup on 2026-10-15 by
[ARD-008](../../decisions/accepted/ARD-008-workspace-upgrade-compatibility.md).
Existing unfenced workspaces must remain usable through their compatible
storage owner. The fresh-only offline cutover operation retains its explicit
input contract; the refusal behavior below is not a current Session requirement.

On 2026-10-01 the Product owner explicitly ended support for pre-B workspaces
in this delivery. The workspace format boundary is the Coding Product B fence
with runtime protocol epoch `2`. Fresh workspaces and existing, verifiable B
fences are supported; an unfenced workspace containing pre-B Plugin settings,
Desired history, Source bindings, or Store members is unsupported. The release
version that first ships this boundary must be recorded in release metadata;
the repository's `0.1.0` source version and manual `v1.0.0` archive label do
not establish that version. Existing migration implementation and evidence
remain historical or explicit-tool material, but pre-B adoption and old-release
recovery finalization are no longer delivery acceptance gates.

Every Product entry route must identify unsupported pre-B inputs before it
creates settings locks, a B fence, Product roots, or other persistent bytes.
Refusal must leave the old workspace intact and tell the operator that it is
unsupported. The offline fresh cutover CLI performs a read-only settings and
state/store preflight before creating its settings manager on POSIX and the
Windows fresh candidate path. Ordinary Coding Session startup now reuses that
Product-owned preflight before an unfenced workspace can enter B. Real POSIX
startup cases refuse old global/project Plugin settings, Desired history, and
a Package lock without changing the workspace tree. The five focused
startup cases and two CLI shared-preflight cases passed; the complete POSIX
pre-B snapshot file then passed 10/10. Six ordinary Windows Session refusal
cases for old default/custom global and project settings, Desired history,
and Package lock are authored and collected by the Windows native Product
file. A seventh case checks that a fresh ordinary Windows Session refuses
before writes until native automatic B admission. They have no native result
yet. The Windows shell gate also selects the Hosted effective-settings
refusal case; it likewise has no native result. Other Product
entry routes still require matching no-write, user-visible evidence before
release.

The 2026-10-01 sequential Coding regression exposed a conflict in the current
unfenced default route: a fresh ordinary Session wrote legacy Plugin lifecycle
state; a later clone, fork, restore, or replacement of that Session then failed
the pre-B refusal. The run was interrupted after 14 failures and 537 passes.
The Product owner accepted automatic first-B entry for genuinely fresh Linux
workspaces. Ordinary Session startup now performs the no-write preflight, runs
the existing offline fresh cutover and Product builtin bootstrap, and refuses
unsupported old inputs before any Product or legacy write. A later startup
uses the authenticated first-B snapshot to retry an interrupted builtin
bootstrap only if that snapshot was fresh. It first verifies the three settled
builtin install and enable histories, so a completed bootstrap does not
override a later operator disable or remove. It leaves a same-namespace
cutover with old source settings alone. Focused fresh, interruption,
operator-disable, old-snapshot, and clone regressions pass, as does the
complete 87-case Session Runtime file.
The full Coding gate is running; Windows ordinary first-B entry remains closed
until native Product evidence admits it.
The selection-level preflight now checks both canonical default settings paths
and the effective SettingsManager supplied by direct, Session Runtime, or
Hosted construction. Before the fix, a real direct Session negative did not
reject old Plugin settings at a custom path. After the fix, direct, Runtime,
and Hosted refusals preserve those bytes without creating old Plugin roots;
the complete pre-B and Hosted files pass 21/21. This closes that settings-path
bypass. The fresh-route self-conflict is now addressed by first-B entry; the
full Coding gate remains open.

This scope decision does not change sole Desired State for admitted B
workspaces, new-Session selection, management commands, rollback, retention,
or GC. Worker containment, Windows Product execution, and their native evidence
gates remain required. This accepted fresh Linux route does not admit the
general third-party Worker or Windows route.

## Verification And Decision Gates

For each delivery slice, test the real Product entry path with a scripted model
or no model where possible. Assert externally observed Tool/Resource
availability, persisted Model Input when applicable, Package and management
facts, old Session pins, and changed files. Pure planner/codec tests are useful
but cannot replace a shipped-path scenario. Add narrow recorded Session
scenarios for model-visible Prompt/Skill changes; Theme and operator views use
their own consumer/output assertions. Keep the existing `not live`, host-runtime,
and platform selectors. Run pytest outside the managed sandbox under the
workspace rule.

Read-only query tests start from an absent workspace, an incomplete ledger
tail, and an unadmitted Package epoch. Compare before/after file state and
assert zero Plugin imports, recovery calls, owner activation, and executions.
Authoring tests use the public wheel recipe, then the real Coding Product
admission path; they separately assert generic SDK validity and Product wheel
compatibility. A future candidate-overlay preview needs same-identity
replacement, disabled-update, stale-predecessor, and duplicate Skill-name
tests before any user-facing command is offered.

The architecture and safety review must reject:

- preview or list importing executable Plugin code, writing recovery state, or
  treating absence of owner data as success;
- a Resource helper whose package validates but whose claimed Product consumer
  has no source-backed route;
- new author APIs with Graph, Package Store, registry, Approval, Sandbox, or
  credential objects, or a second Resource/Skill selection path;
- a same-user Worker claimed to be contained without proven Sandbox policy;
- an update that changes an active sealed Provider without an accepted refresh
  contract, or cleanup/GC that reports a false terminal state.

On 2026-09-29, the focused Plugin architecture gate passed 55 cases, the
complete Linux old-Installation inventory file passed 32, the non-live Hosting
suite passed 382 with 48 platform skips, and the non-live TUI suite passed
1,377 with one skip. The HarnessTUI non-live suite passed 738 cases with five
render-contract cases deselected; its Ruff and mypy gates passed, with mypy
checking 161 source files. The combined non-live Foundation, Agent, and
AppService suites passed 495 cases. The offline AI and protocol suite passed
856 cases with seven live cases deselected through `make test-ai`. Coding's
segmented non-live run passed 1,569 cases with 17 skips before one Resource
Catalog case refused Plugin Definition approval. That exact case passed alone,
its complete file passed 34 cases, and the six preceding Plugin files plus that
case passed 128 cases with five skips. The cutover CLI file passed 119 cases.
The following Coding segment passed 626 cases before an SDK test's mypy
subprocess hit its 120-second limit while other large suites ran; the SDK
file then passed all 14 cases without concurrent suites, and the remaining
71 files passed 749 cases. The sequence-dependent Resource Catalog failure
is not explained by those narrower passes. A later single-process full Coding
run passed 2,287 cases, skipped 17, and deselected eight before a concurrent
Managed Process startup case returned `managed_storage_conflict`. That exact
case then passed alone and its complete file passed all 10 cases. The full
failure remains undiagnosed. The immediately preceding Managed Process
arguments file plus the target file passed all 29 non-live cases in their
original order, so that pair does not reproduce the failure. The conflict now
reports the observed durable handoff and process-settlement flags without
changing its error code or retry behavior; the four parameterized concurrency
cases passed after that diagnostic was added. A serial run of the files after
the target file passed 550 cases with 15 skips, then exposed a Worker fixture
race: its loader-free test ELF exited so quickly that Hosting sometimes
observed child exit before publishing the lease. The native-release fixture
now stays live until Hosting terminates it after publication. The same
non-protocol fixture still fails the Worker handshake and settles; its
expected refusal includes a bounded handshake timeout. The built-release
path passed, followed by both installed-release and repaired-release paths in
a separate native run. A rerun from the Worker file through the last Coding
file passed 1,704 cases with five skips. The first frozen single-process full
Coding run passed 404 cases before a journal lock write received `EDQUOT`;
the exact case passed alone. A stale 227 MB `/tmp` pytest scratch directory
was removed. A second full run passed 341 cases before the transcript writer
rejected a Python temporary directory under the group-writable workspace
ancestor as unsafe; its exact case passed with `TMPDIR=/var/tmp`. A third full
run used that verified native temporary root and passed 2,080 cases with 17
skips and eight deselections before
`test_lmux_selector.py::test_only_live_mux_among_multiple_services_attaches_without_selector`
returned `local_operation_failed` during its second managed Mux creation.
The exact case first reproduced the failure. Its assertion now includes the
existing sanitized failure-location diagnostic; five subsequent exact runs
passed, as did all 25 cases in the containing file. At that point the
sequence- or timing-sensitive failure had no passing complete Coding result.
Native Windows evidence remains separate.
An additional single-process non-live Coding run on 2026-09-29 used
`TMPDIR=/var/tmp` but left the pytest wrapper's runtime root on the default
164 MB `/run/user/1001` tmpfs. That root filled during the suite. The run was
stopped after 2,203 passes, 17 skips, 8 deselections, 385 failures, and 62
errors; its report contains 229 direct `No space left on device` failures and
many capacity/setup failures. This is an invalid full-gate result caused by
test scratch capacity, not evidence for or against those Product behaviors.
The wrapper cleaned its leased scratch on interruption and the tmpfs returned
to its prior free capacity. The complete suite needs a private disk-backed
`LOUSHANG_RUNTIME_DIR` as well as a secure `TMPDIR` on this host.
With `TMPDIR=/var/tmp` and a private mode-0700 `LOUSHANG_RUNTIME_DIR` under
`/var/tmp`, the complete single-process non-live Coding suite then passed on
2026-09-29: 4,540 passed, 37 platform skips, eight live cases deselected, zero
failures or errors, in 2:03:51. The retained JUnit report independently
verifies 4,577 executed cases and zero failures or errors. Its 37 skips are
Windows and Darwin native contracts and platform-specific staging semantics;
they require their own platform gates. This full run did not reproduce the
earlier Managed Mux timing failure. Later Product edits require a new
appropriate regression gate.
The next single-process non-live Coding run, using the same disk-backed
temporary and runtime roots, completed on 2026-09-30 with 4,533 passes,
49 platform skips, eight live deselections, and zero failures or errors in
2:13:47. It began before the later SDK workspace-identity edits, which have
their own focused Product negative and normal-journey passes; this full result
does not cover those later edits or supply a Windows-native run.
The complete non-live Hosting gate then passed on 2026-09-29 with 505 passes,
48 Windows or CI-matrix-specific skips, zero failures, and zero errors; its
JUnit report independently verifies all 553 executed cases. Hosting Ruff and
mypy also passed, with mypy checking 32 source files. The initial full run had
two outdated architecture assertions: its exact module list omitted the
private gated-child witness, and its H6 source assertion forbade every
`settled_without_process` call despite the new gated path proving group
settlement before issuing that receipt. The assertions now include the friend
module and require the sole settlement call to follow the explicit gated
cleanup, while retaining the conservative async-spawn fence. No Hosting
production behavior changed for this recheck. Windows native gates remain
separate.
The AI Ruff gate passed, and its mypy gate found no issues in 76 source files.
The AppHost Ruff gate passed, and its mypy gate found no issues in 137 source
files. The non-live AppHost/AppServer suite passed 1,782 cases with 11 skips.
The complete current non-live `make test-apphost` suite then passed on
2026-09-29 with 2,755 passed, 12 platform skips, zero failures and zero
errors in 14:51. The retained JUnit report at
`/home/dev/lsspace/.artifacts/plugin-plc9/apphost-nonlive-20260929.xml`
was independently checked: 2,767 executed cases, 12 skipped, zero failures
and zero errors. This local result does not establish Windows-native behavior
or the separate installed-entrypoint evidence gates.
The separate Linux AppHost Product evidence targets also passed on
2026-09-29: G8 had 19 cases, G9 had 16, and G10 had 15 with 12 non-G10
cases deselected. Each retained JUnit report passed its exact evidence
manifest check with zero skips, failures, or errors. The G10 installed
canary passed with `posix-process-group-v1`. These gates cover their named
Linux entry paths, not the remaining Plugin Worker or Windows production
admission decisions.
Coding-wide Ruff passed, and focused mypy found no issues in 59 Coding Plugin
management, legacy, and Package Product source files. An additional mypy run
over all 243 Coding source files reported 66 errors in seven files outside
that focused set; that broader static gate is not green.
The complete non-live Architecture suite passed 654 cases. Because the Windows
candidate CLI changed during that run, the PLC9 baseline and unified Plugin
architecture files were rerun afterward and passed all 68 cases. After the
private-data read owner and updated author-entrypoint inventories, the complete
non-live Architecture suite passed 654 cases again on 2026-09-30 with zero
skips, failures, or errors. Its independently verified JUnit report is retained
outside Git at
`/home/dev/lsspace/.artifacts/plugin-plc9/architecture-nonlive-complete-20260930.xml`.
The changed-file plan selects all local product suites plus the CI-only native
TUI, Harness, host runtime, Windows shell, installed-entrypoint, and real LSP
gates. Local passing suites do not close those platform checks.

After the latest Linux Worker operator and Windows provisioning edits, the
current full non-live Architecture, Harness, TUI, HarnessTUI, and Hosting
reports passed with zero failures or errors on 2026-09-30: respectively 654
passed; 5,114 passed and 114 skipped; 1,371 passed and seven skipped; 743
passed; and 386 passed and 51 skipped. Their JUnit files were independently
verified and are retained outside Git under
`/home/dev/lsspace/.artifacts/plugin-plc9/` with the `*-current-full-20260930.xml`
names. The full Coding rerun finished on 2026-09-30 with 4,577 passes,
49 platform skips, eight live deselections, zero failures and zero errors in
1:58:56. Its JUnit report at
`/home/dev/lsspace/.artifacts/plugin-plc9/coding-current-full-disk-private-20260930.xml`
was independently verified: 4,626 executed cases and zero failures or errors.
This run began before the later management read SDK workspace-guard and original
workspace-binding fixes and is a pre-fix baseline, not the frozen final gate.
The subsequent full Coding attempt was interrupted after 371 passing cases to
fix the binding defect. Another post-SDK attempt was interrupted after 412
passes and eight deselections when the RPC Session scope defect was found.
Neither partial XML is an accepted full report. These Linux reports do not
supply Windows-native acceptance or a post-review final regression.
On 2026-10-01 the current `make test-harnesstui` Product and shared UI gate
passed 1,586 cases, with 69 render-contract cases deliberately deselected
and zero skips, failures, or errors. The repository verifier accepted
`/home/dev/lsspace/.artifacts/plugin-plc9/harnesstui-current-20261001.xml`.
This does not close the failing full Coding gate or native Windows execution.
The current `make test-tui` selection passed 1,371 cases with seven platform
skips, and the full non-live Hosting selection passed 502 cases with 51
platform/host-runtime skips. Both reports had zero failures or errors; the
repository verifier accepted `tui-current-20261001.xml` and
`hosting-current-20261001.xml` with skipped-case allowance. The exact H6.2
Linux native gate above separately ran without host-runtime skips.

On 2026-10-02, the public Coding lifecycle regression was migrated from
pre-B family and lockfile assertions to the fenced Product Session path. Its
complete non-live module passed 54/54 cases, and the PLC9 lifecycle and
unified Plugin architecture inventories passed 68/68 cases. The Product
negatives now exercise corrupted Desired State, GC binding and committed-set
journals, missing or changed committed roots, process-death lease repair,
retryable Tool owner and runtime release, and private Arch cache cleanup after
owner retirement. A Product data Skill update also replayed from committed
bytes after its original Wheel was removed, while two live runtime leases
continued to block exact root GC. These focused results do not replace the
currently running full Coding gate, complete third-party Worker operator
activation, or native Windows acceptance.

The 2026-10-02 full Coding attempt found an obsolete bootstrap test expectation:
`coding-minimal` with the standard Resource policy now enters the Product path
after Product-owned normalization removes legacy package resources. The old
test expected rejection before factory activation. The negative remains for
the incompatible read-only policy on the standard composition, and the
minimal Product activation case now covers both read-only and standard
policies; these three focused cases passed. The running full attempt had
already collected the old expectation, so its expected failure is diagnostic
and a complete run against the corrected test is still required.

The explicit `coding.worker.query` Consumer then passed one installed Linux
native H6 Product Session path in 195.86 seconds, including the query result,
owner-change refusal, and Worker release. The host-Consumer capture gate passed
its focused Session test and rejected an unselected Capability. At that point,
the full Coding run, operator activation, and Windows-native proof remained
open. The three
installed Linux native graph-failure, selected-payload revocation, and
Provider-expiry cases subsequently passed together. Their local evidence does
not establish a Windows Worker production run.

The diagnostic full Coding run exposed Hosted process startup timeouts under
concurrent load. A child stack showed repeated full settlement-record equality
work during Store reads. POSIX Store reads now check the authenticated
settlement ID before one full-record comparison; four focused exact-read,
tombstone, read-only, and GC cases passed. A later timeout showed installed
distribution origin enumeration as another startup cost. In isolation, the
original Hosted `cwd` interaction passed in 18.95 seconds and 17 related
Hosted process cases passed in 214.02 seconds. The complete Harness diagnostic
run had 5,120 passes, 118 skips, and two transcript performance-budget
failures under concurrent load; all three performance cases passed when run
alone. The Architecture diagnostic run had 652 passes and two failures because
the new Coding Worker Consumer had not yet been added to exact import
allowlists. Both exact boundary cases now pass after their allowlists were
updated. The sequential full Coding gate was stopped before completion when
the operator query entrypoint gap was confirmed; its partial result is not a
release gate. The installed Linux native Product Session query case now passes
with an explicit receipt-rechecked Worker start gate and a bounded inherited
slot capture (55.72 seconds). The three gated native graph-failure, selected
payload revocation, and Provider-expiry cases also passed in 137.69 seconds.
Complete current-code Coding, Harness, and Architecture reports remain to be
verified.

The Linux operator query entrypoint is now `loushang-worker-native --workspace
<workspace> query --plugin-id <id> --session-file <existing.jsonl> --symbol
<name>`. It reopens a persisted Coding transcript and current Product selection,
issues a receipt, copies the selected payload into private custody, and starts
the installed native Worker through an explicit gate and the production POSIX
capture host. It then admits only `coding.worker.query`, binds that Provider to
an `AgentProductSession`, consumes the bounded query, rechecks the receipt, and
retires the graph and supervised Worker. The command does not create a
transcript or enter the ordinary Coding route. A fresh-process installed Wheel
journey passed with four successive queries, absent-transcript and
invalid-symbol refusals, and refusal after opt-in revocation (166.59 seconds);
the exact Worker import boundary checks passed 2/2. The Supervisor journal now
resets its bounded retry window after a clean stop while keeping the persisted
epoch contiguous, so successive operator queries do not exhaust a lifetime
three-attempt quota; its focused file passed 6/6. This Linux evidence does not
close Windows Worker activation or the broad regression gates.
The explicit query remains a bounded canary. Opt-in, start-gate, receipt,
Product C5 activation-state, and Linux Product Supervisor histories now rotate
into immutable segments after at most 4,096 records per active segment,
retaining exact older records. The Supervisor
integration passed two forced-rollover/crash-reopen Product tests, 11 existing
payload recovery cases, one no-create/orphan-lock Product test, and one installed
Linux native Worker case. Claims and
transitions still replay all retained history; none of these five journals has
an admitted retirement owner or durable anti-reuse checkpoint for removed
segments. The activation-state stream passed forced rollover, changed seal,
orphan, post-manifest interruption, cross-process CAS, compacted attempt-ID
reuse refusal, and real Product C5 reopen cases. A Product
Wheel case forced opt-in and receipt rollover together and
retained the historical receipt; the complete non-live Product Worker candidate
file passed 28 cases with seven host-runtime skips. General, sustained
third-party Worker routing remains closed pending that retention and recovery
policy.
The Product now exposes a read-only `list-gated-attempts` CLI inventory over
the same strict start-gate history; it returns only retained attempt IDs and
latest phases and grants no settlement power. The strengthened fresh-process
native query journey passed after four launches (1/1, 170.78 seconds),
including an empty-history no-write check and a missing-lock refusal. The
Worker subtree passed 202 cases with 29 platform skips; the full Coding
Worker candidate Product file passed 28 cases with seven host-runtime skips
after the no-create read change. The full Coding run
was interrupted after one failure at 2,716 passed, 19 skipped, and eight
deselected. That failure came from a GC test requesting owner `coding.lsp`
for a Wheel whose current owner is `coding`; the corrected real Product GC
case passed alone (1/1, 42.63 seconds). A stable full Coding rerun is still
required, and the interrupted run is not a passing gate.
An October 3 non-live Coding rerun was stopped after two bootstrap failures at
558 passed and eight deselected. Both tests used temporary workspaces but read
pre-existing old Plugin state from the default user home. Isolating
`LOUSHANG_HOME` in those two tests left the Product's old-input refusal intact;
both focused cases passed, and the complete bootstrap file passed 96/96.
The stopped Coding run is not a passing gate; a complete rerun is required.
A subsequent Coding rerun reached 853 passing cases and eight deselections
before another temporary CLI workspace encountered the same ambient old state
through the developer's default `LOUSHANG_HOME`. Coding tests now isolate that
home per test in `tests/coding/conftest.py`; explicit per-test home overrides
still apply. The failed CLI case, both earlier bootstrap cases, platform path
and HOME-expansion cases passed together (17/17). This is an environment
isolation repair, not a change to Product old-input admission. The complete
Coding gate remains open until a new full run finishes.
The source-backed Capability catalog now includes the exact
`coding.worker.query` Definition, Coding Provider factory, query Consumer,
and explicit Product operator mount. Its catalog consistency case passed 1/1;
the complete Capability convergence plus import-boundary files passed 177/177.
The fresh-process native query journey passed again after the Provider factory
change (1/1, 170.59 seconds). The catalog labels this mount as explicit only;
it does not claim ordinary Coding routing or general Worker availability.
The CLA0 controlled composition-call and generated mount-status lists now
include that same explicit Product path; the complete CLA0 file passed 16/16.
A complete Architecture diagnostic rerun is underway. These focused results
do not substitute for its final summary.

The Windows Worker Product candidate gate now binds its staged PE request and
installed backend plan to the real LPAC profile through a Product-rooted
provisioning store. It asserts that binding is noncommitting, starts the
MSVC-compiled Worker protocol fixture through the real Hosting adapter,
requires a Supervisor handshake and two bounded queries, rechecks the Product
stage marker after the native ACL grant, and closes the process and profile
into a durable settled record. The fixture shares its C protocol source with
the Linux Product query test, which passed once after the portability edit.
The Windows Supervisor journal in this gate is Product-rooted, has a committed
private lock, and offers strict no-create inventory. Its terminal record still
needs to be joined to Job and Package lease recovery before cleanup. A new
generic Supervisor regression injects a failed Hosting tree close after a clean
Worker shutdown acknowledgement and process exit: the attempt remains `fenced`
and incomplete, without a `stopped` or `process_settled` record. This protects
the terminal transition contract but is not Windows-native Job evidence. A new
read-only Product inventory joins retained payload, native provisioning, and
Supervisor attempt IDs under one GC read guard; the native case records clean,
native-only, and partial-payload observations without granting retirement. The
Windows Product request binder now requires a single fresh staged attempt at
initial binding and refuses any other retained attempt or a settled current
attempt on later validation. Linux pure-state cases cover that rule; the
Windows native candidate checks marker substitution while the Worker is
healthy, then rejects reuse after shutdown and reopens the joined inventory
in a fresh process.
Capability publication is also not yet joined. On Linux the two selected
Windows parameter cases collected and skipped; no Windows-native result has
been retained yet.

An October 3 full non-live Coding rerun reached 1,540 passes, 19 skips, and
eight deselections before a disk-quota error interrupted pytest's own result
reporting. Its one reported failure has no reliable traceback, so that run is
diagnostic only. After temporary-file cleanup, the adjacent `lmux` module
passed 56/56. A subsequent full attempt used pytest's failed-only temporary
path retention and kept disk use stable; it was deliberately stopped at 344
passes and eight deselections because the remaining Worker implementation
would require another final run. Neither partial run is a release gate.
A later non-live Coding diagnostic used failed-only temporary-file retention,
kept disk use stable, and was intentionally interrupted after 371 passes and
eight deselections while the Windows recovery join was still being added.
It found no failure in that prefix, and it is not the final full regression.

The POSIX Product GC Worker-payload debt scan now reads from a descriptor
whose directory identity is compared with the Product's original fenced state
root. A real Product regression first showed that a same-user state-root swap
during a path-based `listdir` hid an existing payload stage, then passed after
the descriptor binding. The adjacent empty-payload debt/GC case passed 2/2
with the new regression. Windows keeps its separate native Product boundary;
this Linux check does not establish Windows recovery or general Worker
admission.
The read-only Linux Worker history-retention review now uses that same
original state-root identity. Its real Product negative first reproduced a
false empty payload inventory when an empty private directory replaced the
state root during the scan, then passed after the reader bound the descriptor.
The existing gate/receipt/Supervisor Product recovery case passed with this
change. Attempt-level backup and receipt-reference proofs remain absent, so
history retirement is still closed.
Windows Product root GC now enumerates Worker payload debt through the epoch
owner's pinned Product state-root handle. Its existing native root-GC journey
has an added negative for an unsettled payload directory before GC prepare,
followed by the original successful path after that directory is removed. The
case collected and skipped on Linux; no Windows-native result is claimed.
The same GC guard now refuses retained Windows Worker launch-intent, native
provisioning, Supervisor, activation-receipt, or stage-retirement history after
a payload stage has disappeared. It also recognizes Windows case variants of
payload names and orphan Supervisor lock artifacts. This is a conservative
stop against deleting Package roots
while cross-owner recovery remains unproved; it does not settle those records
or authorize GC after a successful Worker retirement. The native GC journey
includes this negative, but still needs a Windows runner.

An October 5 closure review found that the conservative name-only history
guard also rejects a fully settled Worker attempt forever: a successful stage
retirement deliberately retains its audit receipt. The current candidate now
lets Coding supply a read-only history-debt authority to Product root GC. GC
still refuses payload stages, missing authority, malformed or unrecognized
history, and attempts without complete retirement proof. Coding validates the
retained activation receipts and all observed normal, crash, partial, and
unlaunched attempt histories under Product quiescence and the GC guard before
Package applies its existing exact-revision reference rules. A Windows Product
journey now exercises normal launch, clean retirement, opt-in revocation,
remove, and exact root deletion while keeping the audit receipt; it also
expects active payload, absent authority, and unknown history to refuse.
The same GC assertion now follows both the normal and crash-retirement native
journeys. The normal journey also settles and preserves unlaunched and partial
stage histories before deleting the exact root. Negative checks cover active
payload, absent authority, unknown or staged history, missing retirement
receipt, and a missing activation-receipt lock. All of these paths still need
native reports. This does not authorize pruning retained Worker history or
opening the default Worker route.

Windows now also has a read-only Product orphan-runtime review that joins one
attempt's launch intent, persisted activation receipt, and matching orphan
Package lease. It leaves Job absence explicitly unverified and has no repair
operation. Portable fail-closed projection passed; the native Product journey
collects on Linux and awaits a Windows result.
On 2026-10-04, exact-head CI for `de08051e` passed the full Coding gate,
the Linux Worker sustained query gate, Hosting on Linux/macOS/Windows, and the
Windows Shell job. Its strict Windows reports recorded 156/156 PLC9B
quarantine, 10/10 Worker provisioning, 15/15 manifest, 29/29 native shell,
and 92/92 policy cases; runtime lifecycle had 149 passes and 12 POSIX-only
skips. The Windows Worker job reached the 90-minute job limit during its
second native Product transaction case, after the first case passed. It
produced no Worker report and does not prove Product launch, recovery, or GC.
The next candidate keeps every installed backend member's locked-handle
content and identity check, but verifies at most eight independent members
concurrently within each fresh read. The Worker CI job now retains a 120-minute
bound and enables nonfatal stack diagnostics. Neither the performance change
nor Windows Worker admission is accepted until the new native report passes.
At `72b5cf6b`, the full offline Coding package gate passed 4,108 cases with
63 skips and 31 deselections under its existing selectors. Windows Shell and
Hosting native gates also passed, but the separate Windows Worker job failed
after about 85 minutes when the hosted runner lost communication with GitHub.
The terminal check-run annotation identifies lost runner communication; no
Worker JUnit artifact or job log was retained, and the test step has no
terminal result. This neither proves an asserted Product failure nor supplies
Worker admission evidence. A branch-scoped diagnostic job is authored to run
the first native Windows Product transaction with a 40-minute bound and
periodic Python stack dumps. It is diagnostic evidence only; the complete
Worker job and its strict report remain the acceptance gate. The same CI run
also failed the Rust Analyzer live references readiness check; a bounded
query retry later passed an exact-head run.

Exact-head CI `37228691013` at `d585f8c8` passed the offline Coding package
regression (4,108 passed, 63 skipped, 31 deselected under existing selectors),
Architecture, Harness, HarnessTUI, all live LSP checks including Rust Analyzer,
Linux's 2,049-query explicit Worker Product canary, cross-platform Hosting and
AppService, Windows H6 native material verification, and the strict Windows
Shell reports. The first-transaction diagnostic exceeded its 40-minute job
limit and was cancelled without a JUnit artifact; the per-job log endpoint
currently returns 404 while the full run remains active. This
proves only that the diagnostic did not finish within that bound; it does not
identify a Product assertion failure or grant Windows Worker admission. The
full native Worker job is still running. The next diagnostic candidate stops
its pytest child after 25 minutes, arms a native stack timer before pytest's
scratch lease, captures output to a file, and attempts to upload that file
within the 40-minute Actions job limit. Runner loss can still prevent upload;
the mandatory full Worker gate is unchanged.

On 2026-10-05, exact-head run `37272981989` passed the Windows Shell job with
strict native reports, including Product Package GC and its explicit candidate
CLI on a workspace without Worker history. Its separate bounded Worker
diagnostic again reached the 25-minute evidence deadline during the first
real launch, with the retained stack in the provisioning journal's currentness
check while reading the installed backend Wheel. The mandatory Worker job had
not produced a terminal report at that observation. The GC history journeys
were queued behind other real launch cases, so the next candidate gives normal
and crash retirement-to-GC journeys independent Windows jobs and strict
nonempty, no-skip reports. This improves evidence isolation; it is not native
acceptance of the retained-history GC path.

The split native run exposed two further pre-GC limits. The crash journey's
child was stopped by its 300-second test timeout before it reached the GC
assertions. Its next version waits on the host process with file-backed output
and a bounded one-hour child deadline, preserving the healthy-exit check and
diagnostic output on timeout. The separate Worker admission process exited
with Windows stack overflow after repeated Product rooted reads and before a
terminal JUnit report. The high-frequency `_nt_open_at` primitive constructed
new `ctypes` ABI classes and rebound native functions on every open. The next
candidate retains one process-local binding while keeping each request's
buffers, handles, access flags, ACL and identity checks independent. A native
regression exercises 128 concurrent rooted reads. This is a plausible resource
fix pending native execution, not proof of the stack-overflow root cause. The
normal retirement-to-GC job from the old head was still running at the time of
the next candidate and had produced no report.

Exact-head run `37283105591` passed the Windows Shell native job but all three
real Worker launch jobs reached `CreateProcessW(LPAC)` and failed with Win32
error 267 before any GC assertion. Their pytest-managed temporary directory
made the Product payload working directory about 328 characters. Windows
`CreateProcessW` cannot start a process with a current directory longer than
`MAX_PATH`. The next native candidate uses a system temporary directory for
these isolated acceptance journeys and checks the resulting path length before
launch. This change removes a test-host path limit; it is not proof of Worker
launch, recovery, or retained-history GC. The same CI run also had an unrelated
G17 Windows native observer assertion about a console sidecar descendant;
that failure requires separate final-CI disposition.

The first short-path rerun (`37285066101`) then failed before launch because
`TemporaryDirectory` supplied a Windows path that differed from its resolved
canonical path; Product correctly rejected the workspace. The next fixture
resolves that root before constructing lifecycle and workspace identity, then
checks the canonical payload cwd length. This is still pre-launch evidence.

On `5e42de88`, the crash journey reached a healthy native Worker and completed
its first capability query. Its next test assertion attempted to rewrite the
live payload marker, but the native launch deliberately holds every runtime
file with read sharing only; Windows rejected the write with `PermissionError`.
The Product currentness negative before launch already tests marker tampering.
The next native case checks live write refusal and unchanged marker bytes, then
continues to the recovery and GC assertions. The companion Worker and normal
GC jobs were still running at this observation.

Run `37287143175` passed Windows Shell and all three native Worker journeys
again reached healthy launch and query. Normal close then found a real Product
boundary error: the provisioning store reused launch currentness after the
Supervisor had durably stopped, so Native Profile cleanup was denied. Its next
version admits only exact same-attempt terminal cleanup after the process and
named Job are absent; launch currentness remains closed. The crash journey
settled Supervisor, native profile and orphan lease, then found an identity
tuple mismatch at stage deletion: Product stage review records link count in
the third slot while the native delete primitive expects mode there. The next
version rechecks Product's exact five-field identity on the held descriptor
and converts it to the native same-handle identity. Focused local tests cover
both transitions; native and full CI proof remain pending. An AppService
Windows quality job in the same run had two startup-deadline failures; it
passed on the preceding head and needs final-run disposition.

Run `37290363083` on `2895c56f` passed Windows Shell. The three Worker jobs
crossed their prior cleanup boundaries and then exposed three test-gate defects:
the main Worker test sent a synthetic runtime outside Product state root to a
real Product native-plan method after its real launch had already passed; the
normal GC case asserted the old stage was absent before its pending retirement
child ran; and the crash GC case gave a second real launch only 90 seconds.
The follow-up removes the invalid synthetic plan call, keeps plan assertions
beside the real request, defers the stage-absence assertion until retirement,
and uses a bounded file-backed rotation child with stage checkpoints. One
architecture baseline also needed the new Coding-to-Hosting named-Job observer
listed as an explicit consumer; its focused check now passes. Native GC and
full exact-head results remain pending after rerun.

Run `37292143248` passed the strict Windows Worker report (17 tests, zero
errors/failures/skips), Windows Shell, Linux Harness, and Hosting on all three
platforms. Both GC jobs then retired the old stage and reached the second
real launch, where the test used Supervisor epoch 2 for a new session scope.
The Supervisor correctly requires epoch 1 for a new key. The next revision
corrects that test input; no retained-history Package GC success is claimed
until both journeys pass their final assertions.

Run `37293581528` passed the strict Worker job and Windows Shell again. Its
crash retirement-to-GC native case passed with 1/1 tests and zero
failures/errors/skips, including the exact-root deletion and retained-history
refusals. The normal/partial case passed old-stage retirement and the second
real Worker launch, then correctly rejected the test's fully materialized
`b` stage as an invalid partial tree. The next revision injects a real
pre-marker payload flush interruption to leave a bounded partial stage, which
the partial-stage reviewer can authenticate and retire before GC. Native
normal/partial GC remains pending.

Run `37295573940` on `b0b06f67` passed all four required native Windows
jobs on one exact head: Shell, Worker admission (17/17), normal/partial
retirement-to-GC (1/1), and crash retirement-to-GC (1/1). All three Worker
reports have zero failures, errors, and skips and passed their strict report
verifiers. This satisfies the native evidence condition for the explicit
`--windows-candidate` cutover and offline GC CLI routes; the next revision
opens those two commands only with that flag and verifies them without a
test-only admission override. Ordinary unflagged Windows Session selection,
write/GC commands, and general Worker routing remain separately gated.
The same run had a Harness Linux test fail because its expected late
descendant output file was absent; that test passed on the preceding head
and needs an exact-head rerun or root-cause disposition before delivery.

Three independent final `gpt-6-astra` reviews inspected `f33576a2` after
explicit candidate admission. Architecture and integrity found no concrete
P0/P1/P2. Developer/operator experience found no P0/P1 and one P2: the D3j
contract still described both Windows candidate switches as closed, and the
user guide lacked an executable `--windows-candidate` cutover/GC recipe.
The contract, current inventory status, and user guide now describe the
explicit routes and separate default-route boundary; `check-docs-light`
passes. These documentation corrections need final delivery with CI evidence.

Exact code-head run `37297923719` on `f33576a2` completed successfully with
no failed jobs. Windows Shell, Worker admission, normal/partial GC, and crash
GC all passed their strict native JUnit verifiers. The downloaded reports show
157/157 PLC9B, 17/17 Worker, and 1/1 for each GC journey, all with zero
failures/errors/skips. Linux Harness passed, resolving the preceding
late-descendant output-file failure without Product changes. Hosting passed
on Linux, macOS, and Windows; the sustained Linux Worker Product canary
completed 2,049 queries. Coding's offline package regression passed 4,111
tests, with 63 documented skips and 31 existing-selector deselections.
The remaining Git delivery step carries only the reviewed documentation P2
correction; it does not alter this verified Product code.

After that exact-head run, the delivery branch added an explicit Windows
Coding Session Worker candidate. Product-selected receipt and Provider checks
now accept the exact Windows owner; async graph preparation stages the PE,
commits the launch intent, binds the LPAC provisioning store, and starts the
Supervisor before publishing the query facet. Separate native CI cases now
exercise direct and Hosted first-Session entry through the public Python API.
The corresponding Linux Product transaction passed 16/16, and Linux direct
and Hosted public Session cases each passed 1/1 against the worktree source.
Architecture documentation passed 10/10 and the light documentation check
passed 9/9. The new Windows cases collected but skipped on Linux; their native
results, recovery after these public entries, and the next exact-head full
regression remain pending. This candidate does not open default Windows
routing or general third-party Worker admission.

The 2026-10-06 local regression against the explicit Windows Session candidate
and its architecture-inventory correction passed the complete Harness gate
(5,574 passed, 121 skipped), all 362 Coding test files under `not live` and
`--skip-host-runtime` (4,778 passed, 79 skipped, 8 deselected), the complete
Architecture suite (654 passed), the complete Hosting gate (513 passed,
53 skipped), and the complete AppHost gate (2,758 passed, 12 skipped). The
AppHost G8, G9, and G10 strict evidence reports passed 19/19, 16/16, and
15/15 respectively, and the G10 installed POSIX canary passed. Coding used
sequential file batches with the repository's leased pytest runner because a
single run exceeded the local 164 MB runtime tmpfs; every file batch passed
and cleaned its own scratch. This is Linux and portable regression evidence.
The direct and Hosted Windows Worker Session cases still need non-skipped native
CI reports, including recovery and cleanup. General third-party Worker
admission, default Worker routing, post-development review of this final head,
and Git delivery remain open.

The explicit Linux Direct and Hosted public Coding Session regressions now
also revoke the per-install Worker opt-in after a successful query while each
Session is open. A subsequent public query is fenced; disposal leaves no
additional Worker payload or incomplete Supervisor attempt. The two focused
native cases each passed 1/1 on 2026-10-06. This supplies W5 revocation and
cleanup evidence for both explicit SDK entries, not general third-party
Worker admission or its full operator and update lifecycle.
The direct public Session now also has a separate installed-Product disable
case: while the Session is open, Desired State changes to disabled; its next
Worker query is fenced, disposal clears the new attempt, and a newly created
public Session refuses the unselected Product root with
`package_product_root_not_selected`. This focused native case passed 1/1 on
2026-10-06. A separate direct public Session case installs an accepted Worker
version 2 while version 1 is pinned: the new Product selection is verified,
the old Session's next query is fenced, and disposal leaves no additional
payload or incomplete Supervisor attempt. That focused native case also
passed 1/1 on 2026-10-06. The general W5 author/operator path remains
separate acceptance work.
The Worker `candidate-status` CLI now uses the fenced Product read-only owner
and a shared-lock, no-create opt-in journal read. The journal's focused suite
passed 6/6, the installed Linux Product Session verified the same decision
through the read-only owner (1/1), and the fresh-process operator journey
passed 1/1 with both empty and allowed status responses. The journey checks
that status creates no new files and does not change the opt-in journal bytes.
That first read-only status reported only the retained opt-in decision, not
Worker selection, native release, or Product Session use.
An explicitly Worker-aware read-only Product owner can now load the Worker
Source binding and verify one selected Store root, declaration, and native
executable as inert candidate evidence. The installed Linux public Session
case confirmed the exact version and executable digest (1/1); the ordinary
data preview owner refuses this Worker read. This evidence is internal and
initially did not change the `candidate-status` output or grant execution.
The current `candidate-status` V2 now joins the opt-in observation and that
selected candidate evidence. It marks changed Desired State or opt-in
revisions `stale_evidence`, reports an observed version and executable digest
only for an exact selected Worker, and keeps `productUse: not_checked`.
The cross-process Linux operator journey passed 1/1 for absent, selected, and
disabled candidates; two focused cases cover Desired State and opt-in changes.
This remains partial Product evidence and does not check the native release or
admit a general Worker route.
The V2 status now also compares the exact selected artifact, contribution,
owner, and native platform with the retained opt-in identity. It reports
`identity_match_in_read`, `identity_mismatch`, `not_allowed`, or `not_selected`
without calling that observation readiness or Product use. A focused changed
artifact-digest projection case guards the mismatch result. The real
cross-process operator journey passed 1/1 through unselected, selected without
allow, matching allow, and disabled states; the installed public SDK Session
case passed 1/1 after the read-owner change.
The Linux operator journey now also uses a public `candidate-update` command:
it captures a second exact Wheel, refuses an update while the first revision is
still allowed or the inventory revision is stale, revokes opt-in, commits the
Product update, refuses use before a new allow, and queries the new version
after re-allow. The updated cross-process native case passed 1/1 in 301 seconds
on 2026-10-07. Both Linux and Windows opt-in owners now select the exact
Product-selected Source binding when historical versions remain in the
catalog. The same cross-process journey then removes the v2 selection, uses
the explicit offline Package GC command to delete both v1 and v2 candidates,
and checks that both physical roots are absent. That extended native case
passed 1/1 in 315 seconds on 2026-10-07. This does not establish the Windows
update/GC combination or general third-party self-service.
The same Linux operator flow now accepts an exact retry of the already
committed `candidate-update` operation while its selected revision and
inventory remain current. It derives the Product management command from the
retained Package lifecycle request and checks both artifact digests, the
original inventory CAS, committed selection, and current opt-in. Product
`restart_required` still represents a committed update and is accepted only
with that transition evidence. A different operation ID is refused. The full
cross-process update-to-physical-GC case passed 1/1 in 368 seconds on
2026-10-07; the final exact-head CI gate remains pending.
The Windows Session run on `8abde84b` passed native provisioning release
after Product disable, then exposed a second C5 boundary: its cleanup review
recognized only normal `stopped` Supervisor history, while the revoked facet
correctly leaves a fenced attempt that Hosting physically reaps and records as
`process_settled`. The review now accepts that fenced phase only with the same
complete native settlement history, retained payload and launch identity,
absent Job, retired activation, and no orphan leases. Focused portable cleanup
and recovery cases passed 24/24; a non-skipped native Windows Session report
for this change remains required.
The dedicated Windows Worker Session CI job originally required four JUnit
cases: Direct and Hosted clean first-Session use, plus their two parameterized
crash/reopen/retirement cases. It now requires a fifth native Product-rooted C5
journal reopen and tamper-refusal case. The report rejects skips, failures, and
errors. The generalized verifier and change-gate suite passed 60/60 locally;
this strengthens the native evidence contract but does not substitute for a
non-skipped Windows runner result.
The later native Windows public Session job on `43bf85d8` reached the direct
ordinary graph but failed after 522 seconds when the first-party `coding.lsp`
Provider admission expired before its factory ran. The Session now accepts
each in-process Provider admission and its exact activation decision at graph
start, consumes that decision before a potentially slow Worker preparation,
and carries a single-use in-process start witness for at most 15 minutes.
Factory construction still rechecks current owner, source trust, Product
policy, exact consumed decision, and retained authorization. Without that
witness the original decision and admission expiry rules remain in force.
The component, activation-journal, and AgentProduct contract suite passed
53/53 locally; exact-head native Windows confirmation remains pending.

The 2026-10-06 full Harness check on `2a9962fc` passed Ruff and mypy over 770
source files. Its pytest run had 5,572 passes and 121 skips, with two failing
architecture import-boundary assertions: the new read-only Product preview
imported a Worker type directly. Commit `cb46e2e2` routes that type through the
Package Product adapter instead; both failing cases then passed 2/2, and Ruff
and mypy passed for the changed files. A complete Harness rerun on the fixed
head remains pending, so this is a focused repair rather than a final green
gate.

The Linux author smoke command now accepts `--kind worker` with exact
contribution and owner IDs. It takes one bounded Wheel snapshot, creates a
disposable fenced Product workspace, then checks candidate capture,
installation, enablement, and read-only selection in separate command
processes. It reports native release and Product use as `not_checked` and
does not execute the Worker. The real static-ELF positive and invalid-Wheel
negative cases passed 2/2 on 2026-10-06. This shortens the author feedback
path without opening general Worker self-service.
The full Harness check was then rerun on `0749c90f`: Ruff passed, mypy found
no issues in 770 source files, and pytest finished with 5,574 passes, 121
skips, and zero failures in 20 minutes 42 seconds. This clears the local
Harness regression after the import-boundary repair; Coding's separate broad
suite, Windows-native reports, and final delivery checks remain separate.

On 2026-10-06, the Linux Product Worker segmented journals gained a durable
per-generation active head for the opt-in, start-gate, receipt, activation-state,
and Supervisor streams. It commits the exact active byte length and digest
after each append and is published empty before a new generation becomes
active. Focused journal regressions passed 26/26, including complete-record
truncation, missing head, uncommitted append, and missing successor-head
refusals. Three separate real installed-Product public Session cases passed
for query, disable fencing, and update fencing. Architecture documentation
checks passed 10/10. This closes the active-tail proof for newly created Linux
Product state; attempt-level backup/GC retention, safe pruning, Windows
native Session evidence, and general third-party routing are still open.

The active-head change and its receipt-error regression were committed as
`b95ffd9d` and `ffe8ec6f`. On the latter head, a bounded offline Coding run
covered all 362 sorted test files in separate processes: 4,786 passed, 84
skipped, and eight deselected by existing selectors. A mixed batch exhausted
the default 164 MiB pytest runtime filesystem; the affected SDK file passed
14/14 in a private `/tmp` runtime, Session exports passed 19/19 alone, and the
remaining eight files passed 197/197 alone. The Worker candidate file passed
32 with 12 host-runtime skips after its byte-corruption assertion was aligned
with the new active-head error. Three separate installed-Product public Worker
Session cases passed for query, disable, and update. This is complete file
coverage, not a single-process order-equivalent Coding gate; exact-head CI
remains required. The complete `make check-harness` on `ffe8ec6f` passed Ruff,
mypy over 770 source files, and 5,574 pytest cases with 121 skips and zero
failures in 21 minutes 56 seconds.
The next real public Linux Worker Session regression joined each newly
started start-gate attempt to the read-only retention review after Session
disposal. Query, disable, and update passed 3/3 in 7 minutes 55 seconds. Each
review found a settled ordinary attempt but no C5 activation-state journal,
and retained `activation_state_absent` and
`receipt_references_unverified` as missing proofs. This makes the W5
cross-lifecycle reference gap executable evidence rather than an inferred
permission to prune or open general routing.
The first local host-runtime Worker candidate file run on that head stopped
after its repaired-release case expected the older generic start-gate
corruption error. The active-head journal correctly refused the changed bytes
with `coding_worker_segment_head_changed`; that exact assertion was updated,
and the repaired-release native case passed 1/1 in 3 minutes 3 seconds.
The interrupted file run was not a complete host-runtime gate.
The complete file was then rerun with `not live` and native host-runtime cases
enabled on `b6502668`: 43 passed, one platform-conditional skip, and zero
failures in 24 minutes 22 seconds. The single skipped case does not supply a
Windows-native report; the dedicated Windows Session CI gate remains open.
Linux Package GC then gained a read-only Worker history authority. A
regression first proved that GC accepted an unsettled Supervisor attempt after
its payload directory disappeared. The fixed GC gate refuses that attempt
with or without the bound authority, while a real installed public Session
passes GC after complete settlement and refuses changed retained gate bytes.
The focused Product positive/negative run passed 2/2. Five synthetic payload
repair variants now retain GC debt after their stage is removed because their
Supervisor record has no start-gate reference; the focused repaired case
passed. This is Package root deletion protection, not Worker history pruning
or a general third-party route.
The complete offline Worker candidate and Package GC CLI files passed
35 tests with 12 existing host-runtime skips after those call sites were
updated. Architecture documentation checks passed 10/10. Before this GC
change, the same head passed the complete Hosting gate (513 passed,
53 skipped), AppHost gate (2,758 passed, 12 skipped, all G8/G9/G10 evidence
and installed canary), and Architecture suite (654 passed); those broad
results are a pre-change baseline, not exact-head final regression.
The complete `make check-harness` on `68100ffb` passed Ruff and mypy over
770 source files; pytest had 5,572 passes, 121 skips, and two failures because
the existing C50/C54 import inventories did not yet name the new Linux GC
history owner. Its only Harness Worker import is the native group observer.
Both exact architecture assertions passed 2/2 after the inventories were
updated. This focused repair does not replace a complete Harness rerun on the
repaired head.
The complete Worker candidate file on `508883be` then passed with native
host-runtime enabled: 44 passed, one platform-conditional skip, and zero
failures in 18 minutes 58 seconds. This includes the real settled public
Session Package GC positive, changed retained-gate refusal, and the
no-payload unsettled-history refusal. The final Harness rerun and native
Windows Session report remain separate acceptance gates.
CI run `37520786728` on pushed head `83bfc783` completed the dedicated
Linux sustained Worker job successfully. Its downloaded JUnit report passed
the repository verifier with one test, zero skips, failures, or errors at
`/home/dev/lsspace/.artifacts/plugin-plc9/worker-sustained-37520786728.xml`.
This exercises 2,049 queries within one Product Worker attempt; it does not
exercise 4,096 receipt generations, checkpoint publication, or history pruning.
The run's full Coding job passed. Its Windows Worker Session job also passed;
the downloaded JUnit report passed the repository verifier with four tests,
zero skips, failures, or errors at
`/home/dev/lsspace/.artifacts/plugin-plc9/windows-worker-session-37520786728.xml`.
The overall run concluded as cancelled after the Host Runtime selected gate
failed, so it is not a green exact-head acceptance result.
The Host Runtime selected gate failed after the underlying job reported a real
missing-C5 Package GC assertion and then reached its 10-minute timeout. The
missing-C5 GC check passed its focused local regression after correction, and
the next head raises that job's time limit to 20 minutes. The current run is
therefore not an exact-head acceptance result for the correction.
The explicit Linux Worker query CLI also lacked production C5 writes: its real
cross-process regression showed four bound start gates and zero retained C5
attempts. The CLI now uses the Product C5 coordinator from before first effect
through graph publication and verified post-cleanup settlement. The same
regression passed after the change, including an injected graph-preparation
failure after Worker startup; all five attempts were retained and settled.
Focused C50/C54 architecture tests passed 16/16, and the generated package
dependency document remained current. This is local evidence for the explicit
CLI route; the manual canary fixture and exact-head full CI remain separate.
The Linux retention review now joins each reviewed receipt to exactly one
historical `allow` opt-in decision with the same digest, Plugin, scope, owner
generation, and kill-switch generation. A real installed-Product regression
passed after first reproducing the missing proof; suppressing the retained
opt-in history makes receipt references unverified. This supplies a checkpoint
input, not checkpoint publication or permission to prune history.
The complete local non-live Host Runtime selection on the current branch
passed 29 tests, skipped seven platform-conditional cases, and deselected
18,701 cases in 22 minutes 29 seconds. Because the workflow's 20-minute job
limit could not accommodate that exact scope plus setup time, its limit is now
45 minutes. This does not replace the next pushed-head CI gate or the native
Windows report for the new changes.
The Linux retention review now checks every retained receipt's historical
opt-in binding in the same Product snapshot. A real installed-Product case
passed with an injected second typed receipt lacking its historical allow:
the unrelated first receipt could no longer claim globally verified references.
The focused regression passed 1/1; this remains read-only checkpoint input.
The complete offline Worker candidate file then passed 35 tests with 12
expected host-runtime skips and zero failures.
The C5 attempt replay rules were extracted for Linux and a future Windows
Product journal. A portable canonical-record decoder and the existing Linux
segmented journal passed 11/11 focused tests, and the C5 architecture import
boundary passed 7/7. At that checkpoint Windows Product C5 persistence and
recovery remained open; the decoder alone did not establish lifecycle closure.
The Windows Product-rooted C5 CAS journal now persists each canonical state
revision beneath the pinned private root with an immutable committed-byte head.
It shares Linux's retained-attempt projection. Windows Package GC now accepts
only exact C5 names and checks any present C5 history against launched attempts
and Product receipts plus fresh native Job absence before Package root deletion.
The C5 join requires the Windows V2 native cleanup contract and matches the
retained owner generation to the receipt's Product selection generation.
The shared C5 replay guard now treats the cleanup contract version as an
immutable attempt field; a later revision cannot upgrade a V1 attempt to V2.
It also requires a newly observed attempt to enter as `registered`, so a
retained record cannot first appear with an unsupported settlement claim.
The Windows offline recovery snapshot now carries the retained C5 revision and
attempts as read-only evidence and records whether the C5 owner lock exists,
including an empty interrupted initialization. It also reports a read-only
native Job absence
observation per retained attempt. The current Windows pending Host refuses an existing
C5 owner before any payload or launch-intent effect until it owns C5 writes and
settlement itself. The next native Windows Session job requires its reopen, GC join,
recovery read, and complete-record-loss case in
addition to the existing four Session cases. Local C5 import-boundary checks
passed 7/7; the new Windows case collected and skipped on Linux. Ordinary
Windows Worker C5 writes, cleanup evidence, crash recovery, and native GC
evidence remain open, so this candidate does not open the Windows route.
The native Windows normal-retirement GC case now appends a C5 fixture through
registered, effect-started, retired, and settled revisions for its real
launched attempt before Package deletion. It requires the real
named Job to be absent and injects present and unknown Job observations to
confirm that both refuse GC. This tests the GC join; the fixture does not
represent production Windows Host C5 writes and awaits the next native run.
The Windows LPAC provisioning inventory now projects the exact settled
journal fingerprint from its pinned, strictly decoded state. The native Worker
case compares that value with the profile's V2 settlement witness. This gives
a later C5 cleanup authority a durable byte identity for the native join;
it does not itself authorize C5 settlement.
A read-only Windows cleanup evidence owner now performs the normal-exit join
across C5, Product receipt, launch identity, Supervisor, LPAC journal, and
named Job absence. Its changed-boot and orphan-lease methods refuse. The
ordinary Windows Host now registers and publishes C5, then uses the owner to
settle normal exit or record cleanup debt. A Product-only crash recovery writer
uses the same authority version after exact Supervisor, LPAC, lease, payload,
and Job recovery; it cannot admit a new Worker. These writes await native CI
verification, so Windows C5 production closure is not yet claimed.
The native normal-exit Worker test now exercises that owner against a real
settled attempt and a retired C5 test record, with present-Job and changed-LPAC
witness refusals. It reads actual registry orphan leases. The Windows Session
CI job includes the case and requires six non-skipped results; a native report
is still pending. Portable owner checks passed 4/4, while this case skipped on
Linux. The new C5 Host and crash writeback paths also await that native gate.

CI run `37610885162` on `5321eff8` completed successfully on 2026-10-07.
Its downloaded Windows Worker Session JUnit report passed the strict repository
verifier with six tests, zero skips, failures, or errors: native C5 reopen and
complete-record-loss refusal, Direct and Hosted selected Product Sessions,
their two crash/reopen/retirement variants, and normal-exit C5 cleanup evidence.
The same run completed the full Coding job with 4,231 passes, 63 skips, and
40 deselections; the two Windows GC jobs and Linux 2,049-query sustained
Product job each passed their independently verified native or Product report.
This supplies native evidence for the Windows production Host C5 writeback
on that head. The later Product-selection preflight change and documentation
updates require a new exact-head CI run before final PR acceptance. Explicit
Windows candidate gates and general Worker routing remain separately closed.

On 2026-10-07 the real installed Linux Product Worker `installed-protocol`
case passed on the later branch, with an independently verified 1/1 non-skipped
JUnit report at `/tmp/plc9-v2-product-664.xml`. It published a five-stream
checkpoint, staged and committed the V2 Product owner, retired the owner-named
sealed segments through durable deletion debt, reopened retained history,
prepared Package GC, then created a fresh ordinary Coding Session that queried
the selected Worker after cutover and prepared GC again. The source already
contains this bounded commit/retire path, so an older status line saying that
Product cannot publish or prune V2 history is no longer current. The test does
not prove Windows V2, restore across retired bytes, every publication crash
boundary, or general Worker routing. The focused Product owner commit and
retirement files also passed 12/12 with zero skips on this branch; their strict
JUnit report is `/tmp/plc9-v2-commit-retire-664.xml` and covers stale
precommit facts, interrupted deletion retry, changed bytes/debt, and an active
runtime lease refusal.

## Independent Review Record

On 2026-09-26, three independent `gpt-6-astra` reviews examined this candidate
from architecture, security/recovery, and Product/author-experience views.
Their initial blocking findings concerned cross-owner consistency claims,
read-only construction, public Product-compatible wheel output, and ambiguous
candidate-preview semantics. The design was revised and all three reviewers
reported zero remaining blocking findings on rereview. Their factual followups
on wheel budgets, Method discovery, and preview wording are incorporated here.
This is a design review result, not implementation verification. The Plugin
scope owner accepted this candidate on 2026-09-26. That decision does not
accept later wire schemas, public command names, execution
topologies, or default activation; those need their exact owner contracts and
implementation evidence.

## Latest Delivery Gate

On 2026-10-07, exact code-head Actions run `37646863077` on `cd25e160`
completed with 71 successful checks. The Windows Worker Session job passed
its strict seven-case, non-skipped report gate, including disable while a
public Session remained pinned. Both Windows GC jobs, full Coding, Linux
Harness, Hosting on Linux, macOS, and Windows, and the sustained Linux
2,049-query Product journey also passed. This resolves the earlier pending
native Session and cross-platform CI status for that code head.

The subsequent `a80337bb` commit changes only the Worker authoring guide to
spell out native Hosting release review, approval, installation, and the
separate per-install opt-in decision. Local `make check-docs-light` passed
9/9 and `git diff --check` passed. Final branch-head CI and post-development
architecture, integrity, and author-experience review remain delivery gates.
General third-party Worker self-service, default Worker routing, the Windows
update/GC combination, and remaining Windows V2/restore/crash-boundary
expansion stay behind their separate Product acceptance gates.

The Windows Arch private-data Product client already owns backup, verification,
separately confirmed deletion, restore, restore confirmation, and independently
confirmed backup expiry. A local CLI candidate now routes the existing
`loushang-plugin-private-data` actions through that client on a B-fenced
Windows workspace. Restore confirmation on Windows reopens the saved original
plan file. This adapter does not widen the only supported data type beyond
`coding.arch.default`; its native CLI journey and exact-head cross-platform
report remain acceptance gates before Windows production use is claimed.
