"""Read-only Coding LSP catalog status and doctor commands."""

from __future__ import annotations

from collections.abc import Sequence
from functools import partial

from loushang.coding.composition.capabilities import (
    CODING_LSP_CAPABILITY,
    coding_capability_mount_mode,
)
from loushang.coding.lsp.discovery import bind_coding_lsp_discovery
from loushang.harness.cli.language_server import run_language_server_report
from loushang.harness.cli.parser import (
    CliCommandUsageError,
    extract_root_command,
)


class LspCliUsageError(CliCommandUsageError):
    pass


def extract_lsp_argv(argv: Sequence[str]) -> tuple[str, ...] | None:
    return extract_root_command(argv, "lsp")

run_coding_lsp_command = partial(
    run_language_server_report,
    usage_error=LspCliUsageError,
    read_mount_mode=coding_capability_mount_mode,
    bind_discovery=bind_coding_lsp_discovery,
    program="loushang lsp",
    description="Inspect Coding LSP configuration without starting a server.",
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
