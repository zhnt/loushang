"""Run via the managed wrapper in a fresh interpreter, outside PR routes."""

import ast
import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from loushang.harness.coding.arch import LocalImportGraphInspection
from loushang.harness.tools.workspace.import_graph.providers.python import (
    PythonImportGraphProvider,
)


def test_analysis_client(tmp_path):
    package = tmp_path / "pkg"
    package.mkdir()
    left, right = package / "a.py", package / "b.py"
    left.write_text("import pkg.b\n")
    right.write_text("import pkg.a\n")
    (tmp_path / "unrelated.py").write_text("invalid !")
    client = LocalImportGraphInspection()
    scope = dict(workspace=tmp_path, root="pkg", package_prefix="pkg")
    scans, parses, reads = [], [], []
    scan, parse, read = PythonImportGraphProvider.scan, ast.parse, Path.read_bytes

    def count_scan(provider, root, **kwargs):
        scans.append(root)
        return scan(provider, root, **kwargs)

    def count_parse(text, *args, **kwargs):
        parses.append(kwargs.get("filename"))
        return parse(text, *args, **kwargs)

    def count_read(path):
        reads.append(path)
        return read(path)

    with (
        patch.object(PythonImportGraphProvider, "scan", count_scan),
        patch.object(ast, "parse", count_parse),
        patch.object(Path, "read_bytes", count_read),
    ):
        with pytest.raises(PermissionError):
            client.inspect(workspace=tmp_path, root="..")
        with pytest.raises(ValueError):
            client.summary_and_cycles(**scope, limit=0)
        with pytest.raises(RuntimeError, match="aborted"):
            client.inspect(**scope, signal=SimpleNamespace(aborted=True))
        assert not scans and not reads
        summary, cycles = client.summary_and_cycles(**scope)
        assert summary["cycles"] and cycles["cycles"]
        assert scans == [package] and len(parses) == 2
        assert sorted(reads) == [left, right]
        warm = client.inspect(**scope)
        assert warm["cache"]["hits"] == 2 and len(parses) == 2
        right.write_text("import pkg.c\n")
        changed = client.inspect(**scope)
        assert not changed["cycles"] and len(parses) == 3
        client.inspect(**scope, refresh_cache=True)
        assert len(parses) == 5 and set(reads) == {left, right}
    assert not [
        m
        for m in sys.modules
        if m.startswith(
            (
                "loushang.coding",
                "loushang.harness.coding.lsp",
                "loushang.harness.workspace.process._lsp_runtime",
            )
        )
    ]


def test_injected_refusal_never_constructs_local_runtime(monkeypatch, tmp_path):
    from loushang.coding.arch import tool

    class Refused:
        def __bool__(self):
            return False

        def inspect(self, **kwargs):
            raise PermissionError("denied")

    def unexpected():
        pytest.fail("local fallback")

    monkeypatch.setattr(tool, "ImportGraphToolRuntime", unexpected)
    from loushang.harness.tools import ToolContext
    from loushang.harness.tools.workspace.wrapper import wrap_tool_definition

    definition = tool.create_inspect_import_graph_tool_definition(runtime=Refused())
    wrapped = wrap_tool_definition(
        definition,
        context_provider=lambda *, tool_call_id: ToolContext(
            cwd=str(tmp_path), tool_call_id=tool_call_id
        ),
    )
    with pytest.raises(PermissionError, match="denied"):
        asyncio.run(wrapped.execute("refusal", {"root": "."}))
