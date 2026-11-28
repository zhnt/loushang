"""Explicit canonical Coding application on the existing local listener owner.

No service discovery, directory initialization, daemon spawn or CLI activation.
The managed child still owns durable handoff and every shutdown phase.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from loushang.agent.types import StreamFn
from loushang.ai.model import Model, ModelSelection
from loushang.apphost.local_application import (
    _LocalLaunchFacts,
    _require_connection_root_separation,
    _require_private_connection_root,
    _validate_local_launch_record,
)
from loushang.apphost.managed.contracts import ManagedContractError
from loushang.apphost.managed.invocation import ManagedChildInvocationV1
from loushang.apphost.managed.output_capture import ManagedOutputCaptureFactory
from loushang.apphost.managed.paths import (
    _overlaps,
    _resolve_managed_invocation_paths,
    _session_storage_roots,
    require_separate_managed_session_storage,
)
from loushang.appserver.local_record import LocalConnectionRecordV1, LocalRecordScopeV1
from loushang.appservice.managed_mux import ManagedMuxServiceBindingV1
from loushang.coding.hosted.continuity import CodingHostedContinuityAttemptV1
from loushang.coding.hosted.local import CodingLocalCommandV1
from loushang.coding.hosted.managed.bootstrap import (
    CodingManagedApplicationLaunchV1,
    create_coding_managed_attempt,
)
from loushang.coding.hosted.session import CodingHostedProductRuntimeFactoryForSession
from loushang.coding.hosted.tunnel import read_app_tunnel
from loushang.harness.tools.core import ToolDefinition


@dataclass(frozen=True, slots=True)
class CodingManagedLocalLaunchV1:
    application: CodingManagedApplicationLaunchV1
    connection_root: Path = field(repr=False)
    endpoint: str
    session_discovery: bool = field(default=False, kw_only=True)
    app_tunnel: LocalConnectionRecordV1 | None = field(default=None, repr=False, kw_only=True)
    instance_id: str | None = field(default=None, kw_only=True)
    managed_mux: ManagedMuxServiceBindingV1 | None = field(default=None, repr=False, kw_only=True)

    def __post_init__(self) -> None:
        if self.managed_mux is not None and (type(self.managed_mux) is not ManagedMuxServiceBindingV1
                or self.managed_mux.application_id != self.application.application_id
                or self.managed_mux.instance_id != self.instance_id):
            raise ValueError("managed Mux binding must match launch identity")
        if (type(self.application) is not CodingManagedApplicationLaunchV1
                or type(self.session_discovery) is not bool):
            raise ValueError("invalid managed connection root")
        root = self.connection_root
        _require_private_connection_root(
            root, self.application.host_root, error="invalid managed connection root",
        )
        _require_connection_root_separation(
            root,
            self.application.application_root,
            *_session_storage_roots(self.application.session_root),
            error="managed connection and Session authority must be separate",
        )
        state = self.application.store_state_root
        if state is not None:
            _require_connection_root_separation(
                root, state, error="managed connection and store admission state must be separate",
            )
        _validate_local_launch_record(
            self, application_id=self.application.application_id, product_id="coding",
            instance=self.instance_id, mux_management=True,
        )

    @property
    def scopes(self) -> tuple[LocalRecordScopeV1, ...]:
        # Workspace scopes are learned after authenticating the Host.
        return ()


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

    @property
    def cleanup_pending(self) -> bool:
        return super().cleanup_pending or bool(self._output_capture_factory is not None
                                               and not self._output_capture_factory.settled)

    async def close(self, *, retry_timeout: float | None = None) -> None:
        await super().close(retry_timeout=retry_timeout)
        if self._output_capture_factory is not None:
            await self._output_capture_factory.close()

    def _validate_launch(self, launch: _LocalLaunchFacts) -> None:
        if type(launch) is not CodingManagedLocalLaunchV1:
            raise TypeError("managed local command requires exact admitted launch facts")

    def _connection_instance(self) -> str | None:
        assert type(self._launch) is CodingManagedLocalLaunchV1
        return self._launch.instance_id

    def _mux_management(self) -> bool:
        assert type(self._launch) is CodingManagedLocalLaunchV1
        return self._launch.managed_mux is not None

    def _app_tunnel(self) -> LocalConnectionRecordV1 | None:
        assert type(self._launch) is CodingManagedLocalLaunchV1
        return self._launch.app_tunnel

    def _prepare_session_roots(self) -> None:
        # Managed installation/startup owns preparation of its admitted store.
        return None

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


def create_coding_managed_local_launch(
    invocation: ManagedChildInvocationV1, *, session_root: Path,
    application_id: str, endpoint: str, session_discovery: bool = False,
    store_state_root: Path | None = None,
    managed_mux: ManagedMuxServiceBindingV1 | None = None,
) -> CodingManagedLocalLaunchV1:
    """Derive neutral deployment paths; keep canonical Session selection Coding-owned."""
    if type(invocation) is not ManagedChildInvocationV1 or invocation.service.product_id != "coding":
        raise ManagedContractError()
    if managed_mux is not None and (type(managed_mux) is not ManagedMuxServiceBindingV1
                                    or managed_mux.service_id != invocation.service.service_id
                                    or managed_mux.instance_id != invocation.instance.instance_id
                                    or managed_mux.application_id != application_id):
        raise ManagedContractError()
    paths = _resolve_managed_invocation_paths(invocation)
    application = CodingManagedApplicationLaunchV1(
        Path(invocation.service.host_root), Path(paths.application), application_id, session_root,
        store_state_root=store_state_root,
    )
    state = application.store_state_root
    runtime = Path(invocation.runtime_root)
    if state is not None and _overlaps(state, runtime):
        raise ManagedContractError()
    require_separate_managed_session_storage(invocation, session_root)
    home = Path(invocation.namespace.platform_home)
    tunnel = read_app_tunnel(home) if invocation.service.host_root == str(home) else None
    return CodingManagedLocalLaunchV1(
        application, Path(paths.connection), endpoint, session_discovery=session_discovery,
        instance_id=invocation.instance.instance_id,
        managed_mux=managed_mux,
        app_tunnel=tunnel,
    )


__all__ = ["CodingManagedLocalLaunchV1", "CodingManagedLocalCommandV1", "create_coding_managed_local_launch"]
