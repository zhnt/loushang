"""One read-only Coding presentation of Plugin owner evidence."""

from __future__ import annotations

from collections.abc import Sequence

from loushang.coding.plugin_manager.read_sdk import (
    open_coding_plugin_management_read_client,
)
from loushang.coding.plugin_manager.read_sdk import (
    project_coding_plugin_support_status as project_coding_plugin_support_status,
)
from loushang.harness.cli.plugin_preview import run_plugin_support_status_command
from loushang.harness.plugin_management.current_preview import (
    plugin_package_revision_fingerprint as plugin_package_revision_fingerprint,
)


def main(argv: Sequence[str] | None = None) -> int:
    return run_plugin_support_status_command(
        argv,
        program="loushang-coding-plugin-status",
        description="Read partial Plugin support stages from the fenced Coding Product.",
        default_composition="coding-standard",
        open_client=open_coding_plugin_management_read_client,
        correlation_id="coding:cli:plugin-status",
    )


__all__ = ["main", "project_coding_plugin_support_status"]
