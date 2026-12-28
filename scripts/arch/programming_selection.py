"""Local isolation probe. Run one case per fresh managed pytest invocation."""

import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

_ARCH = (
    "loushang.harness.coding.arch",
    "loushang.coding.arch",
    "loushang.harness.capabilities.import_graph_provider",
    "loushang.harness.tools.workspace.import_graph",
)
_LSP = (
    "loushang.harness.coding.lsp",
    "loushang.coding.lsp",
    "loushang.harness.capabilities.language_server_provider",
    "loushang.harness.tools.workspace.language_server",
    "loushang.harness.workspace.process.language_server_discovery",
    "loushang.harness.workspace.process._lsp_runtime",
    "loushang.harness.workspace.process._lsp_client",
    "loushang.harness.workspace.process._lsp_supervisor",
)


@pytest.mark.parametrize("area", ["none", "arch", "lsp", "both"])
def test_selection(area: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    forbidden = (() if area in ("arch", "both") else _ARCH) + (
        () if area in ("lsp", "both") else _LSP
    )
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
    from loushang.harness.resource_catalog import bootstrap_projection, components
    from loushang.harness.workspace.process.host import ProcessHost

    assert execution and not attempts
    compositions = []
    launches = []
    original = components.compose_resource_catalog

    def observe(*args, **kwargs):
        snapshot = original(*args, **kwargs)
        compositions.append(kwargs["catalog_generation"])
        return snapshot

    async def forbid_launch(*args, **kwargs):
        launches.append(True)
        pytest.fail("unrelated read launched a process")

    for module in (bootstrap_projection, components):
        monkeypatch.setattr(module, "compose_resource_catalog", observe)
    monkeypatch.setattr(ProcessHost, "start", forbid_launch)
    settings = SettingsManager(
        ControlConfig(
            capabilities={
                "coding.arch": "always" if area in ("arch", "both") else "disabled",
                "coding.lsp": "always" if area in ("lsp", "both") else "disabled",
            }
        )
    )
    runtime = default_runtime_builder(
        args=SimpleNamespace(
            no_tools=False, no_builtin_tools=False, tools=(), no_session=True
        ),
        cwd=tmp_path,
        session_dir=tmp_path / "sessions",
        services=create_services(settings_manager=settings),
        tool_registry=build_builtin_tool_registry(settings_manager=settings),
    )
    session = asyncio.run(runtime.create_session(cwd=str(tmp_path)))
    try:
        startup = len(compositions)
        assert startup > 0
        names = {tool.name for tool in session.get_all_tools()}
        assert ("inspect_import_graph" in names) == (area in ("arch", "both"))
        assert ("inspect_symbol" in names) == (area in ("lsp", "both"))
        (tmp_path / "sample.txt").write_text("visible-data", encoding="utf-8")
        read = next(tool for tool in session.agent.tools if tool.name == "read")
        result = asyncio.run(read.execute("selection-read", {"path": "sample.txt"}))
        assert "visible-data" in str(result.content)
        assert names == {tool.name for tool in session.get_all_tools()}
        assert len(compositions) == startup
        print(
            area,
            "startup compositions",
            startup,
            "extra compositions",
            len(compositions) - startup,
        )
    finally:
        asyncio.run(session.dispose())
    assert not attempts and not launches
