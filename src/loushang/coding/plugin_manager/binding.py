"""Coding Product binding for transport-neutral Plugin management CLI ports."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, cast, runtime_checkable

from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.coding.package.epoch_layout import coding_fenced_product_exists
from loushang.coding.package.management_binding import (
    CODING_CLI_MANAGEMENT_ACTOR_ID,
    CODING_CLI_MANAGEMENT_POLICY_REVISION,
    build_coding_fenced_product_management_cli_ports,
)
from loushang.coding.plugin_manager.enablement_compatibility import (
    bind_coding_plugin_enablement_compatibility,
)
from loushang.coding.plugin_manager.lifecycle import (
    _CODING_PLUGIN_RUNTIME_BOOT_ID,
    CodingPluginLifecycleStateLayout,
    _assemble_legacy_plugin_management,
    build_coding_plugin_management_application,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.cli.plugin_management import (
    PluginManagementCliBinding,
    PluginManagementCliProfile,
    WorkspacePluginManagementCli,
)
from loushang.harness.cli.plugin_management import (
    _observe_management_workspace as _capture_workspace_identity,
)
from loushang.harness.plugin_management import (
    PluginManagementApplicationPorts,
    PluginSourceProjectionSourcePort,
)
from loushang.harness.plugin_management.configured_sources import (
    ConfiguredPluginSourceProjection,
)


class CodingPluginManagementCliError(RuntimeError):
    """Stable Product failure while projecting configured Plugin Sources."""

    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code


@runtime_checkable
class CodingConfiguredPluginSourceSettingsPort(Protocol):
    """Coding settings owner used only to capture the current Source list."""

    def get_settings(self) -> object: ...


@dataclass(frozen=True, slots=True)
class CodingConfiguredPluginSourceProjection(ConfiguredPluginSourceProjection):
    settings_manager: object | None
    scope_id: str
    workspace_root: Path

    _product_id = CODING_PRODUCT_ID
    _installation_scope = "workspace"
    _owner_revision_namespace = "coding-settings"
    _settings_port = CodingConfiguredPluginSourceSettingsPort
    @staticmethod
    def _source_error(message: str, reason: str) -> CodingPluginManagementCliError:
        return CodingPluginManagementCliError(message, code=f"coding_plugin_{reason}")


def _bind_legacy_commands(
    layout: CodingPluginLifecycleStateLayout,
    source: PluginSourceProjectionSourcePort,
    finish: Callable[[PluginManagementApplicationPorts], PluginManagementCliBinding],
) -> PluginManagementCliBinding:
    return cast(PluginManagementCliBinding, _assemble_legacy_plugin_management(
        layout, startup_id=_CODING_PLUGIN_RUNTIME_BOOT_ID,
        mode="commands", source=source, finish_ports=finish,
    ))


def _bind_legacy_compatibility(
    layout: CodingPluginLifecycleStateLayout, settings_manager: object | None,
) -> Callable[[], None] | None:
    compatibility = bind_coding_plugin_enablement_compatibility(layout, settings_manager)
    return None if compatibility is None else compatibility.reconcile


def _management_profile(
    layout: CodingPluginLifecycleStateLayout,
) -> PluginManagementCliProfile:
    return PluginManagementCliProfile(
        product_id=CODING_PRODUCT_ID,
        installation_scope="workspace",
        scope_id=layout.scope_id,
        actor_id=CODING_CLI_MANAGEMENT_ACTOR_ID,
        policy_revision=CODING_CLI_MANAGEMENT_POLICY_REVISION,
    )


_WORKSPACE_MANAGEMENT = WorkspacePluginManagementCli(
    resolve_layout=lambda workspace: resolve_coding_plugin_lifecycle_state_layout(workspace),
    make_source=lambda layout, workspace, settings: CodingConfiguredPluginSourceProjection(
        settings_manager=settings, scope_id=layout.scope_id, workspace_root=workspace,
    ),
    make_profile=_management_profile,
    fenced_product_exists=lambda layout: coding_fenced_product_exists(layout),
    open_fenced=lambda layout, guard: build_coding_fenced_product_management_cli_ports(
        layout, workspace_guard=guard,
    ),
    open_legacy_read=lambda layout, source: build_coding_plugin_management_application(
        layout, source=source, read_only=True,
    ),
    bind_legacy_commands=_bind_legacy_commands,
    bind_legacy_compatibility=_bind_legacy_compatibility,
    workspace_changed=lambda: CodingPluginManagementCliError(
        "Coding management workspace changed", code="coding_management_workspace_changed",
    ),
    observe_workspace=lambda workspace: _capture_workspace_identity(workspace),
)


def build_coding_plugin_management_cli_binding(
    cwd: str | Path,
    settings_manager: object | None,
) -> PluginManagementCliBinding:
    return _WORKSPACE_MANAGEMENT.bind(cwd, settings_manager, read_only=False)


def build_coding_plugin_management_cli_read_binding(
    cwd: str | Path,
    settings_manager: object | None,
    *,
    workspace_identity: tuple[int, int] | None = None,
) -> PluginManagementCliBinding:
    """Bind CLI listing without startup recovery or compatibility publication."""

    return _WORKSPACE_MANAGEMENT.bind(
        cwd, settings_manager, read_only=True, expected_workspace_identity=workspace_identity,
    )


__all__ = [
    "CodingConfiguredPluginSourceProjection",
    "CodingConfiguredPluginSourceSettingsPort",
    "CodingPluginManagementCliError",
    "build_coding_plugin_management_cli_binding",
    "build_coding_plugin_management_cli_read_binding",
]
