"""Standalone semantic client. Run in a fresh managed pytest interpreter."""

import asyncio
import sys
from types import SimpleNamespace

import pytest

from loushang.harness.coding.lsp import SemanticToolPack, semantic_tool_pack
from loushang.harness.runtime.bindings import RuntimeBindingState
from loushang.harness.tools import ToolContext
from loushang.harness.tools.workspace.wrapper import wrap_tool_definition
from loushang.harness.workspace.process.lsp_contracts import (
    CodeQueryResult,
    DocumentOutlineResult,
)


def test_independent_semantic_client(tmp_path):
    calls = []

    class Queries:
        async def inspect_symbol(self, **kwargs):
            calls.append(kwargs)
            return CodeQueryResult((), 0, False, "local", 1)

        async def document_outline(self, **kwargs):
            calls.append(kwargs)
            return DocumentOutlineResult((), 0, False, "local", 1)

    state = RuntimeBindingState(Queries())
    lease = state.capture()
    pack = semantic_tool_pack(workspace_label="analysis project")
    assert pack.names == ("document_outline", "inspect_symbol")

    def fail(runtime):
        raise ValueError("second factory refused")

    published = []
    broken = SemanticToolPack((pack.entries[0], (pack.names[1], fail)))
    with pytest.raises(ValueError, match="second factory refused"):
        published.extend(broken.bind(lease.require))
    assert not published and not calls
    outline, symbol = [
        wrap_tool_definition(
            item,
            context_provider=lambda *, tool_call_id: ToolContext(
                tool_call_id=tool_call_id, cwd=str(tmp_path)
            ),
        )
        for item in pack.bind(lease.require)
    ]
    assert not calls
    signal = SimpleNamespace(aborted=False)
    args = {"path": "file.py", "line": 1, "character": 1}
    asyncio.run(outline.execute("outline", {"path": "file.py"}, signal=signal))
    asyncio.run(symbol.execute("symbol", args, signal=signal))
    assert [item["correlation_id"] for item in calls] == ["outline", "symbol"]
    assert all(item["signal"] is signal for item in calls)
    state.invalidate()
    with pytest.raises(RuntimeError, match="stale"):
        asyncio.run(symbol.execute("stale", args))
    assert len(calls) == 2
    assert not [
        m
        for m in sys.modules
        if m.startswith(
            (
                "loushang.coding",
                "loushang.harness.coding.arch",
                "loushang.harness.tools.workspace.import_graph",
            )
        )
    ]
