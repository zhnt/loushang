"""Pair tool identities and factories without starting or retaining a server."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial

from loushang.harness.tools.core import ToolDefinition
from loushang.harness.tools.workspace.language_server import (
    create_document_outline_tool_definition,
    create_inspect_symbol_tool_definition,
)
from loushang.harness.workspace.process.lsp_contracts import (
    CodeQueryResult,
    DocumentOutlineResult,
    InspectSymbolRuntime,
)
from loushang.harness.workspace.semantic_names import (
    DOCUMENT_OUTLINE_TOOL_NAME,
    INSPECT_SYMBOL_TOOL_NAME,
)

_Factory = Callable[[InspectSymbolRuntime], ToolDefinition]


@dataclass(frozen=True, slots=True)
class _LiveQueries:
    """Resolve the exact retained lease on each operation, including old tools."""

    resolve: Callable[[], InspectSymbolRuntime]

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
        return await self.resolve().inspect_symbol(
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
        return await self.resolve().document_outline(
            path=path,
            depth=depth,
            limit=limit,
            correlation_id=correlation_id,
            signal=signal,
        )


@dataclass(frozen=True, slots=True)
class SemanticToolPack:
    entries: tuple[tuple[str, _Factory], ...]

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(name for name, _ in self.entries)

    def definitions(self, runtime: InspectSymbolRuntime) -> tuple[ToolDefinition, ...]:
        definitions = tuple(build(runtime) for _, build in self.entries)
        if tuple(item.name for item in definitions) != self.names:
            raise ValueError("Semantic tool identities changed during construction")
        return definitions

    def bind(
        self, resolve: Callable[[], InspectSymbolRuntime]
    ) -> tuple[ToolDefinition, ...]:
        return self.definitions(_LiveQueries(resolve))


def semantic_tool_pack(*, workspace_label: str) -> SemanticToolPack:
    return SemanticToolPack(
        (
            (DOCUMENT_OUTLINE_TOOL_NAME, create_document_outline_tool_definition),
            (
                INSPECT_SYMBOL_TOOL_NAME,
                partial(
                    create_inspect_symbol_tool_definition,
                    workspace_label=workspace_label,
                ),
            ),
        )
    )
