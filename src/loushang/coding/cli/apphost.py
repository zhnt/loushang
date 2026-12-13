"""Exact, lazy CLI adapter for the installed Coding AppHost canary."""

from __future__ import annotations

from functools import partial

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


def _load_installed_canary() -> AppHostCanaryCliRunner:
    from loushang.apphost.integrations._coding_explicit_canary import (
        run_installed_canary_operation,
    )

    return run_installed_canary_operation


run_coding_apphost_command = partial(
    run_apphost_canary_command,
    load_installed_runner=_load_installed_canary,
    usage_error=AppHostCanaryCliUsageError,
    program="loushang apphost",
    product_label="Coding",
    failed="coding_apphost_canary_command_failed",
)


__all__ = [
    "AppHostCanaryCliResult",
    "AppHostCanaryCliRunner",
    "AppHostCanaryCliUsageError",
    "extract_apphost_argv",
    "run_coding_apphost_command",
]
