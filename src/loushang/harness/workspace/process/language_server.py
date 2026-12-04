"""Read-only language server protocol on the existing process JSON-RPC transport."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from contextlib import suppress
from types import MappingProxyType
from typing import ClassVar

from .json_rpc import ContentLengthJsonRpcProcessTransport
from .types import ProcessHandle

_MAX_CONFIGURATION_ITEMS = 64
_CONTENT_MODIFIED_ERROR_CODE = -32801
DiagnosticPublicationHandler = Callable[[Mapping[str, object]], bool]
ConnectionClosedHandler = Callable[[], None]


class LanguageServerResponseError(RuntimeError):
    """A language server returned a JSON-RPC error."""

    def __init__(self, error: object) -> None:
        super().__init__(f"LSP response error: {error!r}")
        self.code = error.get("code") if isinstance(error, Mapping) else None


class LanguageServerJsonRpcClient(ContentLengthJsonRpcProcessTransport):
    """Own a read-only LSP connection after the caller admits its process."""

    _client_name: ClassVar[str]
    _client_version: ClassVar[str]
    _protocol_label = "LSP"
    _process_label = "language server"
    _cancel_request_method = "$/cancelRequest"
    _response_error_type: ClassVar[type[LanguageServerResponseError]] = LanguageServerResponseError
    _response_retry_limit = 2

    @classmethod
    def _is_transient_response_error(cls, error: BaseException) -> bool:
        return isinstance(error, cls._response_error_type) and (
            not error.code != _CONTENT_MODIFIED_ERROR_CODE
        )

    @classmethod
    def _initialization_parameters(
        cls, root_uri: str, initialization_options: Mapping[str, object]
    ) -> Mapping[str, object]:
        return {
            "processId": None,
            "clientInfo": {"name": cls._client_name, "version": cls._client_version},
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


    def __init__(
        self,
        handle: ProcessHandle,
        *,
        request_timeout_seconds: float,
        shutdown_timeout_seconds: float,
        settings: Mapping[str, object] | None = None,
        on_publish_diagnostics: DiagnosticPublicationHandler | None = None,
        on_close: ConnectionClosedHandler | None = None,
    ) -> None:
        self._initialize_process_binding(
            handle,
            request_timeout_seconds=request_timeout_seconds,
            shutdown_timeout_seconds=shutdown_timeout_seconds,
        )
        self._settings = dict(settings or {})
        self._on_publish_diagnostics = on_publish_diagnostics
        self._initialize_transport_state(on_close=on_close)
        self._initialized = False
        self._initialize_connection_state()
        self._position_encoding = "utf-16"
        self._server_capabilities: Mapping[str, object] = MappingProxyType({})
        self._accepted_diagnostic_publications = 0
        self._discarded_diagnostic_publications = 0
        self._initialize_request_metrics()

    @property
    def position_encoding(self) -> str:
        return self._position_encoding

    @property
    def server_capabilities(self) -> Mapping[str, object]:
        return self._server_capabilities

    @property
    def discarded_diagnostic_publications(self) -> int:
        return self._discarded_diagnostic_publications

    @property
    def accepted_diagnostic_publications(self) -> int:
        return self._accepted_diagnostic_publications

    async def initialize(
        self,
        *,
        root_uri: str,
        initialization_options: Mapping[str, object],
        timeout_seconds: float,
    ) -> None:
        async with self._lifecycle_lock:
            if self._initialized:
                return
            if self.is_closed:
                raise self._error_type("cannot initialize a closed LSP connection")
            self._start_reader()
            result = await self.request(
                "initialize",
                self._initialization_parameters(root_uri, initialization_options),
                timeout_seconds=timeout_seconds,
            )
            if not isinstance(result, Mapping):
                raise self._error_type("initialize response must be an object")
            capabilities = result.get("capabilities", {})
            if not isinstance(capabilities, Mapping):
                raise self._error_type("initialize capabilities must be an object")
            encoding = capabilities.get("positionEncoding", "utf-16")
            if encoding != "utf-16":
                raise self._error_type(
                    f"unsupported LSP position encoding: {encoding!r}"
                )
            self._position_encoding = encoding
            self._server_capabilities = MappingProxyType(dict(capabilities))
            await self.notify("initialized", {})
            self._initialized = True

    async def _handle_server_request(
        self, message: Mapping[str, object], method: str
    ) -> None:
        request_id = message.get("id")
        response: dict[str, object] = {"jsonrpc": "2.0", "id": request_id}
        if method == "workspace/configuration":
            params = message.get("params", {})
            items = params.get("items", []) if isinstance(params, Mapping) else []
            count = (
                min(len(items), _MAX_CONFIGURATION_ITEMS)
                if isinstance(items, list)
                else 0
            )
            response["result"] = [dict(self._settings) for _ in range(count)]
        elif method == "workspace/applyEdit":
            response["result"] = {"applied": False, "failureReason": "unsupported"}
        elif method == "window/showMessageRequest":
            response["result"] = None
        else:
            response["error"] = {"code": -32601, "message": "Method not found"}
        await self._write_message(response)

    async def _shutdown_protocol(self) -> None:
        if self._initialized and (not self.is_closed):
            with suppress(self._error_type):
                await self._request(
                    "shutdown",
                    {},
                    timeout_seconds=self._shutdown_timeout_seconds,
                    allow_closing=True,
                )
            if not self.is_closed:
                with suppress(self._error_type):
                    await self._notify("exit", {}, allow_closing=True)
                with suppress(self._error_type):
                    await self._wait_for_exit()

    async def _handle_method(self, message: Mapping[str, object], method: str) -> None:
        if "id" in message:
            await self._handle_server_request(message, method)
        elif method == "textDocument/publishDiagnostics":
            accepted = False
            params = message.get("params")
            if isinstance(params, Mapping) and self._on_publish_diagnostics is not None:
                try:
                    accepted = self._on_publish_diagnostics(params) is True
                except Exception:
                    accepted = False
            if not accepted:
                self._discarded_diagnostic_publications += 1
            else:
                self._accepted_diagnostic_publications += 1
        return
