# Retained data revisions and recovery

- Authority: Phase 5E architecture, components and detailed design under [ARD-032](../../decisions/accepted/ARD-032-plugin-distribution.md)
- Design status: accepted revision 2
- Implementation status: implemented
- Owners: Harness Package Product and CLI, Coding UI binding

## Boundary

An operator needs to recover a previously working choice even when the
author directory disappeared. Versions reports instances and leases, which
do not prove a prior Product commit. Discovery observes mutable external
files. Extend both additively. No change to ARD-027 operations, ARD-029
Session pins, ARD-008 compatibility or previous commands. No new journal,
source capture, private backup, package cache or historical Session mutation.

    Explicit terminal request -> local Coding binding -> Harness CLI
    CLI -> one installed POSIX Product application -> retained revision observation
    Explicit selection -> fresh observation -> existing update anchor and route
    Product admission -> guarded Desired transition -> new Session selection

Coding injects one optional callable on the same default local binding as
5D with workspace, ID, optional selection token and scope check. Harness
CLI owns parsing, sanitized presentation and existing operation results.
Harness package_product owns a private recovery module for the typed
observation and eligibility checks. It depends on the concrete fenced
POSIX owner for epoch, policy and shared guard identity and existing
journal types. No reverse CLI dependency or Plugin SDK changes. Keep all
objects within one worker request. No lookup from normal Session paths.
Retain attachment, conflict, stale scope, cancellation and uncertain outcome
handling from the management center. Reject absent fence and unsupported
host before opening the application. No migration for unfenced workspaces.

## Observation

/plugins rollbacks ID opens the installed application once. As for update,
opening may perform existing owner preparation and recovery. No update,
anchor, deletion, user source access or discovery from listing. Under the
existing GC read guard, take one read-only Desired snapshot with transitions,
one committed GC binding history, one committed-set event sequence and one
root settlement event sequence. Reuse the application's verified local
source policy. Index by exact identity, once per request. Follow the
selected-root reader's provenance rules for this workspace installation.
Join historical install and update transitions by inventory revision,
command and desired request IDs, scope and exact revision to committed
bindings. Require matching committed operation, root and closure projection
and a corresponding settled root. Check both tombstone streams and GC
reservations including aliases by root ref. Never infer permission from
a leftover Wheel or claim. Missing, ambiguous, malformed or unavailable
evidence refuses the affected choice or the whole observation if the
owner cannot be opened safely. Treat reserved, deleting and cleaned as
unavailable. No GC cancellation. Never use original_source.

Support only self-contained external data releases under current local
data policy with matching plugin ID, controlled source and archive digest.
Exclude Worker, legacy acceptance and dependency closures. Require an
installed current revision. List distinct historical revisions for that ID
including same-label replacements if present. For display and the 32-row window only, group self-contained releases by
plugin ID, original version label, archive SHA-256 and controlled source
identity. Exclude the current release by that same key. A re-admitted Wheel
can receive a new dependency lock. Such a lock alone does not make a new
release. Keep the latest historical transition per release, even if unavailable.
Never search older occurrences for a usable grant. Preserve distinct content
at the same version. All authority checks, including GC, committed closure
and predecessor comparisons, continue to use exact revisions and bindings.
Only the latest displayed binding can be submitted. Show current Desired state, version and digest,
target version, digest, reason or selection token, effect on new versus
held Sessions, fresh admission requirement and repair guidance. No implicit
latest or sorting by semantic label. Cap display at 32 most recent choices
and report omissions. A candidate is provisional. Do not verify physical
trees per row. Use expected linear work in owner records plus existing
owner open costs. No recursive scans. Do not expose paths, arbitrary errors
or executable suggestions derived from package data.

## Commit and failure

/plugins rollback ID TOKEN takes the exact printed token comprising the
observed inventory revision and binding ID. This is a selector, never an
authorization. Recompute under the same guards and reject stale, missing,
current, omitted or unavailable targets. Check the one target's existing
settled physical tree through the POSIX read-only root store with bounded
member and byte counts. Release read locks before any write. Recheck scope
and epoch. Use the same application throughout. Allocate a fresh existing
terminal update operation ID and record its standard predecessor anchor
with the observed current revision, inventory revision and exact controlled
source. An orphan anchor alone grants no authority and changes no selection.
Use the ordinary held runtime and route_project_package update with that
source. No external recapture, alternate writer, manual Desired edit or
automatic fallback. Current compatibility, policy and integrity checks
run again on controlled bytes. Existing update predecessor comparison,
Store tombstones and GC reference guard protect the commit across races.
If the owner cannot prove an eligible release, refuse. Later trust policy
applies to the same admission path. Never bypass a failed review.

Preserve operation ID through owner close and use existing explanation,
repair and reload guidance. Failure before an operation can be rechecked.
After an interruption inspect the original operation and Desired state
before retry or owner repair. Never report success from intent or an
unsettled attempt. Keep enablement under existing update semantics.
Removing this feature leaves ordinary update and repair histories readable.

## Verification

Opt-in Linux probes use real Skill and Prompt upgrades, delete the original
author copies, reject stale choices, exercise bounded physical and policy
refusals, cleaned or reserved roots, one-pass observations and exact
rollback. Check held and fresh Session content and repeated rollbacks with regenerated locks. Reuse existing interrupted
retention handoff and stale predecessor cases and terminal repair tests.
Check absent bindings, legacy refusal and old output routes. No new gate.
