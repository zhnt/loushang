"""Opt-in application-local calculator Goal on the canonical AppHost Session."""
from __future__ import annotations

from collections.abc import Callable
from functools import partial
from typing import TYPE_CHECKING

from loushang.ai.model import Model, ModelSelection
from loushang.apphost.application import HostedApplicationRuntimeV1
from loushang.apphost.integrations._coding_stdio_launch import CodingHostedLaunchV1
from loushang.coding.hosted._goal_config import CodingHostedGoalV1 as CodingHostedGoalV1
from loushang.coding.hosted._goal_config import HostedGoalSetup
from loushang.coding.hosted._repository_config import (
    CodingHostedRepositoryGoalV1 as CodingHostedRepositoryGoalV1,
)
from loushang.coding.hosted.goal import create_coding_goal_service_binding

if TYPE_CHECKING:
    from loushang.harnesswork.integrations.planning import RepositoryGoalProfile

_CALCULATOR_PROMPT = (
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
    return await _create_goal_application(launch, goal, model, admit=partial(goal.validate_roots, launch))


async def _create_goal_application(
    launch: CodingHostedLaunchV1, config: CodingHostedGoalV1, model: Model | ModelSelection | None,
    *, admit: Callable[[], RepositoryGoalProfile | None],
) -> HostedApplicationRuntimeV1:
    from loushang.coding.hosted.bootstrap import open_scoped_coding_goal_application

    return await open_scoped_coding_goal_application(
        launch, config, admit=admit, model=model,
        make_setup=lambda config, repository: HostedGoalSetup(config, repository=repository),
        execution=create_coding_goal_service_binding,
        active_tools=["read", "edit", "write"], allowed_tools=["read", "edit", "write", "bash"],
        default_prompt=_CALCULATOR_PROMPT,
    )


async def create_coding_repository_goal_application(
    launch: CodingHostedLaunchV1, goal: CodingHostedRepositoryGoalV1, *,
    model: Model | ModelSelection | None = None,
) -> HostedApplicationRuntimeV1:
    """Run one trusted frozen task on the original hosted Session; no implicit review."""
    if type(launch) is not CodingHostedLaunchV1 or type(goal) is not CodingHostedRepositoryGoalV1:
        raise TypeError("explicit launch and repository Goal required")
    return await _create_goal_application(launch, goal, model, admit=partial(goal.prepare, launch))
