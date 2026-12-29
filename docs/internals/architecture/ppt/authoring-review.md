# Phase 9C authoring design acceptance

[PPT-003](decisions/accepted/PPT-003-authoring.md) · [Governance](../governance-profile.md)

Baseline 2b966bbae, clean local method master e3eee9793c5eb572191bbf88a777b464b7eeb649.
Three isolated reviewers examined architecture, component responsibilities
and detail at 05eae932ee2bf7a9afcaf44c8d16713d93a25920. Their reports
were collected independently before synthesis.

- c9_owner passed the host lifetime and caller review split. Verify
  preflight changes stop before transport. Exercise cancellation during
  cleanup together with a secondary failure.
- c9_edges passed the single source Protocol and authoring to document
  edge. Use the actual 9B value types. Require text-only replies and
  distinguish synthetic transport evidence from prepared payload checks.
- c9_compat passed rollback and failure handling. Even with no tools,
  a tool call can request another model step. Exercise a response with
  JSON and a tool call, with the host preventing any second transport.

Checked the Agent loop, AgentProductSession.execute_prompt, input disposition,
typed values, planner and legacy delegation. Carry these scenarios into
verification of the existing one-dispatch and text-only invariants. No
blockers or changes of meaning. Codex root accepts PPT-003 for the PPT
scope under delegated authority. PPT-002 continues to own all placements
and PPT-001 retains its surviving readback rules.

ARD-037 still limits this new route to offline sources and host experiments.
No production provider admission, new Session service, automatic publication
or PR gate is approved here. PPT owns the implementation and verification
gap recorded in the decision. Design acceptance alone supplies no runtime
evidence.

[Offline feasibility checks](authoring-feasibility.md) cover the existing
dependencies. [Local implementation evidence](authoring-verification.md)
records how the three reviewers' scenarios were exercised.
