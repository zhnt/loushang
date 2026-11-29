"""Coding Product binding for transport-neutral Plugin management CLI ports."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import Protocol, runtime_checkable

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
    _hold_process_startup_lease,
    _release_process_startup_lease,
    build_coding_plugin_management_application,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.cli.plugin_management import (
    PluginManagementCliBinding,
    PluginManagementCliProfile,
    bind_plugin_management_cli_commands,
    bind_plugin_management_cli_read,
)
from loushang.harness.package_product._legacy_runtime import (
    claim_legacy_process_startup,
)
from loushang.harness.plugin_management import (
    PluginManagementApplicationPorts,
)
from loushang.harness.plugin_management.configured_sources import (
    ConfiguredPluginSourceProjection,
)
from loushang.harness.workspace.paths import (
    assert_workspace_directory_identity,
    read_workspace_directory_identity,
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


@dataclass(frozen=True, slots=True)
class _FencedManagementOwner:
    layout: CodingPluginLifecycleStateLayout
    source: CodingConfiguredPluginSourceProjection
    workspace_identity: tuple[int, int] | None

    def open_fenced_ports(self) -> PluginManagementApplicationPorts:
        return build_coding_fenced_product_management_cli_ports(
            self.layout,
            workspace_guard=lambda: _assert_workspace_identity(
                self.source.workspace_root, self.workspace_identity
            ),
        )


@dataclass(frozen=True, slots=True)
class _CodingManagementReadOwner(_FencedManagementOwner):
    def _check_captured_workspace(self) -> None:
        if self.workspace_identity is not None:
            _assert_workspace_identity(self.source.workspace_root, self.workspace_identity)

    def fenced_product_exists(self) -> bool:
        self._check_captured_workspace()
        return coding_fenced_product_exists(self.layout)

    def legacy_state_exists(self) -> bool:
        self._check_captured_workspace()
        try:
            self.layout.root.lstat()
        except FileNotFoundError:
            return False
        return True

    def open_legacy_read_ports(self) -> PluginManagementApplicationPorts:
        self._check_captured_workspace()
        return build_coding_plugin_management_application(
            self.layout, source=self.source, read_only=True
        )


@dataclass(frozen=True, slots=True)
class _CodingManagementCommandOwner(_FencedManagementOwner):
    def fenced_product_exists(self) -> bool:
        return coding_fenced_product_exists(self.layout)

    def acquire_legacy_startup(self) -> Callable[[], None] | None:
        return claim_legacy_process_startup(
            partial(_hold_process_startup_lease, self.layout, startup_id=_CODING_PLUGIN_RUNTIME_BOOT_ID),
            partial(_release_process_startup_lease, self.layout, startup_id=_CODING_PLUGIN_RUNTIME_BOOT_ID),
        )

    def open_legacy_ports(self) -> PluginManagementApplicationPorts:
        return build_coding_plugin_management_application(
            self.layout, source=self.source
        )

    def bind_legacy_compatibility(self) -> Callable[[], None] | None:
        compatibility = bind_coding_plugin_enablement_compatibility(
            self.layout, self.source.settings_manager
        )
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


def _capture_workspace_identity(workspace: Path) -> tuple[int, int] | None:
    try:
        return read_workspace_directory_identity(workspace)
    except OSError:
        return None


def _assert_workspace_identity(
    workspace: Path, identity: tuple[int, int] | None
) -> None:
    assert_workspace_directory_identity(
        workspace,
        identity,
        changed=lambda: CodingPluginManagementCliError(
            "Coding management workspace changed",
            code="coding_management_workspace_changed",
        ),
        read_identity=_capture_workspace_identity,
    )


def _management_workspace(
    cwd: str | Path, settings_manager: object | None,
) -> tuple[
    CodingPluginLifecycleStateLayout, CodingConfiguredPluginSourceProjection,
    tuple[int, int] | None,
]:
    workspace = Path(cwd).expanduser().resolve(strict=False)
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    source = CodingConfiguredPluginSourceProjection(
        settings_manager=settings_manager,
        scope_id=layout.scope_id,
        workspace_root=workspace,
    )
    return layout, source, _capture_workspace_identity(workspace)


def build_coding_plugin_management_cli_binding(
    cwd: str | Path,
    settings_manager: object | None,
) -> PluginManagementCliBinding:
    layout, source, identity = _management_workspace(cwd, settings_manager)
    return bind_plugin_management_cli_commands(
        _management_profile(layout), _CodingManagementCommandOwner(layout, source, identity)
    )


def build_coding_plugin_management_cli_read_binding(
    cwd: str | Path,
    settings_manager: object | None,
    *,
    workspace_identity: tuple[int, int] | None = None,
) -> PluginManagementCliBinding:
    """Bind CLI listing without startup recovery or compatibility publication."""

    layout, source, identity = _management_workspace(cwd, settings_manager)
    if workspace_identity is not None:
        _assert_workspace_identity(source.workspace_root, workspace_identity)
        identity = workspace_identity
    return bind_plugin_management_cli_read(
        _management_profile(layout), _CodingManagementReadOwner(layout, source, identity)
    )


__all__ = [
    "CodingConfiguredPluginSourceProjection",
    "CodingConfiguredPluginSourceSettingsPort",
    "CodingPluginManagementCliError",
    "build_coding_plugin_management_cli_binding",
    "build_coding_plugin_management_cli_read_binding",
]
