# Plugin Management consolidation review and delivery

## Overall architecture

The [architecture](management-consolidation.md) was reviewed at
bcc3d898f4f716d4aab42749a6cd23068da02018 against 86e9f8be7.
Local method master e3eee9793c5eb572191bbf88a777b464b7eeb649 was clean.
Codex, as delegated Harness Plugin management maintainer, collected
all three separate reviews before accepting edition 1 on 2026-12-29.
No blockers or semantic revisions.

- pm_overall_owner verified Product startup ownership and separate
  retirement, GC and private-data obligations against assembly, Package
  Product runtime, service and their refusal tests. Keep both the read-only
  command refusal and strict load policy.
- pm_overall_edges checked all 246 module pairs, including annotations.
  The proposed directory order is feasible. Keep Package Product above GC
  and confine projector reads to operations() in 10G without changing its
  public constructor.
- pm_overall_recovery checked PLC2 retries, staged updates, package cleanup
  and upgrade tests. Verify legacy type metadata and cross-version replay
  throughout. Rechecked assembly.py lines 157–223 and corrected the
  [current description](management-ledger-assembly.md#当前实现) to reflect
  instance binding before service construction and package binding after
  recovery. The host order is unchanged.

## Stage ledger

Harness Plugin management owns resolution of the baseline directory cycle, root-level
implementations and compatibility evidence. Baseline has 64 modules, 246
distinct internal pairs, no module cycles and one root/_instance cycle.
Implementation requires separate accepted detailed designs. Integrate each
stage into lane/plugin, then verify and submit the combined change to main.

| Stage | Remaining scope | Status |
| --- | --- | --- |
| 10C | Model, state, fencing and instance inputs | Implemented, see [verification](#10c) |
| 10D | Instance lifecycle, replay and indexing | Implemented, see [verification](#10d) |
| 10E | Package obligations and GC | Implemented, see [verification](#10e) |
| 10F | Private data and platform proofs | Implemented, see [verification](#10f) |
| 10G | Read/write boundary, adapters, assembly, final acceptance | Implemented, see [verification](#10g) |

## 10C

[Component and detailed design](management-10c.md) reviewed independently at
03f9228ffb810d0f65fd9a353012393fdead27c5. Each reviewer verified the same
clean local method revision as the overall review. All reports collected
before synthesis. Codex accepted edition 1 for Harness Plugin management
on 2026-12-29. No blockers or semantic changes.

- pm_c_owner traced desired recovery context cleanup, intent sharing and
  writable-only recovery through ledger, service and assembly. Preserve
  existing conditional admission and retry order.
- pm_c_edges simulated 257 pairs including forwarders, with no cycles.
  Rechecked the read-only source view and exact ledger binding. Verify
  delayed annotations in legacy module namespaces and source assertions.
- pm_c_recovery checked mixed V1/V2 repair, post-commit failure and denial.
  Preserve global lookup of the four codec callbacks, exercise both import
  orders, actual patch sites and cross-version reopen.

### 10C delivery

Moved the eleven implementations to their accepted owners. Static
forwarders preserve the old globals including codec functions and the
desired recovery context. The four originally loaded namespaces outside
the root export list remain available for delayed annotations. The first
annotation check exposed a missing _RecordT and a missing installation
type under root-only import. Retained both and rechecked in fresh processes.

The repository import analyzer (all imports, module granularity) found
261 distinct pairs including 11 forwarding edges and four namespace
bindings. Normalizing those to the owners recovered all 246 original
pairs. Topological sorts of modules and directories both succeeded.
Zero imports from components into root. Root size fell from 39,186 to
31,980 lines. The new model, state and fencing directories have 2,460,
3,492 and 238 lines respectively. _instance has 1,715.

- Compared 721 signature/export entries in 60 legacy modules and 198
  class annotation outcomes with 86e9f8be7, including pre-existing unresolved
  annotations. Checked both import orders, object identity and resolvable
  class/function pickle globals. Twelve new [manual checks](../../../../../tests/harness/plugin_management/probe_management_boundaries.py) passed.
- 82 architecture and boundary cases passed, 32 Session probes passed.
  In the separate management and reopen run 167 passed and one GC import
  assertion still named flat records. Replaced that exact expected path
  with model.records and reran the case successfully. No allowance added.
  Baseline/candidate/baseline/candidate revisions were 3, 5, 7, 9 and
  page stages were 1, 0, 0, 0 on the same ephemeral workspace.
- Ruff, 1,180 Harness files under mypy and docs passed. The path-sensitive
  architecture tests select the existing full validation plan. An extra
  skip selector on AI omitted two loopback tests and missed coverage.
  The original offline make check-ai passed 951 with 90.53% coverage.
  Reuse this result unless its inputs change. Full combined validation
  belongs to 10G. No native platform claim.

Remaining owner work follows the 10D–10G rows. Rollback restores the
eleven former sources with their imports and exact assertion paths.

## 10D

[Component and detailed design](management-10d.md) reviewed independently at
bedd4c7a83602f58cf4af81b05a13758c3cde99c. Each reviewer verified the same
clean local method revision as the overall review. All reports collected
before synthesis. Codex accepted edition 1 for Harness Plugin management
on 2026-12-29. No blockers or semantic changes.

- pm_d_owner verified family release, durable acceptance and cleanup
  boundaries. Retain callbacks before append and local root clearance on
  success, plus the different application order for indexed and full views.
- pm_d_edges verified security → runtime → history and snapshots, the
  existing three consumer views and exact ledger checks. Observe the shared
  factory through a module call and check restored annotation globals.
- pm_d_recovery verified V1 acceptance retries and strict Continuity entry.
  Keep capture and host evidence imports. Verify lock and seal probes,
  compare page counts and follow all extracted code in the existing
  forbidden-call assertion.

### 10D delivery

The ledger is now in _instance.runtime with one history interpreter and
separate immutable snapshots. The 2,976-line runtime became a 2,451-line
owner plus history (400) and snapshots (208). Projection, guard and security
owners moved with their observation points. Runtime calls the shared history
module for empty replay so the manual observer sees both sources of calls.

The all-import graph has 282 pairs. Both topological sorts pass and no
component imports the root. Root size is 28,225 lines. All 721 surface
entries and 198 annotation outcomes match the baseline in fresh processes.
The two import orders matched on 257 common object bindings. A draft
forwarder alias collided with a private journal helper and was corrected
before verification. Ruff, mypy (84 files) and documentation checks passed.

148 instance, Package, Continuity, path, identity and reopen cases passed.
The successive workspace revisions and page stages matched 10C. Forty
Session and scalability cases passed, including interleaving, lost seals,
old writers, security refusal and cleanup. First passes processed 11, 67
and 83 pages with selection counts 12, 68 and 88. All repeat counters
were empty. Script instrumentation follows the moved globals. The PTY
script was statically checked only. The 10C AI inputs are unchanged.
Restore the four former modules and observation paths together on rollback.
Remaining stages cover Packages, private data and application composition.

## 10E

[Component and detailed design](management-10e.md) reviewed independently at
652a28d9fd474eb66ae38c6833e7dbb0924899a4. Each reviewer verified the same
clean local method revision as the overall review. All reports collected
before synthesis. Codex accepted edition 1 for Harness Plugin management
on 2026-12-29. No blockers or semantic changes.

- pm_e_owner accepted task durability, release outside the lock, debt
  and Store authority. Check the predecessor anchor in binding.
- pm_e_edges accepted package direction, existing ports, the dependency
  chain and shared gate. Preserve lifecycle subclass handling separately
  from the exact Session index check.
- pm_e_recovery accepted replay, compatibility and the import budget.
  Check codec callbacks, pre-existing fixtures and the actual lock patch.

### 10E delivery

Twelve owners moved. Kept the strict projection import budget by restoring
its identity from the eager compatibility module. Included the two anonymous
dependency journal and repair encoders explicitly. Both encoder/decoder
pairs retained the original globals. Package binding still records the
update predecessor anchor. The shared gate, exact Session path and
lifecycle subclass rule are unchanged. Repointed fault injection at the
reservation owner and inventory checks at the same implementations.

- 283 cases passed across package lifecycle, snapshot fixtures, management
  boundaries, real temporary GC CLI and Store flows, lock-time workspace
  replacement, PLC9, Continuity, unified architecture and four opens of
  the original workspace. Revisions 3/5/7/9 staged 1/0/0/0 pages.
- 34 additional Session, rejection, pin race and Store probes passed.
  Full Coding coverage including the two predecessor interruption cases
  remains part of 10G where selected.
- Ruff, mypy on 98 management files, 721 surface entries, 198 annotation
  outcomes and 395 shared bindings passed. The all-import graph has 296
  pairs, no component-to-root imports, both topological orders and no lost
  original pairs after mapping. Root 21,105 lines, packages 2,849, gc 4,549.

Native and full combined verification stay with the original delivery plan.
Rollback restores the twelve former owners and their paths in one change.

## 10F

[Component and detailed design](management-10f.md) reviewed independently at
dcff4ef8f77336b7121cf2632bd6fddaab930174. Each reviewer verified the same
clean local method revision as the overall review. All reports collected
before synthesis. Codex accepted edition 1 for Harness Plugin management
on 2026-12-29. No blockers or semantic changes.

- pm_f_owner accepted Product custody, transaction lifetime and separate
  confirmation paths. Preserve descriptor closure and absent-archive recovery.
- pm_f_edges confirmed the expiry → restore → archive split and narrow
  confirmation and receipt ports. Point Windows plans to the shared contract
  and keep probes on each global actually used.
- pm_f_recovery confirmed platform-specific terminal checks, legacy records
  and rollback. Verify dynamically created journal initializer identity as
  well as module-level identities and existing traces.

### 10F delivery

Fourteen legacy modules now expose sixteen private_data implementations.
Archive retention and verification, POSIX restore and POSIX expiry are
separate. The original shared deletion-receipt check remains in archive.
A syntax-tree comparison against 86e9f8be7 found only one modified function
or class body in 10E–10F. The journal constructor factory restores the
generated initializer's module from its own legacy identity. The four
generated initializers match 10E. Root import loads no Arch or Windows
management implementation. The original Coding wire overrides still apply.

- Initial manual run had 232 failures. Direct comparison at 958ea3c82
  reproduced 206 against the same fixtures. Moved the 26 new fault
  injections to the event factory, split descriptor scopes and Windows
  preview owner. Reconnected old archive, Journal binding and Windows
  probes to the current modules, actual descriptor closer and deferred
  transaction import. Left expected bytes, exception chains, trace hashes
  and counts unchanged. Second run passed 508, leaving only 69 lineage
  cases. The missing import observation was corrected and all 69 passed
  in the next run, which totaled 174 passed, 42 skipped and 7 deselected
  including CLI, deletion, backup, expiry, refusal and source inventory.
  These are portable observations on Linux. Native Windows remains unverified.
- Reopened the same workspace across versions with revisions 3/5/7/9
  and 1/0/0/0 page stages. Resolved five annotation differences by retaining
  inherited namespaces and generic parameters. Both orders now match all
  198 outcomes, 721 surface entries and 661 shared names. Ruff and mypy
  on 115 management files passed.
- All imports give 325 pairs and two valid topological orders. The former
  archive edges follow the extracted restore and expiry owners. No upward
  imports. Root has 13,102 lines and private_data has 8,623. The final
  application and integration work remains in 10G. Reverse the complete
  slice including observers to roll back.

## 10G

[Component and detailed design](management-10g.md) reviewed independently at
4c6e3d7988fdbe378dee050cf8c301a9f72f431a. Each reviewer verified the same
clean local method revision as the overall review. All reports collected
before synthesis. Codex accepted edition 1 for Harness Plugin management
on 2026-12-29. No blockers or semantic changes.

- pm_g_owner accepted mutation sites, lifetime and startup sequencing.
  Keep CLI refusal distinct from load policy, empty family replay and
  the single-item versus Product group cleanup responsibilities.
- pm_g_edges verified all eighteen dependency sets, one-method projector
  need and history independence. Keep constructor annotations stable and
  export projection at the compatibility boundary.
- pm_g_recovery accepted replay and settled verification, lock and version
  ordering. Preserve inspect_settled_management_capture outside __all__,
  native fallback exception names and both pinned compatibility stamps.

### 10G implementation and structural acceptance

Eighteen remaining flat owners moved to the five accepted groups. Projection
and DTO validation use one skew ordering in boundary.application.
PluginManagementReadModelProjector keeps its original constructor and
holds a one-method internal reference. Execution history contains the sole
interpreter. Binding, legacy lifecycle and managed preparation are separate.
Class/function syntax-tree comparison with 86e9f8be7 for this stage found
only the projector field annotation and its new private Protocol.

| Component | Python files including initializer | Physical lines |
| --- | ---: | ---: |
| Root, initializer and static compatibility | 60 | 1,854 |
| model | 5 | 2,460 |
| fencing | 3 | 238 |
| state | 4 | 3,492 |
| _instance | 12 | 5,643 |
| packages | 3 | 2,849 |
| gc | 11 | 4,551 |
| private_data | 17 | 8,623 |
| boundary | 6 | 2,163 |
| execution | 5 | 3,249 |
| adapters | 4 | 2,770 |
| queries | 8 | 2,692 |
| composition | 4 | 1,097 |

The root defines no classes or functions. Total source rose from 39,524
to 41,681 lines, including compatibility exports and split module imports.
No aliases are scheduled for removal. The repository import analyzer
with all imports found 376 distinct module pairs. Topological sorting
succeeded for both the module graph and the 13 groups including root.
There are zero component-to-root edges. Ignore compatibility-only bindings,
map endpoints back to the pre-split owners and discard resulting self
edges. The result matches all 246 baseline pairs with no additions.

- Both import orders passed 721 signature/export comparisons, 198 annotation
  comparisons and 959 common name identities including pickle checks.
  The legacy enablement and preview namespaces retain their generic parameters.
  Harness mypy passed 1,244 files and Ruff passed the affected sources.
- 417 management, native fallback, preview and cross-version cases passed.
  The same workspace recorded revisions 3/5/7/9 and staged 1/0/0/0 pages.
  All 116 selected management, cost and Session checks passed. Cold page
  counts 11/67/83 and selection counts 12/68/88 match 10D. Each immediate
  repeat recorded zero calls for both counters.
- Of 109 affected architecture checks, 107 passed initially. Reproduced
  two stale Resource Catalog paths at 0d9d11d4e. Retargeted the three
  existing Skill selector reads to _product_composition/base_plugin.py,
  the same receipt-only import set to _product_composition/catalog.py and
  the former private Coding import to its public catalog_receipt.py bridge.
  Both passed on rerun. Fixtures and CI configuration are unchanged.

### 10G combined delivery

Local plan selected against origin/main 86e9f8be7 on 2026-12-29. Ran
the repository scope runner sequentially with the same commands and
coverage reuse across Harness and AppHost. Reused the unchanged passing
AI result above and the GUI checks below. All applicable local scopes
passed. Counts are per scope with overlap.

| Scope | Passed |
| --- | ---: |
| Agent | 170 |
| Coding | 4,455 |
| HarnessTUI | 1,085 |
| Coding UI | 622 |
| TUI unit and playback | 1,323 and 319 |
| Harness | 6,443 |
| Hosting | 525 |
| AppHost including installed G10 canary | 3,275 plus canary |
| AppService | 653 |
| CI tests and Foundation | 156 and 124 |
| Unit routes for Agent, AppServer, AppService, Foundation, Harness extras and Hosting | 172, 915, 229, 124, 3 and 405 |

Documentation and current package dependencies passed. The copied GUI
dependencies lacked the locked hashes package. A clean install from the
lockfile resolved type checking. Of 216 GUI tests, 200 passed immediately.
The six affected files passed 99 of 105 on rerun. All remaining timeouts
passed on focused reruns ending with the full four-case recovery file.
Kept original assertions and default timeout throughout. No GUI, workflow,
selector, required check, platform or configuration change.

The original native TUI and Harness, sustained Hosting, host runtime,
Windows shell, registered reboot, installation and real LSP scopes remain
with Actions as selected by the PR plan. Existing skips and deselections
apply. Local Linux observations cannot establish native Windows or macOS
behavior. No live provider checks. The public imports, workspace formats
and recovery paths require no operator change. Roll back the combined PR
or reverse 10G through 10C together with the respective compatibility
exports and inventories. Do not convert or reset workspaces.
