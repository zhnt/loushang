"""Session-scoped lazy LSP runtime ownership and startup single-flight."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass

from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.workspace.process._lsp_catalog import LspCatalog
from loushang.harness.workspace.process._lsp_client import LspClient
from loushang.harness.workspace.process._lsp_diagnostics import DiagnosticInbox
from loushang.harness.workspace.process._lsp_model import (
    LspProtocolError,
    LspServerKey,
    LspServerSelection,
)
from loushang.harness.workspace.process._lsp_ports import AuthorizedProcessLauncher
from loushang.harness.workspace.process._lsp_status import (
    LspServerRuntimeState as LspServerRuntimeState,
)
from loushang.harness.workspace.process._lsp_status import (
    LspServerRuntimeStatus,
    LspSessionStatus,
)
from loushang.harness.workspace.process.language_server_supervision import (
    LanguageServerSupervisor,
)

_MAX_RUNTIME_STATUS_RECORDS = 128


@dataclass(frozen=True, slots=True)
class LspRuntimeHandle:
    key: LspServerKey
    runtime_id: int
    client: LspClient


class LspServerSupervisor(
    LanguageServerSupervisor[LspServerKey, LspRuntimeHandle, LspClient]
):
    """Bind Coding server selection and status types to Workspace process custody."""

    _disposed_message = "LSP supervisor is disposed"
    _startup_disposed_message = "LSP supervisor was disposed during startup"
    _dispose_task_name = "coding-lsp-dispose"
    _status_history_limit = _MAX_RUNTIME_STATUS_RECORDS

    def __init__(
        self,
        *,
        catalog: LspCatalog,
        launcher: AuthorizedProcessLauncher,
        baseline_environment: Mapping[str, str],
        open_document_count: Callable[[int], int] | None = None,
        release_runtime_documents: Callable[[int], None] | None = None,
        diagnostics: DiagnosticInbox | None = None,
    ) -> None:
        self._catalog = catalog
        super().__init__(
            definition_for=lambda definition_id: self._catalog.definition(definition_id),
            client_type=lambda: LspClient,
            make_runtime=LspRuntimeHandle,
            launcher=launcher,
            baseline_environment=baseline_environment,
            open_document_count=open_document_count,
            release_runtime_documents=release_runtime_documents,
            diagnostics=diagnostics,
        )

    async def ensure_runtime(
        self,
        selection: LspServerSelection,
        *,
        correlation_id: str,
        signal: object | None = None,
    ) -> LspRuntimeHandle:
        key = LspServerKey(selection.definition_id, selection.workspace_root)
        return await self._ensure_process_runtime(
            key,
            correlation_id=correlation_id,
            signal=signal,
            task_name=lambda: f"coding-lsp-start:{selection.definition_id}",
        )

    async def stop(self, key: LspServerKey) -> bool:
        return await self._stop_process_runtime(key)

    def _stop_task_name(self, key: LspServerKey) -> str:
        return f"coding-lsp-stop:{key.definition_id}"

    def _supervision_error(self, message: str) -> LspProtocolError:
        return LspProtocolError(message)

    def status(self) -> LspSessionStatus:
        """Return the current Coding view of the language-server runtimes."""

        return self._language_server_status(LspServerRuntimeStatus, LspSessionStatus)


__all__ = ["LspRuntimeHandle", "LspServerSupervisor"]


_restore_module_identities(globals(), __name__, "loushang.coding.lsp.supervisor")
