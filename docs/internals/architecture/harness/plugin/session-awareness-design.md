# Local Plugin selection and browser components

- Authority: component design under [ARD-029](../../decisions/accepted/ARD-029-plugin-session-awareness.md)
- Design status: accepted
- Implementation status: implemented
- Owners: Harness Session, Harness CLI and Coding UI

## 4C — Selection inputs

Expose a synchronous optional Session Protocol returning an immutable
observation (tuple of existing package revision references, complete flag,
excluded IDs) or None for unavailable. Session owns the coverage decision.
Only a verified fenced selection with known coverage can set complete.
A missing ID means not selected only if complete and outside excluded IDs.
Never derive coverage from the management projection or folder layout.
The active Session reads ProductSessionSelection.manifests() from composition assembly and
already held management leases for the legacy base and capabilities.
Use the pinned lease package, never its current replacement. No publication,
tool preparation, lazy access, receipts from disk, model calls or lease changes.
Absent owner, pending admission or unverifiable coverage cannot establish
negative selection. Fenced inventory with a known complete pin set can
report not selected. Legacy partial coverage reports positive evidence only.
When a deferred slot exists, exclude its plugin ID from negative inference
even after activation. Include a positive pin only when the already active
generation exposes an exact package reference through its held lease.
Do not activate the slot or extrapolate from the declared capability.
Unidentified gaps require partial coverage. Reject conflicting duplicate
references or mismatched identities as unknown.
Keep concrete selection internals within Session.

The bound local command captures Session, canonical workspace and directory
identity as in ARD-027. Read Session references on the controller thread.
Use one management read on the worker, with the existing settings and
correlation, filtered by ID for info. Check scope before work and again
before returning or opening UI. Fail closed with a short local error on
owner change. Preserve injected handlers and commands without workspace
bindings. No fallback from a failed provider to a new live owner.

A private CLI comparison module joins by validated plugin ID within one
workspace and compares complete PluginPackageRevisionRefV1 values including
source, dependency and content identity. Keep these fields private. A missing
version label can still have a comparable identity. Preserve the existing
Desired revision, convergence, unknown dimensions, skew, recovery and backup
text. Preserve original list handling for older injected documents without
enough evidence. Never derive a Session pin from an instance or installation.
For full lists include pinned IDs missing from workspace rows with unknown
workspace state. Reject ambiguous workspace rows. Compare one ID for info.

| Workspace observation | Session pin | Display |
| --- | --- | --- |
| Enabled and selected | same package | Matched |
| Enabled and selected | different package | Update pending, even if labels match |
| Enabled and selected | confirmed absent | Not selected |
| Disabled or removed | pinned | Still pinned, no claim of access |
| Disabled or removed | confirmed absent | Disabled or removed |
| Unavailable, unresolved selection or insufficient evidence | any unresolved comparison | Unknown |

Explain that explicit reload re-evaluates policy. It cannot guarantee use.
Unknown instance counts do not invalidate known package references. No
source paths, exception text or untrusted command fragments in added output.
Avoid rendering a missing installation as proof of removal.

## 4D — Local presentation

Use the same dispatch and scope guard, with an optional Coding-supplied
synchronous presentation callback. Plain or absent Screen binding returns
a textual view with command guidance. The Screen adapter in Coding UI uses
the existing ScreenSurfaceManager and a command surface with local content.
No new generic TUI command or dependency. Open only when the callback is
live, no other surface is active and no draft would be displaced. Keep a
detached presentation snapshot only while the view is open. Search and
arrow keys select a row. Enter shows its details and relevant command
choices. Back returns to the list. Escape closes without a side effect.
Offer inspection, enable or disable, removal for installations and explicit
reload where appropriate. Provide install and update command templates
for local data Wheels, with paths left for the operator. Handle empty lists.

Restrict proposals to fixed command verbs and single validated terminal
tokens. Never interpolate paths or descriptions. Check the originating
Session, workspace, active view and empty composer at the actual handoff.
Do not overwrite intervening edits or deliver after surface replacement. Use the standard
command selection mechanism to populate an empty composer only. Never
execute from the view or enqueue model input. A selection is a draft,
not approval of an inventory revision. Manual submission targets the then
current workspace under unchanged command checks. Reload and package
writes retain their separate preconditions. Do not retain an action task
on cancellation or replacement. Refresh by closing and reopening.

## Cost, verification and rollback

For P pinned packages and W projected rows, use O(P + W) temporary join
space and expected lookup work plus rendering and existing owner cost.
A full snapshot can include all operation and instance data. No per-row
queries. Bound visible rows by terminal height, constrain labels and use
local filtering. Close discards the view. No new startup or invalidation
path. Keep ARD-027 and ARD-028 as the command authorities. Existing owner
and dependency diagrams remain applicable.

Exercise real local data Wheel v1 to v2 before and after reload, absent,
disabled, same-version, unknown and mismatched identities, stale scope,
identical references with different coverage, deferred slots before and
after activation, pending operations, one-read counts, navigation, draft and conflict
guards, empty state, cancellation and plain fallback. Use existing checks
and manually invoked probes. Roll back the optional UI first, then the
comparison and observation. Existing workspaces need no repair.
