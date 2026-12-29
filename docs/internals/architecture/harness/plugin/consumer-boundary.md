# 8A — Product access to existing Plugin operations

- Authority: component detail under [team adoption](../../decisions/accepted/ARD-033-plugin-team-adoption.md) and [workflow policy](../../decisions/accepted/ARD-024-workflow-provider-boundary.md)
- Design status: accepted, see [review](consumer-boundary-review.md)
- Implementation status: local implementation, see [evidence](consumer-boundary-review.md)
- Owners: Harness CLI and Approval, Coding UI, authoring and workflow

## Change and invariants

At b76697a01 four Coding modules use eight private imports. Correct their
access paths before adding another Product. Preserve [project rules](project-environment.md),
[author operations](author-release.md), all provider decisions and public
commands. This only replaces the Python access paths listed here. No
manifest, stored value, service, UI flow or lifecycle diagram changes.
No additional host imports in Plugin, no Product dependency in Harness.

| Caller | Harness contract | Lifetime and failures |
| --- | --- | --- |
| Coding authoring release and wheel, UI annotations | cli.plugin_distribution publishes the existing immutable WheelCandidate and InspectWheel callback identities and a signed-only publication function | Use explicit directory, explicit list of sources, inspector and check callback. Lazily call the same team catalog writer with signed_author fixed true. Forward its result and errors unchanged. No second inspection, copy, trust source or index. Coding retains staging, expected identity and cleanup. |
| Coding UI product_binding | cli.coding_plugin_management exposes the existing project Product Protocol under a project-specific name for typing. A factory returns that Protocol given the existing workspace, bound routes and terminal client factory. A recovery function accepts routes, workspace, plugin id, optional token and check | Import FencedProduct or recovery locally only when requested. Forward the same objects exactly once. Retain the existing command fences, fresh bootstrap, terminal results and host-owned cleanup. Never cache the Product or change pinned Sessions. |
| Coding workflow policy | approval.plugin_window owns the existing PluginApprovalWindow value and journal operations. Keep its old module binding as an alias for existing callers. | Move just the value with unchanged methods. Explicit authorization callback, times, subject, revocation and journal revision remain mandatory as before. No public Session issuer or automatic approval. Product still validates policy and owns the ExitStack. |

For distribution move the candidate and callback to the public module with
the same validation, retain aliases in diagnostics. Resolve the writer inside
the function to avoid cyclic initialization. For project typing use a
type-only alias where necessary to avoid eager discovery. Reuse concrete
validated values and existing protocols, without a new root facade.

## Dependency evidence and verification

31ccf0520 moved native executable inspection out of Harness authoring.
Plugin artifacts now own the format logic. Remove exactly plugin_authoring
to worker from both baseline lists and decrement the recorded edge count.
The authoring adapter must remain independent of Worker. Keep every other
critical edge, private-import budget and assertion. No CI selection changes.

Check the two architecture regressions, generated graph, no new edges or
cycles, old/new value identity, imports in fresh processes, project and
team flows including refusal, signing and recovery, and workflow grants.
Reconcile Phase 7 delivery status separately from its historical reviews.
Rollback restores both sides of each import move together. Restore the edge
only if its actual dependency returns. No workspace migration.
