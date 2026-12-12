"""Opt-in hosted Goal facade borrowing the original canonical Coding Session."""
from __future__ import annotations

from functools import partial

from loushang.apphost.integrations._foreground_application import (
    _bind_hosted_execution_profile,
)
from loushang.apphost.integrations.session_control import (
    _HostedGoalReview,
    _HostedScopedGoalExecution,
)
from loushang.appservice.execution_registry import ExecutionLimitsV1
from loushang.coding.adapters.goal import CodingGoal
from loushang.coding.hosted._goal_config import CodingHostedGoalV1, HostedGoalSetup
from loushang.coding.hosted.execution import CodingHostedExecutionSessionV1

_REPOSITORY_VISIBLE_STEPS = frozenset({"planning", "inspect", "repair", "report", "validation", "review"})


class CodingHostedGoalSessionV1(
    _HostedScopedGoalExecution[CodingGoal], CodingHostedExecutionSessionV1,
):
    def __init__(self, binding, setup: HostedGoalSetup, *, owner=None):
        self._initialize_scoped_execution(
            binding, owner=owner, configuration=setup, configuration_type=HostedGoalSetup,
            invalid_configuration="hosted Goal requires fresh Coding binding and fixed setup",
            prepare=partial(
                self._stage_scoped_goal, binding=binding, goal_type=CodingGoal, setup=setup,
                repository_execution=_repository_execution, provider_attempts=1,
                repository_title="Repository Goal", repository_visible_steps=_REPOSITORY_VISIBLE_STEPS,
            ),
        )


def _repository_execution(config: CodingHostedGoalV1) -> tuple[type[CodingGoal], _HostedGoalReview]:
    from loushang.coding.adapters._goal_repository import _RepositoryGoal
    from loushang.coding.adapters._goal_repository_task import REPOSITORY_REVIEW
    from loushang.coding.hosted._repository_config import CodingHostedRepositoryGoalV1

    assert isinstance(config, CodingHostedRepositoryGoalV1) and config.reviewer is not None
    return _RepositoryGoal, (config.reviewer, config.reviewer_id, REPOSITORY_REVIEW)


def create_coding_goal_service_binding(application_id, *, service_instance_id=None):
    return _bind_hosted_execution_profile(
        application_id, CodingHostedGoalSessionV1, service_instance_id=service_instance_id,
        limits=ExecutionLimitsV1(active=1, submissions=1), scoped_work="goal",
    )
