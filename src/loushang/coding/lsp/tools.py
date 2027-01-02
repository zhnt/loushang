"""Coding's model-facing tool and result bindings for Workspace semantic queries."""

from __future__ import annotations

from loushang.harness.tools.core import ToolDefinition
from loushang.harness.tools.workspace.language_server import (
    create_document_outline_tool_definition as create_document_outline_tool_definition,
)
from loushang.harness.tools.workspace.language_server import (
    create_inspect_symbol_tool_definition as _create_inspect_symbol_tool_definition,
)
from loushang.harness.workspace.process.lsp_contracts import (
    DOCUMENT_OUTLINE_TOOL_NAME,
    INSPECT_SYMBOL_TOOL_NAME,
    MAX_DOCUMENT_OUTLINE_DEPTH,
    MAX_DOCUMENT_OUTLINE_RESULTS,
    MAX_HOVER_CONTENT_CHARACTERS,
    MAX_INSPECT_SYMBOL_RESULTS,
    CodingLspTools,
)
from loushang.harness.workspace.process.lsp_contracts import (
    InspectSymbolRuntime as InspectSymbolRuntime,
)


def create_inspect_symbol_tool_definition(
    runtime: InspectSymbolRuntime,
) -> ToolDefinition:
    """Create the bounded semantic-query tool over an injected binding."""
    return _create_inspect_symbol_tool_definition(runtime, workspace_label="Coding workspace")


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
