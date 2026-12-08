"""Bind Coding LSP to the standard hosted Session command adapter."""

from __future__ import annotations

from loushang.apphost.integrations._session_commands import HostedLanguageServerCommands
from loushang.coding.lsp.commands import _LSP_DISABLED_MESSAGE, LSP_SESSION_COMMAND_NAME
from loushang.harness.session.agent_product import AgentProductSession


class CodingHostedSessionCommands(HostedLanguageServerCommands[AgentProductSession]):
    _language_server_command = LSP_SESSION_COMMAND_NAME
    _language_server_disabled_message = _LSP_DISABLED_MESSAGE
