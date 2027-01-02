"""Manual local management probe. Run explicitly through scripts/dev/run_pytest.py."""

import asyncio
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from loushang.coding.ui.product_binding import build_coding_ui_controller
from loushang.harnesstui.conversation.intents import PromptIntent
from tests.coding.test_package_external_data_wheel import (
    _p2_preflight,
    _p2_session,
    _p2_wheel_source,
    _p2_workspace,
)


def _ok(controller, text):
    result = asyncio.run(controller.dispatch(PromptIntent(text)))
    assert not result.error_message and result.status_message, result
    return result.status_message


@pytest.mark.skipif(os.name != "posix", reason="POSIX Product Source")
def test_terminal_changes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    workspace, _, settings = _p2_workspace(tmp_path, monkeypatch)
    dist = workspace / "my wheels"
    controller = build_coding_ui_controller(session=object(), plugin_workspace=workspace)
    wheel = _p2_wheel_source(dist, plugin_id="reviewpack", skill_name="review")
    assert "install" in _ok(controller, "/plugins help")
    installed = _ok(controller, f'/plugins install "{wheel.relative_to(workspace)}"')
    assert "Installed reviewpack 1" in installed
    assert "coding-external-tui-install:" in _ok(controller, installed.splitlines()[-1])
    assert "installed_disabled" in _ok(controller, "/plugins info reviewpack")
    _ok(controller, "/plugins enable reviewpack")
    old = _p2_session(workspace, settings, tmp_path / "old")
    opened = [old]
    try:
        controller = build_coding_ui_controller(session=old, plugin_workspace=workspace)
        assert "# Review v1" in _p2_preflight(old, "review").loaded_skills[0].content
        new = _p2_wheel_source(dist, plugin_id="reviewpack", skill_name="review", version_id="2")
        updated = _ok(controller, f'/plugins update "{new}"')
        assert "Updated reviewpack 2" in updated and "--resume" in updated
        versions = _ok(controller, "/plugins versions reviewpack")
        assert "Selected version: 2" in versions and "Observed instances: unknown" in versions, versions
        assert "# Review v1" in _p2_preflight(old, "review").loaded_skills[0].content
        from loushang.coding.resources.catalog import (
            CodingResourceCatalogAdmissionError,
        )

        with pytest.raises(CodingResourceCatalogAdmissionError, match="product_selected_resource_refresh_requires_restart"):
            asyncio.run(old.refresh_resources())
        assert "# Review v1" in _p2_preflight(old, "review").loaded_skills[0].content
        current = _p2_session(workspace, settings, tmp_path / "current")
        opened.append(current)
        assert "# Review v2" in _p2_preflight(current, "review").loaded_skills[0].content
    finally:
        for session in reversed(opened):
            asyncio.run(session.dispose())


def test_local_input_boundaries(tmp_path, monkeypatch):
    from io import StringIO
    from unittest.mock import Mock

    from loushang.coding.ui import product_binding
    from loushang.harnesstui.conversation.action_presentation import (
        build_standard_presented_conversation_action_host,
    )
    from loushang.harnesstui.conversation.agent_application import ResumeHistoryActions
    from loushang.harnesstui.conversation.control import (
        ConversationRunControl,
        ConversationTextAction,
    )
    from loushang.harnesstui.conversation.host import (
        build_standard_conversation_host_profile,
    )
    from tests.coding.test_ui_controller import _Session

    session = _Session()
    write = Mock(side_effect=AssertionError("unexpected write"))
    monkeypatch.setattr(product_binding, "_change_package", write)
    controller = build_coding_ui_controller(session=session, plugin_workspace=tmp_path)
    target = Mock()
    screen = build_standard_presented_conversation_action_host(
        presenter=target, controller=controller, stderr=StringIO(), verbose=True, attachments=tuple,
    )
    plain = build_standard_conversation_host_profile(
        workspace_command=controller.workspace_command, lifecycle=ConversationRunControl(),
        local_actions=Mock(), command_effect=Mock(), session_running=lambda: False, trace=Mock(), now=Mock(),
    )
    history = ResumeHistoryActions(
        runtime=Mock(), target=tmp_path, history=SimpleNamespace(selected_records=()),
        recent_records=(), app=target, prepare_input=None, query_type=object,
        observe_outcome=Mock(), stderr=StringIO(), events=Mock(), build_live=Mock(),
        workspace_command=controller.workspace_command,
    )
    path = "/private/example.whl"
    text = f"/plugins install {path}"
    for bad in (text + "\t", f"/plugins\tinstall {path}", f" /plugins\ninstall {path}",
                "/follow " + text, "/follow\t" + text):
        action = ConversationTextAction(bad)
        assert asyncio.run(controller.dispatch(plain.parse(action))).error_message
        asyncio.run(screen.submit(action))
    for route in (screen.steer, screen.follow_up, history.submit):
        asyncio.run(route(ConversationTextAction("  " + text)))
    for operand in ("--unsafe.whl", "a.whl b.whl", "../a.whl", "https://a.whl", "'a.whl", "~/a.whl"):
        assert asyncio.run(controller.dispatch(PromptIntent("/plugins update " + operand))).error_message
    assert asyncio.run(controller.dispatch(PromptIntent(text, images=(object(),)))).error_message
    custom = build_coding_ui_controller(session=session, plugin_workspace=tmp_path, plugin_command=Mock())
    assert asyncio.run(custom.dispatch(PromptIntent(text))).error_message
    session.list_commands = lambda: [SimpleNamespace(name="plugins")]
    assert asyncio.run(controller.dispatch(PromptIntent(text))).error_message
    write.assert_not_called()
    assert path not in str(target.mock_calls)
    assert not session.prompts and not session.steers and not session.follow_ups
    asyncio.run(controller.dispatch(PromptIntent("/pluginsX")))
    assert session.prompts == ["/pluginsX"]


def test_filtered_read(tmp_path, monkeypatch):
    from unittest.mock import Mock

    from loushang.coding.ui import product_binding
    from loushang.harness.plugin_management import PluginPackageRevisionRefV1

    ref = PluginPackageRevisionRefV1("demo", "1", "a" * 64, "b" * 64, "/private").to_dict()
    row = {
        "installationKey": {"pluginId": "demo"}, "desiredState": "installed_enabled",
        "unknownDimensions": [], "convergence": "unknown", "selectedPackageRevision": ref,
        "instances": [{"instanceRevisionRef": {"pluginId": "demo"}, "packageRevision": ref,
                       "state": "active", "openLeaseCount": 3}] * 10,
    }
    document = {"projectionVersion": 1, "installations": [row], "ownerRevisions": {"desiredState": 4}}
    client = Mock()
    client.management_snapshot.return_value = document
    monkeypatch.setattr(product_binding, "open_coding_plugin_management_read_client", lambda path: client)
    controller = build_coding_ui_controller(session=object(), plugin_workspace=tmp_path)
    text = _ok(controller, "/plugins versions demo")
    assert text.count("leases 3") == 8 and "2 more" in text and "/private" not in text
    client.management_snapshot.assert_called_once()
    assert client.management_snapshot.call_args.kwargs["plugin_ids"] == ("demo",)
    assert "No installation" in _ok(controller, "/plugins info absent")
    for key, value in (("pluginVersion", "/private"), ("pluginId", "alien")):
        with monkeypatch.context() as context:
            context.setitem(ref, key, value)
            error = asyncio.run(controller.dispatch(PromptIntent("/plugins info demo"))).error_message
            assert error and "/private" not in error


@pytest.mark.parametrize("mode", ("before", "after", "directory"))
def test_stale_scope(tmp_path, monkeypatch, mode):
    from loushang.coding.ui import product_binding
    from loushang.harness.host.types import HostActionResult

    workspace = tmp_path / "root"
    workspace.mkdir()
    runtime = SimpleNamespace(current_session=object())
    text = "/plugins install demo.whl"
    runtime.get_current_session = lambda: runtime.current_session
    calls = []

    def replace():
        if mode == "directory":
            workspace.rename(tmp_path / "previous")
            workspace.mkdir()
        else:
            runtime.current_session = object()

    def change(path, action, source, check):
        if mode != "after":
            replace()
        check()
        calls.append(source)
        replace()
        return HostActionResult(status_message="late success")

    monkeypatch.setattr(product_binding, "_change_package", change)
    controller = build_coding_ui_controller(
        session=runtime.current_session, runtime=runtime, plugin_workspace=workspace,
    )
    result = asyncio.run(controller.dispatch(PromptIntent(text)))
    assert result.error_message and not result.status_message
    assert len(calls) == int(mode == "after")


def test_legacy_refusal(tmp_path, monkeypatch):
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "root"
    workspace.mkdir()
    controller = build_coding_ui_controller(session=object(), plugin_workspace=workspace)
    result = asyncio.run(controller.dispatch(PromptIntent("/plugins install absent.whl")))
    assert "fenced" in result.error_message and not list(workspace.iterdir())


@pytest.mark.parametrize("fault", ("observation", "close", "desired_committed"))
def test_late_failure(fault, tmp_path, monkeypatch):
    from contextlib import nullcontext
    from dataclasses import replace
    from unittest.mock import Mock

    from loushang.harness.cli.coding_plugin_management import (
        bind_coding_fenced_package_cli_routes,
    )
    from loushang.harness.package_product import _plugin_bootstrap, product_runtime

    bootstrap = Mock()
    owner = bootstrap.open_installed_application.return_value
    owner.epoch_runtime.control_root = tmp_path
    bootstrap.source_catalogs.capture_inert_posix.return_value = SimpleNamespace(
        wheel_filename="demo.whl", version="1", plugin_id="demo",
    )
    management = Mock()
    evidence = management.bind_fenced_owner.return_value.observe_package_change_failure
    evidence.return_value.stage = "desired_committed"
    if fault == "close":
        owner.close.side_effect = RuntimeError("/private")
    if fault == "observation":
        evidence.side_effect = RuntimeError("/private")
    ids = []

    def route(runtime, *, operation_id, entrypoint, **kwargs):
        assert entrypoint == "session"
        ids.append(operation_id)
        record = SimpleNamespace(
            action="install", operation_id=operation_id, failure_code="hidden",
            lifecycle="installed" if fault == "close" else "failed",
        )
        return SimpleNamespace(handled=True, record=record)

    monkeypatch.setattr(_plugin_bootstrap, "route_project_package", route)
    monkeypatch.setattr(product_runtime, "hold_local_wheel_product_runtime", lambda *a, **kw: nullcontext())
    routes = replace(bind_coding_fenced_package_cli_routes(product_bootstrap=bootstrap), management=management)
    result = routes.change_terminal(tmp_path, "install", tmp_path / "demo.whl", lambda: None)
    assert len(ids) == 1 and ids[0] in result.error_message
    assert not result.status_message and "/private" not in result.error_message
    if fault == "desired_committed":
        assert fault in result.error_message
    owner.close.assert_called_once()


def test_cancel_wait(tmp_path, monkeypatch):
    from threading import Event

    from loushang.coding.ui import product_binding
    from loushang.harness.host.types import HostActionResult

    released = Event()
    completed = []

    async def scenario():
        loop = asyncio.get_running_loop()
        started = asyncio.Event()

        def change(workspace, action, source, check):
            loop.call_soon_threadsafe(started.set)
            if released.wait(10):
                completed.append(source)
            return HostActionResult(status_message="late")

        monkeypatch.setattr(product_binding, "_change_package", change)
        controller = build_coding_ui_controller(session=object(), plugin_workspace=tmp_path)
        task = asyncio.create_task(controller.dispatch(PromptIntent("/plugins install demo.whl")))
        try:
            await asyncio.wait_for(started.wait(), 5)
            task.cancel()
            result = await task
            assert result.error_message and not result.status_message
        finally:
            released.set()

    asyncio.run(scenario())
    assert completed == [tmp_path / "demo.whl"]
