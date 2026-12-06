"""Coding profile for the shared language server connection."""

from __future__ import annotations

from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.workspace.process._lsp_model import LspProtocolError
from loushang.harness.workspace.process.language_server import (
    ConnectionClosedHandler,
    DiagnosticPublicationHandler,
    LanguageServerJsonRpcClient,
    LanguageServerResponseError,
)


class _LspResponseError(LanguageServerResponseError, LspProtocolError):
    """Retain the original Coding error identity for the shared connection."""


class LspClient(LanguageServerJsonRpcClient):
    """Bind the original Coding client identity and protocol error types."""

    _client_name = "loushang"
    _client_version = "0.1"
    _reader_task_name = "coding-lsp-reader"
    _process_exit_task_name = "coding-lsp-process-exit"
    _error_type = LspProtocolError
    _response_error_type = _LspResponseError


__all__ = ["ConnectionClosedHandler", "DiagnosticPublicationHandler", "LspClient"]


_restore_module_identities(globals(), __name__, "loushang.coding.lsp.client")
