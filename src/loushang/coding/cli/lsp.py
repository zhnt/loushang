"""Read-only Coding LSP catalog status and doctor commands."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, TextIO

from loushang.coding.composition.capabilities import (
    CODING_LSP_CAPABILITY,
    coding_capability_mount_mode,
)
from loushang.coding.lsp.discovery import (
    coding_lsp_config_paths,
    default_lsp_environment,
    discover_lsp_catalog,
)
from loushang.harness.cli.language_server import run_language_server_report
from loushang.harness.cli.parser import (
    CliCommandUsageError,
    RaisingArgumentParser,
    extract_root_command,
)


class LspCliUsageError(CliCommandUsageError):
    pass


class _NoExitParser(RaisingArgumentParser):
    usage_error_type = LspCliUsageError


def extract_lsp_argv(argv: Sequence[str]) -> tuple[str, ...] | None:
    return extract_root_command(argv, "lsp")


async def run_coding_lsp_command(
    argv: Sequence[str],
    *,
    stdin: TextIO,
    stdout: TextIO,
    stderr: TextIO,
    cwd: str | Path | None = None,
    services: Any | None = None,
    build_services: Callable[[Path], Any],
) -> int:
    """Inspect Product configuration without constructing a session or process."""

    del stdin
    return run_language_server_report(
        argv, stdout=stdout, stderr=stderr, cwd=cwd, services=services,
        build_services=build_services,
        read_mount_mode=coding_capability_mount_mode,
        config_paths=lambda settings, root: coding_lsp_config_paths(settings, workspace_root=root),
        discover=discover_lsp_catalog,
        default_environment=default_lsp_environment,
        parser=_NoExitParser(
            prog="loushang lsp", add_help=False,
            description="Inspect Coding LSP configuration without starting a server.",
        ),
        capability=CODING_LSP_CAPABILITY,
        missing_message=(
            "Doctor: no language server is available; install a Product "
            "default or configure .loushang/lsp.json.\n"
        ),
    )


__all__ = [
    "LspCliUsageError",
    "extract_lsp_argv",
    "run_coding_lsp_command",
]
