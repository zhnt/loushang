"""One read-only Coding presentation of Plugin owner evidence."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.coding.plugin_manager.operation_guidance import (
    coding_desired_repair_command as coding_desired_repair_command,
)
from loushang.harness.cli.plugin_preview import run_plugin_support_status_command
from loushang.harness.plugin_management.current_preview import (
    plugin_package_revision_fingerprint as plugin_package_revision_fingerprint,
)
from loushang.harness.plugin_management.records import (
    PluginInstallationKeyV1 as PluginInstallationKeyV1,
)
from loushang.harness.plugin_management.records import (
    PluginPackageRevisionRefV1 as PluginPackageRevisionRefV1,
)
from loushang.harness.plugin_management.support_evidence import (
    project_plugin_support_evidence,
)
from loushang.harness.resources.plugins.selection import (
    PluginInstanceRevisionRef as PluginInstanceRevisionRef,
)


def project_coding_plugin_support_status(
    management: dict[str, object],
    preview: dict[str, object],
    *,
    correlation_id: str,
) -> dict[str, object]:
    """Join existing owner reads without claiming a live Session consumer."""

    return project_plugin_support_evidence(
        management,
        preview,
        correlation_id=correlation_id,
        product_id=CODING_PRODUCT_ID,
        product_label="Coding",
        repair_command=coding_desired_repair_command,
    )


def _read_workspace_support_status(workspace: Path, composition_set: str) -> dict[str, object]:
    from loushang.coding.plugin_manager.read_sdk import (
        open_coding_plugin_management_read_client,
    )

    return open_coding_plugin_management_read_client(workspace).support_status(
        correlation_id="coding:cli:plugin-status",
        composition_set_id=composition_set,
    )


def main(argv: Sequence[str] | None = None) -> int:
    return run_plugin_support_status_command(
        argv,
        program="loushang-coding-plugin-status",
        description="Read partial Plugin support stages from the fenced Coding Product.",
        default_composition="coding-standard",
        read_status=_read_workspace_support_status,
    )


__all__ = ["main", "project_coding_plugin_support_status"]
