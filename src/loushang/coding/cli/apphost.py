"""Exact, lazy CLI adapter for the installed Coding AppHost canary."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import TextIO

from loushang.harness.cli.apphost import (
    AppHostCanaryCliOperation as AppHostCanaryCliOperation,
)
from loushang.harness.cli.apphost import (
    AppHostCanaryCliResult as AppHostCanaryCliResult,
)
from loushang.harness.cli.apphost import (
    AppHostCanaryCliRunner as AppHostCanaryCliRunner,
)
from loushang.harness.cli.apphost import extract_apphost_argv as extract_apphost_argv
from loushang.harness.cli.apphost import run_apphost_canary_command
from loushang.harness.cli.parser import CliCommandUsageError


class AppHostCanaryCliUsageError(CliCommandUsageError):
    pass


async def run_coding_apphost_command(
    argv: Sequence[str],
    *,
    stdout: TextIO,
    stderr: TextIO,
    cwd: str | Path | None = None,
    canary_runner: AppHostCanaryCliRunner | None = None,
) -> int:
    """Parse one explicit canary operation before normal Coding bootstrap."""

    return await run_apphost_canary_command(
        argv, stdout=stdout, stderr=stderr, cwd=cwd,
        runner=canary_runner, installed_runner=_run_installed_canary,
        usage_error=AppHostCanaryCliUsageError, program="loushang apphost",
        product_label="Coding", failed="coding_apphost_canary_command_failed",
    )


async def _run_installed_canary(
    *,
    operation: AppHostCanaryCliOperation,
    cwd: Path,
) -> AppHostCanaryCliResult:
    # Importing the root Coding CLI must not construct or even import the G9
    # composition. The exact command is the sole lazy activation edge.
    from loushang.apphost.integrations._coding_explicit_canary import (
        CodingAppHostCanaryRequestV1,
        run_installed_coding_canary,
    )

    return await run_installed_coding_canary(
        CodingAppHostCanaryRequestV1(operation=operation, cwd=cwd)
    )


__all__ = [
    "AppHostCanaryCliResult",
    "AppHostCanaryCliRunner",
    "AppHostCanaryCliUsageError",
    "extract_apphost_argv",
    "run_coding_apphost_command",
]
