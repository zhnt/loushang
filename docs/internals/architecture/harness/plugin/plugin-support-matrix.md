# Plugin Support Matrix

This is the current Product-facing support projection. Source code and executable
tests remain the authority for behavior. A successful author build or `validate`
checks an artifact only; it does not establish Product admission, selection, or
consumer use. The owner of each Product route makes those decisions. This page
does not add a second Plugin registry or change a default route.

The unbound internal PLC9B offline-restore coordinator and isolated legacy-runtime
launchers have been retired by
[HAR-PLUG-ARD-001](decisions/accepted/HAR-PLUG-ARD-001-retire-unbound-legacy-restore.md).
Pre-B snapshots and backup inspection remain available; there is no shipped
Product command that launches an isolated old runtime. Existing unfenced
workspaces continue through their compatible ordinary Session owner.

| Kind and entry | Artifact build/validation | Product admission | Selection and consumer evidence | Platform and default | Remaining gate |
| --- | --- | --- | --- | --- | --- |
| Signed author CLI | Installed keygen, sign, verify, publish and single-build release | Disposable Product verification during release | Signed local snapshot with adjacent proofs and v2 index | POSIX host installation | No automatic deployment or consumer trust |
| Native Skill | `.loushang/skills/<name>/SKILL.md` | Native Resource discovery; no Wheel installation | New Coding Session selects the Skill; `/skill:<name>` injects its text into model input | Coding workspace; no package lifecycle | Verify a concrete Session when asserting use |
| Native Prompt | `.loushang/prompts/<name>.md` | Native Resource discovery; no Wheel installation | New Coding Session expands `/<name>` into model input | Coding workspace; no package lifecycle | Verify a concrete Session when asserting use |
| Native Extension | `.loushang/extensions/<name>.py` or `<name>/extension.py`; single-file `loushang-coding-extension init` | Native Resource/Extension discovery; trusted Python loaded in the Coding process | Can register hooks, tools, commands, flags, and dynamic resources; `loushang-coding-extension smoke` proves one Tool through an offline Session | Coding workspace; separate from Wheel Package lifecycle | No general self-service executable Wheel admission follows from this route |
| Native Theme | `.loushang/themes/<name>.json` | Native Catalog discovery | Catalog visibility exists; native file alone does not change Coding Screen colors | Coding workspace | Screen selection/application remains Product controlled |
| Native Method | `methods/<name>/SKILL.md` | Method loader, separate from Plugin Package | Non-interactive `--method` path; no TUI/RPC Method execution | Coding | No public Method Wheel profile |
| Team center | /plugins manage overview and manage detail ID | Read-only Product observation, policy and controlled data Wheel evidence | Compare project intent, local selection and held Session. Actual use requires a separate check | Local POSIX Coding terminal | No activation from the view. Remote queries and changes require separate commands |
| Project environment | Explicit export of one to eight Skill, Prompt or mixed Wheels | Existing Package and Desired operations after project plan and confirmation | Offline status compares the selected revision, user trust and enabled intent. Held Sessions keep their pins | Fenced POSIX Coding terminal | Named sources only, no group transaction, no automatic removals or downgrades |
| Composite Skill and Prompt Wheel | init --template bundle, check v2, 2 to 8 documents | Whole group admitted or refused | One offline Session proves each command, fresh consumer sees one revision | Fenced POSIX Coding | Package-level lifecycle, commands subject to conflicts |
| Retained releases | Explicit rollbacks for previously committed self-contained Skill and Prompt Wheels | Current Product update admission and GC checks | Held Sessions stay pinned, new Sessions observe enabled selection | Fenced POSIX terminal | Last 32 distinct historical choices, no recovery of cleaned roots |
| Publisher trust | Detached Ed25519 JWS for Skill, Prompt and composite | Rechecked on capture, admission, enable and rollback | New Sessions omit refused releases, held Sessions retain content | POSIX Coding | User-managed keys and local clock, Theme via unsigned compatibility only |
| Team HTTPS | publish complete static snapshot, remote reads index only | Explicit remote-apply verifies pinned choice and reuses local admission | Enable and check a fresh Session, retained releases work offline | Default fenced POSIX Coding terminal | Signed v2 required for new installs and updates, v1 listing only |
| Local distribution | Explicit browse, named directories and update checks for Skill and Prompt | Digest-pinned apply uses the existing fenced owner | Enable and open a fresh Session to verify use | Local POSIX terminal, including mounted directories | Offline publisher policy on submission, no automatic updates |
| Data Skill Wheel | `build-coding-skill` | Fenced Coding Product admits the constrained document-only profile | Enabled selected revision appears in a new Session; `/skill:<name>` reaches persisted prepared model input | Linux/POSIX Product path verified; not a default global Plugin selection | Per-workspace install/enable and exact Session proof |
| Data Prompt Wheel | `build-coding-prompt` | Same constrained data profile | Enabled selected revision expands `/<name>` into persisted prepared model input | Linux/POSIX Product path verified | Per-workspace install/enable and exact Session proof |
| Screen Theme Wheel | `init-coding-theme` then `build-coding-theme`; disposable Screen smoke | Explicit Coding Screen candidate profile | Exact selected revision and `theme: plugin:<name>` setting change a new Screen; no model-input use | Candidate route; Hosted Mux and live refresh excluded | Separate Product rollout decision |
| Native Worker Wheel | `build-coding-worker-candidate`; disposable Linux or Windows smoke proves only artifact admission and selection | Explicit Product `candidate-capture`, install, enable, update, disable, remove, native release, per-install allow/revoke, and separate offline Package GC within each accepted platform route | An explicit Linux Python SDK query or persisted `coding-standard` ordinary turn using `--worker-query-plugin`; the Windows AMD64 candidate adds the same read-only ordinary turn behind its Product release and opt-in | The Linux x86-64 route was approved after [PR #653](https://github.com/zhnt/loushang/pull/653) passed native and independent reviews. It requires `posix-static-query-contained-elf-v1`. The Windows explicit turn requires `windows-lpac-contained-pe-v1` and native acceptance; ordinary Windows B Sessions were admitted by PR #662. Default Worker routing stays closed | Each installation needs exact native release approval, current Product selection, and per-install opt-in. macOS ordinary turns, dependency execution, effectful Tools, general self-service, and default Worker routing remain closed; PR #660 verifies Linux registered-before-effect recovery across a real reboot |
| Other declared Resource kinds | Declaration/IR may exist | No corresponding public Coding Wheel profile for Method, Asset, or Source | No Product consumer proof from declaration alone | None claimed | Open each kind only with its Product owner and evidence |

Ordinary Windows Coding Sessions select the fenced B Product in Direct,
Session Runtime, and Hosted construction. This does not activate Worker queries.
The Windows AMD64 `--worker-query-plugin` route requires an explicit persisted
`coding-standard` print- or text-mode Session, exact Product selection, approved native
release, and per-install opt-in. It adds only one read-only query Tool; default
Worker routing remains closed. PR #662 records the earlier ordinary B Session
acceptance, separate from this Worker route.

The Linux Worker decision covers one locally installed immutable static Wheel,
one read-only `coding.worker.query` facet, and an explicit new Session. The
Product rechecks the current release, selected revision, and opt-in for use;
the Host enforces the approved containment profile when launching. Native
checks, ordinary Product turns, sustained queries, same-boot crash/reopen, C5
settlement, and Package GC passed at the
final PR head; the merged tree contains the same code. The Windows seven-case
Session result is compatibility evidence for a separate platform decision.

The Linux offline `settle-crashed-c5` operation also supports a launched
attempt from an earlier boot after the exact orphan runtime lease, Supervisor
attempt, and payload debt have been repaired. The cleanup authority reopens
the durable five-stream history and C5 state under Product custody, requires
the original native boot identity to differ from the current boot, and retains
cleanup debt if the proof is rejected. The Product test simulates a changed
boot identity against a real native Worker process and reopens the settled
history from another process. It is not a physical reboot drill. A C5 record
that never crossed its effect-start edge still lacks a Product history-retention
contract and has no recovery route here.

The local Extension row is the simple file-based author path comparable in
shape to pi extensions. It runs trusted Python in-process. A Wheel is the
versioned Package path with installation, enablement, Product admission, and
retirement; the two paths have different authority and lifecycle guarantees.
The removed `--extension`/`-e` raw CLI flags are not a supported way to bypass
Resource discovery or the Product gate.

`loushang --discover-local-plugins` is the read-only local inventory route.
Its version 1 JSON form distinguishes installed Plugin Installations from
native Resource candidates, names source completeness and truncation, and
keeps native-only Catalog selection separate from fenced Product selection.
It uses Product-declared local sources and does not inspect unrelated paths or
execute Extension Python.

## Current composition and management

Coding already defines `coding-minimal`, `coding-standard`, and
`coding-architecture` composition sets. Their inert Product requests contain,
respectively, no Plugin, `coding.base` plus optional `coding.lsp.default`, and
those two plus optional `coding.arch.default`. The sets are Product policy;
actual admission and new-Session selection still depend on the exact owner,
Desired State, and Product gate. A new general-purpose profile system is not
implied by these sets. See the
[composition-set code](../../../../../src/loushang/coding/composition/sets.py).

For an ordinary new Coding Session, `loushang --composition-set coding-minimal`
(or `coding-standard`/`coding-architecture`) selects one of these canonical
requests. With no option, a configured `coding.arch` settings key selects
`coding-architecture`; otherwise the CLI selects `coding-standard`. An
explicit choice wins even when the Arch key is present. The Session header pins
the plan fingerprint. Runtime preparation stores a separate startup receipt
with selected Package revision fingerprints, effective Catalog selection, and
owner generation references; `/session` diagnostics reads that evidence when
the Base command pack is selected. A restored Session reuses its
pinned set and refuses an explicit conflicting choice. The option does not
enable a disabled Provider or change an active Session.
When Base is disabled, the receipt still lists independently selected LSP/Arch
Package revisions and the Catalog selection; Base Tools and `/session` are
absent. Product Desired State or selected manifest changes between Session
construction and startup are rechecked before the Session accepts input.
An older persisted Session without the composition header has no verifiable
set choice and cannot be resumed through this route; create a new Session.

The durable [management service](../../../../../src/loushang/harness/plugin_management/execution/service.py)
owns desired-state operations. The fenced Coding Product exposes bounded
CLI, optional Coding RPC, TUI `/plugins`, and local SDK query/command/repair
adapters; the TUI command route currently supports enable, disable, remove,
and own-operation repair. Read-only composition preview reports
`partial_evidence`: it captures the Product-selected Package and contribution
identity alongside a disposable Catalog generation and exact selected
candidate fingerprint. The preview emits an opaque Package revision fingerprint
because the owner's Source identity may contain a local path. This is evidence
for a *new-Session projection*, not proof that an existing Session consumed the
Resource. The version 2 support-status projection joins this receipt with the
management owner's exact Installation, selected Package and Instance revision,
then retains `productUse=not_checked`. It marks policy, authority, settings, or
Desired State drift as stale. See the
[TUI command adapter](../../../../../src/loushang/harness/cli/_coding_plugin_management.py),
[preview contract](../../../../../src/loushang/harness/plugin_management/queries/current_preview.py),
and [read SDK](../../../../../src/loushang/coding/plugin_manager/read_sdk.py).

The explicit `loushang-worker-windows-candidate` command is gated to Windows
AMD64; its old `--windows-candidate` switch remains accepted but is optional.
It captures an inert Wheel, installs, updates,
enables, disables, and removes an exact candidate through Product management;
update and removal require revoked opt-in. Removal leaves Package retirement
as a separate operation. The command reviews and approves the current Loushang backend
release, installs that approved release, and records a per-install allow or
revoke decision. `release-status` and `candidate-status` expose the durable
generations needed by those commands. `inspect` and `recover-crash` remain
offline recovery operations. `list-attempts` identifies retained debt;
`review-normal` and `retire-normal` provide the
exact offline stage retirement needed between settled Windows Worker Sessions;
they refuse active Product runtimes. The hosted
crash/reopen Product case calls `inspect` and `recover-crash`, verifies refusal
at injected partial-settlement boundaries, then completes recovery through the
command. The earlier exact code head `cd25e160` passed the seven-case native
Windows Session gate with no skipped cases. The later operator actions passed
native CI on the merged Goal 2 head. The candidate command does not open
default Worker routing or dependency-bearing and effectful Worker admission.

`loushang-worker-native candidate-status` reads the retained per-install Worker
opt-in decision and observes an exact selected Worker candidate through the
fenced Product's read-only owner. `observed_in_read` is partial selection
evidence, not an execution grant. The status marks changed Desired State or
opt-in revisions as `stale_evidence`. `candidateOptInAlignment` compares the
selected candidate identity with the retained opt-in decision; even
`identity_match_in_read` does not prove that a native release is current or
that any Session used the Worker.
The disposable Worker author smoke proves admission and selected candidate
bytes for its temporary Linux or Windows workspace only; its `nativeRelease` and
`productUse` remain `not_checked`.

For Skill and Prompt authors, `loushang-plugin init-coding-skill` or
`init-coding-prompt` creates source and prints a build command. The resulting
Wheel can be checked with `loushang-coding-plugin-smoke`, which runs install, enable, new
Session selection, and persisted model-input use in a disposable offline
fenced Coding workspace. Its `productAdmission`, `productSelection`, and
`productUse` fields report the stage reached. A passing smoke result is evidence
for that exact Wheel in the temporary workspace, not an admission receipt for
another workspace or platform. See the [authoring guide](plugin-authoring-guide.md).

For a fenced POSIX workspace, `loushang-coding-plugin-status --workspace PATH`,
`/plugins status`, and the local read SDK's `support_status()` use the same
read-only Coding projection. It joins the management owner's Desired State and
the Product's current composition preview. `selected` means the exact
Installation, Package revision, Instance revision, contribution, and Catalog
receipt agree; `projected` means only the Product composition identified the
Plugin. Neither stage proves live use. `productUse` remains `not_checked` until
an exact Session or Screen owner receipt proves use. A changed Desired State,
Product policy/authority, or persisted disabled-Skill settings revision reports
`stale_evidence`. Pending A1 operations carry their original actor and exact
operation ID. CLI-origin and TUI-origin operations present only their own repair
commands.

`--explain-plugin-operation`, `/plugins explain`, and the Coding read SDK
classify an observed A2 Package operation separately from an A1-only Desired
State command. A successful A1 enable with no Package operation has no Package
handoff gap. An incomplete, exactly joined A2 handoff can offer
`loushang-package-repair repair-handoff` when the Product-owned Desired commit
has an exact receipt or verified transition. The A2 management actor remains
`product:coding`; the operator repair command does not recast it as a CLI-owned
Desired operation. The status row includes the exact Installation, an opaque Package
revision fingerprint, Instance revision, retirement states, and cleanup debt;
TUI list and status show nonempty debt.

## Product and platform gates

| Route | Current status | Evidence and limit |
| --- | --- | --- |
| Linux workspace startup | Existing unfenced workspaces retain their compatible Session owner; fresh workspaces enter Product, fenced workspaces reopen Product | [ARD-008](../../decisions/accepted/ARD-008-workspace-upgrade-compatibility.md), [Coding user guide](../../../../en/user-guide/README.md) and startup regressions; explicit fresh-only cutover remains separate |
| Windows fresh workspace | Explicit `--windows-candidate` first-B cutover and offline GC are open; unflagged ordinary B Sessions enter through Direct, Session Runtime, and Hosted construction | PR #662 records ordinary B acceptance. A Worker query remains opt-in through the AMD64 `--worker-query-plugin` route, approved native release, and per-install decision; pre-B migration remains closed |
| macOS | Hosting has native CI evidence | No claim here of an equivalent full Coding Product end-to-end gate |
| Management | Fenced Product-backed CLI, optional Coding RPC, TUI, and local SDK have bounded query/command/repair routes | Exact owner/scope and command gates apply; generic Hosts do not automatically expose Coding routes |

PLC9 historical implementation and acceptance evidence is recorded in the
[closure ledger](plugin-experience-and-plc9-closure-design.md). Its earlier
time-stamped statements may describe a gate before a later native run opened
it; use the latest exact-head evidence and current source for status.

## Exact owners and executable evidence

| Route | Decision and evidence owner | Focused evidence |
| --- | --- | --- |
| Native Skill, Prompt, Theme, Extension | Harness Resource Catalog supplies candidates; Coding Session and Extension runtime decide consumer use | [native discovery](../../../../../tests/coding/test_resource_loader.py), [Extension behavior](../../../../../tests/coding/test_extension_platform.py) |
| Data Wheel | Coding Package Product admits the exact Wheel, Resource Catalog selects it, Coding Session commits model input | [Product admission and prepared-input cases](../../../../../tests/coding/test_package_external_data_wheel.py), [author smoke](../../../../../tests/coding/test_plugin_author_smoke.py) |
| Screen Theme | Coding Package Product and Coding Screen own selection and visual application | [Theme Product cases](../../../../../tests/coding/test_package_external_data_wheel.py) |
| Worker | Coding Product owns explicit candidate selection/receipt; Hosting owns native launch and containment | [PLC9 exact-head native report](plugin-experience-and-plc9-closure-design.md) |
| Method | Coding Method loader owns selection, outside Plugin Wheel lifecycle | [Method loader cases](../../../../../tests/method/test_method_loader.py) |
