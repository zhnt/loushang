"""Local-only analysis for a caller-authorized workspace."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import ClassVar, cast

from loushang.harness.tools.workspace.import_graph.analysis import ImportGraphAnalyzer
from loushang.harness.tools.workspace.import_graph.inspection import (
    BoundaryRuleInput,
    project_import_graph_inspection_result,
    validate_import_graph_inspection_request,
)
from loushang.harness.tools.workspace.import_graph.model import (
    ImportGranularity,
    ImportSelection,
)
from loushang.harness.tools.workspace.runtime import raise_if_tool_aborted
from loushang.harness.workspace.paths import resolve_path_inside_workspace


@dataclass
class LocalImportGraphInspection:
    """Run a bounded query through a caller-owned local analyzer."""

    analyzer: ImportGraphAnalyzer = field(default_factory=ImportGraphAnalyzer)
    _root_escape_message: ClassVar[str] = "analysis root must stay in the workspace"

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
        return self._project(
            workspace=workspace,
            root=root,
            package_prefix=package_prefix,
            language=language,
            granularity=granularity,
            imports=imports,
            queries=(query,),
            source=source,
            target=target,
            limit=limit,
            excludes=excludes,
            boundary_rules=boundary_rules,
            refresh_cache=refresh_cache,
            signal=signal,
        )[0]

    def summary_and_cycles(
        self,
        *,
        workspace: str | Path,
        root: str = ".",
        package_prefix: str | None = None,
        limit: int = 100,
        signal: object | None = None,
    ) -> tuple[dict[str, object], dict[str, object]]:
        """Project summary and cycle evidence from exactly one local scan."""
        summary, cycles = self._project(
            workspace=workspace,
            root=root,
            package_prefix=package_prefix,
            language="auto",
            granularity="module",
            imports="eager",
            queries=("summary", "cycles"),
            source=None,
            target=None,
            limit=limit,
            excludes=None,
            boundary_rules=None,
            refresh_cache=False,
            signal=signal,
        )
        return summary, cycles

    def _project(
        self,
        *,
        workspace: str | Path,
        root: str,
        package_prefix: str | None,
        language: str,
        granularity: str,
        imports: str,
        queries: tuple[str, ...],
        source: str | None,
        target: str | None,
        limit: int,
        excludes: list[str] | None,
        boundary_rules: list[BoundaryRuleInput] | None,
        refresh_cache: bool,
        signal: object | None,
    ) -> tuple[dict[str, object], ...]:
        raise_if_tool_aborted(signal)
        if not isinstance(root, str) or not root.strip():
            raise ValueError("import graph root must be a non-empty path")
        workspace_root = Path(workspace).expanduser().resolve()
        resolved_root = resolve_path_inside_workspace(
            root,
            workspace_root,
            error_type=PermissionError,
            message=self._root_escape_message,
        )
        for query in queries:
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
        results = tuple(
            project_import_graph_inspection_result(
                graph,
                query=query,
                source=source,
                target=target,
                limit=limit,
                boundary_rules=boundary_rules,
            )
            for query in queries
        )
        raise_if_tool_aborted(signal)
        return results
