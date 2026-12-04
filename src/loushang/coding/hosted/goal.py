"""Opt-in hosted Goal facade borrowing the original canonical Coding Session."""
from __future__ import annotations

from secrets import token_hex

from loushang.apphost.integrations.session_control import (
    _HostedScopedGoalExecution,
    project_private_goal_work,
)
from loushang.appserver.method_work import MethodWorkObservationV1
from loushang.appservice.execution_registry import ExecutionLimitsV1
from loushang.appservice.execution_service import HostedExecutionServiceBindingV1
from loushang.coding.adapters.goal import CodingGoal
from loushang.coding.hosted._goal_config import HostedGoalSetup
from loushang.coding.hosted._goal_work import GoalInvocation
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
        if setup.repository is not None:
            from loushang.coding.adapters._goal_repository import _RepositoryGoal
            goal: CodingGoal = _RepositoryGoal(setup.config.workspace, setup.config.data_root)
            goal._profile = setup.repository
        else:
            goal = CodingGoal(setup.config.workspace, setup.config.data_root)
        self._bind_scoped_goal(
            goal, read_limits=lambda: (setup.config, setup.profile_id),
            execution_available=lambda: binding.execution_available,
            make_invocation=lambda owner, execution_id, cancelled: GoalInvocation(
                owner, binding.control, setup, execution_id, cancelled,
            ),
            work_projection=lambda: _repository_observation if setup.repository is not None else None,
        )

    def _private_goal_content_title(self) -> str | None:
        return "Repository Goal" if self._setup.repository is not None else None

def create_coding_goal_service_binding(application_id, *, service_instance_id=None):
    def select(port):
        return port if isinstance(port, CodingHostedGoalSessionV1) else None

    return HostedExecutionServiceBindingV1(
        application_id, service_instance_id or token_hex(16), select,
        ExecutionLimitsV1(active=1, submissions=1), select_goal_port=select,
    )


def _repository_observation(observed: MethodWorkObservationV1) -> MethodWorkObservationV1:
    return project_private_goal_work(
        observed, visible_steps={"planning", "inspect", "repair", "report", "validation", "review"},
    )
