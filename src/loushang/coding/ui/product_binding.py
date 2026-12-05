"""Coding policy bound to the shared HarnessTUI conversation components."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import Any, TextIO, cast

from loushang.ai.types import ImagePart
from loushang.coding.diagnostics.debug_status import debug_status_text
from loushang.coding.package.product_repair import (
    CodingPackageRepairResultV1,
    open_coding_package_repair_client,
)
from loushang.coding.plugin_manager.operation_guidance import (
    coding_desired_repair_command,
)
from loushang.coding.plugin_manager.read_sdk import (
    open_coding_plugin_management_read_client,
)
from loushang.coding.plugin_manager.ui import (
    execute_coding_plugin_management_ui_command,
)
from loushang.coding.plugin_manager.ui import (
    format_coding_plugin_support_status as _format_coding_plugin_support_status,
)
from loushang.foundation.observability import get_log
from loushang.harness.cli.package_lifecycle import (
    execute_package_repair_terminal_command,
)
from loushang.harness.cli.plugin_explanation import render_plugin_operation_explanation
from loushang.harness.cli.plugin_listing import render_plugin_management_list
from loushang.harness.cli.plugin_management import (
    bind_workspace_plugin_terminal_dispatch,
)
from loushang.harness.cli.plugin_preview import (
    render_plugin_preview as _format_coding_plugin_preview,
)
from loushang.harness.conversation import CommandExecutionRecord
from loushang.harness.host.types import HostActionResult
from loushang.harness.session import (
    SessionControlPort,
    SessionOperationAvailability,
    SessionOperationResolver,
    current_session_operation_resolver,
    require_active_session,
    session_operation_resolver,
)
from loushang.harnesstui.conversation.action_presentation import (
    ConversationActionPresentationPort,
    PresentedConversationActionHost,
    build_standard_presented_conversation_action_host,
)
from loushang.harnesstui.conversation.agent_binding import (
    agent_image_parts_from_prompt_attachments,
)
from loushang.harnesstui.conversation.controller import (
    ConversationUiController,
    bind_session_command_actions,
    bind_user_bash_executor,
    build_standard_conversation_ui_controller,
    dispatch_current_session_command,
)
from loushang.harnesstui.conversation.debug_action import bind_screen_debug_action
from loushang.harnesstui.conversation.intents import ConversationIntent

_LOG = get_log(__name__).bind(component="CodingUiController")
_format_coding_plugin_operation_explanation = render_plugin_operation_explanation

@dataclass(frozen=True, slots=True)
class ScreenCodingDebugBinding:
    """Late-bound Product effects for the Native screen ``/debug`` command."""

    current_session: Callable[[], object]
    current_cwd: Callable[[], str]
    enable: Callable[..., Path]
    disable: Callable[[], None]


def build_coding_ui_controller(
    *,
    session: Any,
    runtime: Any | None = None,
    verbose: bool = False,
    plugin_workspace: str | Path | None = None,
    plugin_preview: Callable[[], dict[str, object]] | None = None,
    plugin_management_snapshot: Callable[[], dict[str, object]] | None = None,
    plugin_support_status: Callable[[], dict[str, object]] | None = None,
    plugin_operation_explanation: Callable[[str], dict[str, object]] | None = None,
    plugin_command: Callable[[str], HostActionResult] | None = None,
    plugin_package_repair_command: Callable[[str], HostActionResult] | None = None,
    on_bash_record: Callable[[CommandExecutionRecord], None] | None = None,
) -> ConversationUiController:
    get_operations = build_coding_session_operation_resolver(
        session=session,
        runtime=runtime,
    )

    def current_session() -> Any:
        return _current_coding_session(session=session, runtime=runtime)

    dispatch_plugins = bind_workspace_plugin_terminal_dispatch(
        current_session=current_session,
        fallback_workspace=plugin_workspace,
        open_read_client=lambda workspace: open_coding_plugin_management_read_client(workspace),
        correlation_prefix="coding:tui:plugins",
        preview=(plugin_preview, _format_coding_plugin_preview),
        inventory=(plugin_management_snapshot, _format_coding_plugin_management_list),
        support=(plugin_support_status, _format_coding_plugin_support_status),
        explain=plugin_operation_explanation,
        command=plugin_command,
        repair_package=plugin_package_repair_command,
        execute_command=lambda workspace, text: execute_coding_plugin_management_ui_command(workspace, text),
        execute_package_repair=partial(
            execute_package_repair_terminal_command,
            open_client=open_coding_package_repair_client,
            result_type=CodingPackageRepairResultV1,
        ),
    )

    async def dispatch_product_command(text: str, has_attachments: bool) -> HostActionResult | None:
        from loushang.coding.interaction.goal import (
            execute_goal_command,
            is_goal_command,
        )

        if is_goal_command(text):
            return await dispatch_current_session_command(
                current_session, execute_goal_command, text,
                has_attachments=has_attachments,
                attachment_error="/goal does not accept image attachments.",
                stale_result_error="Goal result belongs to the previous Session.",
            )
        if text == "/plugins" or text.startswith("/plugins "):
            return await dispatch_plugins(text, has_attachments)
        return None

    async def cancel_product_command(current: object) -> None:
        from loushang.harnesswork.integrations.goal_run import (
            cancel_foreground_goal_command,
        )

        await cancel_foreground_goal_command(current)

    dispatch_command, abort_command = bind_session_command_actions(
        current_session, dispatch_local=dispatch_product_command,
        cancel_local=cancel_product_command,
    )

    return build_standard_conversation_ui_controller(
        get_operations=get_operations,
        dispatch_session_command=dispatch_command,
        execute_bash=bind_user_bash_executor(
            current_session, on_record=on_bash_record
        ),
        abort_command=abort_command,
        verbose=verbose,
        problem_code_prefix="coding_ui",
        problem_logger=_LOG,
    )


def build_coding_session_operation_resolver(
    *,
    session: Any,
    runtime: Any | None = None,
    availability: SessionOperationAvailability | None = None,
) -> SessionOperationResolver:
    """Bind Coding to an explicit dynamic or fixed Session operation mode."""

    if runtime is not None:
        return current_session_operation_resolver(
            runtime,
            availability=availability,
        )

    control = cast(
        SessionControlPort,
        getattr(session, "session_control", session),
    )
    return session_operation_resolver(
        lambda: control,
        availability=availability,
    )


def _current_coding_session(*, session: Any, runtime: Any | None) -> Any:
    return session if runtime is None else require_active_session(runtime)


def _format_coding_plugin_management_list(document: dict[str, object]) -> str:
    return render_plugin_management_list(document, repair_command=coding_desired_repair_command)


def build_screen_coding_action_host(
    *,
    presenter: ConversationActionPresentationPort,
    controller: ConversationUiController,
    stderr: TextIO,
    verbose: bool,
    debug: ScreenCodingDebugBinding | None = None,
) -> PresentedConversationActionHost[
    ConversationIntent,
    tuple[ImagePart, ...] | None,
]:
    dispatch_intent: Callable[[ConversationIntent], Awaitable[HostActionResult]] = controller.dispatch
    if debug is not None:
        dispatch_intent = bind_screen_debug_action(
            controller.dispatch,
            enable=lambda scopes: debug.enable(session=debug.current_session(), scopes=scopes),
            disable=debug.disable,
            enabled_status=lambda path, scopes: debug_status_text(
                path, scopes=scopes, cwd=debug.current_cwd(),
            ),
            disabled_status="Debug logging disabled.",
            on_error=lambda error, message: _LOG.problem(
                "coding_ui_debug_failed", source="tui", message=message,
                recoverable=True, exc=error,
            ),
            verbose=verbose,
        )

    return build_standard_presented_conversation_action_host(
        presenter=presenter,
        controller=controller,
        stderr=stderr,
        verbose=verbose,
        attachments=agent_image_parts_from_prompt_attachments,
        dispatch_intent=dispatch_intent,
    )


__all__ = [
    "build_coding_session_operation_resolver",
    "build_coding_ui_controller",
    "build_screen_coding_action_host",
    "ScreenCodingDebugBinding",
]
