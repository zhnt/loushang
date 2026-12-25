# Session reload delivery

- Authority: review and validation for Coding, HarnessTUI and Harness
- Design status: not-applicable
- Implementation status: pending
- Method: e3eee9793c5eb572191bbf88a777b464b7eeb649

Three independent reviewers assessed both [ARD-028](../decisions/accepted/ARD-028-local-session-reload.md)
and the [component design](session-reload-design.md) on each revision.

| Revision | Responsibility (scale_resp) | Cohesion and dependencies (scale_edges) | Compatibility and recovery (scale_compat) |
| --- | --- | --- | --- |
| 23a0ce61a | Decision passed. Detail blocked on the first destructive hook. | Both passed. Request-local validation belongs before Session construction. | Decision passed. Detail blocked on failure while the old slot remains selected. |
| 676413e28 | Both passed. Mark retirement before child or input shutdown. | Both passed. Keep strict rebind behavior specific to reload. | Both passed. Cover veto and irreversible failure separately. |

Codex accepted the revised decision and design under delegated scope
authority on 2026-12-25. No outstanding blockers. The local command and
serialized reload remain to be implemented. A disposable Linux experiment
with a persistent transcript found that ordinary restore collided with
the existing writer. Serialized release then restore on the same root
preserved the conversation ID and loaded the updated Skill.
