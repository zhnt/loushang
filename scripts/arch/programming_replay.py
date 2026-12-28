"""Manual three-run replay. Use one private empty directory across revisions."""

import asyncio
import os
from pathlib import Path

import pytest

from loushang.ai.model import Capabilities, Model
from loushang.ai.types import TextPart, UserMessage
from loushang.coding.composition import bootstrap
from loushang.coding.control import ControlConfig, SettingsManager
from loushang.coding.session.manager import SessionManager


@pytest.mark.parametrize("stage", ["seed", "upgrade", "rollback"])
def test_programming_replay(stage, monkeypatch):
    root = Path(os.environ["PROGRAMMING_REPLAY"]).resolve(strict=True)
    assert (
        root.name.startswith("programming-replay.") and root.stat().st_mode & 0o077 == 0
    )
    assert Path(bootstrap.__file__).resolve().is_relative_to(Path.cwd() / "src")
    workspace = root / "workspace"
    monkeypatch.setenv("LOUSHANG_HOME", str(root / "home"))
    if stage == "seed":
        workspace.mkdir()
        (workspace / "pkg").mkdir()
        (workspace / "pkg/sample.py").write_text("import sys\n")
    settings = SettingsManager(
        ControlConfig(capabilities={"coding.arch": "always", "coding.lsp": "disabled"}),
        global_settings_path=root / "global.json",
        project_settings_path=workspace / ".loushang/settings.json",
    )
    model = Model(
        id="replay",
        name="Replay",
        provider="faux",
        endpoint="anthropic-messages",
        capabilities=Capabilities(
            input=("text",), context_window=128000, max_tokens=4096
        ),
    )

    async def exercise(prior=None):
        if prior:
            path = Path((root / prior).read_text())
            assert path.resolve().is_relative_to(root)
            original = path.read_bytes()
            manager = await SessionManager.load(path)
        else:
            manager = await SessionManager.new_with_composition(
                session_dir=root / "sessions",
                cwd=str(workspace),
                composition_set="coding-architecture",
                persist=True,
            )
        session = bootstrap.create_agent_session(
            session_manager=manager,
            model=model,
            services=bootstrap.create_services(settings_manager=settings),
        )
        try:
            await session.prepare_model_call_runtime()
            names = set(session.get_active_tool_names())
            assert "inspect_import_graph" in names and "inspect_symbol" not in names
            tool = next(
                t for t in session.agent.tools if t.name == "inspect_import_graph"
            )
            summary = await tool.execute("replay", {"root": "pkg", "query": "summary"})
            assert summary.details["cache"]["hits" if prior else "misses"] == 1 or (
                not prior and summary.details["cache"]["hits"] == 1
            )
            if not prior:
                await manager.append_message(
                    UserMessage(
                        role="user",
                        content=[TextPart(type="text", text=stage)],
                        timestamp=0.0,
                    )
                )
                (root / stage).write_text(str(manager.get_session_file()))
        finally:
            await session.dispose()
        if prior:
            assert path.read_bytes().startswith(original)

    async def journey():
        if stage != "seed":
            await exercise("seed")
        if stage == "rollback":
            await exercise("upgrade")
        await exercise()

    asyncio.run(journey())
