"""Coding Product binding for transport-neutral Plugin management CLI ports."""

from __future__ import annotations

from loushang.coding.package.management_binding import (
    _coding_cli_profile,
)
from loushang.harness.cli.plugin_management import (
    WorkspacePluginManagementCli,
)
from loushang.harness.package_product._coding_package_layout import (
    coding_fenced_product_exists,
    matches_coding_workspace_layout,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product._coding_plugin_enablement import (
    bind_coding_plugin_enablement_compatibility,
)
from loushang.harness.package_product._coding_product_state import (
    CodingFencedProductManagementApplication,
)
from loushang.harness.plugin_management.configured_sources import (
    CodingConfiguredPluginSourceProjection,
    CodingConfiguredPluginSourceSettingsPort,
    CodingPluginManagementCliError,
)
from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
    build_coding_plugin_management_application,
)
from loushang.harness.session.plugin_lifecycle._coding_owner_generations import (
    _MANAGEMENT_STARTUP,
)

CODING_WORKSPACE_PLUGIN_MANAGEMENT = WorkspacePluginManagementCli(
    resolve_layout=lambda workspace: resolve_coding_plugin_lifecycle_state_layout(workspace),
    matches_layout=matches_coding_workspace_layout,
    make_source=lambda layout, workspace, settings: CodingConfiguredPluginSourceProjection(
        settings_manager=settings, scope_id=layout.scope_id, workspace_root=workspace,
    ),
    make_profile=lambda layout: _coding_cli_profile(scope_id=layout.scope_id),
    fenced_product_exists=lambda layout: coding_fenced_product_exists(layout),
    bind_fenced_owner=CodingFencedProductManagementApplication,
    open_legacy_read=lambda layout, source: build_coding_plugin_management_application(
        layout, source=source, read_only=True,
    ),
    bind_legacy_commands=_MANAGEMENT_STARTUP.finish_command_binding,
    bind_legacy_compatibility=lambda layout, settings: bind_coding_plugin_enablement_compatibility(
        layout, settings,
    ),
    workspace_changed=lambda: CodingPluginManagementCliError(
        "Coding management workspace changed", code="coding_management_workspace_changed",
    ),
    repair_not_fenced="coding_product_not_fenced",
)


__all__ = [
    "CodingConfiguredPluginSourceProjection",
    "CodingConfiguredPluginSourceSettingsPort",
    "CodingPluginManagementCliError",
]
