"""Bind the installed Package and legacy Plugin owners to management routes."""

from __future__ import annotations

from functools import partial

from loushang.harness.cli.plugin_management import (
    PluginManagementCliProfile,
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
    CodingPluginManagementCliError,
)
from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
    build_coding_plugin_management_application,
)
from loushang.harness.session.plugin_lifecycle._coding_owner_generations import (
    _MANAGEMENT_STARTUP,
)

CODING_CLI_MANAGEMENT_ACTOR_ID = "coding:cli"
CODING_CLI_MANAGEMENT_POLICY_REVISION = "coding-plugin-management-cli-v1"

_coding_cli_profile = partial(
    PluginManagementCliProfile,
    product_id="coding",
    installation_scope="workspace",
    actor_id=CODING_CLI_MANAGEMENT_ACTOR_ID,
    policy_revision=CODING_CLI_MANAGEMENT_POLICY_REVISION,
)

CODING_WORKSPACE_PLUGIN_MANAGEMENT = WorkspacePluginManagementCli(
    resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
    matches_layout=matches_coding_workspace_layout,
    make_source=lambda layout, workspace, settings: CodingConfiguredPluginSourceProjection(
        settings_manager=settings, scope_id=layout.scope_id, workspace_root=workspace,
    ),
    make_profile=lambda layout: _coding_cli_profile(scope_id=layout.scope_id),
    fenced_product_exists=coding_fenced_product_exists,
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
