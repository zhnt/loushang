"""Real Coding AgentSession binding behind the product-neutral hosted port."""

from __future__ import annotations

from collections.abc import Callable
from functools import partial
from typing import TYPE_CHECKING, cast

from loushang.apphost.integrations._canonical_transcript_catalog import (
    HostedCandidateConstruction,
)
from loushang.apphost.integrations._coding_hosted_history import (
    CodingHostedCandidateBindingV1,
    CodingHostedHistoryCandidateBindingV1,
    CodingHostedResumeSourceV1,
)
from loushang.apphost.integrations._coding_hosted_identity import (
    CodingHostedCatalogError,
    CodingHostedScopeV1,
    _Record,
)
from loushang.apphost.integrations._goal_commands import _HostedGoalAttachment
from loushang.apphost.integrations._session_projection import (
    CodingHostedEventProjectionV1,
    CodingHostedSnapshotProjectionV1,
    _HostedLivePresentation,
)
from loushang.apphost.integrations._session_projection import (
    CodingHostedHistoryBindingV1 as CodingHostedHistoryBindingV1,
)
from loushang.apphost.integrations.session_control import CodingExecutionWorkV1
from loushang.apphost.integrations.user_choice import ASK_USER, HostedUserChoice
from loushang.coding.hosted_workspace import CodingHostedWorkspace
from loushang.coding.package.product_runtime import (
    CodingFencedProductApplicationSelection,
)
from loushang.coding.session.manager import SessionManager
from loushang.harness.package_product.product_runtime import (
    PackageProductRuntimeFactoryPort,
)

CodingHostedProductRuntimeFactoryForSession = Callable[
    [SessionManager], PackageProductRuntimeFactoryPort
]

if TYPE_CHECKING:
    from loushang.coding.adapters.goal import GoalConstructionError
    from loushang.coding.adapters.interactive_goal import InteractiveGoal
    from loushang.coding.hosted.resume import CodingDeferredHostedSessionV1
    from loushang.coding.session.agent_session import AgentSession


def create_agent_session(**opened) -> AgentSession:
    from loushang.coding.composition.bootstrap import _create_agent_session

    return _create_agent_session(**opened)


def _load_goal_type() -> type[InteractiveGoal]:
    from loushang.coding.adapters.interactive_goal import InteractiveGoal

    return InteractiveGoal


def _load_goal_construction_error() -> type[GoalConstructionError]:
    from loushang.coding.adapters.goal import GoalConstructionError

    return GoalConstructionError


class CodingRealHostedSessionV1(
    _HostedLivePresentation[
        "AgentSession", CodingHostedSnapshotProjectionV1, CodingHostedEventProjectionV1
    ]
):
    _approval_action = "Tool approval"
    _approval_publish_rollback = True
    _snapshot_type = CodingHostedSnapshotProjectionV1
    _event_type = CodingHostedEventProjectionV1
    _transcript_manager_type = SessionManager
    _resume_input_unavailable = CodingHostedCatalogError
    _user_choice_type = HostedUserChoice
    _execution_claimed_message = "Coding Session already has an execution owner"
    _prompt_execution_type = CodingExecutionWorkV1

    _goal_attachment = partial(
        _HostedGoalAttachment["InteractiveGoal", "AgentSession"],
        goal_type=_load_goal_type,
        construction_error=_load_goal_construction_error,
        command_task_name="coding-hosted-goal-command",
        tools_pending=lambda session: session._composition.command_controller.pending_tool_reader() is not None,
    )


def _load_resume_binding() -> type[CodingDeferredHostedSessionV1]:
    from loushang.coding.hosted.resume import CodingDeferredHostedSessionV1

    return CodingDeferredHostedSessionV1


class CodingRealHostedSessionFactoryV1(
    HostedCandidateConstruction[
        CodingHostedScopeV1, CodingHostedWorkspace, SessionManager, _Record,
        CodingHostedHistoryBindingV1, CodingHostedResumeSourceV1[SessionManager],
        "CodingDeferredHostedSessionV1", "AgentSession", CodingRealHostedSessionV1,
    ],
):
    """Trusted outer configuration; no remote module, model or factory names."""

    _error = CodingHostedCatalogError
    _make_runtime_selection = staticmethod(CodingFencedProductApplicationSelection.for_local_application)
    _writable_type = cast("type[CodingHostedCandidateBindingV1[SessionManager]]", CodingHostedCandidateBindingV1)
    _history_type = cast("type[CodingHostedHistoryCandidateBindingV1[SessionManager]]", CodingHostedHistoryCandidateBindingV1)
    _require_writer = staticmethod(SessionManager.require_no_unsettled_resume_activation)
    _load_resume_binding = staticmethod(_load_resume_binding)
    _build_writable = staticmethod(lambda **opened: create_agent_session(**opened))
    _project_writable = CodingRealHostedSessionV1
    _choice_tool = ASK_USER


__all__ = [
    "CodingHostedHistoryBindingV1",
    "CodingHostedProductRuntimeFactoryForSession",
    "CodingRealHostedSessionFactoryV1",
    "CodingRealHostedSessionV1",
]
