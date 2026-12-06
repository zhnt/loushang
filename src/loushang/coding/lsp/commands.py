"""Coding-owned Session command projection for live LSP state."""

from __future__ import annotations

from loushang.harness.commands import SessionCommandDescriptor
from loushang.harness.resources.source import create_source_info
from loushang.harness.session import CommandExecutionResult
from loushang.harness.session.commands.execution import (
    execute_language_server_command,
    language_server_command_mutates,
)
from loushang.harness.workspace.process._lsp_runtime import CodingLspSessionAccess
from loushang.harness.workspace.process._lsp_status import (
    LspSessionStatus,
    disabled_lsp_session_status,
)

LSP_SESSION_COMMAND_NAME = "lsp"
_LSP_DISABLED_MESSAGE = "Coding LSP is disabled for this session."


LspSessionRuntime = CodingLspSessionAccess


def lsp_session_command_descriptor() -> SessionCommandDescriptor:
    return SessionCommandDescriptor(
        name=LSP_SESSION_COMMAND_NAME,
        description="Show or stop language servers owned by this session",
        source="builtin",
        source_info=create_source_info(
            "<builtin>",
            source="builtin",
            scope="project",
            origin="top-level",
        ),
        argument_hint="[status | stop <server-id> <root>]",
    )


def lsp_command_mutates(args: str) -> bool:
    return language_server_command_mutates(args)


async def execute_lsp_session_command(
    runtime: LspSessionRuntime | None,
    args: str,
) -> CommandExecutionResult:
    payload = await execute_language_server_command(
        runtime, args, command=LSP_SESSION_COMMAND_NAME,
        disabled_status=disabled_lsp_session_status,
        disabled_message=_LSP_DISABLED_MESSAGE,
        display_status=_status_display,
    )
    return CommandExecutionResult(invocation_name=LSP_SESSION_COMMAND_NAME, result=payload)


def _status_display(status: LspSessionStatus) -> str:
    if not status.enabled:
        return "LSP session capability: disabled"
    lines = [
        "LSP session runtime: "
        f"{status.ready_count} ready, {status.starting_count} starting, "
        f"{status.failed_count} failed"
    ]
    if not status.servers:
        lines.append("No language server has been started in this session.")
    for server in status.servers:
        lines.append(
            f"{server.state}\t{server.definition_id}\t{server.workspace_root}\t"
            f"documents={server.open_document_count}\t"
            f"diagnostics={server.current_diagnostic_count}\t"
            f"requests={server.request_count}\ttimeouts={server.timeout_count}\t"
            f"replacements={server.replacement_count}"
        )
    return "\n".join(lines)


__all__ = [
    "LSP_SESSION_COMMAND_NAME",
    "LspSessionRuntime",
    "execute_lsp_session_command",
    "lsp_session_command_descriptor",
    "lsp_command_mutates",
]
