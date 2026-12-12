"""Bind the installed Package and legacy Plugin owners to management routes."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Literal, Protocol

from loushang.harness.cli.package_lifecycle import FencedPackageCliRoutes
from loushang.harness.cli.plugin_management import (
    PluginManagementCliProfile,
    PluginTerminalCommandClient,
    WorkspacePluginManagementCli,
    WorkspacePluginManagementCommandClient,
    WorkspacePluginManagementReadClient,
    execute_plugin_management_terminal_command,
)
from loushang.harness.host.types import HostActionResult
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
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
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
    build_coding_plugin_management_application,
)
from loushang.harness.session.plugin_lifecycle._coding_owner_generations import (
    _MANAGEMENT_STARTUP,
)

if TYPE_CHECKING:
    from loushang.harness.host.rpc.routing import _SessionWorkspaceWitness
    from loushang.harness.host.rpc.runtime import RpcProductSessionScope
    from loushang.harness.package_product._coding_product_state import (
        CodingPackageRepairClientV1,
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


bind_coding_fenced_package_cli_routes = partial(
    FencedPackageCliRoutes[CodingPluginLifecycleStateLayout],
    product_id="coding",
    open_management=CodingFencedProductManagementApplication,
    management=CODING_WORKSPACE_PLUGIN_MANAGEMENT,
    operation_prefix="coding-external-",
    runtime_prefix="coding-external-cli:",
    removal_namespace="coding:uninstall:",
    removal_max_attempts=32,
    program="loushang",
    repair_program="loushang-package-repair",
    gc_program="loushang-package-gc",
)


class CodingPluginManagementCommandSdkError(RuntimeError):
    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class CodingPluginManagementCommandClientV1(
    WorkspacePluginManagementCommandClient[CodingPluginLifecycleStateLayout],
):
    layout: CodingPluginLifecycleStateLayout
    owner_profile: Literal["sdk", "tui"] = "sdk"

    _product_id = "coding"
    _product_label = "Coding"
    _actor_profiles = {
        "sdk": ("coding:sdk", "coding-plugin-management-sdk-v1"),
        "tui": ("coding:tui", "coding-plugin-management-tui-v1"),
    }

    _management_cli = CODING_WORKSPACE_PLUGIN_MANAGEMENT

    @staticmethod
    def _workspace_change_error() -> CodingPluginManagementCommandSdkError:
        return CodingPluginManagementCommandSdkError("Coding management workspace changed", code="coding_management_workspace_changed")

    @classmethod
    def _unfenced_error(cls) -> CodingPluginManagementCommandSdkError:
        return CodingPluginManagementCommandSdkError(
            "Coding Plugin Product is not fenced",
            code="coding_product_not_fenced",
        )


def open_coding_plugin_management_command_client(
    workspace: str | Path,
) -> CodingPluginManagementCommandClientV1:
    return CodingPluginManagementCommandClientV1._open_workspace(workspace, owner_profile="sdk")


def open_coding_plugin_management_tui_command_client(
    workspace: str | Path,
) -> CodingPluginManagementCommandClientV1:
    """Bind the local TUI actor to the same fenced Product command owner."""

    return CodingPluginManagementCommandClientV1._open_workspace(workspace, owner_profile="tui")


def open_coding_plugin_rpc_scope(
    *,
    witness_type: type[_SessionWorkspaceWitness],
    unavailable: Callable[[], Exception],
    open_management: Callable[[Path], WorkspacePluginManagementReadClient[CodingPluginLifecycleStateLayout]],
    open_package_repair: Callable[[Path], CodingPackageRepairClientV1],
) -> RpcProductSessionScope:
    """Bind all Plugin RPC operations to the admitted Coding Session workspace."""
    from loushang.harness.host.rpc.routing import open_workspace_plugin_rpc_scope

    return open_workspace_plugin_rpc_scope(
        product_id="coding",
        actor_id="coding:rpc",
        policy_revision="coding-plugin-management-rpc-v1",
        witness_attribute="coding_product_workspace_witness",
        witness_type=witness_type,
        unavailable=unavailable,
        open_management=open_management,
        open_desired=open_coding_plugin_management_command_client,
        open_package_repair=open_package_repair,
        open_preview=WorkspacePluginManagementReadClient.bind_preview,
        open_explanation=WorkspacePluginManagementReadClient.bind_explanation,
    )


class CodingPluginUiCommandClient(PluginTerminalCommandClient, Protocol):
    @property
    def layout(self) -> CodingPluginLifecycleStateLayout: ...


def execute_coding_plugin_management_ui_command(
    workspace: str | Path,
    text: str,
    *,
    open_client: Callable[[str | Path], CodingPluginUiCommandClient] = (
        open_coding_plugin_management_tui_command_client
    ),
) -> HostActionResult:
    return execute_plugin_management_terminal_command(
        workspace, text, open_client=open_client, product_id="coding"
    )



_command_sdk_identity = "loushang.coding.plugin_management_command_sdk"
_command_sdk_seen: set[int] = set()
for _command_sdk_value in (
    CodingPluginManagementCommandClientV1,
    CodingPluginManagementCommandSdkError,
    open_coding_plugin_management_command_client,
    open_coding_plugin_management_tui_command_client,
):
    _restore_identity(_command_sdk_value, __name__, _command_sdk_identity, _command_sdk_seen)
