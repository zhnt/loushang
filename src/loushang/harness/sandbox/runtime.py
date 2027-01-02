from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from loushang.foundation.host_environment import (
    HostEnvironmentProbe,
)
from loushang.harness.authorization import (
    EffectiveExecutionProfile,
    ExecutionProfileProvider,
    constrain_execution_profile,
)
from loushang.harness.diagnostics.types import DiagnosticDraft
from loushang.harness.tools.process_hosting import (
    ProcessExecutionScope,
    ScopeBoundProcessLauncher,
    _bind_process_owner_launcher,
)
from loushang.harness.worker.launch import (
    ManagedWorkerLaunchPort,
    _bind_managed_worker_launch_port,
)
from loushang.harness.workspace.exec import (
    ExecRequest,
    ExecService,
    ExecUpdateCallback,
    LocalExecBackend,
)
from loushang.harness.workspace.process import AuthorizedProcessLauncher
from loushang.harness.workspace.process.host import ProcessHost

from .authorization import WorkspaceSandboxScopePolicy
from .binding import SandboxExecutionBinding, bind_sandbox_execution
from .exec_backend import SandboxScopeRequestFactory
from .process import HostedProcessContainmentPlanner
from .registry import SandboxBackendRegistry
from .service import SandboxDiagnosticSink
from .types import SandboxDiagnostic, SandboxSettings, SandboxStatus

if TYPE_CHECKING:
    from loushang.harness.diagnostics.service import DiagnosticsService


@dataclass(slots=True)
class SandboxExecutionRuntime:
    """Session-owned sandbox binding and its effective execution service."""

    binding: SandboxExecutionBinding
    exec_service: ExecService
    _process_host: ProcessHost
    _process_containment: HostedProcessContainmentPlanner
    _closed: bool = False
    _process_launcher: ScopeBoundProcessLauncher | None = None
    _worker_launcher: ManagedWorkerLaunchPort | None = None
    _close_task: asyncio.Task[None] | None = None

    def status(self) -> SandboxStatus:
        override = self._process_containment.status_override()
        if override is not None:
            return override
        return self.binding.status()

    def bind_process_launcher(
        self,
        scope: ProcessExecutionScope,
    ) -> AuthorizedProcessLauncher:
        if self._closed or self._close_task is not None:
            raise RuntimeError("sandbox execution runtime is closing")
        if self._process_launcher is not None:
            raise RuntimeError("process launcher is already bound for this runtime")
        launcher = _bind_process_owner_launcher(
            scope=scope,
            host=self._process_host,
            containment=self._process_containment,
            managed_owner_authority=(
                self._process_containment._claim_managed_process_owner_authority()
            ),
            managed_plan_verifier=(
                self._process_containment._verify_managed_process_plan
            ),
        )
        self._process_launcher = launcher
        return launcher

    def bind_managed_worker_launch_port(
        self,
        scope: ProcessExecutionScope,
    ) -> ManagedWorkerLaunchPort:
        """Mint one Worker-only port over the owned Process/Sandbox boundary."""

        if self._closed or self._close_task is not None:
            raise RuntimeError("sandbox execution runtime is closing")
        if self._worker_launcher is not None:
            raise RuntimeError("managed Worker launch port is already bound")
        launcher = _bind_process_owner_launcher(
            scope=scope,
            host=self._process_host,
            containment=self._process_containment,
            managed_owner_authority=(
                self._process_containment._claim_managed_process_owner_authority()
            ),
            managed_plan_verifier=(
                self._process_containment._verify_managed_process_plan
            ),
        )
        port = _bind_managed_worker_launch_port(launcher)
        self._worker_launcher = port
        return port

    async def close(self) -> None:
        task = self._close_task
        if task is None:
            task = asyncio.create_task(
                self._close_owned(),
                name="harness-sandbox-execution-runtime-close",
            )
            self._close_task = task
        await _await_close_before_propagating_cancellation(task)

    async def _close_owned(self) -> None:
        errors: list[BaseException] = []
        for close in (
            self._process_host.close,
            self._process_containment.close,
            self.binding.close,
        ):
            try:
                await close()
            except BaseException as exc:
                errors.append(exc)
        self._closed = True
        if not errors:
            return
        primary = errors[0]
        for secondary in errors[1:]:
            primary.add_note(f"later cleanup failure: {secondary}")
        raise primary


def bind_sandbox_execution_runtime(
    *,
    base_exec_service: ExecService,
    settings: SandboxSettings = SandboxSettings(),
    scope_request_factory: SandboxScopeRequestFactory | None = None,
    registry: SandboxBackendRegistry | None = None,
    environment_probe: HostEnvironmentProbe | None = None,
    diagnostic_sink: SandboxDiagnosticSink | None = None,
    execution_profile: EffectiveExecutionProfile | None = None,
    execution_profile_provider: ExecutionProfileProvider | None = None,
    diagnostics_service: DiagnosticsService | None = None,
    session_id: str | None = None,
    prepare_workspace_scope: Callable[[], WorkspaceSandboxScopePolicy] | None = None,
) -> SandboxExecutionRuntime:
    """Wrap one existing execution service without creating a bypass path."""

    if prepare_workspace_scope is not None and settings.enabled:
        if scope_request_factory is not None:
            raise ValueError("sandbox runtime requires one workspace scope")
        scope_request_factory = prepare_workspace_scope()
        execution_profile = scope_request_factory.execution_profile
    base_profile = getattr(base_exec_service, "execution_profile", None)
    if base_profile is not None and not isinstance(
        base_profile,
        EffectiveExecutionProfile,
    ):
        raise TypeError("base execution profile must be an EffectiveExecutionProfile")
    effective_profile = (
        constrain_execution_profile(base_profile, execution_profile)
        if base_profile is not None and execution_profile is not None
        else execution_profile or base_profile
    )
    if execution_profile_provider is not None and effective_profile is None:
        raise TypeError("live execution selection requires an EffectiveExecutionProfile ceiling")
    if diagnostic_sink is None and diagnostics_service is not None:
        diagnostic_sink = partial(
            _record_sandbox_diagnostic, diagnostics_service, session_id
        )
    local_backend = _ExecServiceBackend(base_exec_service)
    binding = bind_sandbox_execution(
        settings=settings,
        registry=registry,
        environment_probe=environment_probe,
        local_backend=local_backend,
        scope_request_factory=scope_request_factory,
        diagnostic_sink=diagnostic_sink,
    )
    process_containment = HostedProcessContainmentPlanner(
        settings=settings,
        resolution=binding.resolution,
        scope_request_factory=scope_request_factory,
        diagnostic_sink=diagnostic_sink,
    )
    return SandboxExecutionRuntime(
        binding=binding,
        exec_service=(
            base_exec_service
            if binding.status().state == "disabled" and effective_profile is None
            and execution_profile_provider is None
            else ExecService(
                backend=binding.exec_backend,
                execution_profile=effective_profile,
                execution_profile_provider=execution_profile_provider,
            )
        ),
        _process_host=ProcessHost(),
        _process_containment=process_containment,
    )


class _WorkspaceSandboxScopeFactory(Protocol):
    def __call__(
        self,
        *,
        workspace_root: Path,
        writable_workspace: bool,
        execution_profile: EffectiveExecutionProfile | None,
        execution_profile_provider: ExecutionProfileProvider | None,
    ) -> WorkspaceSandboxScopePolicy: ...


def bind_workspace_sandbox_runtime(
    scope_policy: _WorkspaceSandboxScopeFactory,
    *,
    workspace_root: str | Path,
    writable_workspace: bool,
    settings: SandboxSettings,
    base_exec_service: ExecService,
    diagnostics_service: DiagnosticsService | None = None,
    session_id: str | None = None,
    registry: SandboxBackendRegistry | None = None,
    environment_probe: HostEnvironmentProbe | None = None,
    execution_profile: EffectiveExecutionProfile | None = None,
    execution_profile_provider: ExecutionProfileProvider | None = None,
) -> SandboxExecutionRuntime:
    """Bind one runtime and resolve its workspace scope only when enabled."""

    return bind_sandbox_execution_runtime(
        base_exec_service=base_exec_service,
        settings=settings,
        registry=registry,
        environment_probe=environment_probe,
        diagnostics_service=diagnostics_service,
        session_id=session_id,
        execution_profile=execution_profile,
        execution_profile_provider=execution_profile_provider,
        prepare_workspace_scope=lambda: scope_policy(
            workspace_root=Path(workspace_root),
            writable_workspace=writable_workspace,
            execution_profile=execution_profile,
            execution_profile_provider=execution_profile_provider,
        ),
    )


def _record_sandbox_diagnostic(
    service: DiagnosticsService, session_id: str | None, diagnostic: SandboxDiagnostic
) -> None:
    service.record_drafts(
        (
            DiagnosticDraft(
                code=diagnostic.code,
                message=diagnostic.message,
                details={
                    "backend_id": diagnostic.backend_id,
                    "sandbox_state": "degraded",
                },
            ),
        ),
        phase="runtime",
        source="exec",
        session_id=session_id,
    )


class _ExecServiceBackend:
    """Adapt an injected ExecService to the common materialized backend shape."""

    def __init__(self, service: ExecService) -> None:
        self._service = service
        # Disabled containment still wraps live authority. Retain only the
        # capture capability the delegate explicitly admits; execute-only
        # adapters must continue to refuse managed output capture.
        capture_factory = getattr(service, "capture_executor", None)
        captured = capture_factory() if callable(capture_factory) else None
        self.execute_captured = None if captured is None else captured.execute

    def _uses_builtin_local_backend(self) -> bool:
        return (
            type(self._service) is ExecService
            and type(self._service._backend) is LocalExecBackend
        )

    async def __call__(
        self,
        request: ExecRequest,
        *,
        signal: object | None = None,
        on_update: ExecUpdateCallback | None = None,
    ):
        return await self._service.execute(
            request,
            signal=signal,
            on_update=on_update,
        )


async def _await_close_before_propagating_cancellation(
    task: asyncio.Task[None],
) -> None:
    cancellation: asyncio.CancelledError | None = None
    while True:
        try:
            await asyncio.shield(task)
            break
        except asyncio.CancelledError as exc:
            if task.cancelled():
                raise
            if cancellation is None:
                cancellation = exc
        except BaseException as exc:
            if cancellation is not None:
                raise cancellation from exc
            raise
    if cancellation is not None:
        raise cancellation


__all__ = ["SandboxExecutionRuntime", "bind_sandbox_execution_runtime"]
