# Plugin selection and local browser delivery

- Authority: delivery and review evidence for Coding, Harness and HarnessTUI
- Design status: not-applicable
- Implementation status: planned
- Method: e3eee9793c5eb572191bbf88a777b464b7eeb649

Each reviewer independently checked [ARD-029](../../decisions/accepted/ARD-029-plugin-session-awareness.md)
and its [component design](session-awareness-design.md) on both revisions.

| Revision | Responsibilities (scale_resp) | Cohesion and dependencies (scale_edges) | Compatibility and recovery (scale_compat) |
| --- | --- | --- | --- |
| 999485158 | Architecture and 4D passed. Blocked 4C on incomplete coverage of deferred generations. | Architecture and 4D passed. The CLI could not distinguish partial from complete pins. | Architecture and 4D passed. Identical evidence could give contradictory answers for missing IDs. |
| 654414368 | Both passed. Exclude deferred gaps from negative inference. | Both passed. Use held references only and guard the actual command handoff. | Both passed. Recheck the view and draft at selection. |

Codex accepted the revised design as delegated maintainer for the affected
scopes on 2026-12-26. All blockers closed before implementation. A local
Linux data Wheel experiment confirmed a selected package can still be
present when the instance dimension is unknown and a disabled installation
can still report a workspace package version.
