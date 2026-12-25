"""Workspace Tool bindings for admitted language-server queries."""

from __future__ import annotations

from dataclasses import asdict
from typing import Never

from loushang.harness.tools.authoring import ToolContext, direct_tool
from loushang.harness.tools.core import ToolDefinition, tool
from loushang.harness.workspace.process._lsp_ports import InspectSymbolRuntime
from loushang.harness.workspace.process._lsp_queries import (
    DOCUMENT_OUTLINE_TOOL_NAME,
    INSPECT_SYMBOL_TOOL_NAME,
    MAX_DOCUMENT_OUTLINE_DEPTH,
    MAX_DOCUMENT_OUTLINE_RESULTS,
    MAX_INSPECT_SYMBOL_RESULTS,
)


def _json_fields(fields: list[tuple[str, object]]) -> dict[str, object]:
    """Project tuple fields, including nested symbol children, as hook JSON arrays."""
    return {key: list(value) if isinstance(value, tuple) else value for key, value in fields}


class DormantLanguageServerTools:
    """Allow the original tool factories to describe a dormant language server."""

    async def inspect_symbol(self, **_kwargs: object) -> Never:
        raise RuntimeError("activate the LSP tools before calling them")

    async def document_outline(self, **_kwargs: object) -> Never:
        raise RuntimeError("activate the LSP tools before calling them")


def create_inspect_symbol_tool_definition(
    runtime: InspectSymbolRuntime, *, workspace_label: str = "workspace",
) -> ToolDefinition:
    """Create the bounded semantic-query tool over an injected binding."""

    @tool(
        name=INSPECT_SYMBOL_TOOL_NAME,
        label="Inspect Symbol",
        description=(
            "Resolve a bounded semantic symbol query using the admitted language "
            f"server for a file in the current {workspace_label}."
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
        return asdict(result, dict_factory=_json_fields)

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
        return asdict(result, dict_factory=_json_fields)

    return direct_tool(document_outline)
