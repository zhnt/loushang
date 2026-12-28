# ARD-028 — Explicit reload of the current local Session

- Authority: cross-scope decision for Phase 4B
- Design status: accepted
- Implementation status: implemented
- Owners: Coding, Harness Session and HarnessTUI

## Decision

An operator who has updated an installed Skill should be able to continue
the saved conversation under the current authorized selection without
leaving the terminal. Offer `/reload session` on an idle local Coding
terminal with the standard built-in reload command. Preserve bare
`/reload` for its existing resource and extension refresh. Do not change
command manifests, SDK commands, RPC, hosted or automated dispatch.

Keep the running generation pinned until this explicit request. Resume
the same persisted conversation using the normal current Session factory,
selection, policy, lease and transcript owners. No auto-update, special
Plugin refresh, implicit grants, goal restart, input replay, Worker change
or promise that a particular Plugin will be available. Security revocation
continues independently. The existing [management decision](../accepted/ARD-027-plugin-management-center.md)
remains in force. No change to persisted contracts or owner topology.

## Boundary and failure

Two simultaneous writers for one transcript conflict. Directly invoking
the regular replacement operation while the old Session owns the writer
fails. Dropping lease checks or repointing a live graph is unsafe. Serialize
an explicit close then reopen on the existing transition host. Only the
current, already materialized, owned persistent transcript in the local
authority is eligible. Preserve conversation identity, branch and workspace.
Refuse unsupported states including unsaved, busy or queued work. Reuse
the normal switch veto, shutdown, cleanup and activation hooks. The old
runtime is retired before a replacement acquires write access. Retirement starts before the first release hook. A failure or
cancellation from that point cannot promise rollback even when the old
object is still selected. Stop the affected terminal in that case and direct recovery through explicit saved Resume.
Never create a blank fallback, replay an earlier action or print a path.

One explicit reload pays one ordinary restore including transcript loading,
admission and UI projection. No initial, per-turn or tool scan, second
catalog, new index, process cache, polling, migration, or PR gate change.
Withdraw the local command to reverse the feature. Existing saved histories
stay usable. Other hosts keep their original command behavior.
