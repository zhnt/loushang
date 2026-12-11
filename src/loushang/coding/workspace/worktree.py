"""Coding adapter for persistent Harness Git workspace handoff."""

from __future__ import annotations

from functools import partial
from pathlib import Path

from loushang.harness.multiagent.workspace import _ConfiguredGitWorktreeLeasePort
from loushang.harness.workspace.git_handoff import (
    GitWorkspaceManager,
    default_git_workspace_state_root,
)


def default_coding_workspace_state_root() -> Path:
    """Return Coding's durable Product state root outside project worktrees."""

    return default_git_workspace_state_root("coding")


create_coding_git_workspace_manager = partial(
    GitWorkspaceManager.for_workspace, default_coding_workspace_state_root,
)


class CodingGitWorktreeLeasePort(_ConfiguredGitWorktreeLeasePort):
    """Bind isolated Git leases to Coding's existing state layout."""

    _isolated_mode_error = "Coding worktree leases require isolated mode"
    _open_manager = staticmethod(create_coding_git_workspace_manager)


__all__ = [
    "CodingGitWorktreeLeasePort",
    "create_coding_git_workspace_manager",
    "default_coding_workspace_state_root",
]
