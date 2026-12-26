# ARD-029 — Compare workspace selection with the active Session

- Authority: cross-scope decision for Phases 4C and 4D
- Design status: accepted
- Implementation status: implemented
- Owners: Coding, Harness Session and CLI, HarnessTUI

## Decision

A local operator needs to know what a workspace change means for this
conversation before applying it. Keep the workspace Desired State and
selected package, the package pinned by this Session and command execution
as distinct facts. Show the first two selections side by side, including
same-version package replacements. Neither observation establishes current
authorization, invocation or availability after reload. Leave enforcement,
revocation, retirement, GC, policy and all writer lifetimes with their owners.

Extend the [management entry](../accepted/ARD-027-plugin-management-center.md)
with evidence on list and info and an explicit local `/plugins manage` command.
Preserve preview, status, versions, repair guidance and plain command syntax.
Offer a searchable Screen browser with per-plugin actions. Choosing an action
prepares a command for inspection and editing. Require an independent normal
submission, including for [Session reload](../accepted/ARD-028-local-session-reload.md).
Show a textual guide with the same observations in plain terminals. Keep
attachments, conflicting commands, non-active history and queued input
outside this route. No automatic mutation, implicit reload, remote API,
additional input reader or change to command registration.

## Boundaries and alternatives

Session owns an on-demand read of existing in-memory pins. Management owns
the current workspace projection. Harness CLI compares them per explicit
request. Coding owns presentation and wiring through the existing command
surface. No Plugin vocabulary in generic input, new reverse imports, schema,
graph changes or PR gate. A preview, process-wide lease count or saved
transcript could describe a different selection. Avoid these substitutes.
Retain unknowns on partial evidence. Discard observations crossing Session
or workspace boundaries. Use bounded presentation and safe identifiers.

No new startup, restore, first-use or close processing. One management
snapshot per request can still cost a full inventory and existing owner
reads. No background refresh, second index, global cache, historical replay
or cross-Session scans added. Reopening requests a fresh observation.
Rollback removes the observation and browser bindings without data changes.
See the [component design](../../harness/plugin/session-awareness-design.md).
