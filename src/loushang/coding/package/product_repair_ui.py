"""Explicit local TUI actions over the Coding Product Package repair owner."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from loushang.harness.cli.package_lifecycle import (
    execute_package_repair_terminal_command,
)
from loushang.harness.host.types import HostActionResult

from .product_repair import (
    CodingPackageRepairClientV1,
    CodingPackageRepairResultV1,
    open_coding_package_repair_client,
)


def execute_coding_package_repair_ui_command(
    workspace: str | Path,
    text: str,
    *,
    open_client: Callable[[str | Path], CodingPackageRepairClientV1] = (
        open_coding_package_repair_client
    ),
) -> HostActionResult:
    return execute_package_repair_terminal_command(
        text,
        perform=lambda action, operation_id: open_client(workspace).perform(action, operation_id),
        result_type=CodingPackageRepairResultV1,
    )


__all__ = ["execute_coding_package_repair_ui_command"]
