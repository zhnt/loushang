"""Opt-in Goal scope and single-reader checks."""

import asyncio
from unittest.mock import AsyncMock

import pytest

from loushang.appserver.execution.goal_model import InteractiveGoalViewV1
from loushang.appserver.protocol import MuxSelectorV1, SessionScopeV1
from loushang.harnesstui.mux.shell import HostedMuxShellV1
from loushang.tui.input import InputEvent

from .probe_lmux_interactions import approval, key
from .test_hosted_mux_profile import _Client
from .test_hosted_mux_requests import send, settle
from .test_hosted_mux_shell import FINGERPRINT


@pytest.mark.parametrize("action", ["legacy", "switch", "edit", "refresh", "event"])
def test_explicit_status_read_cannot_take_over_content_or_retarget_creation(action):
    async def run():
        client = _Client()
        entered, release = asyncio.Event(), asyncio.Event()

        class Port:
            goals_negotiated = action != "legacy"
            service_instance_id = "instance"
            create_interactive_goal = AsyncMock(return_value=InteractiveGoalViewV1("ready"))

            async def interactive_goal_status(self, control, instance):
                entered.set()
                await release.wait()
                return InteractiveGoalViewV1("ready")

        port = Port()
        shell = HostedMuxShellV1(
            client, selector=MuxSelectorV1(name="dev"), product_id="coding",
            execution_client=port, enable_goals=True, scopes=((SessionScopeV1.CWD, FINGERPRINT),),
        )
        await shell.start()
        try:
            await shell.poll()
            assert not entered.is_set()
            send(shell, "/goal create original")
            if action == "legacy":
                assert not entered.is_set() and "unavailable" in shell.notice
                return
            await asyncio.wait_for(entered.wait(), 2)
            if action == "switch":
                key(shell, "tab")
                key(shell, "tab")
            if action == "edit":
                shell.handle(InputEvent(kind="text", text="next"))
            if action == "refresh":
                await shell._controller.refresh_snapshot()
                shell._sync_editor()
            if action == "event":
                client.events = (approval(3, "question", "original event"),)
                await shell.poll()
                assert shell.state.active_window.last_cursor == 3
            release.set()
            await settle(shell)
            assert not shell.goals.pending
            assert port.create_interactive_goal.await_count == int(action == "event")
            if action == "edit":
                assert shell.screen.composer.value == "next"
            if action == "event":
                assert shell.state.active_window.pending_interaction_id == "question"
                assert not shell.state.snapshot_required
        finally:
            release.set()
            await shell.close()

    asyncio.run(run())
