"""Attachment-local Goal coordination over one borrowed Coding Session."""

from __future__ import annotations

from typing import TYPE_CHECKING

from loushang.apphost.integrations._goal_commands import _HostedGoalAttachment

if TYPE_CHECKING:
    from loushang.coding.adapters.goal import GoalConstructionError
    from loushang.coding.adapters.interactive_goal import InteractiveGoal
    from loushang.coding.session.agent_session import AgentSession as AgentSession


class HostedSessionGoal(_HostedGoalAttachment["InteractiveGoal", "AgentSession"]):
    _command_task_name = "coding-hosted-goal-command"

    @staticmethod
    def _goal_construction_error() -> type[GoalConstructionError]:
        from loushang.coding.adapters.goal import GoalConstructionError

        return GoalConstructionError

    @staticmethod
    def _goal_type() -> type[InteractiveGoal]:
        from loushang.coding.adapters.interactive_goal import InteractiveGoal

        return InteractiveGoal
