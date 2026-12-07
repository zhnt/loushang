"""Opaque workspace leases carried by the technical multi-agent runtime."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import ClassVar, Literal, Protocol

from loushang.harness.workspace.exec import ExecService
from loushang.harness.workspace.git_handoff import (
    GitWorkspaceManager,
    GitWorkspaceRecord,
    _UuidFactory,
    require_git_workspace_directory,
)

from .types import AgentRef, require_agent_name

WorkspaceMode = Literal["inherit", "isolated"]


@dataclass(frozen=True, slots=True)
class WorkspaceLeaseRequest:
    """Product-neutral request derived from an admitted agent type."""

    agent_ref: AgentRef
    agent_type: str
    mode: WorkspaceMode

    def __post_init__(self) -> None:
        require_agent_name(self.agent_type, field_name="agent type")
        if self.mode not in {"inherit", "isolated"}:
            raise ValueError(f"invalid workspace mode: {self.mode}")


@dataclass(frozen=True, slots=True)
class WorkspaceLease:
    """Opaque identity plus a Product-interpreted execution reference."""

    workspace_ref: str
    execution_ref: str

    def __post_init__(self) -> None:
        if not self.workspace_ref.strip():
            raise ValueError("workspace_ref must be non-empty")
        if not self.execution_ref.strip():
            raise ValueError("workspace execution_ref must be non-empty")


@dataclass(frozen=True, slots=True)
class WorkspaceLeaseSnapshot:
    """Current Product observation without interpreting its change format."""

    workspace_ref: str | None
    artifact_refs: tuple[str, ...] = ()
    change_set_ref: str | None = None
    changed: bool = False
    retained: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "artifact_refs", tuple(self.artifact_refs))
        if type(self.changed) is not bool or type(self.retained) is not bool:
            raise TypeError("workspace changed and retained flags must be bools")
        if self.workspace_ref is not None and not self.workspace_ref.strip():
            raise ValueError("workspace_ref must be non-empty when provided")
        if any(not ref.strip() for ref in self.artifact_refs):
            raise ValueError("artifact_refs must contain non-empty values")
        if self.change_set_ref is not None and not self.change_set_ref.strip():
            raise ValueError("change_set_ref must be non-empty when provided")
        if self.retained and not self.changed:
            raise ValueError("an unchanged workspace cannot be retained")
        if self.changed and self.workspace_ref is None:
            raise ValueError("a changed workspace must keep a workspace_ref")
        if self.artifact_refs and self.workspace_ref is None:
            raise ValueError("workspace artifacts require a workspace_ref")


class WorkspaceLeasePort(Protocol):
    """Product implementation for acquire, inspect, and release."""

    async def acquire(self, request: WorkspaceLeaseRequest) -> WorkspaceLease: ...

    async def snapshot(self, lease: WorkspaceLease) -> WorkspaceLeaseSnapshot: ...

    async def release(self, lease: WorkspaceLease) -> WorkspaceLeaseSnapshot: ...


class GitWorktreeLeasePort(WorkspaceLeasePort):
    """Bind Git acquisition, capture and release to the same execution path."""

    _isolated_mode_error = "Git worktree leases require isolated mode"

    def __init__(self, create_manager: Callable[[], GitWorkspaceManager]) -> None:
        self._create_manager = create_manager
        self._manager_instance: GitWorkspaceManager | None = None

    @property
    def manager(self) -> GitWorkspaceManager:
        if self._manager_instance is None:
            self._manager_instance = self._create_manager()
        return self._manager_instance

    async def acquire(self, request: WorkspaceLeaseRequest) -> WorkspaceLease:
        if request.mode != "isolated":
            raise ValueError(self._isolated_mode_error)
        record = await self.manager.acquire(
            owner_ref=str(request.agent_ref),
            name_hint="-".join(request.agent_ref.path.parts),
        )
        return WorkspaceLease(
            workspace_ref=record.workspace_ref,
            execution_ref=record.path,
        )

    async def snapshot(self, lease: WorkspaceLease) -> WorkspaceLeaseSnapshot:
        self._require_execution_ref(lease)
        capture = await self.manager.capture(lease.workspace_ref)
        return WorkspaceLeaseSnapshot(
            workspace_ref=capture.record.workspace_ref,
            artifact_refs=capture.artifact_refs,
            changed=capture.changed,
            retained=capture.changed,
        )

    async def release(self, lease: WorkspaceLease) -> WorkspaceLeaseSnapshot:
        self._require_execution_ref(lease)
        record = await self.manager.release(lease.workspace_ref)
        if record.status == "discarded":
            return WorkspaceLeaseSnapshot(workspace_ref=None)
        changed = record.status in {
            "retained",
            "applied",
            "needs_inspection",
            "missing",
        }
        return WorkspaceLeaseSnapshot(
            workspace_ref=record.workspace_ref,
            artifact_refs=record.artifact_refs,
            changed=changed,
            retained=changed,
        )

    def _require_execution_ref(self, lease: WorkspaceLease) -> GitWorkspaceRecord:
        record = self.manager.get(lease.workspace_ref)
        if Path(record.path).resolve() != Path(lease.execution_ref).resolve():
            raise RuntimeError(
                f"workspace execution reference changed: {lease.workspace_ref}"
            )
        return record


class _ConfiguredGitWorktreeLeasePort(GitWorktreeLeasePort):
    """Admit the lease inputs now and open the persistent Git manager on use."""

    _default_state_root: ClassVar[Callable[[], Path]]

    def __init__(
        self,
        *,
        cwd: str | Path,
        exec_service: ExecService | None = None,
        lease_root: str | Path | None = None,
        state_root: str | Path | None = None,
        uuid_factory: _UuidFactory | None = None,
        timeout_seconds: float = 60.0,
    ) -> None:
        directory = require_git_workspace_directory(cwd)
        if timeout_seconds <= 0:
            raise ValueError("worktree timeout_seconds must be positive")
        super().__init__(partial(
            GitWorkspaceManager.for_workspace,
            cwd=directory,
            default_state_root=type(self)._default_state_root,
            state_root=state_root,
            managed_root=lease_root,
            exec_service=exec_service,
            uuid_factory=uuid_factory,
            timeout_seconds=timeout_seconds,
        ))


__all__ = [
    "GitWorktreeLeasePort",
    "WorkspaceLease",
    "WorkspaceLeasePort",
    "WorkspaceLeaseRequest",
    "WorkspaceLeaseSnapshot",
    "WorkspaceMode",
]
