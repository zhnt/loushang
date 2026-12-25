# Session reload delivery

- Authority: review and validation for Coding, HarnessTUI and Harness
- Design status: not-applicable
- Implementation status: implemented
- Method: e3eee9793c5eb572191bbf88a777b464b7eeb649

Three independent reviewers assessed both [ARD-028](../decisions/accepted/ARD-028-local-session-reload.md)
and the [component design](session-reload-design.md) on each revision.

| Revision | Responsibility (scale_resp) | Cohesion and dependencies (scale_edges) | Compatibility and recovery (scale_compat) |
| --- | --- | --- | --- |
| 23a0ce61a | Decision passed. Detail blocked on the first destructive hook. | Both passed. Request-local validation belongs before Session construction. | Decision passed. Detail blocked on failure while the old slot remains selected. |
| 676413e28 | Both passed. Mark retirement before child or input shutdown. | Both passed. Keep strict rebind behavior specific to reload. | Both passed. Cover veto and irreversible failure separately. |

Codex accepted the revised decision and design under delegated scope
authority on 2026-12-25. No outstanding blockers. A disposable Linux experiment
with a persistent transcript found that ordinary restore collided with
the existing writer. Serialized release then restore on the same root
preserved the conversation ID and loaded the updated Skill.

## Implemented behavior

The local Coding controller enables the explicit Session variant.
The existing transition host serializes the final idle check, input
closure, retirement and reopen. The transcript store validates the
same saved target before building the replacement. The ordinary
Session factory prepares and activates it. Screen uses live rebind.
Plain closes the prior subscription and rebuilds its presentation before
reading another line. See the [local terminal guide](../../../en/user-guide/README.md).

On Linux, the [manual probe](../../../../tests/coding/probe_session_reload.py)
ran outside the PR routes through the managed wrapper. It installs and
enables a v1 data Skill, updates the workspace to v2, checks that a
pending reservation blocks replacement and submits `/reload session`
through Screen and plain. Both retain the path, conversation ID and
leaf, load v2 and append another message. Screen uses a test terminal
driver. No external model calls are needed.

Additional cases cover file and directory replacement, branch drift,
command routing and attachments, switch veto, input in preparation,
release and observer failures, cancellation before the slot clears,
failed retirement with retained cleanup, writer conflict, rollback of
a mismatched candidate, activation and rebind failure. The targeted run
including lifecycle, transitions, UI, resume and Plugin management had
129 passing tests. Writer competition and lifecycle failures in this
suite use injected faults. The initial concurrent-writer experiment
above used real transcript ownership.
