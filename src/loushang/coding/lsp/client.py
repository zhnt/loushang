"""Coding profile for the shared language server connection."""

from __future__ import annotations

from collections.abc import Mapping

from loushang.coding.lsp.model import LspProtocolError
from loushang.harness.workspace.process.language_server import (
    ConnectionClosedHandler,
    DiagnosticPublicationHandler,
    LanguageServerJsonRpcClient,
)

_MAX_HEADER_BYTES = 16 * 1024
_MAX_MESSAGE_BYTES = 4 * 1024 * 1024
_MAX_PENDING_REQUESTS = 128
_CONTENT_MODIFIED_ERROR_CODE = -32801


class _LspResponseError(LspProtocolError):
    def __init__(self, error: object) -> None:
        super().__init__(f"LSP response error: {error!r}")
        self.code = error.get("code") if isinstance(error, Mapping) else None


class LspClient(LanguageServerJsonRpcClient):
    """Bind Coding capabilities and protocol errors to one language server."""

    _protocol_label = "LSP"
    _process_label = "language server"
    _reader_task_name = "coding-lsp-reader"
    _process_exit_task_name = "coding-lsp-process-exit"
    _max_header_bytes = _MAX_HEADER_BYTES
    _max_message_bytes = _MAX_MESSAGE_BYTES
    _max_pending_requests = _MAX_PENDING_REQUESTS
    _cancel_request_method = "$/cancelRequest"
    _error_type = LspProtocolError
    _response_error_type = _LspResponseError
    _response_retry_limit = 2

    @staticmethod
    def _is_transient_response_error(error: BaseException) -> bool:
        return isinstance(error, _LspResponseError) and (
            not error.code != _CONTENT_MODIFIED_ERROR_CODE
        )

    @staticmethod
    def _initialization_parameters(
        root_uri: str, initialization_options: Mapping[str, object]
    ) -> Mapping[str, object]:
        return {
            "processId": None,
            "clientInfo": {"name": "loushang", "version": "0.1"},
            "rootUri": root_uri,
            "workspaceFolders": [{"uri": root_uri, "name": "workspace"}],
            "capabilities": {
                "general": {"positionEncodings": ["utf-16"]},
                "textDocument": {
                    "synchronization": {
                        "dynamicRegistration": False,
                        "didSave": False,
                    },
                    "definition": {"dynamicRegistration": False},
                    "references": {"dynamicRegistration": False},
                    "hover": {
                        "dynamicRegistration": False,
                        "contentFormat": ["markdown", "plaintext"],
                    },
                    "implementation": {"dynamicRegistration": False},
                    "documentSymbol": {
                        "dynamicRegistration": False,
                        "hierarchicalDocumentSymbolSupport": True,
                    },
                    "publishDiagnostics": {
                        "relatedInformation": False,
                        "tagSupport": {"valueSet": [1, 2]},
                        "versionSupport": True,
                    },
                },
                "workspace": {"configuration": True, "applyEdit": False},
            },
            "initializationOptions": dict(initialization_options),
        }


__all__ = ["ConnectionClosedHandler", "DiagnosticPublicationHandler", "LspClient"]
