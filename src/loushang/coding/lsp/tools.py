"""Coding's model-facing tool and result bindings for Workspace semantic queries."""

from __future__ import annotations

from loushang.harness.tools.core import ToolDefinition
from loushang.harness.tools.workspace.language_server import (
    build_document_outline_tool,
    build_inspect_symbol_tool,
)
from loushang.harness.workspace.process._lsp_ports import (
    InspectSymbolRuntime as InspectSymbolRuntime,
)
from loushang.harness.workspace.process._lsp_queries import (
    DOCUMENT_OUTLINE_TOOL_NAME,
    INSPECT_SYMBOL_TOOL_NAME,
    MAX_DOCUMENT_OUTLINE_DEPTH,
    MAX_DOCUMENT_OUTLINE_RESULTS,
    MAX_HOVER_CONTENT_CHARACTERS,
    MAX_INSPECT_SYMBOL_RESULTS,
    CodingLspTools,
)


def create_inspect_symbol_tool_definition(
    runtime: InspectSymbolRuntime,
) -> ToolDefinition:
    """Create the bounded semantic-query tool over an injected binding."""

    return build_inspect_symbol_tool(
        lambda **inputs: runtime.inspect_symbol(**inputs),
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
        max_results=MAX_INSPECT_SYMBOL_RESULTS,
    )


def create_document_outline_tool_definition(
    runtime: InspectSymbolRuntime,
) -> ToolDefinition:
    """Create the bounded, hierarchy-preserving document outline tool."""

    return build_document_outline_tool(
        lambda **inputs: runtime.document_outline(**inputs),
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
        max_depth=MAX_DOCUMENT_OUTLINE_DEPTH,
        max_results=MAX_DOCUMENT_OUTLINE_RESULTS,
    )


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
