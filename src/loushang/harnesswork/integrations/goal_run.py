"""A finite invocation of the original advance port, without another scheduler."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from hmac import compare_digest
from typing import Protocol, TypeVar, cast
from uuid import uuid4

from loushang.harness.runtime.execution_deadline import ExecutionDeadline
from loushang.harnesswork.goal import GoalError, GoalState
from loushang.harnesswork.goal.tasks import review_identity_digest

_OwnerT = TypeVar("_OwnerT")


async def attach_goal_owner(
    open_owner: Callable[[], Awaitable[_OwnerT]],
    retain: Callable[[_OwnerT], None],
    construction_error: type[RuntimeError],
) -> _OwnerT:
    """Keep the same owner for close after successful or partial construction."""
    try:
        owner = await open_owner()
    except construction_error as error:
        retain(cast(_OwnerT, getattr(error, "owner")))
        raise
    retain(owner)
    return owner


def control_observed_goal(
    owner, goal_id: str, state: GoalState, action: str, *, command_id: str, reason: str,
) -> None:
    """Apply the command to the revision and epoch seen by its caller."""
    owner.controller.control(
        goal_id, action, command_id=command_id, revision=state.revision,
        epoch=state.epoch, reason=reason,
    )


async def control_foreground_goal(owner, goal_id: str, action: str, *, command_id: Callable[[], str]):
    """Pause, or attempt the control record and then cancel the original Work."""
    if action not in {"pause", "cancel", "abandon"}:
        raise GoalError("unknown Goal control")
    state = owner.controller.query(goal_id)
    control_error = None
    try:
        if state.status in {"active", "paused"}:
            control_observed_goal(
                owner, goal_id, state, "abandon" if action == "abandon" else "pause",
                command_id=command_id(), reason="user_" + action,
            )
    except Exception as error:
        if action == "pause":
            raise
        control_error = str(error)
    if action == "pause":
        return None, None
    return await owner.controller.request_cancel(goal_id), control_error


class _ForegroundGoalCommands:
    """Keep one foreground invocation active through result presentation."""

    def __init__(self) -> None:
        self.running = self.opening = False
        self.owner = self.goal_id = None

    def _retain_goal_owner(self, owner):
        self.owner = owner

    def _attachment_inputs(self):
        raise NotImplementedError

    async def _create_foreground_task(self, make_task):
        if self.opening or self.running:
            raise GoalError("Goal command already in progress")
        self.opening = True
        try:
            task = make_task()
            if self.owner is None:
                open_owner, construction_error = self._attachment_inputs()
                await attach_goal_owner(open_owner, self._retain_goal_owner, construction_error)
            self.goal_id = await self.owner.create_task(task)
            return self.status()
        finally:
            self.opening = False

    async def _close_foreground_goal(self):
        if self.owner is not None:
            await self.owner.close()

    def require_owner(self):
        raise NotImplementedError

    def status(self):
        raise NotImplementedError

    async def _run_foreground(self, action, *, steps, resume_id, run):
        if self.running:
            raise GoalError("Goal run already in progress")
        owner, goal_id = self.require_owner()
        self.running = True
        try:
            if action == "resume":
                state = owner.controller.query(goal_id)
                control_observed_goal(
                    owner, goal_id, state, "resume", command_id=resume_id(), reason="user_resume",
                )
            await run(owner, goal_id, steps=steps)
            return self.status()
        finally:
            self.running = False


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
            control_observed_goal(
                owner, goal_id, state, "pause",
                command_id=f"stop-{uuid4().hex}", reason="run_interrupted",
            )
        await owner.controller.request_cancel(goal_id)
        raise
    return owner.controller.query(goal_id)


class _GoalReviewDecision(Protocol):
    @property
    def goal_id(self) -> str: ...

    @property
    def review_token(self) -> str: ...

    @property
    def decision(self) -> str: ...

    @property
    def reason(self) -> str | None: ...


async def submit_goal_review(owner, command: _GoalReviewDecision) -> None:
    """Submit a decision for the current basis and verify its Work reached completion."""
    goal_id = command.goal_id
    try:
        identity = await owner.review_basis(goal_id)
        if not compare_digest(review_identity_digest(identity), command.review_token):
            raise GoalError("review candidate changed; review again")
        if command.decision == "accept":
            receipt = await owner.accept(goal_id, identity)
        else:
            receipt = await owner.review(goal_id, identity, approved=False, reason=command.reason)
    except asyncio.CancelledError:
        await owner.controller.request_cancel(goal_id)
        raise
    facts = owner.controller.facts()
    operations = {batch.operation_id for batch in facts.batches if batch.command_id == receipt.id}
    if not any(run.operation_id in operations and run.status == "completed" for run in facts.runs):
        raise GoalError("review Work did not finish")
