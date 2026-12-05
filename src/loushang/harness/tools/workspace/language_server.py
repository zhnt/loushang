"""Workspace Tool bindings for admitted language-server queries."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import asdict
from typing import TYPE_CHECKING, Never

from loushang.harness.tools.authoring import ToolContext, direct_tool
from loushang.harness.tools.core import ToolDefinition, tool

if TYPE_CHECKING:
    from _typeshed import DataclassInstance


class DormantLanguageServerTools:
    """Allow the original tool factories to describe a dormant language server."""

    async def inspect_symbol(self, **_kwargs: object) -> Never:
        raise RuntimeError("activate the LSP tools before calling them")

    async def document_outline(self, **_kwargs: object) -> Never:
        raise RuntimeError("activate the LSP tools before calling them")


def build_inspect_symbol_tool(
    query_runtime: Callable[..., Awaitable[DataclassInstance]],
    *,
    name: str,
    label: str,
    description: str,
    prompt_snippet: str,
    prompt_guidelines: tuple[str, ...],
    max_results: int,
) -> ToolDefinition:
    """Bind the bounded Workspace query to the original language-server runtime."""

    @tool(
        name=name,
        label=label,
        description=description,
        prompt_snippet=prompt_snippet,
        prompt_guidelines=prompt_guidelines,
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
                    "maximum": max_results,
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
        result = await query_runtime(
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


def build_document_outline_tool(
    query_runtime: Callable[..., Awaitable[DataclassInstance]],
    *,
    name: str,
    label: str,
    description: str,
    prompt_snippet: str,
    prompt_guidelines: tuple[str, ...],
    max_depth: int,
    max_results: int,
) -> ToolDefinition:
    """Bind the bounded Workspace query to the original language-server runtime."""

    @tool(
        name=name,
        label=label,
        description=description,
        prompt_snippet=prompt_snippet,
        prompt_guidelines=prompt_guidelines,
        schema_overrides={
            "properties": {
                "depth": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": max_depth,
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": max_results,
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
        result = await query_runtime(
            path=path,
            depth=depth,
            limit=limit,
            correlation_id=ctx.tool_call_id,
            signal=ctx.signal,
        )
        return asdict(result)

    return direct_tool(document_outline)
