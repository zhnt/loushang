from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from loushang.harness.authorization import (
    EffectiveExecutionProfile,
    ExecutionProfileProvider,
)
from loushang.harness.authorization.execution_profile import WorkspaceExecutionSelection
from loushang.harness.diagnostics.service import DiagnosticsService
from loushang.harness.environment import HostEnvironmentProbe
from loushang.harness.permissions import PermissionProfileSnapshot
from loushang.harness.sandbox import (
    SandboxBackendRegistry,
    SandboxExecutionRuntime,
    SandboxSettings,
    bind_sandbox_execution_runtime,
)
from loushang.harness.sandbox.authorization import WorkspaceSandboxScopePolicy
from loushang.harness.sandbox.authorization import (
    host_execution_profile as coding_host_execution_profile,
)
from loushang.harness.sandbox.authorization import (
    workspace_execution_profile as coding_workspace_execution_profile,
)
from loushang.harness.workspace.exec import ExecService
from loushang.harness.workspace.git import git_workspace_access_roots


@dataclass(frozen=True, slots=True)
class CodingExecutionAuthority(WorkspaceExecutionSelection):
    """Live user selection within immutable Product and delegated ceilings."""

    workspace_root: Path
    workspace_profile: EffectiveExecutionProfile
    ceiling: EffectiveExecutionProfile
    permission_snapshot: Callable[[], PermissionProfileSnapshot]
    current_workspace_roots: Callable[[], tuple[Path, ...]] | None = None


@dataclass(frozen=True, slots=True)
class CodingSandboxScopePolicy(WorkspaceSandboxScopePolicy):
    """Derive one usable process scope from a Coding session workspace."""

    workspace_root: Path
    writable_workspace: bool = True
    _readable_roots: tuple[Path, ...] = field(init=False, repr=False)
    _writable_roots: tuple[Path, ...] = field(init=False, repr=False)
    execution_profile: EffectiveExecutionProfile | None = None
    execution_profile_provider: ExecutionProfileProvider | None = None

    _workspace_roots = staticmethod(git_workspace_access_roots)
    _product_label = "Coding"


def bind_coding_sandbox_runtime(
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
    """Bind Coding's workspace policy to the Product-neutral sandbox runtime."""

    return bind_sandbox_execution_runtime(
        base_exec_service=base_exec_service,
        settings=settings,
        registry=registry,
        environment_probe=environment_probe,
        diagnostics_service=diagnostics_service,
        session_id=session_id,
        execution_profile=execution_profile,
        prepare_workspace_scope=lambda: CodingSandboxScopePolicy(
            workspace_root=Path(workspace_root),
            writable_workspace=writable_workspace,
            execution_profile=execution_profile,
            execution_profile_provider=execution_profile_provider,
        ),
        execution_profile_provider=execution_profile_provider,
    )


__all__ = [
    "CodingSandboxScopePolicy",
    "CodingExecutionAuthority",
    "bind_coding_sandbox_runtime",
    "coding_workspace_execution_profile",
    "coding_host_execution_profile",
]
