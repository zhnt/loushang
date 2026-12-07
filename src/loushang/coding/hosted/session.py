"""Real Coding AgentSession binding behind the product-neutral hosted port."""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

from loushang.agent.types import StreamFn
from loushang.ai.model import Model, ModelSelection
from loushang.apphost import SessionBindingKeyV1
from loushang.apphost.integrations._canonical_transcript_catalog import (
    HostedCandidateConstruction,
    _HostedWritableSessionInputs,
)
from loushang.apphost.integrations._session_projection import (
    CodingHostedEventProjectionV1,
    CodingHostedSnapshotProjectionV1,
    _HostedLivePresentation,
)
from loushang.apphost.integrations._session_projection import (
    CodingHostedHistoryBindingV1 as CodingHostedHistoryBindingV1,
)
from loushang.apphost.integrations.resource_access import HostedResourceAccess
from loushang.apphost.integrations.session_control import CodingExecutionWorkV1
from loushang.apphost.integrations.user_choice import ASK_USER, HostedUserChoice
from loushang.appserver.protocol import SessionIdentityV1
from loushang.coding.composition.bootstrap import (
    BootstrapServices,
    _acquire_ordinary_coding_session_factory,
    _CodingResumeBootstrapAdmission,
)
from loushang.coding.composition.bootstrap import (
    construct_coding_agent_session as create_agent_session,
)
from loushang.coding.composition.sets import resolve_coding_composition_set
from loushang.coding.hosted.catalog import (
    CodingHostedCandidateBindingV1,
    CodingHostedCatalogError,
    CodingHostedHistoryCandidateBindingV1,
    CodingHostedResumeSourceV1,
    CodingHostedScopeV1,
    _Record,
)
from loushang.coding.hosted.session_goal import HostedSessionGoal
from loushang.coding.hosted_workspace import CodingHostedWorkspace
from loushang.coding.package.product_runtime import (
    CodingFencedProductApplicationSelection,
)
from loushang.coding.session.agent_session import AgentSession
from loushang.coding.session.manager import SessionManager
from loushang.harness.approval import (
    InteractiveApprovalResolver,
)
from loushang.harness.package_product.product_runtime import (
    PackageProductRuntimeFactoryPort,
)
from loushang.harness.policy import PolicyEvaluator
from loushang.harness.tools.core import ToolDefinition
from loushang.harness.workspace.exec.capture_lease import ExecCaptureFactory

CodingHostedProductRuntimeFactoryForSession = Callable[
    [SessionManager], PackageProductRuntimeFactoryPort
]

if TYPE_CHECKING:
    from loushang.coding.hosted.resume import CodingDeferredHostedSessionV1


class CodingRealHostedSessionV1(
    _HostedLivePresentation[
        AgentSession, CodingHostedSnapshotProjectionV1, CodingHostedEventProjectionV1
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

    def __init__(
        self,
        session: AgentSession,
        identity: SessionIdentityV1,
        approval: InteractiveApprovalResolver,
        *,
        workspace: Path | None = None,
        resource_access: HostedResourceAccess | None = None,
        user_choice_enabled: bool = False,
    ) -> None:
        super().__init__(
            session, identity, approval, goal_attachment=HostedSessionGoal,
            workspace=workspace, user_choice_enabled=user_choice_enabled,
            resource_access=resource_access,
            resource_transcript=lambda current: current._coding_session_manager,
        )

class CodingRealHostedSessionFactoryV1(
    HostedCandidateConstruction[
        CodingHostedScopeV1, CodingHostedWorkspace, SessionManager, _Record,
        CodingHostedHistoryBindingV1, CodingHostedResumeSourceV1,
        "CodingDeferredHostedSessionV1", AgentSession, CodingRealHostedSessionV1,
    ],
):
    """Trusted outer configuration; no remote module, model or factory names."""

    def __init__(
        self,
        *,
        services_factory: Callable[[Path | None], BootstrapServices],
        workspace_environment: Callable[[CodingHostedScopeV1], CodingHostedWorkspace] | None = None,
        model: Model | ModelSelection | None = None,
        stream_fn: StreamFn | None = None,
        tools: list[ToolDefinition] | None = None,
        session_tool_policy: PolicyEvaluator | None = None,
        session_active_tools: list[str] | None = None,
        session_allowed_tools: list[str] | None = None,
        session_system_prompt: str | None = None,
        output_capture_factory: ExecCaptureFactory | None = None,
        package_product_runtime_factory_for_session: (
            CodingHostedProductRuntimeFactoryForSession | None
        ) = None,
    ) -> None:
        super().__init__(
            CodingHostedCatalogError,
            lambda: CodingFencedProductApplicationSelection(windows_candidate=sys.platform == "win32"),
            writable_type=CodingHostedCandidateBindingV1,
            history_type=CodingHostedHistoryCandidateBindingV1,
            acquire_runtime_factory=_acquire_ordinary_coding_session_factory,
            construct_ordinary=_CodingResumeBootstrapAdmission.construct_ordinary,
            load_resume_binding=_load_resume_binding, build_writable=_build_writable,
            project_writable=CodingRealHostedSessionV1,
            choice_tool=ASK_USER,
            active_tools=session_active_tools,
            allowed_tools=session_allowed_tools,
            tool_policy=session_tool_policy,
            tools=tools,
            model=model,
            services_factory=services_factory,
            workspace_environment=workspace_environment,
            runtime_factory=package_product_runtime_factory_for_session,
            stream_fn=stream_fn,
            output_capture_factory=output_capture_factory,
            system_prompt=session_system_prompt,
        )

    async def create_session(
        self,
        *,
        binding_key: SessionBindingKeyV1,
        opaque_session_binding: object,
    ) -> (
        CodingRealHostedSessionV1
        | CodingHostedHistoryBindingV1
        | CodingDeferredHostedSessionV1
    ):
        return await super().create_session(
            binding_key=binding_key, opaque_session_binding=opaque_session_binding,
        )


def _load_resume_binding() -> type[CodingDeferredHostedSessionV1]:
    from loushang.coding.hosted.resume import CodingDeferredHostedSessionV1

    return CodingDeferredHostedSessionV1


def _build_writable(opened: _HostedWritableSessionInputs[SessionManager]) -> AgentSession:
    return create_agent_session(**opened, composition_set=resolve_coding_composition_set())


__all__ = [
    "CodingHostedHistoryBindingV1",
    "CodingHostedProductRuntimeFactoryForSession",
    "CodingRealHostedSessionFactoryV1",
    "CodingRealHostedSessionV1",
]
