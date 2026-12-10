"""Opt-in hosted Goal facade borrowing the original canonical Coding Session."""
from __future__ import annotations

from loushang.apphost.integrations._foreground_application import (
    _bind_hosted_execution_profile,
)
from loushang.apphost.integrations.session_control import (
    _HostedScopedGoalExecution,
    project_private_goal_work,
)
from loushang.appserver.method_work import MethodWorkObservationV1
from loushang.appservice.execution_registry import ExecutionLimitsV1
from loushang.coding.adapters.goal import CodingGoal
from loushang.coding.hosted._goal_config import HostedGoalSetup
from loushang.coding.hosted.execution import CodingHostedExecutionSessionV1
from loushang.coding.hosted.session import CodingRealHostedSessionV1


class CodingHostedGoalSessionV1(
    _HostedScopedGoalExecution[CodingGoal], CodingHostedExecutionSessionV1,
):
    def __init__(self, binding, setup: HostedGoalSetup, *, owner=None):
        if type(binding) is not CodingRealHostedSessionV1 or type(setup) is not HostedGoalSetup:
            raise TypeError("hosted Goal requires fresh Coding binding and fixed setup")
        self._setup = setup
        super().__init__(binding, owner=owner)
        config = setup.config
        goal_type: type[CodingGoal] = CodingGoal
        review = None
        if setup.repository is not None:
            from loushang.coding.adapters._goal_repository import _RepositoryGoal
            from loushang.coding.adapters._goal_repository_review import (
                REPOSITORY_REVIEW,
            )
            from loushang.coding.hosted._repository_config import (
                CodingHostedRepositoryGoalV1,
            )

            assert isinstance(config, CodingHostedRepositoryGoalV1) and config.reviewer is not None
            goal_type = _RepositoryGoal
            review = (config.reviewer, config.reviewer_id, REPOSITORY_REVIEW)
        self._stage_scoped_goal(
            workspace=config.workspace, data_root=config.data_root, goal_type=goal_type,
            repository=setup.repository, review=review,
            read_limits=lambda: (setup.config, setup.profile_id),
            execution_available=lambda: binding.execution_available,
            session=binding._command_session(), goal_id=setup.goal_id, allowance=setup.allowance,
            tool_policy=setup.policy, provider_attempts=1,
            work_projection=lambda: _repository_observation if setup.repository is not None else None,
        )

    def _private_goal_content_title(self) -> str | None:
        return "Repository Goal" if self._setup.repository is not None else None

def create_coding_goal_service_binding(application_id, *, service_instance_id=None):
    return _bind_hosted_execution_profile(
        application_id, CodingHostedGoalSessionV1, service_instance_id=service_instance_id,
        limits=ExecutionLimitsV1(active=1, submissions=1), scoped_work="goal",
    )


def _repository_observation(observed: MethodWorkObservationV1) -> MethodWorkObservationV1:
    return project_private_goal_work(
        observed, visible_steps={"planning", "inspect", "repair", "report", "validation", "review"},
    )
