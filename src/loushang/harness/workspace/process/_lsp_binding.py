"""Composition root for one session/workspace Coding LSP capability."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import Path

from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.workspace.process._lsp_catalog import LspCatalog
from loushang.harness.workspace.process._lsp_diagnostics import (
    DiagnosticInbox,
    DiagnosticInboxSnapshot,
)
from loushang.harness.workspace.process._lsp_documents import LspDocumentManager
from loushang.harness.workspace.process._lsp_model import (
    CodeDiagnostic,
    CodeQueryResult,
    DocumentOutlineResult,
    LspInvalidInputError,
    LspServerDefinition,
    LspServerKey,
)
from loushang.harness.workspace.process._lsp_ports import (
    AuthorizedProcessLauncher,
    InspectSymbolRuntime,
    PathExists,
    WorkspaceTextReader,
)
from loushang.harness.workspace.process._lsp_queries import CodingLspTools
from loushang.harness.workspace.process._lsp_selector import LspSelector
from loushang.harness.workspace.process._lsp_status import LspSessionStatus
from loushang.harness.workspace.process._lsp_supervisor import LspServerSupervisor
from loushang.harness.workspace.process.language_server_supervision import (
    LanguageServerSessionOwner,
)


class _CodingLspQueries:
    """Share the asynchronous query surface across the LSP ownership views."""

    __slots__ = ()

    def _query_target(self) -> InspectSymbolRuntime:
        raise NotImplementedError

    async def inspect_symbol(
        self,
        *,
        path: str,
        line: int,
        character: int,
        query: str = "definition",
        include_declaration: bool = True,
        limit: int = 50,
        correlation_id: str,
        signal: object | None = None,
    ) -> CodeQueryResult:
        return await self._query_target().inspect_symbol(
            path=path,
            line=line,
            character=character,
            query=query,
            include_declaration=include_declaration,
            limit=limit,
            correlation_id=correlation_id,
            signal=signal,
        )

    async def document_outline(
        self,
        *,
        path: str,
        depth: int = 4,
        limit: int = 200,
        correlation_id: str,
        signal: object | None = None,
    ) -> DocumentOutlineResult:
        return await self._query_target().document_outline(
            path=path,
            depth=depth,
            limit=limit,
            correlation_id=correlation_id,
            signal=signal,
        )


class CodingLspBinding(
    _CodingLspQueries, LanguageServerSessionOwner[DiagnosticInbox, LspServerSupervisor, CodingLspTools],
):
    """Own and dispose the complete first active LSP vertical slice."""

    _stop_key = LspServerKey
    _stop_error = LspInvalidInputError
    _stop_boundary_message = "LSP Server root must stay within the Coding workspace"

    def __init__(
        self,
        *,
        workspace_root: str | Path,
        definitions: Iterable[LspServerDefinition],
        launcher: AuthorizedProcessLauncher,
        read_text: WorkspaceTextReader,
        baseline_environment: Mapping[str, str],
        path_exists: PathExists | None = None,
    ) -> None:
        super().__init__(
            workspace_root=workspace_root, definitions=definitions, launcher=launcher,
            read_text=read_text, baseline_environment=baseline_environment, path_exists=path_exists,
            make_catalog=LspCatalog, make_selector=LspSelector, make_documents=LspDocumentManager,
            make_diagnostics=DiagnosticInbox, make_supervisor=LspServerSupervisor, make_queries=CodingLspTools,
        )

    def _query_target(self) -> CodingLspTools:
        return self._tools

    def status(self) -> LspSessionStatus:
        return self._supervisor.status()

    def current_diagnostics(self) -> tuple[CodeDiagnostic, ...]:
        return self._diagnostics.current()

    def diagnostics_snapshot(self) -> DiagnosticInboxSnapshot:
        return self._diagnostics.snapshot()

    async def __aenter__(self) -> CodingLspBinding:
        return self


__all__ = ["CodingLspBinding"]


_restore_module_identities(globals(), __name__, "loushang.coding.lsp.binding")
