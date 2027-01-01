"""Opt-in Session plugin activation checks. No live providers or workspace changes."""

import asyncio

import pytest

from loushang.appserver.execution.model import ExecutionServiceErrorV1
from loushang.appserver.execution.session_commands import SessionCommandInvocationV1
from loushang.appserver.protocol import AppServiceError

from .arch.test_activation import _create_cli_session
from .probe_harness_consumers import _private_home
from .test_hosted_interactive_goal import _chat, _managed


def test_activation(tmp_path):
    session = _create_cli_session(tmp_path, mode="on_demand", lsp_mode="on_demand")

    async def run():
        try:
            assert session.session_plugin_states() == {"arch": "available", "lsp": "available"}
            for key in ("arch", "lsp"):
                before = session.get_active_tool_names()
                assert await session.activate_session_plugin(key, lambda: None) == "activated"
                assert session.session_plugin_states()[key] == "active"
                assert set(before) <= set(session.get_active_tool_names())
                assert await session.activate_session_plugin(key, lambda: None) == "already active"
        finally:
            await session.dispose()
    asyncio.run(run())


def test_hosted_activation(standalone_workspace, monkeypatch):
    _private_home(standalone_workspace, monkeypatch)

    async def run():
        settings = {"capabilities": {"coding.lsp": "on_demand"}}
        async with _managed(standalone_workspace, settings_data=settings) as managed:
            _, client, _, address, hosted, adapter, _ = managed
            port = client.execution_client
            instance = port.service_instance_id
            invoke = SessionCommandInvocationV1("plugins", "activate lsp")
            read = SessionCommandInvocationV1("plugins", "status")
            session = hosted._product_binding.control
            state = (await port.read_session_command(address, instance, read)).data["sessionPlugins"]
            assert state == {"arch": "excluded", "lsp": "available"}
            with pytest.raises((AppServiceError, ExecutionServiceErrorV1)):
                await port.read_session_command(address, instance, invoke)
            assert session._deferred_tool_slot.state == "dormant"
            catalog = await port.session_command_catalog(address, instance, "/plugins activate lsp")
            entry, = (c for c in catalog.commands if c.name == "plugins")
            assert not entry.read_only and not entry.unavailable_reason
            accepted = await port.submit_session_command(address, instance, "activate", invoke)
            execution_id = accepted.state.execution_id
            async with asyncio.timeout(45):
                while not (await port.get_execution(address, instance, execution_id)).state.status.terminal:
                    await asyncio.sleep(0.01)
            result = await port.session_command_result(address, instance, execution_id)
            assert result.data["sessionPlugins"]["lsp"] == "active"
            same = await port.submit_session_command(address, instance, "activate", invoke)
            assert same.state.execution_id == execution_id
            assert not adapter.chat_calls
            await _chat(client, address, "publish")
            assert session.session_plugin_states()["lsp"] == "active"

    asyncio.run(run())


def test_plugin_picker(tmp_path):
    from loushang.coding.ui.product_binding import build_coding_ui_controller
    from loushang.harnesstui.conversation.intents import PromptIntent
    from loushang.tui import InputEvent, RenderConstraints

    session = _create_cli_session(tmp_path, mode="on_demand", lsp_mode="disabled")
    shown = []
    controller = build_coding_ui_controller(
        session=session, present_session_plugins=shown.append, plugin_preview=lambda: {},
    )

    async def run():
        try:
            await controller.dispatch(PromptIntent(text="/plugins"))
            picker, = shown
            assert picker.render(RenderConstraints(width=90, max_height=10)).lines
            assert picker.handle_input(InputEvent(kind="key", key="down")) is None
            assert picker.handle_input(InputEvent(kind="text", text=" ")) is None
            assert picker.handle_input(InputEvent(kind="key", key="up")) is None
            assert picker.handle_input(InputEvent(kind="key", key="enter")) is None
            assert picker.handle_input(InputEvent(kind="text", text=" ")).text == "arch"
            assert session.session_plugin_states()["arch"] == "available"
            assert (await picker.activate("arch")).status_message
            assert picker.states["arch"] == "active"
            assert picker.handle_input(InputEvent(kind="key", key="space")) is None
            answer = await controller.dispatch(PromptIntent(text="/plugins activate arch"))
            assert "already active" in answer.status_message
            denied = await controller.dispatch(PromptIntent(text="/plugins activate lsp"))
            assert denied.error_message
        finally:
            await session.dispose()

    asyncio.run(run())


def test_busy_and_filtered(tmp_path):
    session = _create_cli_session(tmp_path, mode="on_demand", no_tools=True)
    try:
        assert "available" not in session.session_plugin_states().values()
    finally:
        asyncio.run(session.dispose())
    session = _create_cli_session(tmp_path / "normal", mode="on_demand")

    async def run():
        ticket = session.runtime.execution_admission.begin_input()
        try:
            with pytest.raises(RuntimeError):
                await session.activate_session_plugin("arch", lambda: None)
            assert session.session_plugin_states()["arch"] == "available"
        finally:
            ticket.close()
            await session.dispose()

    asyncio.run(run())


def test_stale_target_and_refresh_failure(tmp_path, monkeypatch):
    session = _create_cli_session(tmp_path, mode="on_demand", lsp_mode="disabled")

    async def run():
        checks = 0

        def stale():
            nonlocal checks
            checks += 1
            if checks == 2:
                raise RuntimeError("target changed")

        async def fail_refresh(*args, **kwargs):
            raise RuntimeError("failed refresh")

        try:
            with pytest.raises(RuntimeError, match="target changed"):
                await session.activate_session_plugin("arch", stale)
            assert session.session_plugin_states()["arch"] == "available"
            with monkeypatch.context() as guard:
                guard.setattr(type(session._composition.extension_bridge), "refresh", fail_refresh)
                with pytest.raises(RuntimeError, match="failed refresh"):
                    await session.activate_session_plugin("arch", lambda: None)
            assert session.session_plugin_states()["arch"] == "active"
            assert await session.activate_session_plugin("arch", lambda: None) == "already active"
        finally:
            await session.dispose()
    asyncio.run(run())
