"""A finite invocation of the original advance port, without another scheduler."""

from __future__ import annotations

import asyncio
import time
from hmac import compare_digest
from uuid import uuid4

from loushang.harness.runtime.execution_deadline import ExecutionDeadline
from loushang.harnesswork.goal import GoalError
from loushang.harnesswork.goal.tasks import review_identity_digest


async def run_goal(owner, goal_id: str, *, steps: int = 24, seconds: float = 600):
    """Keep per-Goal allowances; each explicit call has its own time window."""
    deadline = ExecutionDeadline(
        clock=time.monotonic,
        cancel_requested=lambda: False,
        total_reason="goal_run_deadline",
        phase_reason="goal_run_deadline",
    )
    deadline.start_deadlines(seconds)
    try:
        async with asyncio.timeout(seconds):
            for _ in range(steps):
                deadline.checkpoint()
                state = owner.controller.query(goal_id)
                if state.status != "active":
                    break
                result = await owner.advance(
                    goal_id,
                    command_id=f"run-{uuid4().hex}",
                    revision=state.revision,
                    epoch=state.epoch,
                )
                if result.outcome != "work_finished":
                    break
    except (TimeoutError, asyncio.CancelledError):
        state = owner.controller.query(goal_id)
        if state.status == "active" and not owner.controller.fenced:
            owner.controller.control(
                goal_id,
                "pause",
                command_id=f"stop-{uuid4().hex}",
                revision=state.revision,
                epoch=state.epoch,
                reason="run_interrupted",
            )
        await owner.controller.request_cancel(goal_id)
        raise
    return owner.controller.query(goal_id)


async def submit_goal_review(owner, goal_id: str, *, token: str, approved: bool, reason: str | None) -> None:
    """Submit a decision for the current basis and verify its Work reached completion."""
    try:
        identity = await owner.review_basis(goal_id)
        if not compare_digest(review_identity_digest(identity), token):
            raise GoalError("review candidate changed; review again")
        if approved:
            receipt = await owner.accept(goal_id, identity)
        else:
            receipt = await owner.review(goal_id, identity, approved=False, reason=reason)
    except asyncio.CancelledError:
        await owner.controller.request_cancel(goal_id)
        raise
    facts = owner.controller.facts()
    operations = {batch.operation_id for batch in facts.batches if batch.command_id == receipt.id}
    if not any(run.operation_id in operations and run.status == "completed" for run in facts.runs):
        raise GoalError("review Work did not finish")
