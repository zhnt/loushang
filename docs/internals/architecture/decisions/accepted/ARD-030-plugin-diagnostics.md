# ARD-030 — Local Plugin diagnostics and Wheel inspection

- Authority: cross-scope decision for 5A and 5B
- Design status: accepted
- Implementation status: implemented
- Owners: Harness Session and CLI, Coding, Plugin artifacts and authoring

Extend [ARD-029](../accepted/ARD-029-plugin-session-awareness.md) to explain
the evidence behind selection and to inspect one candidate before a write.
Keep ARD-027 command authority and ARD-028 explicit reload. A local read
cannot grant permission, prove invocation or predict the next admission.
The Session owns its held declarations. Management owns installation and
convergence. The existing inert authoring profile owns local artifact facts.
Coding supplies the profile through an optional callable to Harness CLI,
which joins and displays the observations. Coding interaction offers drafts
through the existing browser. No generic TUI, RPC or persistent contract change.

5A extends info and adds doctor for all or one Plugin. 5B adds inspect for
one local Skill or Prompt data Wheel, the supported inert author validation
profiles. Other artifacts receive a refusal. Installing into a temporary
workspace would test different policy and incur writes. Reopening source
paths from installation records could describe different bytes. Avoid both.
Keep missing evidence explicit even on legacy workspaces. No new selection
index, automatic query, refresh, model call, historical replay or activation.
No gate changes. The [component design](../../harness/plugin/diagnostics-design.md)
defines the optional contracts. Existing dependency directions remain in place.
Rollback removes these local commands and projections without migration.
