"""Trusted, bounded calculator Goal configuration; never client-selected code."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from loushang.apphost.integrations._foreground_launch import (
    validate_foreground_goal_configuration,
    validate_foreground_goal_deadline,
    validate_foreground_goal_roots,
)
from loushang.coding.adapters._goal_planning_limits import PlanningCallAllowance
from loushang.coding.adapters._goal_planning_work import PlanningToolPolicy


@dataclass(frozen=True, slots=True)
class CodingHostedGoalV1:
    workspace: Path
    data_root: Path
    max_advances: int = 8
    max_model_calls: int = 8
    max_output_tokens: int = 1024
    deadline_seconds: float = 120.0

    def __post_init__(self) -> None:
        validate_foreground_goal_configuration(
            self.workspace, self.data_root,
            budgets=((self.max_advances, 8), (self.max_model_calls, 8), (self.max_output_tokens, 1024)),
            validate_deadline=self._validate_deadline,
        )

    def _validate_deadline(self) -> None:
        validate_foreground_goal_deadline(self.deadline_seconds, maximum=120)

    def validate_roots(self, launch) -> None:
        validate_foreground_goal_roots(self.workspace, self.data_root, launch)


class HostedGoalSetup:
    def __init__(self, config: CodingHostedGoalV1, *, repository=None) -> None:
        self.config = config
        self.repository = repository
        self.goal_id = "repository" if repository is not None else "calculator"
        self.profile_id = "repository-closeout" if repository is not None else "calculator"
        self.allowance = PlanningCallAllowance(total_limit=config.max_model_calls, max_output_tokens=config.max_output_tokens)
        self.policy = repository.tool_policy(config.workspace) if repository is not None else PlanningToolPolicy(config.workspace)
