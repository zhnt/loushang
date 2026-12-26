"""Manual regressions for the read-only local plugin reports."""

import asyncio
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from loushang.coding.interaction.plugin_browser import PluginBrowserContent
from loushang.coding.ui import product_binding
from loushang.harness.cli._plugin_diagnostics import doctor
from loushang.harness.session.plugin_lifecycle.selection import (
    HeldDeclarations,
    PluginDeclarationHint,
    SessionPluginPins,
)
from loushang.harnesstui.conversation.intents import PromptIntent
from loushang.plugin.authoring.coding.data import build_coding_data_prompt_wheel
from loushang.tui import InputEvent
from tests.coding.probe_plugin_selection import PACKAGE, inventory
from tests.coding.test_package_external_data_wheel import (
    _p2_session,
    _p2_wheel_source,
    _p2_workspace,
)


def send(controller, text, **kwargs):
    return asyncio.run(controller.dispatch(PromptIntent("/plugins " + text, **kwargs)))


def report(controller, text):
    result = send(controller, text)
    assert result.status_message and not result.error_message, result
    return result.status_message


def test_old_session_and_missing_evidence(tmp_path):
    document = inventory(PACKAGE)
    row = document["installations"][0]
    row.update(operations=[{"status": "running"}], cleanupDebtIds=["private"])
    pins = SessionPluginPins((PACKAGE,), True)
    session = SimpleNamespace(observe_plugin_selection=Mock(return_value=pins))
    read = Mock(return_value=document)
    controller = product_binding.build_coding_ui_controller(
        session=session, plugin_workspace=tmp_path, plugin_management_snapshot=read,
    )
    text = report(controller, "doctor")
    assert "Matched" in text and "Session declarations: unknown" in text
    assert "Pending operations: 1" in text and "Cleanup debt: 1" in text and "private" not in text
    session.observe_plugin_diagnostics = Mock(side_effect=ValueError("private"))
    text = report(controller, "info demo")
    assert "Workspace 1" in text and "Session unknown" in text and "private" not in text
    session.observe_plugin_selection.assert_called_once()
    session.observe_plugin_diagnostics.assert_called_once()
    assert read.call_count == 2
    assert send(controller, "inspect demo.whl").error_message
    assert send(controller, "doctor", images=(object(),)).error_message
    assert read.call_count == 2
    empty = HeldDeclarations(PACKAGE, ())
    text = doctor(document, SessionPluginPins((PACKAGE,), True, declarations=(empty,)), None)
    assert "Session declarations: none" in text
    hints = (PluginDeclarationHint("tool", "bad\nvalue"),) * 10
    group = HeldDeclarations(PACKAGE, hints)
    text = doctor(document, SessionPluginPins((PACKAGE,), True, declarations=(group,)), None)
    assert "2 more omitted" in text and "bad" not in text


def test_prompt_inspection_and_scope(tmp_path, monkeypatch):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    wheel = workspace / "demo-1-py3-none-any.whl"
    wheel.write_bytes(build_coding_data_prompt_wheel(
        plugin_id="demo", version="1", contribution_id="review", prompt_name="check",
        prompt_document=b"Review changes",
    ))
    read = Mock(return_value=inventory(PACKAGE))
    monkeypatch.setattr(product_binding, "open_coding_plugin_management_read_client",
                        lambda _: SimpleNamespace(management_snapshot=read))
    write = Mock(side_effect=AssertionError("unexpected write"))
    monkeypatch.setattr(product_binding, "_change_package", write)
    hint = PluginDeclarationHint("prompt", "review", "check")
    pins = SessionPluginPins((PACKAGE,), True, declarations=(HeldDeclarations(PACKAGE, (hint,)),))
    session = SimpleNamespace(observe_plugin_diagnostics=lambda: pins)
    controller = product_binding.build_coding_ui_controller(session=session, plugin_workspace=workspace)
    command = "inspect " + wheel.name
    text = report(controller, command)
    assert "prompt review (check)" in text and "Same version label" in text
    assert "Added: none" in text and "Removed: none" in text and "admission: not checked" in text
    assert read.call_args.kwargs["plugin_ids"] == ("demo",)
    assert str(workspace) not in text and "Review changes" not in text

    def move(**kwargs):
        workspace.rename(tmp_path / "old")
        workspace.mkdir()
        return inventory(PACKAGE)

    read.side_effect = move
    result = send(controller, command)
    assert result.error_message and "outcome" not in result.error_message
    wheel.write_bytes(b"invalid")
    assert "refused" in send(controller, command).error_message
    assert send(controller, "inspect ../demo.whl").error_message
    assert read.call_count == 2
    write.assert_not_called()


@pytest.mark.skipif(sys.platform != "linux", reason="fenced Product fixture")
def test_product_skill_diagnostics(tmp_path, monkeypatch):
    workspace, _, settings = _p2_workspace(tmp_path, monkeypatch)
    wheel = _p2_wheel_source(workspace, plugin_id="reviewpack", skill_name="review")
    controller = product_binding.build_coding_ui_controller(session=object(), plugin_workspace=workspace)
    report(controller, "install " + wheel.name)
    report(controller, "enable reviewpack")
    session = _p2_session(workspace, settings, tmp_path / "session")
    try:
        controller = product_binding.build_coding_ui_controller(session=session, plugin_workspace=workspace)
        before = report(controller, "info reviewpack")
        assert "skill " in before and "(review)" in before, before
        text = report(controller, "doctor reviewpack")
        assert "Matched" in text and "actual use: unknown" in text
        same = report(controller, "inspect " + wheel.name)
        assert "Added: none" in same and "Removed: none" in same, same
        other = _p2_wheel_source(workspace, plugin_id="another", skill_name="review")
        text = report(controller, "inspect " + other.name)
        assert "observed Session declarations: reviewpack" in text, text
        new = _p2_wheel_source(workspace, plugin_id="reviewpack", skill_name="revise", version_id="2")
        text = report(controller, "inspect " + new.name)
        assert "Added: skill" in text and "Removed: skill" in text, text
        assert report(controller, "info reviewpack") == before
    finally:
        asyncio.run(session.dispose())


@pytest.mark.parametrize(("search", "command"), [("Diagnose plugins", "/plugins doctor"),
                                                 ("Inspect Wheel", "/plugins inspect")])
def test_drafts(search, command):
    host = Mock()
    host.current = PluginBrowserContent((), host, Mock()).view
    host.current.handle_input(InputEvent(kind="text", text=search))
    host.current.handle_input(InputEvent(kind="key", key="enter"))
    host.select_command.assert_called_once_with(command, close_surface=True)
