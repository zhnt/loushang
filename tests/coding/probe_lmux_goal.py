"""Opt-in 11J2e managed journey over the actual two-ended Execution transport."""

import asyncio
import sys
from types import SimpleNamespace

import pytest

from loushang.appserver.connection import AppServerConnectionV1
from loushang.appserver.framing import AppFramedStreamV1
from loushang.appserver.protocol import MuxDetachV1
from loushang.appserver.protocol.connection_profile import AppConnectionProfileV1
from loushang.appserver.remote_client import RemoteAppClientV1
from loushang.harnesstui.mux.launch import bind_mux_connection_shell
from loushang.tui import RenderConstraints
from loushang.tui.input import InputEvent
from tests.appserver.test_connection import _pair

from .test_hosted_interactive_goal import _managed
from .test_hosted_interactive_goal import _private_home as _private_home
from .test_hosted_interactive_goal import tmp_path as tmp_path


@pytest.mark.skipif(sys.platform != "linux", reason="Managed workspace")
def test_goal_journey(tmp_path, monkeypatch):
    async def run():
        async with _managed(tmp_path) as (_, client, selector, address, _, adapter, _):
            identity = (await client.snapshot_session(address)).identity
            await client.detach_mux(MuxDetachV1(address.attachment_id, address.controller_generation))
            profile = AppConnectionProfileV1.LOCAL_EXECUTION
            left, right = _pair()
            port = client.execution_client
            server = AppServerConnectionV1(client, AppFramedStreamV1(right), profile=profile, execution=port)
            task = asyncio.create_task(server.serve())
            remote = RemoteAppClientV1(AppFramedStreamV1(left), profile=profile, session_thinking=True, goal_recovery=True)
            await remote.start()
            execution = remote.execution_client
            assert execution.goals_negotiated
            connection = SimpleNamespace(client=remote, execution_client=execution, discovery_client=None)
            build = bind_mux_connection_shell(product_id="coding", enable_goals=True)

            async def attach():
                result = build(connection, selector, ((identity.scope, identity.scope_fingerprint),))
                await result.start()
                return result

            shell = await attach()

            def key(name):
                shell.handle(InputEvent(kind="key", key=name))

            def send(text):
                if shell.screen.details_visible:
                    key("escape")
                shell.handle(InputEvent(kind="text", text="/goal " + text))
                key("enter")

            async def perform(text):
                send(text)
                async with asyncio.timeout(30):
                    while shell.goals.pending:
                        await asyncio.sleep(0.005)
                detail = shell.screen._detail
                return detail.text if detail else shell.notice

            async def settled():
                async with asyncio.timeout(30):
                    while True:
                        view = await execution.interactive_goal_status(shell.view_target()[0], execution.service_instance_id)
                        if view.command.status not in ("running", "settling"):
                            return view
                        await asyncio.sleep(0.01)

            try:
                assert "not_ready" in await perform("status")
                assert await perform("create Write a greeting in note.txt")
                assert "active" in await perform("status")
                assert not port._streams and not adapter.calls and not adapter.chat_calls
                adapter.goal_mode = True
                original = execution.control_interactive_goal
                submitted = []

                async def lose_reply(*args):
                    submitted.append(args[-1])
                    await original(*args)
                    raise TimeoutError()

                monkeypatch.setattr(execution, "control_interactive_goal", lose_reply)
                notice = await perform("run")
                assert len(submitted) == 1 and submitted[0].command_id in notice, notice
                result = await settled()
                assert result.review_available and result.command.command_id == submitted[0].command_id
                assert not port._streams
                await shell.close()
                shell = await attach()
                assert "Original command matched" in await perform("status " + submitted[0].command_id)
                assert "Original outcome unknown" in await perform("status wrong")
                assert "Changed files" in await perform("review")
                review = shell.goals.review
                assert review.value.review_token not in review.pager.text
                assert "not sent" in await perform("accept " + review.code)
                assert "Changed files" in await perform("review")
                shell.screen.render(RenderConstraints(width=100, max_height=32))
                code = shell.goals.review.code
                assert "Last command accept" in await perform("accept " + code)
                assert "not sent" in await perform("accept " + code)
                assert (await settled()).status == "completed"
                assert "Original outcome unknown" in await perform("status " + submitted[0].command_id)
                assert len(submitted) == 1 and not adapter.chat_calls
                assert not port._streams
                assert "unavailable" in await perform("recovery")
            finally:
                await shell.close()
                await remote.close()
                await task

    asyncio.run(run())
