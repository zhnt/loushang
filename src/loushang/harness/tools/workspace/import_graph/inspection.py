"""Bounded queries and Workspace generation views over the import graph analyzer."""

from __future__ import annotations

import inspect
from collections.abc import Awaitable
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import ClassVar, NotRequired, Protocol, TypedDict, cast

from loushang.harness.tools.authoring import (
    FilesystemActionAdapter,
    ToolContext,
    authorized_tool,
)
from loushang.harness.tools.core import ToolDefinition, tool
from loushang.harness.workspace.paths import resolve_path_inside_workspace
from loushang.harness.workspace.semantic_names import (
    INSPECT_IMPORT_GRAPH_TOOL_NAME as INSPECT_IMPORT_GRAPH_TOOL_NAME,
)

from ..runtime import raise_if_tool_aborted
from .analysis import (
    ImportGraphAnalyzer,
    project_import_provider_scan,
    query_import_graph,
)
from .cache import ImportFactCache
from .model import (
    IMPORT_GRAPH_GRANULARITIES,
    IMPORT_GRAPH_QUERIES,
    IMPORT_GRAPH_SELECTIONS,
    ArchitectureDiagnostic,
    BoundaryRule,
    ImportGranularity,
    ImportGraph,
    ImportGraphQuery,
    ImportSelection,
)
from .providers.python import (
    WorkspacePythonReadPort,
    WorkspacePythonSearchPort,
    scan_python_workspace,
)

MAX_INSPECT_IMPORT_GRAPH_LIMIT = 200
MAX_INSPECT_IMPORT_GRAPH_EXCLUDES = 100
MAX_INSPECT_IMPORT_GRAPH_BOUNDARY_RULES = 100


class BoundaryRuleInput(TypedDict):
    source: str
    target: str
    rule_id: NotRequired[str]


class ImportGraphInspectionRuntime(Protocol):
    """Bounded query port shared by local and workspace capability runtimes."""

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
class _LocalImportGraphInspection:
    """Run a bounded query through a caller-owned local analyzer."""

    analyzer: ImportGraphAnalyzer = field(default_factory=ImportGraphAnalyzer)
    _root_escape_message: ClassVar[str]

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
    ) -> dict[str, object]:
        raise_if_tool_aborted(signal)
        if not isinstance(root, str) or not root.strip():
            raise ValueError("import graph root must be a non-empty path")
        workspace_root = Path(workspace).expanduser().resolve()
        resolved_root = resolve_path_inside_workspace(
            root, workspace_root, error_type=PermissionError,
            message=self._root_escape_message,
        )
        validate_import_graph_inspection_request(
            granularity=granularity,
            imports=imports,
            query=query,
            limit=limit,
            excludes=excludes,
            boundary_rules=boundary_rules,
        )
        graph = self.analyzer.analyze(
            resolved_root,
            package_prefix=package_prefix,
            language=language,
            granularity=cast(ImportGranularity, granularity),
            imports=cast(ImportSelection, imports),
            excludes=tuple(excludes or ()),
            refresh_cache=refresh_cache,
        )
        raise_if_tool_aborted(signal)
        return project_import_graph_inspection_result(
            graph,
            query=query,
            source=source,
            target=target,
            limit=limit,
            boundary_rules=boundary_rules,
        )




def build_import_graph_inspection_tool(
    runtime: ImportGraphInspectionRuntime,
    *,
    workspace_label: str = "workspace",
) -> ToolDefinition:
    """Authorize a bounded import graph query through the Workspace tool Gateway."""

    @tool(
        name=INSPECT_IMPORT_GRAPH_TOOL_NAME,
        label="Inspect Import Graph",
        description=(
            "Inspect a bounded, deterministic import dependency view within the "
            f"current {workspace_label}. Query summaries, cycles, edges, paths, "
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
                        f"by the current {workspace_label}."
                    ),
                },
                "language": {
                    "type": "string",
                    "description": "Language provider id, or auto to detect one.",
                },
                "granularity": {"type": "string", "enum": list(IMPORT_GRAPH_GRANULARITIES)},
                "imports": {"type": "string", "enum": list(IMPORT_GRAPH_SELECTIONS)},
                "query": {
                    "type": "string",
                    "enum": list(IMPORT_GRAPH_QUERIES),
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
            raise RuntimeError(f"{INSPECT_IMPORT_GRAPH_TOOL_NAME} requires a {workspace_label}")
        result = runtime.inspect(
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


@dataclass(slots=True)
class WorkspaceImportGraph:
    """Retain the graph and diagnostics of one admitted Workspace generation."""

    workspace_root: Path
    workspace_read: WorkspacePythonReadPort = field(repr=False)
    workspace_search: WorkspacePythonSearchPort = field(repr=False)
    cache: ImportFactCache = field(repr=False)
    label: str
    _diagnostics: tuple[ArchitectureDiagnostic, ...] = field(
        default=(),
        init=False,
        repr=False,
    )
    _disposed: bool = field(default=False, init=False, repr=False)

    def dispose(self) -> None:
        self._disposed = True

    def _require_open(self) -> None:
        if self._disposed:
            raise RuntimeError(f"{self.label} Provider generation is disposed")


@dataclass(frozen=True, slots=True)
class WorkspaceImportGraphAnalysisView:
    _owner: WorkspaceImportGraph = field(repr=False)

    async def analyze(
        self,
        *,
        root: str = ".",
        package_prefix: str | None = None,
        language: str = "auto",
        granularity: ImportGranularity = "module",
        imports: ImportSelection = "eager",
        excludes: tuple[str, ...] = (),
        refresh_cache: bool = False,
        signal: object | None = None,
    ) -> ImportGraph:
        owner = self._owner
        owner._require_open()
        resolved_root = resolve_path_inside_workspace(
            root, owner.workspace_root, error_type=PermissionError,
            message=f"{owner.label} analysis root must stay in the workspace",
        )
        if language not in {"auto", "python"}:
            raise ValueError(
                f"unsupported import graph language {language!r}; "
                "available providers: python"
            )
        scan = await scan_python_workspace(
            resolved_root,
            package_prefix=package_prefix,
            excludes=excludes,
            read=owner.workspace_read,
            search=owner.workspace_search,
            cache=owner.cache,
            refresh_cache=refresh_cache,
            signal=signal,
        )
        graph = project_import_provider_scan(
            scan,
            root=resolved_root,
            package_prefix=package_prefix,
            granularity=granularity,
            imports=imports,
        )
        owner._diagnostics = graph.diagnostics
        return graph


@dataclass(frozen=True, slots=True)
class WorkspaceImportGraphToolView:
    _owner: WorkspaceImportGraph = field(repr=False)

    async def inspect(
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
    ) -> dict[str, object]:
        owner = self._owner
        owner._require_open()
        if Path(workspace).expanduser().resolve() != owner.workspace_root:
            raise PermissionError(
                f"{owner.label} Tool workspace does not match its Provider scope"
            )
        validate_import_graph_inspection_request(
            granularity=granularity,
            imports=imports,
            query=query,
            limit=limit,
            excludes=excludes,
            boundary_rules=boundary_rules,
        )
        graph = await WorkspaceImportGraphAnalysisView(owner).analyze(
            root=root,
            package_prefix=package_prefix,
            language=language,
            granularity=cast(ImportGranularity, granularity),
            imports=cast(ImportSelection, imports),
            excludes=tuple(excludes or ()),
            refresh_cache=refresh_cache,
            signal=signal,
        )
        return project_import_graph_inspection_result(
            graph,
            query=query,
            source=source,
            target=target,
            limit=limit,
            boundary_rules=boundary_rules,
        )


@dataclass(frozen=True, slots=True)
class WorkspaceImportGraphDiagnosticsView:
    _owner: WorkspaceImportGraph = field(repr=False)

    def current(self) -> tuple[ArchitectureDiagnostic, ...]:
        self._owner._require_open()
        return self._owner._diagnostics


def validate_import_graph_inspection_request(
    *,
    granularity: str,
    imports: str,
    query: str,
    limit: int,
    excludes: list[str] | None,
    boundary_rules: list[BoundaryRuleInput] | None,
) -> None:
    if granularity not in IMPORT_GRAPH_GRANULARITIES:
        raise ValueError(f"unsupported import graph granularity: {granularity!r}")
    if imports not in IMPORT_GRAPH_SELECTIONS:
        raise ValueError(f"unsupported import selection: {imports!r}")
    if query not in IMPORT_GRAPH_QUERIES:
        raise ValueError(f"unsupported import graph query: {query!r}")
    if not isinstance(limit, int) or isinstance(limit, bool):
        raise TypeError("query limit must be an integer")
    if not 1 <= limit <= MAX_INSPECT_IMPORT_GRAPH_LIMIT:
        raise ValueError(
            f"query limit must be between 1 and {MAX_INSPECT_IMPORT_GRAPH_LIMIT}"
        )
    if excludes is not None and len(excludes) > MAX_INSPECT_IMPORT_GRAPH_EXCLUDES:
        raise ValueError(
            f"too many exclude patterns; maximum is {MAX_INSPECT_IMPORT_GRAPH_EXCLUDES}"
        )
    if excludes is not None and any(not isinstance(value, str) for value in excludes):
        raise TypeError("exclude patterns must be strings")
    if (
        boundary_rules is not None
        and len(boundary_rules) > MAX_INSPECT_IMPORT_GRAPH_BOUNDARY_RULES
    ):
        raise ValueError(
            "too many boundary rules; maximum is "
            f"{MAX_INSPECT_IMPORT_GRAPH_BOUNDARY_RULES}"
        )


def project_import_graph_inspection_result(
    graph: ImportGraph,
    *,
    query: str,
    source: str | None,
    target: str | None,
    limit: int,
    boundary_rules: list[BoundaryRuleInput] | None,
) -> dict[str, object]:
    """Project a source-backed graph into the bounded Tool result contract."""

    result = query_import_graph(
        graph,
        cast(ImportGraphQuery, query),
        source=source,
        target=target,
        limit=limit,
        boundary_rules=_boundary_rules(boundary_rules or []),
    )
    _bound_tool_payload(result, query=cast(ImportGraphQuery, query), limit=limit)
    result["cache"] = asdict(graph.cache_stats)
    return result


def _boundary_rules(values: list[BoundaryRuleInput]) -> tuple[BoundaryRule, ...]:
    rules: list[BoundaryRule] = []
    for value in values:
        if not isinstance(value, dict):
            raise TypeError("boundary rules must be objects")
        source = value.get("source")
        target = value.get("target")
        rule_id = value.get("rule_id", "")
        if not isinstance(source, str) or not isinstance(target, str):
            raise TypeError("boundary rule source and target must be strings")
        if not isinstance(rule_id, str):
            raise TypeError("boundary rule id must be a string")
        rules.append(BoundaryRule(source=source, target=target, rule_id=rule_id))
    return tuple(rules)


def _bound_tool_payload(
    payload: dict[str, object],
    *,
    query: ImportGraphQuery,
    limit: int,
) -> None:
    cycle_member_limit = min(limit, 20)
    if query == "summary":
        members_truncated = False
        for key in ("cycles", "eager_cycles", "typing_cycles"):
            cycles = payload.get(key)
            if not isinstance(cycles, list):
                continue
            for index, cycle in enumerate(cycles):
                if not isinstance(cycle, list):
                    continue
                members_truncated = members_truncated or len(cycle) > cycle_member_limit
                cycles[index] = cycle[:cycle_member_limit]
        payload["cycle_members_truncated"] = members_truncated
        return
    if query == "cycles":
        cycles = payload.get("cycles")
        if not isinstance(cycles, list):
            return
        for cycle in cycles:
            if not isinstance(cycle, dict):
                continue
            nodes = cycle.get("nodes")
            if not isinstance(nodes, list):
                continue
            cycle["nodes"] = nodes[:cycle_member_limit]
            cycle["nodes_truncated"] = len(nodes) > cycle_member_limit
        return
    if query == "path":
        nodes = payload.get("nodes")
        edges = payload.get("edges")
        if not isinstance(nodes, list) or not isinstance(edges, list):
            return
        payload["nodes"] = nodes[:limit]
        payload["edges"] = edges[: max(0, limit - 1)]
        payload["truncated"] = len(nodes) > limit
