"""Opt-in application-local calculator Goal on the canonical AppHost Session."""
from __future__ import annotations

from collections.abc import Callable

from loushang.ai.model import Model, ModelSelection
from loushang.apphost.application import HostedApplicationRuntimeV1
from loushang.apphost.integrations._coding_stdio_launch import CodingHostedLaunchV1
from loushang.coding.adapters.goal import _GOAL_EXECUTION_PROFILE
from loushang.coding.hosted._goal_config import CodingHostedGoalV1 as CodingHostedGoalV1
from loushang.coding.hosted._goal_config import HostedGoalSetup
from loushang.coding.hosted._repository_config import (
    CodingHostedRepositoryGoalV1 as CodingHostedRepositoryGoalV1,
)
from loushang.coding.hosted.goal import create_coding_goal_service_binding

_CALCULATOR_SYSTEM_PROMPT = (
    "Pursue the finite calculator Goal. Planning turns return only the requested JSON; "
    "Method steps may use file tools and change only calculator.py. "
    "Do not change requirements, tests, Method or permissions. "
    "Only independent verification establishes completion."
)


async def create_coding_goal_application(
    launch: CodingHostedLaunchV1, goal: CodingHostedGoalV1, *, model: Model | ModelSelection | None = None,
) -> HostedApplicationRuntimeV1:
    if type(launch) is not CodingHostedLaunchV1 or type(goal) is not CodingHostedGoalV1:
        raise TypeError("explicit launch and calculator Goal required")
    return await _open_goal_application(launch, goal, lambda: HostedGoalSetup(goal), model)


async def _open_goal_application(
    launch: CodingHostedLaunchV1, goal: CodingHostedGoalV1,
    prepare: Callable[[], HostedGoalSetup], model: Model | ModelSelection | None,
) -> HostedApplicationRuntimeV1:
    from loushang.coding.hosted.bootstrap import open_scoped_coding_goal_application

    return await open_scoped_coding_goal_application(
        launch, config=goal, prepare=prepare,
        execution=create_coding_goal_service_binding, model=model,
        execution_profile=_GOAL_EXECUTION_PROFILE, default_system_prompt=_CALCULATOR_SYSTEM_PROMPT,
    )


async def create_coding_repository_goal_application(
    launch: CodingHostedLaunchV1, goal: CodingHostedRepositoryGoalV1, *,
    model: Model | ModelSelection | None = None,
) -> HostedApplicationRuntimeV1:
    """Run one trusted frozen task on the original hosted Session; no implicit review."""
    if type(launch) is not CodingHostedLaunchV1 or type(goal) is not CodingHostedRepositoryGoalV1:
        raise TypeError("explicit launch and repository Goal required")
    return await _open_goal_application(
        launch, goal, lambda: HostedGoalSetup(goal, repository=goal._prepare_for_admitted_launch(launch)), model,
    )
