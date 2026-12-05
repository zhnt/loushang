"""Coding Product binding for transport-neutral Plugin management CLI ports."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import Protocol, cast, runtime_checkable

from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.coding.package.epoch_layout import coding_fenced_product_exists
from loushang.coding.package.management_binding import (
    _coding_cli_profile,
    _ProductCliOwner,
)
from loushang.coding.plugin_manager.enablement_compatibility import (
    bind_coding_plugin_enablement_compatibility,
)
from loushang.coding.plugin_manager.lifecycle import (
    _MANAGEMENT_STARTUP,
    CodingPluginLifecycleStateLayout,
    build_coding_plugin_management_application,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.cli.plugin_management import (
    PluginManagementCliBinding,
    WorkspacePluginManagementCli,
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
    return cast(PluginManagementCliBinding, _MANAGEMENT_STARTUP.assemble(
        layout, source=source, finish_ports=finish,
    ))


def _bind_legacy_compatibility(
    layout: CodingPluginLifecycleStateLayout, settings_manager: object | None,
) -> Callable[[], None] | None:
    compatibility = bind_coding_plugin_enablement_compatibility(layout, settings_manager)
    return None if compatibility is None else compatibility.reconcile


_WORKSPACE_MANAGEMENT = WorkspacePluginManagementCli(
    resolve_layout=lambda workspace: resolve_coding_plugin_lifecycle_state_layout(workspace),
    make_source=lambda layout, workspace, settings: CodingConfiguredPluginSourceProjection(
        settings_manager=settings, scope_id=layout.scope_id, workspace_root=workspace,
    ),
    make_profile=lambda layout: _coding_cli_profile(scope_id=layout.scope_id),
    fenced_product_exists=lambda layout: coding_fenced_product_exists(layout),
    bind_fenced_owner=_ProductCliOwner,
    open_legacy_read=lambda layout, source: build_coding_plugin_management_application(
        layout, source=source, read_only=True,
    ),
    bind_legacy_commands=_bind_legacy_commands,
    bind_legacy_compatibility=_bind_legacy_compatibility,
    workspace_changed=lambda: CodingPluginManagementCliError(
        "Coding management workspace changed", code="coding_management_workspace_changed",
    ),
)

repair_coding_plugin_desired_cli = partial(
    _WORKSPACE_MANAGEMENT.repair_desired,
    correlation_id="cli:repair-plugin-desired-operation",
    not_fenced="coding_product_not_fenced",
    workspace_changed="coding_management_workspace_changed",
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
