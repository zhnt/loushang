"""Explicit canonical Coding application on the existing local listener owner.

No service discovery, directory initialization, daemon spawn or CLI activation.
The managed child still owns durable handoff and every shutdown phase.
"""

from __future__ import annotations

from pathlib import Path as Path

from loushang.agent.types import StreamFn
from loushang.ai.model import Model, ModelSelection
from loushang.apphost.integrations._coding_launch import (
    CodingManagedApplicationLaunchV1 as CodingManagedApplicationLaunchV1,
)
from loushang.apphost.integrations._coding_launch import (
    CodingManagedLocalLaunchV1 as CodingManagedLocalLaunchV1,
)
from loushang.apphost.integrations._coding_launch import (
    create_coding_managed_local_launch as create_coding_managed_local_launch,
)
from loushang.apphost.local_application import (
    _LocalLaunchFacts,
)
from loushang.apphost.managed.output_capture import ManagedOutputCaptureFactory
from loushang.appserver.local_record import (
    LocalConnectionRecordV1 as LocalConnectionRecordV1,
)
from loushang.appservice.managed_mux import (
    ManagedMuxServiceBindingV1 as ManagedMuxServiceBindingV1,
)
from loushang.coding.hosted.continuity import CodingHostedContinuityAttemptV1
from loushang.coding.hosted.local import CodingLocalCommandV1
from loushang.coding.hosted.managed.bootstrap import (
    create_coding_managed_attempt,
)
from loushang.coding.hosted.session import CodingHostedProductRuntimeFactoryForSession
from loushang.harness.tools.core import ToolDefinition


class CodingManagedLocalCommandV1(CodingLocalCommandV1):
    """Select only the managed attempt; inherit the original lifetime intact."""

    def __init__(self, launch: CodingManagedLocalLaunchV1, *, model: Model | ModelSelection | None = None,
                 stream_fn: StreamFn | None = None, tools: list[ToolDefinition] | None = None,
                 startup_timeout: float = 30.0, settlement_timeout: float = 30.0,
                 output_capture_factory: ManagedOutputCaptureFactory | None = None,
                 package_product_runtime_factory_for_session: (
                     CodingHostedProductRuntimeFactoryForSession | None
                 ) = None) -> None:
        self._output_capture_factory = output_capture_factory
        super().__init__(launch, model=model, stream_fn=stream_fn, tools=tools,
                         startup_timeout=startup_timeout, settlement_timeout=settlement_timeout,
                         package_product_runtime_factory_for_session=(
                             package_product_runtime_factory_for_session
                         ))

    def _validate_launch(self, launch: _LocalLaunchFacts) -> None:
        if type(launch) is not CodingManagedLocalLaunchV1:
            raise TypeError("managed local command requires exact admitted launch facts")

    _uses_managed_launch = True

    def _create_attempt(
        self, launch: _LocalLaunchFacts, *, model: Model | ModelSelection | None,
        stream_fn: StreamFn | None, tools: list[ToolDefinition] | None,
    ) -> CodingHostedContinuityAttemptV1:
        assert type(launch) is CodingManagedLocalLaunchV1
        return create_coding_managed_attempt(
            launch.application, model=model, stream_fn=stream_fn, tools=tools,
            session_discovery=launch.session_discovery,
            managed_mux=launch.managed_mux,
            output_capture_factory=self._output_capture_factory,
            package_product_runtime_factory_for_session=(
                self._package_product_runtime_factory_for_session
            ),
        )


__all__ = ["CodingManagedLocalLaunchV1", "CodingManagedLocalCommandV1", "create_coding_managed_local_launch"]
