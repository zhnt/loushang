# ARD-041 Session plugin activation

- Authority: normative cross-scope decision after 11G+
- Design status: accepted
- Implementation status: local — [verification](../../harness/plugin-activation-verification.md)
- Owners: Coding, Harness, AppHost, HarnessTUI and GUI

## Decision and scope

Keep [composition selection](../accepted/ARD-040-product-composition-selection.md)
at creation and recovery. Collapse the GUI choice under advanced options. No
prompt, new preset, /mode switch or implicit expansion. Default Hosted standard
can offer LSP. Arch requires an architecture Session and an allowed mount.
Existing Embedded inference and explicit CLI options survive. Keep automatic
and lazy paths as today. A request for a capability can also come directly
from the operator. No natural language classifier or tool interception.

    operator → Embedded Coding command ─────────────┐
             → GUI/lmux → existing Session command → Coding activation
                                                  → existing Session tools/slot
                                                  → existing owner cleanup

An active plugin here means its admitted Session tools are selected. It says
nothing about a running server, tool invocation, approval or execution authority.
Activate only Arch and LSP. Never toggle off, install, change desired state,
authorize execution, replace a composition or persist a new activation setting.
Keep trust, recovery, publication and disposal with their existing owners.

This narrows the read-only restriction of 11G for **one explicit Session work
request**. The status path stays read-only. Reuse V1 command catalog, read,
submit and receipt. No new wire type, control, management route, multi-client
authority or changes to approval. Reject unknown arguments and older servers
without retry or fallback. Earlier clients can render the additive status data.
Rollback removes the new action and picker. No data migration.

## Component design

1. Coding Session owns a small internal port for an inert snapshot and additive
   activation. Reuse the exact name groups from capability_metadata and retained
   startup owner/slot evidence, never infer authority from a visible name or
   configuration. Before preparation reject missing, disabled, unselected,
   tool-filtered, stale, busy and unapproved resume contexts. Require the
   entire group. On valid cold requests use ordinary guarded Session preparation
   to publish admitted owners, including default tools. Recheck owner, context
   and permissions before applying the union with the **post-preparation** active
   set. Use existing set_active_tools and deferred single flight. Serialize
   with Session input and reject overlapping activation. Already active is a
   no-op. A failed publish or refresh reports no success. Reobserve actual
   state on retry. No direct construction, index, workspace discovery, model
   call, tool call or server start. Reuse existing failure cleanup.
2. Coding owns the grammar and bounded result. Bare /plugins shows current
   Session entries. /plugins activate arch and /plugins activate lsp are exact
   Session requests. Hosted /plugins status is a read alias. Keep Embedded
   /plugins status workspace diagnostics and include Session status, preserve
   bare workspace preview alongside Session information and keep list, manage,
   help and management actions. Reject attachments, malformed separators and
   collisions. No new singular command that could shadow an extension.
3. AppHost uses descriptor identity for Product observation and explicit
   parameterized work. Check the full invocation at catalog, read, submit and
   execution, including after admission. A shadowed descriptor cannot dispatch
   the action. Bare/status and malformed inputs cannot submit. Reads never
   activate. Avoid generic argument completion on these routes. Use the
   existing guarded work and result projection. Only fixed safe labels and
   state values augment the bounded Session snapshot. No paths or raw errors.
4. HarnessTUI owns shared list interaction. Embedded routes through its local
   binding, lmux through existing catalog and submission with original window,
   Session and instance checks. GUI consumes the same status and existing
   confirmation and receipt handling. In a focused list use arrows to navigate,
   Enter for details, Escape to leave and Space to request activation only on
   available entries. Keep draft editing isolated, suppress repeat submission,
   reject stale targets, keep plain text and explicit commands usable. Show
   availability and how to start an architecture Session when excluded.
   UI state never confers authority.
5. Verify locally with opt-in probes for cold/warm, repeat, filtered and
   disabled cases, old status and conflict, read/submit isolation, recovery,
   disposal, preserved tools, no duplicate index work, focused key handling,
   GUI and installed lmux. Existing checks stay unchanged. No new gate.
