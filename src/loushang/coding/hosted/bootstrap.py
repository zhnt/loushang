"""Trusted Product bootstrap shared by the explicit G14 and G16 deployments.

The returned G13 attempt owns admission before effects. This module selects
installed Coding code, not a transport, process owner or installed command.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import partial
from importlib.metadata import version
from pathlib import Path
from secrets import token_hex
from typing import TYPE_CHECKING

from loushang.agent.types import StreamFn
from loushang.ai.model import Model, ModelSelection
from loushang.apphost import AppHostShutdownBudgetV1
from loushang.apphost.integrations._continuity_preparation import (
    _create_installed_continuity_attempt,
)
from loushang.apphost.integrations._foreground_application import (
    _prepare_installed_foreground_request,
)
from loushang.apphost.integrations._foreground_launch import (
    _validate_application_launch_roots,
)
from loushang.appserver.protocol import SessionScopeV1
from loushang.appserver.protocol.connection_profile import AppConnectionProfileV1
from loushang.appservice.managed_mux import ManagedMuxServiceBindingV1
from loushang.coding.hosted.application import (
    CODING_HOSTED_APPLICATION_PROFILE_ID,
    CodingForegroundHostedApplicationRequestV1,
)
from loushang.coding.hosted.catalog import (
    CODING_HOSTED_COMPATIBILITY_ID,
    CodingHostedCandidateValidatorV1,
    CodingHostedScopeV1,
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
from loushang.harness.machine_resources import prepare_private_directory_chain
from loushang.harness.policy import PolicyEvaluator
from loushang.harness.tools.core import ToolDefinition
from loushang.harness.workspace.exec.capture_lease import ExecCaptureFactory

if TYPE_CHECKING:
    from loushang.appservice.execution_service import HostedExecutionServiceBindingV1
    from loushang.coding.hosted._goal_config import HostedGoalSetup
    from loushang.coding.hosted.method import CodingHostedMethodV1
    from loushang.coding.hosted.workspace_catalog import CodingWorkspaceCatalog


@dataclass(frozen=True, slots=True)
class CodingHostedLaunchV1:
    """Trusted launch facts, never decoded from a client or continuity record."""

    workspace: Path = field(repr=False)
    application_root: Path = field(repr=False)
    application_id: str
    cwd_sessions: Path = field(repr=False)
    home_sessions: Path = field(repr=False)

    def __post_init__(self) -> None:
        _validate_application_launch_roots(
            self.application_id, self.workspace, self.application_root,
            self.cwd_sessions, self.home_sessions,
            canonical_error="hosted paths must be explicitly canonical",
            missing_error="hosted workspace and application parent must exist",
            overlap_error="hosted application and Session roots must be separate",
        )

    @property
    def scopes(self) -> tuple[CodingHostedScopeV1, ...]:
        return (
            CodingHostedScopeV1(SessionScopeV1.CWD, self.cwd_sessions, self.workspace),
            CodingHostedScopeV1(
                SessionScopeV1.USER_HOME, self.home_sessions, self.workspace
            ),
        )

    def describe(
        self, *, profile: AppConnectionProfileV1 = AppConnectionProfileV1.STDIO
    ) -> dict[str, object]:
        if type(profile) is not AppConnectionProfileV1:
            raise ValueError("invalid hosted connection profile")
        return {
            "profile": profile.value,
            "productId": "coding",
            "applicationId": self.application_id,
            "scopes": [
                {"scope": scope.scope.value, "scopeFingerprint": scope.fingerprint}
                for scope in self.scopes
            ],
        }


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
    if type(session_discovery) is not bool:
        raise TypeError("invalid discovery activation")
    if type(owned_transcripts) is not bool:
        raise TypeError("invalid owned transcript activation")
    # Keep Product execution negotiation cross-platform while retaining the
    # existing native Writer support boundary used by Embedded Coding.
    owned_transcripts = owned_transcripts and sys.platform == "linux"
    generation = token_hex(16)
    catalog_type = (
        _NativeResumeCatalog
        if owned_transcripts and package_product_runtime_factory_for_session is None
        else CodingHostedSessionCatalogV1
    )
    catalog = catalog_type(launch.scopes, owned_transcripts=owned_transcripts)
    return _create_coding_attempt(
        application_root=launch.application_root, application_id=launch.application_id,
        catalog=catalog, generation=generation, model=model, stream_fn=stream_fn, tools=tools,
        session_discovery=session_discovery, owned_transcripts=owned_transcripts,
        profile_id=CODING_HOSTED_APPLICATION_PROFILE_ID,
        package_product_runtime_factory_for_session=(
            package_product_runtime_factory_for_session
        ),
    )


def prepare_coding_hosted_session_roots(launch: CodingHostedLaunchV1) -> None:
    """Prepare owned Session leaves only after an explicit startup is admitted."""
    if type(launch) is not CodingHostedLaunchV1:
        raise TypeError("invalid hosted launch")
    for scope in launch.scopes:
        prepare_private_directory_chain(scope.session_dir)


def _create_coding_attempt(
    *, application_root: Path, application_id: str, catalog: CodingHostedSessionCatalogV1 | CodingWorkspaceCatalog,
    generation: str, model: Model | ModelSelection | None, stream_fn: StreamFn | None,
    tools: list[ToolDefinition] | None, session_discovery: bool, owned_transcripts: bool,
    profile_id: str, managed_selection: bool = False,
    managed_mux: ManagedMuxServiceBindingV1 | None = None,
    output_capture_factory: ExecCaptureFactory | None = None,
    package_product_runtime_factory_for_session: (
        CodingHostedProductRuntimeFactoryForSession | None
    ) = None,
) -> CodingHostedContinuityAttemptV1:
    """Installed Product wiring shared by explicit legacy/managed launch facts."""
    foreground = _coding_foreground_request(
        application_id=application_id, catalog=catalog, generation=generation,
        model=model, stream_fn=stream_fn, tools=tools, session_discovery=session_discovery,
        owned_transcripts=owned_transcripts, profile_id=profile_id,
        managed_selection=managed_selection, managed_mux=managed_mux,
        output_capture_factory=output_capture_factory,
        package_product_runtime_factory_for_session=package_product_runtime_factory_for_session,
    )
    return _create_installed_continuity_attempt(
        application_id=application_id, application_root=application_root, foreground=foreground,
        make_request=CodingHostedContinuityRequestV1,
        make_attempt=create_coding_hosted_continuity_attempt,
    )



def _coding_foreground_request(
    *, application_id: str, catalog: CodingHostedSessionCatalogV1 | CodingWorkspaceCatalog,
    generation: str, model: Model | ModelSelection | None, stream_fn: StreamFn | None,
    tools: list[ToolDefinition] | None, session_discovery: bool, owned_transcripts: bool,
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
    from loushang.coding.hosted.workspace_catalog import CodingWorkspaceCatalog

    workspaces = catalog if type(catalog) is CodingWorkspaceCatalog else None
    return _prepare_installed_foreground_request(
        product_id="coding", profile_id=profile_id, generation_id=generation,
        application_id=application_id, compatibility_id=CODING_HOSTED_COMPATIBILITY_ID,
        catalog=catalog, session_discovery=session_discovery, workspaces=workspaces,
        session_owner=catalog if owned_transcripts else None,
        installed_version=lambda: version("loushang"),
        make_candidate_validator=CodingHostedCandidateValidatorV1,
        make_session_factory=lambda: CodingRealHostedSessionFactoryV1(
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
