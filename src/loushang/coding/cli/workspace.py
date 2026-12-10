"""Coding CLI entry point for retained Git workspaces."""

from __future__ import annotations

from collections.abc import Sequence
from functools import partial

from loushang.coding.workspace.worktree import create_coding_git_workspace_manager
from loushang.harness.cli.git_workspaces import (
    WorkspaceOutputFormat as WorkspaceOutputFormat,
)
from loushang.harness.cli.git_workspaces import (
    run_git_workspace_command,
)
from loushang.harness.cli.parser import (
    CliCommandUsageError,
    extract_root_command,
)


class WorkspaceCliUsageError(CliCommandUsageError):
    pass


def extract_workspace_argv(argv: Sequence[str]) -> tuple[str, ...] | None:
    return extract_root_command(argv, "workspace")

run_coding_workspace_command = partial(
    run_git_workspace_command,
    usage_error=WorkspaceCliUsageError,
    manager_factory=create_coding_git_workspace_manager,
    program="loushang workspace",
    description="Review and explicitly hand off retained Coding workspaces.",
)


__all__ = [
    "WorkspaceCliUsageError",
    "extract_workspace_argv",
    "run_coding_workspace_command",
]
