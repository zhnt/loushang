"""Trusted real Coding composition for the explicit detachable local profile."""

from __future__ import annotations

from collections.abc import Callable
from functools import partial
from pathlib import Path as Path
from typing import ClassVar

from loushang.agent.types import StreamFn
from loushang.ai.model import Model, ModelSelection
from loushang.apphost.integrations._coding_launch import (
    CodingLocalLaunchV1 as CodingLocalLaunchV1,
)
from loushang.apphost.integrations._coding_stdio_launch import (
    CodingHostedLaunchV1 as CodingHostedLaunchV1,
)
from loushang.apphost.local import (
    _failed as _failed,
)
from loushang.apphost.local import _require_budget as _require_local_budget
from loushang.apphost.local_application import (
    _LocalApplicationStartup,
)
from loushang.apphost.local_application import (
    _LocalLaunchFacts as _LocalLaunchFacts,
)
from loushang.coding.hosted.bootstrap import (
    create_coding_hosted_attempt,
)
from loushang.coding.hosted.continuity import CodingHostedContinuityAttemptV1
from loushang.coding.hosted.session import CodingHostedProductRuntimeFactoryForSession
from loushang.harness.tools.core import ToolDefinition


class CodingLocalCommandV1(_LocalApplicationStartup):
    """Own startup until the ready AppHost deployment adopts the application.

    Before handoff, retain the G13 attempt and any late application. Afterwards
    AppHost is the only application-stop owner; this wrapper must not reset its
    budget, close the application separately, or stop it on client EOF.
    """

    _launch_type: ClassVar[type[_LocalLaunchFacts]] = CodingLocalLaunchV1
    _invalid_launch = "local command requires admitted launch facts"

    def __init__(
        self,
        launch: _LocalLaunchFacts,
        *,
        model: Model | ModelSelection | None = None,
        stream_fn: StreamFn | None = None,
        tools: list[ToolDefinition] | None = None,
        startup_timeout: float = 30.0,
        settlement_timeout: float = 30.0,
        package_product_runtime_factory_for_session: (
            CodingHostedProductRuntimeFactoryForSession | None
        ) = None,
    ) -> None:
        super().__init__(
            launch, startup_timeout=startup_timeout, settlement_timeout=settlement_timeout,
            require_budget=_require_budget,
            load_attempt_factory=self._load_attempt_factory,
            attempt_options={
                "model": model,
                "stream_fn": stream_fn,
                "tools": tools,
                "package_product_runtime_factory_for_session": package_product_runtime_factory_for_session,
            },
        )

    _session_execution = True

    @staticmethod
    def _load_attempt_factory() -> Callable[..., CodingHostedContinuityAttemptV1]:
        return create_coding_hosted_attempt

    _startup_error_prefix = "coding_local"


_require_budget = partial(
    _require_local_budget, exceeds_bound="Coding local budget exceeds profile bound"
)

__all__ = ["CodingLocalLaunchV1", "CodingLocalCommandV1"]
