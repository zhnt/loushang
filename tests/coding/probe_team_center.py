"""Manual team handoff and offline management center with the installed author command."""

import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from loushang.coding.authoring.plugin_smoke import (
    _OFFLINE_MODEL,
    _build_authoring_session,
)
from loushang.coding.interaction.plugin_browser import PluginBrowserContent
from loushang.coding.session.manager import SessionManager
from loushang.coding.ui import product_binding
from loushang.harness.cli._discovery import center, registry
from loushang.harness.cli._discovery.project import documents, product
from loushang.harness.cli._discovery.team import transport
from loushang.harness.cli._plugin_selection import compare_plugins
from loushang.harness.session.plugin_lifecycle.selection import SessionPluginPins
from loushang.tui import InputEvent
from tests.coding.probe_distribution import send
from tests.coding.probe_plugin_selection import PACKAGE, inventory
from tests.coding.probe_project import confirmation, terminal, transfer
from tests.coding.probe_signed_journey import prove
from tests.coding.probe_team import repo as repo
from tests.coding.probe_trust import write_policy
from tests.coding.test_package_external_data_wheel import _p2_workspace

pytestmark = pytest.mark.skipif(os.name != "posix", reason="POSIX local Product")


def test_offline_view(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    legacy = tmp_path / "old"
    legacy.mkdir()
    ui = terminal(legacy)
    content = send(ui, "manage overview")
    assert "none configured" in content and "Local state unavailable" in content
    assert not list(legacy.iterdir())
    world, _, _ = _p2_workspace(tmp_path, monkeypatch)
    observe = Mock(return_value=SessionPluginPins((PACKAGE,), True))
    session = SimpleNamespace(observe_plugin_diagnostics=observe)
    ui = product_binding.build_coding_ui_controller(session=session, plugin_workspace=world)
    send(ui, f"source-add team {legacy}")
    (world / ".loushang/plugins.lock").write_text("bad")
    fetch = Mock(side_effect=AssertionError)
    monkeypatch.setattr(transport, "fetch", fetch)
    stores = []
    for obj, name in ((registry, "read"), (transport, "endpoints"), (documents, "read"), (product, "ReleaseBindings"),
                      (center, "index_pins"), (product.release_trust, "observe"),
                      (product, "bind_read_only_product_desired_state")):
        spy = Mock(wraps=getattr(obj, name))
        monkeypatch.setattr(obj, name, spy)
        stores.append(spy)
    body = send(ui, "manage overview")
    assert all(token in body for token in ("Still pinned", "Project unavailable", "browse-source team")), body
    assert "private" not in body
    for spy in [*stores, observe]:
        spy.assert_called_once()
    fetch.assert_not_called()
    original = center.render

    def switch(*args):
        text = original(*args)
        world.rename(tmp_path / "moved")
        world.mkdir()
        return text

    monkeypatch.setattr(center, "render", switch)
    assert "unavailable" in send(ui, "manage overview", error=True)


def test_draft_only():
    host = Mock()
    check = Mock()
    enter = InputEvent(kind="key", key="enter")
    rows = compare_plugins(inventory(PACKAGE), None)
    view = host.current = PluginBrowserContent(rows, host, check).view
    view.handle_input(InputEvent(kind="text", text="Team overview"))
    view.handle_input(enter)
    host.select_command.assert_called_once_with("/plugins manage overview", close_surface=True)
    host.reset_mock()
    view = host.current = PluginBrowserContent(rows, host, check).view
    view.handle_input(enter)
    view.handle_input(InputEvent(kind="text", text="Team details"))
    check.side_effect = RuntimeError
    view.handle_input(enter)
    host.select_command.assert_not_called()
    assert "Context changed" in view.feedback


def test_team_handoff(tmp_path, monkeypatch, repo):
    author, consumer = tmp_path / "author", tmp_path / "consumer"
    for directory in (author, consumer):
        directory.mkdir(mode=0o700)
    monkeypatch.setenv("HOME", str(author))
    monkeypatch.setenv("LOUSHANG_HOME", str(author / "app"))
    cli = Path(sys.executable).with_name("loushang-plugin")

    def run(*args):
        result = subprocess.run([cli, *args], cwd=author, check=True, capture_output=True, text=True,
                                env={k: v for k, v in os.environ.items() if k != "PYTHONPATH"}, timeout=360)
        return json.loads(result.stdout) if "--json" in args else result.stdout

    key = author / "private.pem"
    policy = dict(publisher="authors", publicKey=run("keygen", key, "--json")["publicKey"],
                  notBefore=0, expires=4000000000, revoked=False)
    plugins = dict(analyze="authors", simplify="authors", toolkit="authors")
    write_policy(author, policy, plugins=plugins)
    wheels = {}
    for plugin, kind, version in (("analyze", "skill", "1"), ("simplify", "prompt", "1"),
                                  ("toolkit", "bundle", "1"), ("toolkit", "bundle", "2")):
        root = author / (plugin + version)
        run("init", root, "--template", kind, "--plugin-id", plugin, "--version", version)
        for path in root.rglob("*.md"):
            path.write_text(path.read_text() + f"\n验证 {plugin} {version} {path.relative_to(root)}\n")
        output = author / f"repo-{plugin}{version}"
        published = run("release", root, output, "--publisher", "authors", "--key-file", key, "--json")
        wheel, = output.glob("*.whl")
        wheels[plugin, version] = wheel
        assert run("verify", wheel, "--json")["artifacts"] == published["artifacts"]
    run("publish", repo.root, *wheels.values(), "--json")
    for version in ("1", "2"):
        files = [wheels["analyze", "1"], wheels["simplify", "1"], wheels["toolkit", version]]
        send(terminal(author / ("toolkit" + version)), "project export remote team " + " ".join(map(str, files)))
    assert not repo.calls
    monkeypatch.setenv("HOME", str(consumer))
    write_policy(consumer, policy, plugins=plugins)
    repo.config.rename(consumer / repo.config.name)
    world, _, settings = _p2_workspace(consumer, monkeypatch)
    transfer(author / "toolkit1", world)

    def sync():
        ui = terminal(world)
        send(ui, confirmation(ui))

    sync()
    assert len(repo.calls) == 5
    inspect = Mock(wraps=product_binding._inspect_wheel)
    monkeypatch.setattr(product_binding, "_inspect_wheel", inspect)

    def session(label):
        return _OFFLINE_MODEL.hold_session(
            SessionManager, lambda manager, model: _build_authoring_session(manager, model, settings),
            workspace=world, session_dir=consumer / label,
        )

    async def view(pair, verb):
        ui = product_binding.build_coding_ui_controller(session=pair[1], plugin_workspace=world)
        return await asyncio.to_thread(send, ui, verb)

    async def exercise():
        async with session("old") as old:
            await prove(old, "1", full=True)
            overview = await view(old, "manage overview")
            assert all(s in overview for s in ("Matched", "verified publisher authors", "remote team", "toolkit-plan")), overview
            assert "local-only-sentinel" not in overview and str(author) not in overview
            inspect.assert_not_called()
            detail = await view(old, "manage detail toolkit")
            controlled, = (line for line in detail.splitlines() if line.startswith("Controlled Wheel · "))
            members = controlled.removeprefix("Controlled Wheel · ").split(", ")
            assert len(members) == 4 and set(members) == {
                f"{kind} toolkit-{name}-{kind} (/{prefix}toolkit-{name})"
                for kind, prefix in (("skill", "skill:"), ("prompt", "")) for name in ("plan", "review")
            }
            assert "Session declarations: prompt" in detail or "Session declarations: skill" in detail
            inspect.assert_called_once()
            assert len(repo.calls) == 5
            transfer(author / "toolkit2", world)
            assert "update" in await view(old, "manage detail toolkit")
            await asyncio.to_thread(sync)
            assert "Update pending" in await view(old, "manage detail toolkit")
            await prove(old, "1")
            async with session("updated") as updated:
                await prove(updated, "2", full=True)
                choices = await view(updated, "rollbacks toolkit")
                command, = [line[9:] for line in choices.splitlines() if line.startswith("/plugins rollback ")]
                await view(updated, command)
                await prove(updated, "2")
                assert "Update pending" in await view(updated, "manage detail toolkit")
                async with session("restored") as restored:
                    await prove(restored, "1", full=True)
                    write_policy(consumer, dict(policy, revoked=True), plugins=plugins)
                    inspect.reset_mock()
                    assert "Trust refused" in await view(restored, "manage detail toolkit")
                    inspect.assert_not_called()
        assert len(repo.calls) == 8

    asyncio.run(exercise())
