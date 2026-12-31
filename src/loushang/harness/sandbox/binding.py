"""Bind session execution without granting local execution to a required sandbox."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.foundation.host_environment import (
    HostEnvironmentProbe,
    LocalHostEnvironmentProbe,
)
from loushang.harness.authorization.execution_profile import WorkspaceExecutionSelection
from loushang.harness.workspace.exec import (
    ExecBackend,
    ExecCaptureSink,
    ExecRequest,
    ExecResult,
    ExecUpdateCallback,
    LocalExecBackend,
)

from .authorization import WorkspaceSandboxScopePolicy
from .backends import default_sandbox_backend_registry
from .exec_backend import SandboxExecBackend, SandboxScopeRequestFactory
from .protocols import SandboxService
from .registry import (
    SandboxBackendRegistry,
    SandboxBackendResolution,
)
from .service import LocalSandboxService, SandboxDiagnosticSink
from .types import (
    SandboxDiagnostic,
    SandboxSettings,
    SandboxStatus,
    SandboxUnavailableError,
)


@dataclass(frozen=True, slots=True)
class _UnavailableExecBackend:
    """Keep both session execution ports closed when isolation is unavailable."""

    reason: str

    async def __call__(
        self, request: ExecRequest, *, signal: object | None = None,
        on_update: ExecUpdateCallback | None = None, capture: ExecCaptureSink | None = None,
    ) -> ExecResult:
        """Reject before touching the command, the output sink or a local backend."""
        raise SandboxUnavailableError(self.reason)

    # Managed session construction requires the capture port even to reopen history.
    execute_captured = __call__


@dataclass(slots=True)
class SandboxExecutionBinding:
    exec_backend: ExecBackend
    service: SandboxService | None
    resolution: SandboxBackendResolution | None
    _status: SandboxStatus

    def status(self) -> SandboxStatus:
        if self.service is not None:
            return self.service.status()
        return self._status

    async def close(self) -> None:
        if self.service is not None:
            await self.service.close()


def bind_sandbox_execution(
    *,
    settings: SandboxSettings = SandboxSettings(),
    registry: SandboxBackendRegistry | None = None,
    environment_probe: HostEnvironmentProbe | None = None,
    local_backend: ExecBackend | None = None,
    scope_request_factory: SandboxScopeRequestFactory | None = None,
    diagnostic_sink: SandboxDiagnosticSink | None = None,
) -> SandboxExecutionBinding:
    resolved_local_backend = (
        local_backend if local_backend is not None else LocalExecBackend()
    )
    if not settings.enabled:
        return SandboxExecutionBinding(
            exec_backend=resolved_local_backend,
            service=None,
            resolution=None,
            _status=SandboxStatus(state="disabled"),
        )
    if scope_request_factory is None:
        raise ValueError("enabled sandboxing requires a scope request factory")

    resolved_registry = registry or default_sandbox_backend_registry(
        local_backend=resolved_local_backend
    )
    resolved_probe = environment_probe or LocalHostEnvironmentProbe()
    resolution = resolved_registry.resolve(resolved_probe.detect())
    backend = resolution.backend
    backend_status = resolution.selected_status
    if backend is None or backend_status is None:
        reason = resolution.unavailable_reason()
        if settings.requirement == "required":
            # On Windows a restored attached workspace must remain readable even
            # when no command can be isolated. Keep ordinary required binds strict.
            if not (
                resolution.environment.os_family == "windows"
                and backend is None
                and isinstance(scope_request_factory, WorkspaceSandboxScopePolicy)
                and isinstance(scope_request_factory.execution_profile_provider, WorkspaceExecutionSelection)
                and scope_request_factory.execution_profile_provider.current_workspace_roots is not None
            ):
                raise SandboxUnavailableError(reason)

            status = SandboxStatus(state="unavailable", reason=reason)
            fallback: ExecBackend = _UnavailableExecBackend(reason)
        else:
            status = SandboxStatus(state="degraded", reason=reason)
            fallback = resolved_local_backend
        if diagnostic_sink is not None:
            diagnostic_sink(
                SandboxDiagnostic(
                    code="sandbox_unavailable",
                    message=reason,
                )
            )
        return SandboxExecutionBinding(
            exec_backend=fallback,
            service=None,
            resolution=resolution,
            _status=status,
        )

    service = LocalSandboxService(
        backend=backend,
        backend_status=backend_status,
        requirement=settings.requirement,
        local_backend=resolved_local_backend,
        diagnostic_sink=diagnostic_sink,
    )
    return SandboxExecutionBinding(
        exec_backend=SandboxExecBackend(
            service=service,
            scope_request_factory=scope_request_factory,
        ),
        service=service,
        resolution=resolution,
        _status=service.status(),
    )


__all__ = ["SandboxExecutionBinding", "bind_sandbox_execution"]
