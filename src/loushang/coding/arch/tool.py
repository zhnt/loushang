"""Model-facing import-graph tool over the deterministic analyzer."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.tools.core import ToolDefinition
from loushang.harness.tools.workspace.import_graph.inspection import (
    MAX_INSPECT_IMPORT_GRAPH_BOUNDARY_RULES as MAX_INSPECT_IMPORT_GRAPH_BOUNDARY_RULES,
)
from loushang.harness.tools.workspace.import_graph.inspection import (
    MAX_INSPECT_IMPORT_GRAPH_EXCLUDES as MAX_INSPECT_IMPORT_GRAPH_EXCLUDES,
)
from loushang.harness.tools.workspace.import_graph.inspection import (
    MAX_INSPECT_IMPORT_GRAPH_LIMIT,
    _LocalImportGraphInspection,
    build_import_graph_inspection_tool,
    project_import_graph_inspection_result,
    validate_import_graph_inspection_request,
)
from loushang.harness.tools.workspace.import_graph.inspection import (
    BoundaryRuleInput as _BoundaryRuleInput,
)
from loushang.harness.tools.workspace.import_graph.inspection import (
    ImportGraphInspectionRuntime as ImportGraphInspectionRuntime,
)

INSPECT_IMPORT_GRAPH_TOOL_NAME = "inspect_import_graph"


class BoundaryRuleInput(_BoundaryRuleInput):
    """Wire shape of a boundary rule accepted by the Coding Tool."""


@dataclass
class ImportGraphToolRuntime(_LocalImportGraphInspection):
    """Keep one analyzer and its versioned per-file fact cache warm."""

    _root_escape_message = "import graph root must stay within the coding workspace"


def create_inspect_import_graph_tool_definition(
    *,
    runtime: ImportGraphInspectionRuntime | None = None,
) -> ToolDefinition:
    """Create the optional Coding architecture tool definition."""

    shared_runtime = runtime or ImportGraphToolRuntime()

    return build_import_graph_inspection_tool(
        lambda **inputs: shared_runtime.inspect(**inputs),
        name=INSPECT_IMPORT_GRAPH_TOOL_NAME,
        label="Inspect Import Graph",
        description=(
            "Inspect a bounded, deterministic import dependency view within the "
            "current coding workspace. Query summaries, cycles, edges, paths, "
            "hotspots, or boundary violations without returning the full graph."
        ),
        prompt_snippet=(
            "- inspect_import_graph: Query architecture dependency facts for a "
            "workspace source tree; prefer summary first and narrow follow-up queries."
        ),
        prompt_guidelines=(
            "Use inspect_import_graph for verifiable import dependencies, cycles, "
            "paths, hotspots, and boundary violations.",
            "Start with query=summary, then use bounded focused queries instead of "
            "requesting a complete dependency graph.",
        ),
        workspace_label="coding workspace",
    )


__all__ = [
    "INSPECT_IMPORT_GRAPH_TOOL_NAME",
    "MAX_INSPECT_IMPORT_GRAPH_LIMIT",
    "BoundaryRuleInput",
    "ImportGraphToolRuntime",
    "ImportGraphInspectionRuntime",
    "create_inspect_import_graph_tool_definition",
    "project_import_graph_inspection_result",
    "validate_import_graph_inspection_request",
]
