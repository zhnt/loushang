"""Coding CLI entry point for retained Git workspaces."""

from __future__ import annotations

from functools import partial

from loushang.coding.workspace.worktree import create_coding_git_workspace_manager
from loushang.harness.cli.git_workspaces import (
    WorkspaceOutputFormat as WorkspaceOutputFormat,
)
from loushang.harness.cli.git_workspaces import (
    run_git_workspace_command,
)
from loushang.harness.cli.parser import CliCommandUsageError


class WorkspaceCliUsageError(CliCommandUsageError):
    pass


run_coding_workspace_command = partial(
    run_git_workspace_command,
    usage_error=WorkspaceCliUsageError,
    manager_factory=create_coding_git_workspace_manager,
    program="loushang workspace",
    description="Review and explicitly hand off retained Coding workspaces.",
)


__all__ = [
    "WorkspaceCliUsageError",
    "run_coding_workspace_command",
]
