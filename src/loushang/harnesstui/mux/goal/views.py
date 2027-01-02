"""Bounded public Goal facts and correlation with one explicit command."""

from __future__ import annotations

import json
from dataclasses import dataclass
from hashlib import sha256

from loushang.appserver.execution.goal_model import (
    InteractiveGoalRecoveryV1,
    InteractiveGoalReviewV1,
    InteractiveGoalViewV1,
)
from loushang.appserver.protocol import SessionIdentityV1

HELP = (
    "/goal status [command-id] · Check the last command\n"
    "/goal create <target> · Prepare a Goal in this session\n"
    "/goal run | step | pause | resume | cancel\n"
    "/goal review · Read the evidence before deciding\n"
    "/goal recovery · Read historical work only\n"
    "Actions depend on the current session and policy."
)


@dataclass(frozen=True, slots=True)
class Origin:
    instance: str
    mux: str
    member: str
    identity: SessionIdentityV1

    def command_id(self, nonce: str, goal: str, action: str) -> str:
        # Correlation only. The attachment generation changes on reattach.
        session = self.identity
        data = json.dumps((
            nonce, self.instance, self.mux, self.member, session.product_id,
            session.session_id, session.continuity_id, session.scope.value,
            session.scope_fingerprint, goal, action,
        ))
        return nonce + "." + sha256(data.encode()).hexdigest()[:24]

    def status(self, view: InteractiveGoalViewV1, expected: str = "") -> str:
        lines = [f"Goal {view.availability}"]
        command = view.command
        if expected:
            matched = bool(
                command and view.goal_id and command.command_id == expected
                and self.command_id(expected.partition(".")[0], view.goal_id, command.action) == expected
            )
            lines.insert(0, "Original command matched" if matched else "Original outcome unknown")
        if view.goal_id:
            lines.extend((
                f"{view.goal_id} · {view.status} · revision {view.revision} · epoch {view.epoch}",
                f"Execution unresolved {view.execution_unresolved}",
            ))
        if command:
            lines.append(f"Last command {command.action} · {command.status} · {command.command_id}")
        if view.review_available:
            lines.append("Review available · /goal review")
        if view.availability == "historical":
            lines.append("Read-only history · /goal recovery")
        return "\n".join((*lines, "", HELP))


def history(value: InteractiveGoalRecoveryV1) -> str:
    lines = [f"Read-only history · {value.presence} · {value.reason_code}"]
    if value.goal_id:
        lines.extend((
            f"{value.goal_id} · {value.goal_status} · revision {value.revision} · epoch {value.epoch}",
            f"Batches {value.batch_count} · completed {value.completed_count} · failed {value.failed_count}",
            f"Cancelled {value.cancelled_count} · orphaned {value.orphaned_count}",
            f"Execution unresolved {value.execution_unresolved}",
        ))
    return "\n".join((*lines, "History cannot confirm a command or resume work."))


def evidence(review: InteractiveGoalReviewV1, code: str) -> str:
    lines = [
        f"{review.goal_id} · revision {review.revision} · epoch {review.epoch}",
        f"Checks {review.check_count} · satisfied {review.checks_satisfied}",
        f"Changed files ({len(review.changed_files)})",
        *(json.dumps(path) for path in review.changed_files),
        "",
        "Press Esc, then enter one decision",
    ]
    if review.files_truncated:
        lines.append("File list truncated. Acceptance unavailable.")
    else:
        lines.append(f"/goal accept {code}")
    lines.append(f"/goal reject {code} <reason>")
    return "\n".join(lines)
