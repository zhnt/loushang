"""Model-facing import-graph tool over the deterministic analyzer."""

from __future__ import annotations

import inspect
from collections.abc import Awaitable
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Protocol

from loushang.harness.tools.authoring import (
    FilesystemActionAdapter,
    ToolContext,
    authorized_tool,
)
from loushang.harness.tools.core import ToolDefinition, tool
from loushang.harness.tools.workspace.import_graph.analysis import ImportGraphAnalyzer
from loushang.harness.tools.workspace.import_graph.inspection import (
    MAX_INSPECT_IMPORT_GRAPH_BOUNDARY_RULES as MAX_INSPECT_IMPORT_GRAPH_BOUNDARY_RULES,
)
from loushang.harness.tools.workspace.import_graph.inspection import (
    MAX_INSPECT_IMPORT_GRAPH_EXCLUDES as MAX_INSPECT_IMPORT_GRAPH_EXCLUDES,
)
from loushang.harness.tools.workspace.import_graph.inspection import (
    MAX_INSPECT_IMPORT_GRAPH_LIMIT,
    _LocalImportGraphInspection,
    project_import_graph_inspection_result,
    validate_import_graph_inspection_request,
)
from loushang.harness.tools.workspace.import_graph.inspection import (
    BoundaryRuleInput as _BoundaryRuleInput,
)

INSPECT_IMPORT_GRAPH_TOOL_NAME = "inspect_import_graph"


class BoundaryRuleInput(_BoundaryRuleInput):
    """Wire shape of a boundary rule accepted by the Coding Tool."""


class ImportGraphInspectionRuntime(Protocol):
    """Structural runtime accepted by the direct and Capability Tool paths."""

    def inspect(
        self,
        *,
        workspace: str | Path,
        root: str = ".",
        package_prefix: str | None = None,
        language: str = "auto",
        granularity: str = "module",
        imports: str = "eager",
        query: str = "summary",
        source: str | None = None,
        target: str | None = None,
        limit: int = 100,
        excludes: list[str] | None = None,
        boundary_rules: list[BoundaryRuleInput] | None = None,
        refresh_cache: bool = False,
        signal: object | None = None,
    ) -> dict[str, object] | Awaitable[dict[str, object]]: ...


@dataclass
class ImportGraphToolRuntime(_LocalImportGraphInspection):
    """Keep one analyzer and its versioned per-file fact cache warm."""

    analyzer: ImportGraphAnalyzer = field(default_factory=ImportGraphAnalyzer)
    _root_escape_message = "import graph root must stay within the coding workspace"


def create_inspect_import_graph_tool_definition(
    *,
    runtime: ImportGraphInspectionRuntime | None = None,
) -> ToolDefinition:
    """Create the optional Coding architecture tool definition."""

    shared_runtime = runtime or ImportGraphToolRuntime()

    @tool(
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
        schema_overrides={
            "properties": {
                "root": {
                    "type": "string",
                    "description": (
                        "Workspace-relative source root, or an absolute path contained "
                        "by the current coding workspace."
                    ),
                },
                "language": {
                    "type": "string",
                    "description": "Language provider id, or auto to detect one.",
                },
                "granularity": {"type": "string", "enum": ["module", "subsystem"]},
                "imports": {"type": "string", "enum": ["eager", "all"]},
                "query": {
                    "type": "string",
                    "enum": [
                        "summary",
                        "cycles",
                        "edges",
                        "path",
                        "hotspots",
                        "boundaries",
                    ],
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": MAX_INSPECT_IMPORT_GRAPH_LIMIT,
                },
            }
        },
    )
    async def inspect_import_graph(
        ctx: ToolContext,
        root: str,
        package_prefix: str | None = None,
        language: str = "auto",
        granularity: str = "module",
        imports: str = "eager",
        query: str = "summary",
        source: str | None = None,
        target: str | None = None,
        limit: int = 100,
        excludes: list[str] | None = None,
        boundary_rules: list[BoundaryRuleInput] | None = None,
        refresh_cache: bool = False,
    ) -> dict[str, object]:
        if ctx.cwd is None:
            raise RuntimeError("inspect_import_graph requires a coding workspace")
        result = shared_runtime.inspect(
            workspace=ctx.cwd,
            root=root,
            package_prefix=package_prefix,
            language=language,
            granularity=granularity,
            imports=imports,
            query=query,
            source=source,
            target=target,
            limit=limit,
            excludes=excludes,
            boundary_rules=boundary_rules,
            refresh_cache=refresh_cache,
            signal=ctx.signal,
        )
        return await result if inspect.isawaitable(result) else result

    definition = authorized_tool(
        inspect_import_graph,
        action=FilesystemActionAdapter(
            operation="read",
            path_argument="root",
            default_path=".",
        ),
    )
    return replace(definition, execution_mode="sequential")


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
