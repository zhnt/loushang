"""Explicit offline checks for one-shot first-message admission."""

from __future__ import annotations

import asyncio
from dataclasses import replace

import pytest

from loushang.appserver.protocol import MuxSelectorV1, SessionScopeV1
from loushang.harnesstui.mux.shell import HostedMuxShellV1
from loushang.tui.input import InputEvent

from .test_hosted_mux_profile import FINGERPRINT, _Client


def _empty(*, automatic=True):
    client = _Client()
    first, next_view = client.attachments
    client.attachments[0] = replace(first, mux_space=replace(first.mux_space, members=()), sessions=())
    member = next_view.mux_space.members[0]
    client.attachments[1] = replace(
        next_view, mux_space=replace(next_view.mux_space, members=(member,)),
        sessions=next_view.sessions[:1],
    )
    shell = HostedMuxShellV1(
        client, selector=MuxSelectorV1(name="dev"), product_id="coding",
        scopes=((SessionScopeV1.CWD, FINGERPRINT),), first_prompt=automatic,
    )
    return shell, client


def _send(shell, text):
    shell.handle(InputEvent(kind="text", text=text))
    shell.handle(InputEvent(kind="key", key="enter"))


async def _settled(shell):
    async with asyncio.timeout(3):
        while shell.pending_actions:
            await asyncio.sleep(0)


@pytest.mark.parametrize("case", ["success", "different", "lost", "exit", "explicit", "manual"])
def test_first_message(case, monkeypatch):
    async def scenario():
        shell, client = _empty(automatic=case != "manual")
        entered, release = asyncio.Event(), asyncio.Event()
        original = client.open_member

        async def open_member(request):
            entered.set()
            await release.wait()
            result = await original(request)
            if case == "lost":
                raise ConnectionError()
            return result

        client.open_member = open_member
        monkeypatch.setattr("loushang.harnesstui.mux.shell.token_hex",
                            lambda size: "other" if case == "different" else "continuity-1")
        await shell.start()
        try:
            shell.handle(InputEvent(kind="key", key="enter"))
            assert not shell.pending_actions
            _send(shell, "/new cwd First" if case == "explicit" else "hi")
            if case == "manual":
                assert not shell.pending_actions and "/new cwd" in shell.notice
                assert shell.screen.composer.value == "hi"
                return
            await asyncio.wait_for(entered.wait(), 1)
            shell.handle(InputEvent(kind="key", key="enter"))
            if case == "exit":
                shell.handle(InputEvent(kind="key", key="ctrl+b"))
                shell.handle(InputEvent(kind="text", text="d"))
            release.set()
            await _settled(shell)
            assert [name for name, _ in client.calls].count("open_member") == 1
            starts = [r for name, r in client.calls if name == "start"]
            if case == "success":
                assert len(starts) == 1 and starts[0].text == "hi"
                assert starts[0].member_id == "member-1"
                assert shell.screen.composer.value == ""
            else:
                assert not starts
            if case == "lost":
                assert shell.state.snapshot_required and "/refresh" in shell.notice
                assert shell.screen.composer.value == "hi"
                shell.handle(InputEvent(kind="key", key="enter"))
                assert not shell.pending_actions
            if case == "different":
                assert shell.screen.composer.value == ""
                assert "not sent" in shell.notice
        finally:
            release.set()
            await shell.close()

    asyncio.run(scenario())
