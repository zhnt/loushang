"""Coding's model-facing tool and result bindings for Workspace semantic queries."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from loushang.coding.lsp.documents import LspDocumentManager
from loushang.coding.lsp.model import (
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
from loushang.coding.lsp.ports import InspectSymbolRuntime as InspectSymbolRuntime
from loushang.coding.lsp.positions import (
    fallback_public_range,
    to_lsp_position,
    to_public_range,
)
from loushang.coding.lsp.selector import LspSelector
from loushang.coding.lsp.supervisor import LspRuntimeHandle, LspServerSupervisor
from loushang.harness.tools.authoring import ToolContext, direct_tool
from loushang.harness.tools.core import ToolDefinition, tool
from loushang.harness.workspace.process.language_server_queries import (
    LanguageServerQueries,
)

INSPECT_SYMBOL_TOOL_NAME = "inspect_symbol"
DOCUMENT_OUTLINE_TOOL_NAME = "document_outline"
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


def create_inspect_symbol_tool_definition(
    runtime: InspectSymbolRuntime,
) -> ToolDefinition:
    """Create the bounded semantic-query tool over an injected binding."""

    @tool(
        name=INSPECT_SYMBOL_TOOL_NAME,
        label="Inspect Symbol",
        description=(
            "Resolve a bounded semantic symbol query using the admitted language "
            "server for a file in the current Coding workspace."
        ),
        prompt_snippet=(
            "- inspect_symbol: Query definitions, references, hover information, or "
            "implementations at a one-based workspace source position."
        ),
        prompt_guidelines=(
            "Use inspect_symbol when language-semantic symbol information is more "
            "reliable than textual search. The limit bounds location results.",
        ),
        schema_overrides={
            "properties": {
                "line": {"type": "integer", "minimum": 1},
                "character": {"type": "integer", "minimum": 1},
                "query": {
                    "type": "string",
                    "enum": [
                        "definition",
                        "references",
                        "hover",
                        "implementation",
                    ],
                },
                "include_declaration": {"type": "boolean"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": MAX_INSPECT_SYMBOL_RESULTS,
                },
            }
        },
    )
    async def inspect_symbol(
        ctx: ToolContext,
        path: str,
        line: int,
        character: int,
        query: str = "definition",
        include_declaration: bool = True,
        limit: int = 50,
    ) -> dict[str, object]:
        result = await runtime.inspect_symbol(
            path=path,
            line=line,
            character=character,
            query=query,
            include_declaration=include_declaration,
            limit=limit,
            correlation_id=ctx.tool_call_id,
            signal=ctx.signal,
        )
        return asdict(result)

    return direct_tool(inspect_symbol)


def create_document_outline_tool_definition(
    runtime: InspectSymbolRuntime,
) -> ToolDefinition:
    """Create the bounded, hierarchy-preserving document outline tool."""

    @tool(
        name=DOCUMENT_OUTLINE_TOOL_NAME,
        label="Document Outline",
        description=(
            "Return a bounded semantic hierarchy of symbols in one workspace file "
            "using its admitted language server."
        ),
        prompt_snippet=(
            "- document_outline: Inspect the semantic symbol hierarchy of one "
            "workspace file."
        ),
        prompt_guidelines=(
            "Use document_outline to understand a file's classes, functions, and "
            "nested members without reading the entire file.",
        ),
        schema_overrides={
            "properties": {
                "depth": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": MAX_DOCUMENT_OUTLINE_DEPTH,
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": MAX_DOCUMENT_OUTLINE_RESULTS,
                },
            }
        },
    )
    async def document_outline(
        ctx: ToolContext,
        path: str,
        depth: int = 4,
        limit: int = 200,
    ) -> dict[str, object]:
        result = await runtime.document_outline(
            path=path,
            depth=depth,
            limit=limit,
            correlation_id=ctx.tool_call_id,
            signal=ctx.signal,
        )
        return asdict(result)

    return direct_tool(document_outline)


__all__ = [
    "CodingLspTools",
    "DOCUMENT_OUTLINE_TOOL_NAME",
    "INSPECT_SYMBOL_TOOL_NAME",
    "InspectSymbolRuntime",
    "MAX_DOCUMENT_OUTLINE_DEPTH",
    "MAX_DOCUMENT_OUTLINE_RESULTS",
    "MAX_HOVER_CONTENT_CHARACTERS",
    "MAX_INSPECT_SYMBOL_RESULTS",
    "create_document_outline_tool_definition",
    "create_inspect_symbol_tool_definition",
]
