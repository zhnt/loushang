"""Manual distribution replay. Set PLUGIN_BASELINE_SRC to a V2 checkout's src.

Invoke this file explicitly with scripts/dev/run_pytest.py. The subprocesses
share only a test workspace and the wrapper's private runtime namespace.
"""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path


def test_round_trip(tmp_path: Path) -> None:
    old = Path(os.environ["PLUGIN_BASELINE_SRC"]).resolve(strict=True)
    new = Path(__file__).resolve().parents[2] / "src"
    assert old != new
    for stage, src in (("install", old), ("upgrade", new), ("rollback", old)):
        subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), stage, str(tmp_path)],
            cwd=src.parent,
            env={
                **os.environ,
                "PYTHONPATH": os.pathsep.join((str(src), str(src.parent))),
            },
            check=True,
        )


async def replay(stage: str, root: Path) -> None:
    from loushang import plugin
    from loushang.plugin._coding_data_wheel_validation import validate_coding_data_wheel
    from tests.coding import test_workspace_storage_compatibility as fixture

    assert Path(plugin.__file__).resolve().is_relative_to(Path.cwd() / "src")
    workspace = root / "workspace"
    settings = workspace / ".loushang/settings.json"
    layout = fixture.resolve_coding_plugin_lifecycle_state_layout(workspace)
    state = root / "observations.json"
    initial = stage == "install"
    if initial:
        settings.parent.mkdir(parents=True)
        settings.write_text('{"disabled_plugins":["coding.arch.default"]}')
    services = fixture.create_services(
        settings_manager=fixture.SettingsManager(
            global_settings_path=root / "global.json", project_settings_path=settings
        )
    )
    if initial:
        manager = await fixture.SessionManager.new_with_composition(
            session_dir=root / "sessions", cwd=str(workspace), persist=True
        )
    else:
        expected = json.loads(state.read_text())
        manager = await fixture.SessionManager.load(Path(expected["file"]))
    session = fixture.create_agent_session(
        session_manager=manager, services=services, model=fixture._model()
    )
    try:
        await session.prepare_model_call_runtime()
        tools = sorted(session.get_active_tool_names())
        assert "read" in tools
        if initial:
            await manager.append_message(
                fixture.UserMessage(
                    role="user",
                    content=[fixture.TextPart(type="text", text="SDK replay")],
                    timestamp=0.0,
                )
            )
    finally:
        await session.dispose()
    transcript = manager.get_session_file()
    assert transcript and b"SDK replay" in transcript.read_bytes()
    assert json.loads(settings.read_text())["disabled_plugins"] == [
        "coding.arch.default"
    ]
    current = {
        "file": str(transcript),
        "tools": tools,
        "settings": settings.read_text(),
        "lock": json.loads(layout.package_lockfile.read_text()),
    }
    if initial:
        state.write_text(json.dumps(current))
        (root / "original").write_bytes(transcript.read_bytes())
    else:
        assert current == expected
        assert transcript.read_bytes().startswith((root / "original").read_bytes())

    skill = b"---\nname: review\ndescription: Review files\n---\n# Review\n"
    wheel = plugin.write_coding_data_skill_wheel(
        root / stage,
        plugin_id="reviewpack",
        version="1",
        contribution_id="review-skill",
        skill_name="review",
        skill_document=skill,
    )
    for other in root.glob("*/*.whl"):
        assert other.read_bytes() == wheel.read_bytes()
        report = validate_coding_data_wheel(other)
        assert report["valid"], report


async def observe_builtins(root: Path, stage: str) -> None:
    import pytest

    from loushang.coding.control import ControlConfig
    from loushang.harness.resources.plugins.selection import PluginDeclarationBatch
    from tests.coding import test_workspace_storage_compatibility as fixture

    assert (
        Path(sys.modules["loushang"].__file__ or "")
        .resolve()
        .is_relative_to(Path.cwd() / "src")
    )
    original = PluginDeclarationBatch.__post_init__
    observed: dict[str, dict[str, object]] = {}

    def after_validation(batch: PluginDeclarationBatch) -> None:
        original(batch)
        for item in batch.declarations:
            entries = observed.setdefault(item.plugin_id, {})
            value = [item.fingerprint, item.to_dict()]
            assert entries.setdefault(item.contribution_id, value) == value

    workspace = root / "workspace"
    saved = root / "transcript"
    if stage == "old":
        workspace.mkdir()
        manager = await fixture.SessionManager.new_with_composition(
            session_dir=root / "sessions",
            cwd=str(workspace),
            composition_set="coding-architecture",
            persist=True,
        )
    else:
        manager = await fixture.SessionManager.load(Path(saved.read_text()))
    services = fixture.create_services(
        settings_manager=fixture.SettingsManager(
            ControlConfig(
                capabilities={"coding.arch": "always", "coding.lsp": "always"}
            )
        )
    )
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(PluginDeclarationBatch, "__post_init__", after_validation)
        session = fixture.create_agent_session(
            session_manager=manager,
            services=services,
            model=fixture._model(),
            composition_set="coding-architecture",
        )
        try:
            await session.prepare_model_call_runtime()
            assembly = session._coding_capability_plugin_assembly
            assert assembly and session._coding_base_product_compilation
            for name in ("coding.arch.default", "coding.lsp.default"):
                assert assembly.tool_owner_for(name) is not None
            if stage == "old":
                await manager.append_message(
                    fixture.UserMessage(
                        role="user",
                        content=[
                            fixture.TextPart(
                                type="text", text="keep installed selection"
                            )
                        ],
                        timestamp=0.0,
                    )
                )
                saved.write_text(str(manager.get_session_file()))
        finally:
            await session.dispose()
    assert {
        "coding.base",
        "coding.lsp.default",
        "coding.arch.default",
    } <= observed.keys(), observed
    (root / stage).write_text(json.dumps(observed, sort_keys=True))


def test_sealed_builtins(tmp_path: Path) -> None:
    """Private Arch inputs are scoped to one installation and one persisted Session."""
    old = Path(os.environ["PLUGIN_BASELINE_SRC"]).resolve(strict=True)
    new = Path(__file__).resolve().parents[2] / "src"
    assert old != new
    for stage, src in (("old", old), ("new", new), ("restored", old)):
        subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), stage, str(tmp_path)],
            cwd=src.parent,
            env={
                **os.environ,
                "PYTHONPATH": os.pathsep.join((str(src), str(src.parent))),
                "LOUSHANG_HOME": str(tmp_path / "home"),
            },
            check=True,
        )
        before = json.loads((tmp_path / "old").read_text())
        after = json.loads((tmp_path / stage).read_text())
        assert after.keys() == before.keys()
        for name in before:
            assert before[name].keys() == after[name].keys()
            for key in before[name]:
                assert before[name][key] == after[name][key], (name, key)


if __name__ == "__main__":
    operation = (
        observe_builtins(Path(sys.argv[2]), sys.argv[1])
        if sys.argv[1] in {"old", "new", "restored"}
        else replay(sys.argv[1], Path(sys.argv[2]))
    )
    asyncio.run(operation)
