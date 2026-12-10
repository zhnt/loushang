"""Coding-owned Session command projection for live LSP state."""

from __future__ import annotations

from functools import partial

from loushang.harness.session.command_controller import (
    run_session_language_server_command,
)
from loushang.harness.session.commands.catalog import language_server_command_descriptor
from loushang.harness.session.commands.execution import (
    language_server_command_mutates as lsp_command_mutates,
)
from loushang.harness.workspace.process._lsp_runtime import (
    CodingLspSessionAccess as LspSessionRuntime,
)
from loushang.harness.workspace.process._lsp_status import disabled_lsp_session_status

LSP_SESSION_COMMAND_NAME = "lsp"
_LSP_DISABLED_MESSAGE = "Coding LSP is disabled for this session."


lsp_session_command_descriptor = partial(language_server_command_descriptor, LSP_SESSION_COMMAND_NAME)
execute_lsp_session_command = partial(
    run_session_language_server_command,
    command=LSP_SESSION_COMMAND_NAME,
    disabled_status=disabled_lsp_session_status,
    disabled_message=_LSP_DISABLED_MESSAGE,
)


__all__ = [
    "LSP_SESSION_COMMAND_NAME",
    "LspSessionRuntime",
    "execute_lsp_session_command",
    "lsp_session_command_descriptor",
    "lsp_command_mutates",
]
