"""Coding CLI entry point for retained Git workspaces."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import TextIO

from loushang.coding.workspace.worktree import create_coding_git_workspace_manager
from loushang.harness.cli.git_workspaces import (
    GitWorkspaceManagerFactory as ManagerFactory,
)
from loushang.harness.cli.git_workspaces import (
    WorkspaceOutputFormat as WorkspaceOutputFormat,
)
from loushang.harness.cli.git_workspaces import (
    run_git_workspace_command,
)
from loushang.harness.cli.parser import (
    CliCommandUsageError,
    RaisingArgumentParser,
    extract_root_command,
)


class WorkspaceCliUsageError(CliCommandUsageError):
    pass


class _NoExitParser(RaisingArgumentParser):
    usage_error_type = WorkspaceCliUsageError


def extract_workspace_argv(argv: Sequence[str]) -> tuple[str, ...] | None:
    return extract_root_command(argv, "workspace")


async def run_coding_workspace_command(
    argv: Sequence[str],
    *,
    stdin: TextIO,
    stdout: TextIO,
    stderr: TextIO,
    cwd: str | Path | None = None,
    manager_factory: ManagerFactory = create_coding_git_workspace_manager,
) -> int:
    return await run_git_workspace_command(
        argv,
        stdin=stdin,
        stdout=stdout,
        stderr=stderr,
        cwd=cwd,
        manager_factory=manager_factory,
        parser=_NoExitParser(
            prog="loushang workspace",
            add_help=False,
            description="Review and explicitly hand off retained Coding workspaces.",
        ),
    )


__all__ = [
    "WorkspaceCliUsageError",
    "extract_workspace_argv",
    "run_coding_workspace_command",
]
