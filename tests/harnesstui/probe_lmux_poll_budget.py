"""Opt-in Hosted polling checks, no terminal, clocks or model services required."""

import asyncio

import pytest

from loushang.appserver.protocol import (
    AttachmentEventV1,
    SessionEventKindV1,
    SessionEventV1,
)

from .test_hosted_mux_profile import _Client
from .test_hosted_mux_shell import _shell


@pytest.mark.parametrize(
    ("chunk", "expected"), [(0, [64]), (1, [64] * 16), (63, [64, 64, 64, 64, 4])],
)
def test_read_budget_includes_short_frames(chunk, expected, monkeypatch):
    async def run():
        client = _Client()
        shell = _shell(client)
        await shell.start()
        requests, cursors = [], [2, 2]

        async def read(*, attachment_id, controller_generation, limit):
            requests.append(limit)
            items = []
            for i in range(min(chunk, limit)):
                index = i % 2
                cursors[index] += 1
                items.append(AttachmentEventV1(
                    attachment_id, f"member-{index + 1}", SessionEventV1(
                        f"session-{index + 1}", cursors[index], SessionEventKindV1.ASSISTANT_DELTA, "x"
                    ),
                ))
            return tuple(items)

        client.read_events = read
        try:
            with monkeypatch.context() as patch:
                patch.setattr(asyncio.get_running_loop(), "time", lambda: 1.0)
                await shell.poll()
            assert requests == expected
            assert [w.last_cursor for w in shell.state.windows] == cursors
            assert not shell.state.snapshot_required
        finally:
            await shell.close()

    asyncio.run(run())


@pytest.mark.parametrize("boundary", ["gap", "question", "elapsed", "reattach"])
def test_stop_before_following_frame(boundary, monkeypatch):
    async def run():
        client = _Client()
        shell = _shell(client)
        await shell.start()
        calls = []
        now = [1.0]

        async def read(*, attachment_id, controller_generation, limit):
            calls.append(limit)
            if boundary == "reattach":
                await shell._controller.refresh_snapshot()
            if boundary == "elapsed":
                now[0] += 0.026
            event = (
                SessionEventV1("session-1", 3, SessionEventKindV1.INTERACTION_REQUESTED,
                               "confirm", interaction_id="pending")
                if boundary == "question" else
                SessionEventV1("session-1", 4 if boundary == "gap" else 3,
                               SessionEventKindV1.ASSISTANT_DELTA, "x")
            )
            return (AttachmentEventV1(attachment_id, "member-1", event),)

        client.read_events = read
        try:
            with monkeypatch.context() as patch:
                if boundary == "elapsed":
                    patch.setattr(asyncio.get_running_loop(), "time", lambda: now[0])
                await shell.poll()
            assert calls == [64]
            assert shell.state.snapshot_required == (boundary == "gap")
            window = shell.state.active_window
            assert window.last_cursor == (2 if boundary in {"gap", "reattach"} else 3)
            if boundary == "question":
                assert window.pending_interaction_id == "pending"
            if boundary == "reattach":
                assert shell.state.attachment_id == "attachment-2"
        finally:
            await shell.close()

    asyncio.run(run())
