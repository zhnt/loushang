"""Explicit Coding launch facts and optional managed application preparation.

Construction discovers no defaults and starts no Product or deployment. The
returned application attempt retains admission before its explicit open.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import partial
from pathlib import Path

from loushang.agent.types import StreamFn
from loushang.ai.model import Model, ModelSelection
from loushang.apphost.integrations._foreground_launch import (
    validate_managed_application_launch,
)
from loushang.appservice.managed_mux import ManagedMuxServiceBindingV1
from loushang.coding.hosted.application import (
    _MANAGED_CATALOG,
    CODING_MANAGED_APPLICATION_PROFILE_ID,
)
from loushang.coding.hosted.bootstrap import (
    _INSTALLED_CONTINUITY,
    _coding_foreground_request,
)
from loushang.coding.hosted.continuity import CodingHostedContinuityAttemptV1
from loushang.coding.hosted.session import CodingHostedProductRuntimeFactoryForSession
from loushang.harness.tools.core import ToolDefinition
from loushang.harness.workspace.exec.capture_lease import ExecCaptureFactory


@dataclass(frozen=True, slots=True)
class CodingManagedApplicationLaunchV1:
    """Explicit canonical Session launch, separate from legacy G16 roots."""

    host_root: Path = field(repr=False)
    application_root: Path = field(repr=False)
    application_id: str
    session_root: Path = field(repr=False)
    store_state_root: Path | None = field(default=None, repr=False, kw_only=True)

    def __post_init__(self) -> None:
        validate_managed_application_launch(
            self.application_id, self.host_root, self.application_root, self.session_root,
            self.store_state_root,
        )


def create_coding_managed_attempt(
    launch: CodingManagedApplicationLaunchV1, *, model: Model | ModelSelection | None = None,
    stream_fn: StreamFn | None = None, tools: list[ToolDefinition] | None = None,
    session_discovery: bool = False,
    managed_mux: ManagedMuxServiceBindingV1 | None = None,
    output_capture_factory: ExecCaptureFactory | None = None,
    package_product_runtime_factory_for_session: (
        CodingHostedProductRuntimeFactoryForSession | None
    ) = None,
) -> CodingHostedContinuityAttemptV1:
    """Prepare the owned Product application; no daemon/default-path effects."""
    return _INSTALLED_CONTINUITY.managed(
        launch, launch_type=CodingManagedApplicationLaunchV1, policy=_MANAGED_CATALOG,
        session_discovery=session_discovery, managed_mux=managed_mux, model=model,
        prepare_foreground=partial(
            _coding_foreground_request,
            model=model, stream_fn=stream_fn, tools=tools, session_discovery=session_discovery,
            profile_id=CODING_MANAGED_APPLICATION_PROFILE_ID, managed_selection=True,
            managed_mux=managed_mux, output_capture_factory=output_capture_factory,
            package_product_runtime_factory_for_session=package_product_runtime_factory_for_session,
        ),
    )


__all__ = ["CodingManagedApplicationLaunchV1", "create_coding_managed_attempt"]
