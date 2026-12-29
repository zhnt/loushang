"""Standard public results over the bounded Workspace language-server queries."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.workspace.process._lsp_documents import LspDocumentManager
from loushang.harness.workspace.process._lsp_model import (
    CodeHover,
    CodeLocation,
    CodePosition,
    CodeQueryResult,
    CodeRange,
    CodeSymbol,
    DocumentOutlineResult,
    LspInvalidInputError,
    LspProtocolError,
    LspServerSelection,
)
from loushang.harness.workspace.process._lsp_ports import (
    InspectSymbolRuntime as InspectSymbolRuntime,
)
from loushang.harness.workspace.process._lsp_positions import (
    fallback_public_range,
    to_lsp_position,
    to_public_range,
)
from loushang.harness.workspace.process._lsp_selector import LspSelector
from loushang.harness.workspace.process._lsp_supervisor import (
    LspRuntimeHandle,
    LspServerSupervisor,
)
from loushang.harness.workspace.process.language_server_queries import (
    LanguageServerQueries,
)
from loushang.harness.workspace.semantic_names import (
    DOCUMENT_OUTLINE_TOOL_NAME as DOCUMENT_OUTLINE_TOOL_NAME,
)
from loushang.harness.workspace.semantic_names import (
    INSPECT_SYMBOL_TOOL_NAME as INSPECT_SYMBOL_TOOL_NAME,
)

MAX_INSPECT_SYMBOL_RESULTS = 50
MAX_HOVER_CONTENT_CHARACTERS = 12_000
MAX_DOCUMENT_OUTLINE_DEPTH = 8
MAX_DOCUMENT_OUTLINE_RESULTS = 200


@dataclass(slots=True)
class CodingLspTools(LanguageServerQueries[
    LspServerSelection, LspRuntimeHandle, CodeRange, CodeLocation | CodeHover, CodeSymbol,
    CodeQueryResult, DocumentOutlineResult,
]):
    selector: LspSelector
    supervisor: LspServerSupervisor
    documents: LspDocumentManager

    _input_error = LspInvalidInputError
    _protocol_error = LspProtocolError
    _external_warning = "semantic query target is outside the Coding workspace"
    _query_limit = MAX_INSPECT_SYMBOL_RESULTS
    _hover_characters = MAX_HOVER_CONTENT_CHARACTERS
    _outline_depth = MAX_DOCUMENT_OUTLINE_DEPTH
    _outline_limit = MAX_DOCUMENT_OUTLINE_RESULTS
    _make_query_result = CodeQueryResult
    _make_outline_result = DocumentOutlineResult
    _make_location = CodeLocation
    _make_hover = CodeHover
    _make_symbol = CodeSymbol
    _to_public_range = staticmethod(to_public_range)
    _fallback_range = staticmethod(fallback_public_range)

    @staticmethod
    def _request_position(content: str, line: int, character: int) -> dict[str, int]:
        return to_lsp_position(content, CodePosition(line=line, character=character))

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
        return await super(CodingLspTools, self).inspect_symbol(
            path=path, line=line, character=character, query=query,
            include_declaration=include_declaration, limit=limit,
            correlation_id=correlation_id, signal=signal,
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
        return await super(CodingLspTools, self).document_outline(
            path=path, depth=depth, limit=limit, correlation_id=correlation_id, signal=signal,
        )


_restore_module_identities(globals(), __name__, "loushang.coding.lsp.tools")
