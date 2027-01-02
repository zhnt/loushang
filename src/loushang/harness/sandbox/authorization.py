from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import ClassVar

from loushang.harness.authorization import (
    EffectiveExecutionProfile,
    ExecutionProfileProvider,
    constrain_execution_profile,
    select_execution_profile,
)
from loushang.harness.authorization.execution_profile import execution_path_is_covered
from loushang.harness.workspace.exec import ExecRequest
from loushang.harness.workspace.git import (
    attached_process_read_roots,
    git_workspace_access_roots,
)
from loushang.hosting.filesystem import host_filesystem_roots

from .types import SandboxScopeRequest, SandboxSettings


def _workspace_directory(workspace_root: str | Path) -> Path:
    root = Path(workspace_root).expanduser().resolve(strict=False)
    if not root.is_dir():
        raise NotADirectoryError(20, "Not a directory", str(root))
    return root


def workspace_execution_profile(
    workspace_root: str | Path, *, writable: bool,
) -> EffectiveExecutionProfile:
    """Include the workspace and Git metadata readable by its process scope."""
    root = _workspace_directory(workspace_root)
    readable, writable_roots = git_workspace_access_roots(root, writable=writable)
    return EffectiveExecutionProfile(readable, writable_roots, network="allowed")


def host_execution_profile(workspace_root: Path, *, writable: bool) -> EffectiveExecutionProfile:
    """Use the native host roots under an explicitly admitted Product ceiling."""
    roots = host_filesystem_roots(workspace_root)
    return EffectiveExecutionProfile(roots, roots if writable else (), network="allowed")


def select_session_workspace_profiles(
    root: Path,
    settings: SandboxSettings,
    *,
    writable: bool,
    allow_host_access: bool,
    attached_roots: tuple[Path, ...] | None,
    private_roots: tuple[Path, ...],
) -> tuple[EffectiveExecutionProfile, EffectiveExecutionProfile, SandboxSettings]:
    """Return the workspace profile, immutable ceiling and enforcing settings."""
    if attached_roots is not None:
        profile = EffectiveExecutionProfile(
            attached_process_read_roots(attached_roots), attached_roots if writable else (), private_roots,
        )
        if attached_roots:
            settings = replace(settings, enabled=True, requirement="required")
        return profile, profile, settings
    profile = (
        workspace_execution_profile(root, writable=writable)
        if root.is_dir()
        else EffectiveExecutionProfile((root,), (root,) if writable else ())
    )
    if allow_host_access and settings.requirement != "required":
        return profile, host_execution_profile(root, writable=writable), settings
    return profile, profile, settings


@dataclass(frozen=True, init=False, repr=False, eq=False)
class WorkspaceSandboxScopePolicy:
    """Turn a Product's workspace roots into a bounded process scope."""

    __slots__ = ()
    workspace_root: Path
    writable_workspace: bool = True
    _readable_roots: tuple[Path, ...] = field(init=False, repr=False)
    _writable_roots: tuple[Path, ...] = field(init=False, repr=False)
    execution_profile: EffectiveExecutionProfile | None = None
    execution_profile_provider: ExecutionProfileProvider | None = None
    _product_label: ClassVar[str]

    @staticmethod
    def _workspace_roots(
        workspace_root: Path, writable: bool
    ) -> tuple[tuple[Path, ...], tuple[Path, ...]]:
        raise NotImplementedError

    def __post_init__(self) -> None:
        if type(self.writable_workspace) is not bool:
            raise TypeError("writable_workspace must be a bool")
        root = _workspace_directory(self.workspace_root)
        object.__setattr__(self, "workspace_root", root)
        readable, writable = self._workspace_roots(root, self.writable_workspace)
        object.__setattr__(self, "_readable_roots", readable)
        object.__setattr__(self, "_writable_roots", writable)
        workspace_profile = EffectiveExecutionProfile(
            readable_roots=readable, writable_roots=writable
        )
        ceiling = self.execution_profile or workspace_profile
        if not isinstance(ceiling, EffectiveExecutionProfile):
            raise TypeError("execution profile must be an EffectiveExecutionProfile")
        if self.execution_profile_provider is None:
            ceiling = constrain_execution_profile(workspace_profile, ceiling)
        object.__setattr__(self, "execution_profile", ceiling)

    def __call__(self, request: ExecRequest) -> SandboxScopeRequest:
        return authorize_workspace_sandbox_scope(
            request,
            workspace_root=self.workspace_root,
            execution_profile=self.execution_profile,
            execution_profile_provider=self.execution_profile_provider,
            product_label=self._product_label,
        )


def sandbox_scope_request_from_profile(
    profile: EffectiveExecutionProfile,
    *,
    cwd: str | Path,
) -> SandboxScopeRequest:
    """Project authorized execution authority into an enforcing sandbox scope."""

    return SandboxScopeRequest(
        cwd=Path(cwd),
        readable_roots=profile.readable_roots,
        writable_roots=profile.writable_roots,
        denied_roots=profile.denied_roots,
        network=profile.network,
    )


def authorize_workspace_sandbox_scope(
    request: ExecRequest,
    *,
    workspace_root: Path,
    execution_profile: EffectiveExecutionProfile | None,
    execution_profile_provider: ExecutionProfileProvider | None,
    product_label: str,
) -> SandboxScopeRequest:
    """Select current execution authority and project the requested process scope."""
    if request.cwd is None:
        raise ValueError(f"{product_label} sandbox requires a materialized working directory")
    cwd = Path(request.cwd).expanduser().resolve(strict=False)
    assert execution_profile is not None
    selected = select_execution_profile(execution_profile, execution_profile_provider)
    if (
        not execution_path_is_covered(cwd, selected.readable_roots)
        or execution_path_is_covered(cwd, selected.denied_roots)
        or (execution_profile_provider is None and not cwd.is_relative_to(workspace_root))
    ):
        raise PermissionError(
            f"process cwd is outside the {product_label} sandbox workspace: {cwd}"
        )
    requested_profile = request.execution_profile
    if requested_profile is not None and not isinstance(
        requested_profile, EffectiveExecutionProfile
    ):
        raise TypeError("execution profile must be an EffectiveExecutionProfile")
    return sandbox_scope_request_from_profile(
        constrain_execution_profile(selected, requested_profile or selected), cwd=cwd
    )


__all__ = ["sandbox_scope_request_from_profile"]
