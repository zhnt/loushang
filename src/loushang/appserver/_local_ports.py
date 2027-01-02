"""Local capability contracts and pure endpoint validation, without native I/O."""

from __future__ import annotations

from enum import Enum
from typing import Protocol

from .client import AppServicePortV1, SessionDiscoveryPortV1
from .execution.client import ExecutionPortV1
from .framing import AppConnectionClosedError, require_timeout
from .local_record import (
    APP_TUNNEL_ENDPOINT,
    LocalConnectionRecordV1,
    LocalRecordScopeV1,
)
from .managed_mux import ManagedMuxCreationPortV1
from .managed_mux_close import ManagedMuxClosePortV1
from .remote_client import RemoteAppClientV1
from .resume_model import ResumeInputLookupPortV1


class OwnedLocalClientScopeV1(AppServicePortV1, Protocol):
    """Factory result owned by one authenticated peer; not the application."""

    async def close(self) -> None: ...


class OwnedLocalDiscoveryScopeV1(OwnedLocalClientScopeV1, Protocol):
    """Optional factory result; the legacy scope surface stays unchanged."""

    @property
    def discovery_client(self) -> SessionDiscoveryPortV1 | None: ...


class OwnedLocalExecutionScopeV1(OwnedLocalDiscoveryScopeV1, Protocol):
    @property
    def execution_client(self) -> ExecutionPortV1 | None: ...


class OwnedLocalManagedMuxScopeV1(OwnedLocalExecutionScopeV1, Protocol):
    @property
    def managed_mux_client(self) -> ManagedMuxCreationPortV1 | None: ...


class OwnedLocalManagedMuxCloseScopeV1(OwnedLocalManagedMuxScopeV1, Protocol):
    @property
    def managed_mux_close_client(self) -> ManagedMuxClosePortV1 | None: ...


class LocalConnectionModeV1(str, Enum):
    APP = "app"
    STOP = "stop"


def validate_options(
    endpoint: str, application_id: str, product_id: str, scopes: tuple[LocalRecordScopeV1, ...],
    instance: str | None, app_tunnel: LocalConnectionRecordV1 | None,
    auth_timeout: float, close_timeout: float, discovery_scope_factory: object,
    execution_scope_factory: object, managed_mux_scope_factory: object,
    mux_closure: bool, resume_input_lookup: bool,
) -> None:
    require_timeout(auth_timeout)
    require_timeout(close_timeout)
    if auth_timeout > 5 or close_timeout > 30:
        raise ValueError("local deployment timeout exceeds profile bound")
    if discovery_scope_factory is not None and not callable(discovery_scope_factory):
        raise TypeError("invalid discovery scope factory")
    if execution_scope_factory is not None and not callable(execution_scope_factory):
        raise TypeError("invalid execution scope factory")
    if managed_mux_scope_factory is not None and not callable(managed_mux_scope_factory):
        raise TypeError("invalid managed Mux scope factory")
    if type(mux_closure) is not bool or mux_closure and managed_mux_scope_factory is None:
        raise ValueError("close requires an explicit managed scope factory")
    if type(resume_input_lookup) is not bool or resume_input_lookup and execution_scope_factory is None:
        raise ValueError("Resume lookup requires an explicit execution scope factory")
    # Validate all record facts before obtaining a lock or opening IO.
    local = LocalConnectionRecordV1(
        endpoint=endpoint, application_id=application_id, product_id=product_id,
        scopes=scopes, port=1, instance="0" * 32 if instance is None else instance, key=bytes(32),
        session_discovery=discovery_scope_factory is not None,
        session_execution=execution_scope_factory is not None,
        mux_management=managed_mux_scope_factory is not None,
        mux_closure=mux_closure, resume_input_lookup=resume_input_lookup,
    )
    if app_tunnel is not None and (
        type(app_tunnel) is not LocalConnectionRecordV1
        or app_tunnel.endpoint != APP_TUNNEL_ENDPOINT
        or app_tunnel.application_id != local.application_id
        or app_tunnel.product_id != local.product_id
        or app_tunnel.scopes != local.scopes
        or app_tunnel.semantic_profile != local.semantic_profile
    ):
        raise ValueError("app tunnel must be separately provisioned for this application")


class ClientCapabilities:
    _ready: bool
    _closed: bool
    _client: RemoteAppClientV1 | None
    _authenticated_application_id: str | None
    _stop_requested: bool
    _mode: LocalConnectionModeV1
    _scopes: tuple[LocalRecordScopeV1, ...]

    @property
    def client(self) -> AppServicePortV1:
        if not self._ready or self._closed or self._client is None:
            raise AppConnectionClosedError()
        return self._client

    @property
    def discovery_client(self) -> SessionDiscoveryPortV1 | None:
        if not self._ready or self._closed or self._client is None:
            return None
        return self._client.discovery_client

    @property
    def execution_client(self) -> ExecutionPortV1 | None:
        if not self._ready or self._closed or self._client is None:
            return None
        return self._client.execution_client

    @property
    def resume_input_lookup_client(self) -> ResumeInputLookupPortV1 | None:
        if not self._ready or self._closed or self._client is None:
            return None
        return self._client.resume_input_lookup_client

    @property
    def managed_mux_client(self) -> ManagedMuxCreationPortV1 | None:
        if not self._ready or self._closed or self._client is None:
            return None
        return self._client.managed_mux_client

    @property
    def managed_mux_close_client(self) -> ManagedMuxClosePortV1 | None:
        if not self._ready or self._closed or self._client is None:
            return None
        return self._client.managed_mux_close_client

    @property
    def application_id(self) -> str:
        """Identity from this exact authenticated record, never a fresh lookup."""
        if not self._ready or self._closed or self._authenticated_application_id is None:
            raise AppConnectionClosedError()
        return self._authenticated_application_id

    @property
    def stop_requested(self) -> bool:
        return self._stop_requested

    @property
    def scopes(self) -> tuple[LocalRecordScopeV1, ...]:
        """Pathless scope facts from the exact mutually authenticated record."""
        if not self._ready or self._closed or self._mode is not LocalConnectionModeV1.APP:
            raise AppConnectionClosedError()
        return self._scopes
