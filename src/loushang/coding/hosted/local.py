"""Trusted real Coding composition for the explicit detachable local profile."""

from __future__ import annotations

from functools import partial
from pathlib import Path as Path

from loushang.agent.types import StreamFn
from loushang.ai.model import Model, ModelSelection
from loushang.apphost.local import (
    _failed as _failed,
)
from loushang.apphost.local import _require_budget as _require_local_budget
from loushang.apphost.local_application import (
    _describe_explicit_local_launch,
    _explicit_local_scopes,
    _LocalApplicationStartup,
    _LocalLaunchFields,
    _validate_explicit_local_launch,
)
from loushang.apphost.local_application import (
    _LocalLaunchFacts as _LocalLaunchFacts,
)
from loushang.appserver.local_record import (
    LocalRecordScopeV1,
)
from loushang.coding.hosted.bootstrap import (
    CodingHostedLaunchV1,
    create_coding_hosted_attempt,
    prepare_coding_hosted_session_roots,
)
from loushang.coding.hosted.continuity import CodingHostedContinuityAttemptV1
from loushang.coding.hosted.session import CodingHostedProductRuntimeFactoryForSession
from loushang.foundation.dataclass_records import compatibility_record
from loushang.harness.tools.core import ToolDefinition


@compatibility_record
class CodingLocalLaunchV1(_LocalLaunchFields):
    application: CodingHostedLaunchV1

    def __post_init__(self) -> None:
        _validate_explicit_local_launch(self, application_type=CodingHostedLaunchV1, product_id="coding")

    @property
    def scopes(self) -> tuple[LocalRecordScopeV1, ...]:
        return _explicit_local_scopes(self)

    def describe(self) -> dict[str, object]:
        return _describe_explicit_local_launch(self)


class CodingLocalCommandV1(_LocalApplicationStartup):
    """Own startup until the ready AppHost deployment adopts the application.

    Before handoff, retain the G13 attempt and any late application. Afterwards
    AppHost is the only application-stop owner; this wrapper must not reset its
    budget, close the application separately, or stop it on client EOF.
    """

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
        self._package_product_runtime_factory_for_session = (
            package_product_runtime_factory_for_session
        )
        super().__init__(
            launch, startup_timeout=startup_timeout, settlement_timeout=settlement_timeout,
            validate_launch=self._validate_launch, require_budget=_require_budget,
            make_attempt=lambda: self._create_attempt(
                launch, model=model, stream_fn=stream_fn, tools=tools,
            ),
        )

    def _validate_launch(self, launch: _LocalLaunchFacts) -> None:
        if type(launch) is not CodingLocalLaunchV1:
            raise TypeError("local command requires admitted launch facts")

    _session_execution = True

    def _prepare_explicit_session_roots(self) -> None:
        assert type(self._launch) is CodingLocalLaunchV1
        prepare_coding_hosted_session_roots(self._launch.application)

    def _create_attempt(
        self,
        launch: _LocalLaunchFacts,
        *,
        model: Model | ModelSelection | None,
        stream_fn: StreamFn | None,
        tools: list[ToolDefinition] | None,
    ) -> CodingHostedContinuityAttemptV1:
        assert type(launch) is CodingLocalLaunchV1
        return create_coding_hosted_attempt(
            launch.application,
            model=model,
            stream_fn=stream_fn,
            tools=tools,
            session_discovery=launch.session_discovery,
            owned_transcripts=True,
            package_product_runtime_factory_for_session=(
                self._package_product_runtime_factory_for_session
            ),
        )

    _startup_error_prefix = "coding_local"


_require_budget = partial(
    _require_local_budget, exceeds_bound="Coding local budget exceeds profile bound"
)

__all__ = ["CodingLocalLaunchV1", "CodingLocalCommandV1"]
