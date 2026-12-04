"""Attachment-local Goal coordination over one borrowed Coding Session."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

from loushang.apphost.integrations._goal_commands import _HostedGoalAttachment
from loushang.appserver.protocol import SessionIdentityV1
from loushang.coding.hosted.goal_commands import HostedGoalCommands

if TYPE_CHECKING:
    from loushang.coding.adapters.goal import GoalConstructionError
    from loushang.coding.adapters.interactive_goal import InteractiveGoal
    from loushang.coding.session.agent_session import AgentSession


class HostedSessionGoal(_HostedGoalAttachment["InteractiveGoal", "AgentSession"]):
    def __init__(
        self, session: AgentSession, identity: SessionIdentityV1, workspace: Path,
        *, closing: Callable[[], bool], execution_idle: Callable[[], bool],
        title_pending: Callable[[], bool],
    ) -> None:
        super().__init__(
            commands=HostedGoalCommands(), session=session, identity=identity, workspace=workspace,
            closing=closing, execution_idle=execution_idle, title_pending=title_pending,
        )

    @staticmethod
    def _goal_construction_error() -> type[GoalConstructionError]:
        from loushang.coding.adapters.goal import GoalConstructionError

        return GoalConstructionError

    @staticmethod
    def _goal_type() -> type[InteractiveGoal]:
        from loushang.coding.adapters.interactive_goal import InteractiveGoal

        return InteractiveGoal

    def _read_goal_history(self):
        from loushang.coding.adapters.interactive_goal import read_task_history

        return read_task_history(self._session, missing_ok=True)
