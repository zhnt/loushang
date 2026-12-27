"""Coding policy bound to the shared HarnessTUI conversation components."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

from loushang.coding import _CODING_PRODUCT_ID
from loushang.coding.diagnostics.debug_status import debug_status_text
from loushang.coding.package.product_runtime import open_coding_package_repair_client
from loushang.coding.plugin_manager.operation_guidance import (
    coding_desired_repair_command,
)
from loushang.coding.plugin_manager.read_sdk import (
    open_coding_plugin_management_read_client,
)
from loushang.foundation.observability import get_log
from loushang.harness.cli.coding_plugin_management import (
    open_coding_plugin_management_tui_command_client,
)
from loushang.harness.cli.plugin_management import (
    bind_workspace_plugin_terminal_dispatch,
    execute_plugin_management_terminal_command,
)
from loushang.harness.conversation import CommandExecutionRecord
from loushang.harness.host.types import HostActionResult
from loushang.harness.package_product.composition import (
    CodingPackageRepairResultV1,
)
from loushang.harnesstui.conversation.controller import (
    ConversationUiController,
    _build_session_conversation_ui_controller,
)
from loushang.harnesstui.conversation.debug_action import ScreenDebugActions

if TYPE_CHECKING:
    from loushang.harness.cli._discovery.project import Product
    from loushang.harness.cli._plugin_diagnostics import WheelCandidate
    from loushang.harness.cli.plugin_listing import PluginBrowser

_LOG = get_log(__name__).bind(component="CodingUiController")
execute_coding_plugin_management_ui_command = partial(
    execute_plugin_management_terminal_command,
    open_client=open_coding_plugin_management_tui_command_client,
    product_id=_CODING_PRODUCT_ID,
)


def _inspect_wheel(source: Path) -> WheelCandidate | None:
    from loushang.harness.cli._plugin_diagnostics import WheelCandidate
    from loushang.plugin.artifacts.wheels.validation import DataWheelRefusal
    from loushang.plugin.authoring.coding.validation import inspect_coding_data_wheel

    result = inspect_coding_data_wheel(source)
    if isinstance(result, DataWheelRefusal):
        return None
    identity = result.identity
    return WheelCandidate(
        identity.plugin_id, identity.version, identity.digest,
        result.kind, result.contribution_id, result.resource_name,
        tuple((item.kind, item.contribution_id, item.name) for item in result.resources),
    )


def _change_package(
    workspace: Path, action: Literal["install", "update"], source: Path, check: Callable[[], None],
    expected_digest: str | None = None,
) -> HostActionResult:
    from loushang.coding.package.product_runtime import _FRESH_BOOTSTRAP
    from loushang.harness.cli.coding_plugin_management import (
        bind_coding_fenced_package_cli_routes,
    )

    routes = bind_coding_fenced_package_cli_routes(product_bootstrap=_FRESH_BOOTSTRAP)
    return routes.change_terminal(workspace, action, source, check, expected_digest=expected_digest)


def _bind_project(workspace: Path) -> Product:
    from loushang.coding.package.product_runtime import _FRESH_BOOTSTRAP
    from loushang.harness.cli._discovery.project.product import FencedProduct
    from loushang.harness.cli.coding_plugin_management import (
        bind_coding_fenced_package_cli_routes,
    )

    routes = bind_coding_fenced_package_cli_routes(product_bootstrap=_FRESH_BOOTSTRAP)
    return FencedProduct(workspace, routes, open_coding_plugin_management_tui_command_client)


def _recover_package(
    workspace: Path, plugin_id: str, token: str | None, check: Callable[[], None],
) -> HostActionResult:
    from loushang.coding.package.product_runtime import _FRESH_BOOTSTRAP
    from loushang.harness.cli._plugin_recovery import recover
    from loushang.harness.cli.coding_plugin_management import (
        bind_coding_fenced_package_cli_routes,
    )

    routes = bind_coding_fenced_package_cli_routes(product_bootstrap=_FRESH_BOOTSTRAP)
    return recover(routes, workspace, plugin_id, token, check)


def build_coding_ui_controller(
    *,
    session: Any,
    runtime: Any | None = None,
    verbose: bool = False,
    restart_plain: Callable[[object], None] | None = None,
    plugin_workspace: str | Path | None = None,
    present_plugins: PluginBrowser | None = None,
    plugin_preview: Callable[[], dict[str, object]] | None = None,
    plugin_management_snapshot: Callable[[], dict[str, object]] | None = None,
    plugin_support_status: Callable[[], dict[str, object]] | None = None,
    plugin_operation_explanation: Callable[[str], dict[str, object]] | None = None,
    plugin_command: Callable[[str], HostActionResult] | None = None,
    plugin_package_repair_command: Callable[[str], HostActionResult] | None = None,
    on_bash_record: Callable[[CommandExecutionRecord], None] | None = None,
) -> ConversationUiController:
    from loushang.harnesswork.integrations.goal_run import (
        cancel_foreground_goal_command,
    )

    local = plugin_workspace is not None and all(
        handler is None for handler in (
            plugin_preview, plugin_management_snapshot, plugin_support_status,
            plugin_operation_explanation, plugin_command, plugin_package_repair_command,
        )
    )
    bind_plugins = partial(
        bind_workspace_plugin_terminal_dispatch,
        fallback_workspace=plugin_workspace,
        present_plugins=present_plugins,
        open_read_client=open_coding_plugin_management_read_client,
        correlation_prefix="coding:tui:plugins",
        preview=plugin_preview,
        inventory=plugin_management_snapshot,
        desired_repair_hint=coding_desired_repair_command,
        support=plugin_support_status,
        explain=plugin_operation_explanation,
        command=plugin_command,
        repair_package=plugin_package_repair_command,
        change_package=_change_package if local else None,
        inspect_wheel=_inspect_wheel if local else None,
        pinned_change=_change_package if local else None,
        recovery=_recover_package if local else None,
        bind_project=_bind_project if local else None,
        execute_command=execute_coding_plugin_management_ui_command,
        open_package_repair_client=open_coding_package_repair_client,
        package_repair_result=CodingPackageRepairResultV1,
    )
    return _build_session_conversation_ui_controller(
        session=session,
        runtime=runtime,
        read_session_command=_read_goal_command,
        attachment_error="/goal does not accept image attachments.",
        stale_result_error="Goal result belongs to the previous Session.",
        workspace_command="/plugins",
        bind_workspace=bind_plugins,
        cancel_local=cancel_foreground_goal_command,
        on_bash_record=on_bash_record,
        verbose=verbose,
        problem_code_prefix="coding_ui",
        problem_logger=_LOG,
        allow_session_reload=True,
        restart_plain=restart_plain,
    )


def _read_goal_command(text: str) -> Callable[[object, str], Awaitable[HostActionResult]] | None:
    from loushang.coding.interaction.goal import execute_goal_command, is_goal_command

    return execute_goal_command if is_goal_command(text) else None


def bind_coding_screen_debug(
    *,
    current_session: Callable[[], object],
    current_cwd: Callable[[], str],
    enable: Callable[..., Path],
    disable: Callable[[], None],
) -> ScreenDebugActions[Path]:
    """Supply current Coding Session diagnostics and status copy for /debug."""
    return ScreenDebugActions(
        enable=lambda scopes: enable(session=current_session(), scopes=scopes),
        disable=disable,
        enabled_status=lambda path, scopes: debug_status_text(
            path, scopes=scopes, cwd=current_cwd(),
        ),
        on_error=lambda error, message: _LOG.problem(
            "coding_ui_debug_failed", source="tui", message=message,
            recoverable=True, exc=error,
        ),
    )


__all__ = [
    "bind_coding_screen_debug",
    "build_coding_ui_controller",
]
