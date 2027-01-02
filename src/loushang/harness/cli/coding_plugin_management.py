"""Public Coding Plugin management CLI/RPC/TUI bindings."""

from __future__ import annotations

from typing import TYPE_CHECKING

from loushang.harness.cli._coding_plugin_management import (
    CODING_WORKSPACE_PLUGIN_MANAGEMENT,
    bind_coding_fenced_package_cli_routes,
    open_coding_plugin_management_tui_command_client,
    open_coding_plugin_rpc_scope,
)

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from loushang.harness.cli._discovery.project import Product as ProjectProduct
    from loushang.harness.cli.package_lifecycle import FencedPackageCliRoutes
    from loushang.harness.cli.plugin_management import PluginTerminalCommandClient
    from loushang.harness.host.types import HostActionResult


def bind_project_product(
    workspace: Path,
    routes: FencedPackageCliRoutes,
    client: Callable[[Path], PluginTerminalCommandClient],
) -> ProjectProduct:
    from loushang.harness.cli._discovery.project.product import FencedProduct

    return FencedProduct(workspace, routes, client)


def recover_package(
    routes: FencedPackageCliRoutes,
    workspace: Path,
    plugin_id: str,
    token: str | None,
    check: Callable[[], None],
) -> HostActionResult:
    from loushang.harness.cli._plugin_recovery import recover

    return recover(routes, workspace, plugin_id, token, check)


__all__ = [
    "bind_project_product",
    "recover_package",
    "CODING_WORKSPACE_PLUGIN_MANAGEMENT",
    "bind_coding_fenced_package_cli_routes",
    "open_coding_plugin_management_tui_command_client",
    "open_coding_plugin_rpc_scope",
]
