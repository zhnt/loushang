"""One read-only Coding presentation of Plugin owner evidence."""

from __future__ import annotations

from collections.abc import Sequence
from functools import partial

from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.coding.plugin_manager.operation_guidance import (
    coding_desired_repair_command as coding_desired_repair_command,
)
from loushang.harness.cli.plugin_preview import run_plugin_support_status_command
from loushang.harness.plugin_management.current_preview import (
    plugin_package_revision_fingerprint as plugin_package_revision_fingerprint,
)
from loushang.harness.plugin_management.support_evidence import (
    project_plugin_support_evidence,
)

project_coding_plugin_support_status = partial(
    project_plugin_support_evidence,
    product_id=CODING_PRODUCT_ID,
    product_label="Coding",
    repair_command=coding_desired_repair_command,
)


def main(argv: Sequence[str] | None = None) -> int:
    from loushang.coding.plugin_manager.read_sdk import (
        open_coding_plugin_management_read_client,
    )

    return run_plugin_support_status_command(
        argv,
        program="loushang-coding-plugin-status",
        description="Read partial Plugin support stages from the fenced Coding Product.",
        default_composition="coding-standard",
        open_client=open_coding_plugin_management_read_client,
        correlation_id="coding:cli:plugin-status",
    )


__all__ = ["main", "project_coding_plugin_support_status"]
