"""Local isolation probe. Run one case per fresh managed pytest invocation."""

import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

_ARCH = (
    "loushang.coding.arch",
    "loushang.harness.capabilities.import_graph_provider",
    "loushang.harness.tools.workspace.import_graph",
)
_LSP = (
    "loushang.coding.lsp",
    "loushang.harness.capabilities.language_server_provider",
    "loushang.harness.tools.workspace.language_server",
    "loushang.harness.workspace.process.language_server_discovery",
    "loushang.harness.workspace.process._lsp_runtime",
    "loushang.harness.workspace.process._lsp_client",
    "loushang.harness.workspace.process._lsp_supervisor",
)


@pytest.mark.parametrize("area", ["none", "arch", "lsp"])
def test_selection(area: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    forbidden = (() if area == "arch" else _ARCH) + (() if area == "lsp" else _LSP)
    attempts = []

    class Observer:
        def find_spec(self, fullname, path, target=None):
            if fullname.startswith(forbidden):
                attempts.append(fullname)
            return None

    assert not [m for m in sys.modules if m.startswith(forbidden)]
    monkeypatch.setattr(sys, "meta_path", [Observer(), *sys.meta_path])
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    from loushang.coding.cli.__main__ import (
        build_builtin_tool_registry,
        default_runtime_builder,
    )
    from loushang.coding.composition.bootstrap import create_services
    from loushang.coding.hosted import execution
    from loushang.harness.config.agent import ControlConfig, SettingsManager

    assert execution and not attempts
    settings = SettingsManager(ControlConfig(capabilities={
        "coding.arch": "always" if area == "arch" else "disabled",
        "coding.lsp": "always" if area == "lsp" else "disabled",
    }))
    runtime = default_runtime_builder(
        args=SimpleNamespace(no_tools=False, no_builtin_tools=False, tools=(), no_session=True),
        cwd=tmp_path, session_dir=tmp_path / "sessions",
        services=create_services(settings_manager=settings),
        tool_registry=build_builtin_tool_registry(settings_manager=settings),
    )
    session = asyncio.run(runtime.create_session(cwd=str(tmp_path)))
    try:
        names = {tool.name for tool in session.get_all_tools()}
        assert ("inspect_import_graph" in names) == (area == "arch")
        assert ("inspect_symbol" in names) == (area == "lsp")
        (tmp_path / "sample.txt").write_text("visible-data", encoding="utf-8")
        read = next(tool for tool in session.agent.tools if tool.name == "read")
        result = asyncio.run(read.execute("selection-read", {"path": "sample.txt"}))
        assert "visible-data" in str(result.content)
    finally:
        asyncio.run(session.dispose())
    assert not attempts
