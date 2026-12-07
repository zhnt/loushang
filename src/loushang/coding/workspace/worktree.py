"""Coding adapter for persistent Harness Git workspace handoff."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from loushang.harness.multiagent.workspace import _ConfiguredGitWorktreeLeasePort
from loushang.harness.workspace.exec import ExecService
from loushang.harness.workspace.git_handoff import (
    GitWorkspaceManager,
    default_git_workspace_state_root,
)

_UuidFactory = Callable[[], str]


def default_coding_workspace_state_root() -> Path:
    """Return Coding's durable Product state root outside project worktrees."""

    return default_git_workspace_state_root("coding")


def create_coding_git_workspace_manager(
    *,
    cwd: str | Path,
    exec_service: ExecService | None = None,
    state_root: str | Path | None = None,
    managed_root: str | Path | None = None,
    uuid_factory: _UuidFactory | None = None,
    timeout_seconds: float = 60.0,
) -> GitWorkspaceManager:
    return GitWorkspaceManager.for_workspace(
        cwd=cwd, default_state_root=default_coding_workspace_state_root,
        state_root=state_root, managed_root=managed_root, exec_service=exec_service,
        uuid_factory=uuid_factory, timeout_seconds=timeout_seconds,
    )


class CodingGitWorktreeLeasePort(_ConfiguredGitWorktreeLeasePort):
    """Bind isolated Git leases to Coding's existing state layout."""

    _isolated_mode_error = "Coding worktree leases require isolated mode"
    _default_state_root = staticmethod(lambda: default_coding_workspace_state_root())


__all__ = [
    "CodingGitWorktreeLeasePort",
    "create_coding_git_workspace_manager",
    "default_coding_workspace_state_root",
]
