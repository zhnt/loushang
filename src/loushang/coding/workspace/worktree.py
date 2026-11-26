"""Coding adapter for persistent Harness Git workspace handoff."""

from __future__ import annotations

import os
from collections.abc import Callable
from functools import partial
from pathlib import Path

from loushang.harness.multiagent.workspace import GitWorktreeLeasePort
from loushang.harness.workspace.exec import ExecService
from loushang.harness.workspace.git_handoff import GitWorkspaceManager

_UuidFactory = Callable[[], str]


def default_coding_workspace_state_root() -> Path:
    """Return Coding's durable Product state root outside project worktrees."""

    configured = os.environ.get("XDG_STATE_HOME")
    base = (
        Path(configured).expanduser()
        if configured
        else Path.home() / ".local" / "state"
    )
    return (base / "loushang" / "coding" / "git-workspaces").resolve()


def create_coding_git_workspace_manager(
    *,
    cwd: str | Path,
    exec_service: ExecService | None = None,
    state_root: str | Path | None = None,
    managed_root: str | Path | None = None,
    uuid_factory: _UuidFactory | None = None,
    timeout_seconds: float = 60.0,
) -> GitWorkspaceManager:
    root = (
        Path(state_root).expanduser().resolve()
        if state_root is not None
        else default_coding_workspace_state_root()
    )
    checkouts = (
        Path(managed_root).expanduser().resolve()
        if managed_root is not None
        else root / "checkouts"
    )
    return GitWorkspaceManager(
        cwd=cwd,
        state_root=root,
        managed_root=checkouts,
        exec_service=exec_service,
        uuid_factory=uuid_factory,
        timeout_seconds=timeout_seconds,
    )


class CodingGitWorktreeLeasePort(GitWorktreeLeasePort):
    """Bind isolated Git leases to Coding's existing state layout."""

    _isolated_mode_error = "Coding worktree leases require isolated mode"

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
        resolved_cwd = Path(cwd).expanduser().resolve()
        if not resolved_cwd.is_dir():
            raise NotADirectoryError(20, "Not a directory", str(resolved_cwd))
        if timeout_seconds <= 0:
            raise ValueError("worktree timeout_seconds must be positive")
        super().__init__(
            partial(
                create_coding_git_workspace_manager,
                cwd=resolved_cwd,
                exec_service=exec_service,
                state_root=state_root,
                managed_root=lease_root,
                uuid_factory=uuid_factory,
                timeout_seconds=timeout_seconds,
            )
        )

__all__ = [
    "CodingGitWorktreeLeasePort",
    "create_coding_git_workspace_manager",
    "default_coding_workspace_state_root",
]
