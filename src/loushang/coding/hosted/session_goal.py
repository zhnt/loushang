"""Attachment-local Goal coordination over one borrowed Coding Session."""

from __future__ import annotations

from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, cast

from loushang.apphost.integrations._goal_commands import (
    _HostedGoalAttachment,
    _InteractiveGoalStatus,
)
from loushang.appserver.execution.goal_model import (
    InteractiveGoalReviewV1,
    InteractiveGoalViewV1,
)
from loushang.appserver.protocol import SessionIdentityV1
from loushang.coding.hosted.goal_commands import HostedGoalCommands
from loushang.harnesswork.goal.tasks import GoalTask

if TYPE_CHECKING:
    from loushang.coding.adapters.goal import CodingGoal as CodingGoal
    from loushang.coding.session.agent_session import AgentSession


class HostedSessionGoal(_HostedGoalAttachment["CodingGoal", "AgentSession"]):
    def __init__(
        self, session: AgentSession, identity: SessionIdentityV1, workspace: Path,
        *, closing: Callable[[], bool], execution_idle: Callable[[], bool],
        title_pending: Callable[[], bool],
    ) -> None:
        super().__init__(
            commands=HostedGoalCommands(), session=session, identity=identity, workspace=workspace,
            closing=closing, execution_idle=execution_idle, title_pending=title_pending,
        )

    async def create_interactive_goal(
        self, target: str, *, check_current: Callable[[], None] | None = None,
    ) -> _InteractiveGoalStatus:
        """Bind the current Product Session and record one user target."""
        from loushang.coding.adapters.goal import GoalConstructionError
        from loushang.coding.adapters.interactive_goal import InteractiveGoal

        task = GoalTask(target)
        return await self._attach_goal(
            open_owner=lambda: InteractiveGoal.attach(session=self._session),
            create_task=lambda owner, check: cast(InteractiveGoal, owner).create_task(
                task, check_current=check
            ),
            construction_error=GoalConstructionError,
            check_current=check_current,
        )

    async def interactive_goal_review(
        self, goal_id: str, *, check_current: Callable[[], None],
    ) -> InteractiveGoalReviewV1:
        from loushang.coding.adapters.interactive_goal import InteractiveGoal

        return await self._read_attached_goal_review(
            goal_id, check_current=check_current,
            review_owner=InteractiveGoal,
        )

    async def interactive_goal_view(self) -> InteractiveGoalViewV1:
        from loushang.coding.adapters.interactive_goal import (
            InteractiveGoal,
            read_task_history,
        )

        return await self._observe_interactive_goal(
            read_history=partial(read_task_history, self._session, missing_ok=True),
            require_tools=lambda session, workspace: InteractiveGoal.require_session_tools(
                session, workspace,
            ),
        )
