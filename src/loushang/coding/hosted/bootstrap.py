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
    _InstalledForegroundPreparation,
)
from loushang.coding.hosted.application import (
    _MANAGED_CATALOG,
    CODING_HOSTED_APPLICATION_PROFILE_ID,
    CodingForegroundHostedApplicationRequestV1,
    create_coding_foreground_hosted_application,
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
from loushang.harness.tools.core import ToolDefinition

if TYPE_CHECKING:
    from loushang.appservice.execution_service import HostedExecutionServiceBindingV1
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


def _load_coding_execution_factory() -> Callable[[str], HostedExecutionServiceBindingV1]:
    from loushang.coding.hosted.execution import create_coding_execution_service_binding

    return create_coding_execution_service_binding


_INSTALLED_FOREGROUND: _InstalledForegroundPreparation[
    CodingWorkspaceCatalog, CodingForegroundHostedApplicationRequestV1, CodingHostedLaunchV1,
] = _InstalledForegroundPreparation(
    product_id="coding",
    compatibility_id=CODING_HOSTED_COMPATIBILITY_ID,
    workspace_catalog=_MANAGED_CATALOG.workspace_catalog,
    installed_version=lambda: version("loushang"),
    make_candidate_validator=lambda: CodingHostedCandidateValidatorV1(),
    load_session_factory=lambda: CodingRealHostedSessionFactoryV1,
    load_services_factory=lambda: create_hosted_services,
    workspace_environment=lambda workspaces: workspaces.runtime_workspace,
    load_default_execution=_load_coding_execution_factory,
    make_shutdown_budget=lambda: AppHostShutdownBudgetV1(10.0, 5.0),
    make_request=CodingForegroundHostedApplicationRequestV1,
    scoped_profile_id=CODING_HOSTED_APPLICATION_PROFILE_ID,
    make_scoped_catalog=lambda launch: CodingHostedSessionCatalogV1(launch.scopes),
    open_foreground=create_coding_foreground_hosted_application,
    prepare_session_roots=prepare_coding_hosted_session_roots,
)
_coding_foreground_request = _INSTALLED_FOREGROUND.request
open_scoped_coding_work_application = _INSTALLED_FOREGROUND.open_scoped


__all__ = [
    "CodingHostedLaunchV1",
    "create_coding_hosted_attempt",
    "prepare_coding_hosted_session_roots",
]
