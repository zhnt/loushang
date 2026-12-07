"""Trusted Product bootstrap shared by the explicit G14 and G16 deployments.

The returned G13 attempt owns admission before effects. This module selects
installed Coding code, not a transport, process owner or installed command.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from functools import partial
from importlib.metadata import version
from pathlib import Path as Path
from typing import TYPE_CHECKING

from loushang.agent.types import StreamFn
from loushang.ai.model import Model, ModelSelection
from loushang.apphost import AppHostShutdownBudgetV1
from loushang.apphost.integrations._coding_stdio_launch import (
    CodingHostedLaunchV1 as CodingHostedLaunchV1,
)
from loushang.apphost.integrations._coding_stdio_launch import (
    prepare_coding_hosted_session_roots as prepare_coding_hosted_session_roots,
)
from loushang.apphost.integrations._continuity_preparation import (
    _InstalledContinuityLaunch,
)
from loushang.apphost.integrations._foreground_application import (
    _prepare_installed_foreground_request,
)
from loushang.appservice.managed_mux import ManagedMuxServiceBindingV1
from loushang.coding.hosted.application import (
    _MANAGED_CATALOG,
    CODING_HOSTED_APPLICATION_PROFILE_ID,
    CodingForegroundHostedApplicationRequestV1,
)
from loushang.coding.hosted.catalog import (
    CODING_HOSTED_COMPATIBILITY_ID,
    CodingHostedCandidateValidatorV1,
    CodingHostedSessionCatalogV1,
    _NativeResumeCatalog,
)
from loushang.coding.hosted.continuity import (
    CodingHostedContinuityAttemptV1,
    CodingHostedContinuityRequestV1,
    create_coding_hosted_continuity_attempt,
)
from loushang.coding.hosted.models import create_hosted_services
from loushang.coding.hosted.session import (
    CodingHostedProductRuntimeFactoryForSession,
    CodingRealHostedSessionFactoryV1,
)
from loushang.harness.policy import PolicyEvaluator
from loushang.harness.tools.core import ToolDefinition
from loushang.harness.workspace.exec.capture_lease import ExecCaptureFactory

if TYPE_CHECKING:
    from loushang.appservice.execution_service import HostedExecutionServiceBindingV1
    from loushang.coding.hosted._goal_config import HostedGoalSetup
    from loushang.coding.hosted.method import CodingHostedMethodV1
    from loushang.coding.hosted.workspace_catalog import CodingWorkspaceCatalog


_INSTALLED_CONTINUITY = _InstalledContinuityLaunch[
    CodingForegroundHostedApplicationRequestV1,
    CodingHostedContinuityRequestV1,
    CodingHostedContinuityAttemptV1,
](
    make_request=CodingHostedContinuityRequestV1,
    make_attempt=create_coding_hosted_continuity_attempt,
)


def create_coding_hosted_attempt(
    launch: CodingHostedLaunchV1,
    *,
    model: Model | ModelSelection | None = None,
    stream_fn: StreamFn | None = None,
    tools: list[ToolDefinition] | None = None,
    session_discovery: bool = False,
    owned_transcripts: bool = False,
    package_product_runtime_factory_for_session: (
        CodingHostedProductRuntimeFactoryForSession | None
    ) = None,
) -> CodingHostedContinuityAttemptV1:
    """Bind real Coding/G13 once; test seams never enter command-line input."""
    return _INSTALLED_CONTINUITY.scoped(
        launch, read_scopes=lambda: launch.scopes, session_discovery=session_discovery,
        owned_transcripts=owned_transcripts, native_writer=sys.platform == "linux",
        custom_runtime_factory=package_product_runtime_factory_for_session is not None,
        catalog=CodingHostedSessionCatalogV1, detached_catalog=_NativeResumeCatalog,
        prepare_foreground=partial(
            _coding_foreground_request,
            model=model, stream_fn=stream_fn, tools=tools, session_discovery=session_discovery,
            profile_id=CODING_HOSTED_APPLICATION_PROFILE_ID,
            package_product_runtime_factory_for_session=package_product_runtime_factory_for_session,
        ),
    )


def _coding_foreground_request(
    catalog: CodingHostedSessionCatalogV1 | CodingWorkspaceCatalog,
    owned_transcripts: bool, generation: str, application_id: str, *,
    model: Model | ModelSelection | None, stream_fn: StreamFn | None,
    tools: list[ToolDefinition] | None, session_discovery: bool,
    profile_id: str, managed_selection: bool = False,
    managed_mux: ManagedMuxServiceBindingV1 | None = None,
    execution_factory: Callable[[str], HostedExecutionServiceBindingV1] | None = None,
    method: CodingHostedMethodV1 | None = None,
    goal: HostedGoalSetup | None = None,
    session_tool_policy: PolicyEvaluator | None = None,
    session_active_tools: list[str] | None = None,
    session_allowed_tools: list[str] | None = None,
    session_system_prompt: str | None = None,
    output_capture_factory: ExecCaptureFactory | None = None,
    package_product_runtime_factory_for_session: CodingHostedProductRuntimeFactoryForSession | None = None,
) -> CodingForegroundHostedApplicationRequestV1:
    """Shared installed Product composition, independent of application persistence."""
    return _prepare_installed_foreground_request(
        product_id="coding", profile_id=profile_id, generation_id=generation,
        application_id=application_id, compatibility_id=CODING_HOSTED_COMPATIBILITY_ID,
        catalog=catalog, session_discovery=session_discovery, owned_transcripts=owned_transcripts,
        workspace_catalog=_MANAGED_CATALOG.workspace_catalog,
        installed_version=lambda: version("loushang"),
        make_candidate_validator=CodingHostedCandidateValidatorV1,
        make_session_factory=lambda workspaces: CodingRealHostedSessionFactoryV1(
            services_factory=create_hosted_services,
            workspace_environment=workspaces.runtime_workspace if workspaces is not None else None,
            model=model,
            stream_fn=stream_fn,
            tools=tools,
            session_tool_policy=session_tool_policy,
            session_active_tools=session_active_tools,
            session_allowed_tools=session_allowed_tools,
            session_system_prompt=session_system_prompt,
            output_capture_factory=output_capture_factory,
            package_product_runtime_factory_for_session=package_product_runtime_factory_for_session,
        ),
        load_default_execution=_load_coding_execution_factory,
        execution_factory=execution_factory,
        make_shutdown_budget=lambda: AppHostShutdownBudgetV1(10.0, 5.0),
        make_request=partial(
            CodingForegroundHostedApplicationRequestV1, method=method, goal=goal,
            managed_selection=managed_selection, managed_mux=managed_mux,
        ),
    )


def _load_coding_execution_factory() -> Callable[[str], HostedExecutionServiceBindingV1]:
    from loushang.coding.hosted.execution import create_coding_execution_service_binding

    return create_coding_execution_service_binding


__all__ = [
    "CodingHostedLaunchV1",
    "create_coding_hosted_attempt",
    "prepare_coding_hosted_session_roots",
]
