"""Manual offline CLI upgrade and rollback. Supply PLUGIN_BASELINE_SRC."""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
from collections import Counter
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pytest


@pytest.mark.parametrize("optional", [False, True])
def test_upgrade_and_rollback(optional):
    old = Path(os.environ["PLUGIN_BASELINE_SRC"]).resolve(strict=True)
    new = Path(__file__).resolve().parents[2] / "src"
    assert old != new
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        home = root / "home"
        home.mkdir(mode=0o700)
        workspace = root / "workspace"
        workspace.mkdir()
        (workspace / "notes.txt").write_text("offline evidence")
        stages = (
            ("install", old),
            ("by_id", new),
            ("resume", new),
            ("equals", new),
            ("new", new),
            ("warm", new),
            ("rollback", old),
            ("partial", new),
            ("continue_old", old),
            ("fresh", new),
        )
        if optional:
            (workspace / ".loushang").mkdir()
            (workspace / ".loushang/settings.json").write_text(
                json.dumps({"capabilities": {"coding.lsp": "always"}})
            )
            stages = (
                ("install", old),
                ("missing", new),
                ("missing_id", new),
                ("restore", new),
                ("base_missing", new),
                ("restore_old", old),
            )
        for stage, src in stages:
            if stage in {"missing", "base_missing"}:
                wanted = (
                    "coding.base" if stage == "base_missing" else "coding.lsp.default"
                )
                [hidden] = [
                    manifest.parent
                    for manifest in home.rglob("plugin-revisions/sha256/*/plugin.json")
                    if wanted in manifest.read_text()
                ]
                previous = hidden.stat().st_mode
                hidden.chmod(0o700)
                hidden.rename(root / "hidden")
            if stage in {"restore", "restore_old"}:
                (root / "hidden").rename(hidden)
                hidden.chmod(previous)
            if stage in {"resume", "by_id", "new"}:
                (home / ".loushang/state/session-admission-v1").rename(root / stage)
            if stage == "fresh":
                workspace = root / "fresh"
                workspace.mkdir()
                (workspace / "notes.txt").write_text("offline evidence")
            subprocess.run(
                [sys.executable, __file__, stage],
                check=True,
                cwd=workspace,
                env=dict(
                    os.environ,
                    HOME=str(home),
                    LOUSHANG_HOME=str(home / ".loushang"),
                    LOUSHANG_OFFLINE="1",
                    PYTHONPATH=str(src),
                ),
            )


class Tty(StringIO):
    def isatty(self):
        return True


async def run(stage):
    from loushang.ai.types import UserMessage
    from loushang.coding.cli.application import run_cli
    from loushang.coding.package.product_runtime import (
        CodingFencedProductApplicationSelection,
    )
    from loushang.harness.diagnostics.service import DiagnosticsService
    from loushang.harness.journal import _lookup
    from loushang.harness.package_product._coding_package_layout import (
        resolve_coding_plugin_lifecycle_state_layout,
    )
    from loushang.harness.plugin_management.instance_runtime import (
        PluginInstanceRuntimeLedger,
    )
    from loushang.harness.plugin_management.ledger import PluginDesiredStateLedger
    from loushang.harness.plugin_management.service import PluginManagementService

    assert (
        Path(_lookup.__file__).resolve().is_relative_to(Path(os.environ["PYTHONPATH"]))
    )
    layout = resolve_coding_plugin_lifecycle_state_layout(Path.cwd())
    fixture = Path("../original.json")
    baseline = json.loads(fixture.read_text()) if fixture.exists() else None
    counts = Counter()
    revisions = []
    ready = []
    warnings = []
    capture = DiagnosticsService.capture_failure

    def collect(self, **kwargs):
        if kwargs["code"] == "plugin_optional_revision_missing":
            assert kwargs["level"] == "warning"
            warnings.append(kwargs["details"])
        return capture(self, **kwargs)

    DiagnosticsService.capture_failure = collect

    def track(cls, name, label, predicate=lambda _: True):
        method = getattr(cls, name)

        def record(owner, *args, **kwargs):
            result = method(owner, *args, **kwargs)
            if predicate(owner):
                counts[label] += 1
                if label == "write":
                    revisions.append(owner.revision)
            return result

        setattr(cls, name, record)

    track(PluginDesiredStateLedger, "_load_and_replay_unlocked", "desired")
    track(
        _lookup.JournalIndex,
        "checkpoint",
        "write",
        lambda i: i.paths[0] == layout.desired_state,
    )
    track(PluginInstanceRuntimeLedger, "_stage_page", "page")
    track(PluginInstanceRuntimeLedger, "_load_epoch_records_unlocked", "full")
    track(PluginManagementService, "_load_and_replay_unlocked", "management")
    argv = []
    if stage in {"by_id", "missing_id", "restore", "restore_old"}:
        argv = ["--resume", baseline["id"]]
    elif stage in {"resume", "rollback", "equals", "continue_old"}:
        argv = (
            ["--resume", baseline["file"]]
            if stage != "equals"
            else ["--resume=" + baseline["file"]]
        )
    seen = []

    async def use_tools(*, session, **kwargs):
        manager = session.session_manager
        if argv:
            assert manager.get_header().conversation_id == baseline["id"]
            assert any(
                getattr(row.payload, "content", None) == "offline fixture"
                for row in manager.get_entries()
            )
        assert session._plugin_startup_notice is None
        ready.append(counts.copy())
        print(stage, "visible", dict(counts), flush=True)
        await session.prepare_model_call_runtime()
        tools = {tool.name: tool for tool in session.agent.tools}
        assert "read" in session.get_active_tool_names()
        result = await tools["read"].execute("first", {"path": "notes.txt"})
        assert result.content[0].text == "offline evidence"
        seen.append(sorted(tools))
        if stage == "install":
            await manager.append_message(
                UserMessage(role="user", content="offline fixture", timestamp=1)
            )
            fixture.write_text(
                json.dumps(
                    dict(
                        file=str(manager.get_session_file()),
                        id=manager.get_header().conversation_id,
                        tools=seen[0],
                    )
                )
            )
        elif stage in {"missing", "missing_id"}:
            assert set(seen[0]) == set(baseline["tools"]) - {
                "document_outline",
                "inspect_symbol",
            }
            assert len(baseline["tools"]) == 16
        else:
            assert seen[0] == baseline["tools"]
        print(stage, "read", seen[0], "notices", 0, dict(counts), flush=True)
        return 0

    stderr = StringIO()
    with patch.object(
        CodingFencedProductApplicationSelection,
        "factory_for_session",
        return_value=None,
    ):
        code = await run_cli(
            argv,
            stdin=Tty(),
            stdout=Tty(),
            stderr=stderr,
            cwd=Path.cwd(),
            tui_runner=use_tools,
        )
    print(stage, "close", dict(counts), revisions, flush=True)
    if stage == "base_missing":
        assert code != 0 and not seen and not warnings
        assert "revision" in stderr.getvalue().lower(), stderr.getvalue()
        return
    assert code == 0 and len(seen) == 1, stderr.getvalue()
    assert warnings == (
        [{"plugin_id": "coding.lsp.default"}]
        if stage in {"missing", "missing_id"}
        else []
    )
    assert counts == ready[0], "deferred work at first use or close"
    if stage in {"resume", "by_id", "new"}:
        assert counts == Counter(desired=1, management=1, write=1, page=1)
    elif stage == "fresh":
        assert len(revisions) == len(set(revisions))
    elif stage == "continue_old":
        assert counts == Counter(desired=1, page=1)
    elif stage != "install":
        assert not counts

    if stage == "partial":
        from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
            build_coding_plugin_lifecycle,
        )

        lifecycle = build_coding_plugin_lifecycle(layout)
        try:
            with lifecycle.instances._session_index() as index:
                index.seal.unlink()
            assert lifecycle.instances.prepare_index_page(budget_bytes=1) == (False, 1)
        finally:
            lifecycle.release_owned_process_startup_lease()


if __name__ == "__main__":
    os.umask(0o077)
    asyncio.run(run(sys.argv[1]))
