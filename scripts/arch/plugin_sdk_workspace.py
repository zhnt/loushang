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


def observe_builtins(root: Path) -> None:
    import pytest

    from loushang.harness.resources.plugins.selection import PluginDeclarationBatch
    from tests.coding.test_plugin_lifecycle import (
        test_product_base_lsp_and_arch_share_one_session_runtime_lease,
    )

    assert (
        Path(sys.modules["loushang"].__file__ or "")
        .resolve()
        .is_relative_to(Path.cwd() / "src")
    )
    original = PluginDeclarationBatch.__post_init__
    observed: dict[str, dict[str, str]] = {}
    details: dict[str, object] = {}

    def after_validation(batch: PluginDeclarationBatch) -> None:
        original(batch)
        for declaration in batch.declarations:
            entries = observed.setdefault(declaration.plugin_id, {})
            key = declaration.contribution_id
            details[key] = declaration.to_dict()
            assert (
                entries.setdefault(key, declaration.fingerprint)
                == declaration.fingerprint
            )

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(PluginDeclarationBatch, "__post_init__", after_validation)
        test_product_base_lsp_and_arch_share_one_session_runtime_lease(root, patch)
    assert {
        "coding.base",
        "coding.lsp.default",
        "coding.arch.default",
    } <= observed.keys(), observed
    (root / "declarations.json").write_text(json.dumps(details, sort_keys=True))
    (root / "fingerprints.json").write_text(json.dumps(observed, sort_keys=True))


def test_sealed_builtins(tmp_path: Path) -> None:
    old = Path(os.environ["PLUGIN_BASELINE_SRC"]).resolve(strict=True)
    new = Path(__file__).resolve().parents[2] / "src"
    assert old != new
    for stage, src in (("old", old), ("new", new)):
        root = tmp_path / "fixture"
        root.mkdir()
        subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), "builtins", str(root)],
            cwd=src.parent,
            env={
                **os.environ,
                "PYTHONPATH": os.pathsep.join((str(src), str(src.parent))),
            },
            check=True,
        )
        # Both providers include the absolute workspace in their effective inputs.
        root.rename(tmp_path / stage)
    assert json.loads((tmp_path / "old/declarations.json").read_text()) == json.loads(
        (tmp_path / "new/declarations.json").read_text()
    )
    assert (tmp_path / "old/fingerprints.json").read_text() == (
        tmp_path / "new/fingerprints.json"
    ).read_text()


if __name__ == "__main__":
    if sys.argv[1] == "builtins":
        observe_builtins(Path(sys.argv[2]))
    else:
        asyncio.run(replay(sys.argv[1], Path(sys.argv[2])))
