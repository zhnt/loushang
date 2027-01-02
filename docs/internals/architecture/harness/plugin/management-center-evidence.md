# Local Plugin management review and delivery

- Authority: delivery evidence for Coding, HarnessTUI and Harness
- Design status: not-applicable
- Implementation status: implemented
- Method: e3eee9793c5eb572191bbf88a777b464b7eeb649

## Independent reviews

Each reviewer assessed both [ARD-027](../../decisions/accepted/ARD-027-plugin-management-center.md)
and its [component design](management-center-design.md) at each revision.

| Revision | Responsibility and coupling | Failure and lifecycle | Compatibility and verification |
| --- | --- | --- | --- |
| 8f45e0ab3 | Decision passed. Detail blocked on literal-space matching and queued input bypass. | Both passed. Keep A2 identity through observation and cleanup. | Both passed. Protect inactive history and injected authority. |
| 274439371 | Both passed. Product supplies the name, shared controller guards all routes. | Both passed. Check controls before normalization and sanitize late failures. | Both passed. Assert no Session calls on refusal and keep longer names distinct. |

Codex accepted both revised documents on 2026-12-25 under delegated
Coding, HarnessTUI and Harness authority. No blockers remain.

## Delivered scope and verification

Coding supplies the local capability. HarnessTUI guards the configured
name and Harness CLI uses one filtered projection per detail request.
The [operator guide](plugin-authoring-guide.md#inspect-and-change-a-local-data-wheel)
covers local use. No Package authority, schema, index or PR gate changed.

The [explicit non-live probe](../../../../../scripts/arch/plugin_center.py)
runs through the managed test wrapper outside PR routes. It covers
quoted relative and absolute paths, install, explanation, explicit
enable, update, Session consumption and failure boundaries. For a
real fenced workspace on Linux, after v1 → v2 the selected revision was
v2. The existing Session still loaded v1. An attempted resource refresh
returned `product_selected_resource_refresh_requires_restart` and
left v1 usable. A fresh Session loaded v2. The fenced projection did
not supply instance evidence, so its count is unknown. A separate
injected projection verified bounded versions and lease rendering.

Other probes cover invalid operands, malformed and queued input,
history before Session activation, conflicting and custom commands,
unfenced refusal, replaced Session and directory, cancellation, and
operation evidence across simulated post-commit, observation and
close failures. The initial stale Session fixture lacked the runtime
getter. Correcting the fixture exercised both sides of the write.

Existing one-shot CLI install and invalid Wheel tests, HarnessTUI
conversation tests, Coding controller, management, completion and
resume-history tests cover compatibility. No live model or registry
was used. In-place version switching is outside this decision.

The existing `test_resume_current_skill_after_upgrade` in the
[Session probe](../../../../../tests/coding/probe_session_lifecycle_cost.py)
also passed. Reopening a compatible stored conversation kept its ID and
arguments. Ordinary continuation after upgrade included neither Skill
body. Explicit invocation used only v2, while the stored history retained
v1. This verifies Session loading and prepared input with a test adapter.
The terminal hint refers to this existing resume behavior.
