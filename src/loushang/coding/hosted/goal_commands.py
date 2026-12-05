"""Coding run and review policy for the AppHost Goal command owner."""

from __future__ import annotations

from typing import TYPE_CHECKING

from loushang.apphost.integrations._goal_commands import (
    HostedGoalCommands as _HostedGoalCommands,
)
from loushang.harnesswork.goal import GoalError

if TYPE_CHECKING:
    from loushang.coding.adapters.goal import CodingGoal as CodingGoal
    from loushang.coding.adapters.interactive_goal import InteractiveGoal


def _review_owner_type() -> type[InteractiveGoal]:
    from loushang.coding.adapters.interactive_goal import InteractiveGoal

    return InteractiveGoal


class HostedGoalCommands(_HostedGoalCommands["CodingGoal"]):
    def __init__(self) -> None:
        super().__init__(
            review_owner_type=_review_owner_type, error=GoalError,
            task_name="coding-hosted-goal-command",
        )
