"""Opt-in checks for the Hosted approval queue and read-only user questions."""

import asyncio
from dataclasses import replace

import pytest

from loushang.appserver.protocol import (
    AttachmentEventV1,
    SessionEventV1,
    UserChoiceOptionV1,
    UserChoicePromptV1,
)
from loushang.appserver.protocol import (
    SessionEventKindV1 as Kind,
)
from loushang.tui import RenderConstraints
from loushang.tui.input import InputEvent

from .test_hosted_mux_approval_requests import present
from .test_hosted_mux_profile import _Client
from .test_hosted_mux_requests import send, settle
from .test_hosted_mux_shell import _shell


def approval(cursor, request, text=None, member=1, attachment="attachment-1"):
    kind = Kind.INTERACTION_REQUESTED if text else Kind.INTERACTION_DISMISSED
    return AttachmentEventV1(
        attachment, f"member-{member}", SessionEventV1(f"session-{member}", cursor, kind, text, request),
    )


def key(shell, value):
    shell.handle(InputEvent(kind="key", key=value))


def view(shell):
    return str(shell.screen.render(RenderConstraints(width=100, max_height=24)).lines)


def test_approval_order_aba_and_draft_binding():
    async def run():
        client = _Client()
        shell = _shell(client)
        await shell.start()
        try:
            client.events = (
                approval(3, "one", "First"), approval(4, "two", "Second"),
                approval(5, "three", "Third"), approval(3, "other", "Different", 2),
                approval(6, "three"),
            )
            await shell.poll()
            first = shell.state.active_window
            assert first.pending_interaction_id == "one"
            assert "2 approvals pending" in view(shell)
            assert shell.state.waiting_approval_bytes == len("Second")
            present(shell)
            key(shell, "tab")
            assert shell.state.active_window.pending_interaction_id == "other"
            assert not shell.screen.approval_presented()
            key(shell, "tab")
            present(shell)
            shell.handle(InputEvent(kind="text", text="/deny"))
            client.events = (approval(7, "one"),)
            await shell.poll()
            assert first.pending_interaction_id == "two"
            assert shell.state.waiting_approval_bytes == 0
            assert not shell.screen.approval_presented()
            key(shell, "enter")
            await settle(shell)
            assert not any(k == "interaction" for k, _ in client.calls)
            assert shell.screen.composer.value == "/deny "
            assert "Approval changed" in view(shell)
            for _ in shell.screen.composer.value:
                key(shell, "backspace")
            present(shell)
            client.events = (approval(8, "two"), approval(9, "two", "Second"))
            await shell.poll()
            assert not shell.screen.approval_presented()
            present(shell)
            send(shell, "/approve")
            await settle(shell)
            assert [r.interaction_id for k, r in client.calls if k == "interaction"] == ["two"]
            assert first.pending_interaction_id == "two"
        finally:
            await shell.close()

    asyncio.run(run())


@pytest.mark.parametrize("case", ["duplicate", "count", "bytes"])
def test_ambiguous_or_oversized_approval_queue_freezes_until_refresh(case):
    async def run():
        client = _Client()
        shell = _shell(client)
        await shell.start()
        try:
            client.events = (approval(3, "a", "First"),)
            await shell.poll()
            present(shell)
            shell.handle(InputEvent(kind="text", text="/deny"))
            client.events = {
                "duplicate": (approval(4, "a", "Changed"),),
                "count": tuple(approval(n, f"q-{n}", "Q") for n in range(4, 20)),
                "bytes": (approval(4, "b", "文" * 200000), approval(5, "c", "文" * 200000)),
            }[case]
            await shell.poll()
            assert shell.state.snapshot_required
            assert not shell.screen.approval_presented()
            key(shell, "f5")
            await settle(shell)
            assert not shell.state.snapshot_required
            assert shell.state.waiting_approval_bytes == 0
            assert not shell.state.active_window.waiting_approvals
            client.events = (approval(3, "a", "First", attachment="attachment-2"),)
            await shell.poll()
            key(shell, "enter")
            await settle(shell)
            assert not any(k == "interaction" for k, _ in client.calls)
        finally:
            await shell.close()

    asyncio.run(run())


@pytest.mark.parametrize("case", ["reply", "tab_aba", "cursor", "help", "missing", "refresh"])
def test_choice_read_never_responds_or_retargets(case):
    async def run():
        client = _Client()
        shell = _shell(client)
        prompt = UserChoicePromptV1("choice", "Pick a direction", (
            UserChoiceOptionV1("a", "/approve"), UserChoiceOptionV1("b", "Beta", "Other direction"),
        ))
        original = client.attachments[0].sessions[0]
        snap = replace(original.snapshot, user_choice=prompt)
        if case == "refresh":
            other = client.attachments[1]
            client.attachments[1] = replace(other, sessions=(
                replace(other.sessions[0], snapshot=snap), other.sessions[1],
            ))
        entered, release = asyncio.Event(), asyncio.Event()
        calls = []

        async def snapshot(request):
            calls.append(request)
            entered.set()
            await release.wait()
            return replace(snap, user_choice=None) if case == "missing" else snap

        client.snapshot_session = snapshot
        await shell.start()
        try:
            await shell.poll()
            assert not calls
            send(shell, "/choice")
            await asyncio.wait_for(entered.wait(), 2)
            if case == "tab_aba":
                key(shell, "tab")
                key(shell, "tab")
            if case == "cursor":
                client.events = (approval(3, "a", "First"),)
                await shell.poll()
            if case == "help":
                key(shell, "f1")
            if case == "refresh":
                await shell._controller.refresh_snapshot()
                shell._sync_editor()
            release.set()
            await settle(shell)
            assert len(calls) == 1
            assert ("Pick a direction" in view(shell)) == (case == "reply")
            assert not shell.screen.approval_presented()
            if case == "reply":
                assert "Other direction" in view(shell)
                key(shell, "enter")
                key(shell, "escape")
                send(shell, "I choose Beta")
                await settle(shell)
                assert [r.text for k, r in client.calls if k == "start"] == ["I choose Beta"]
            if case == "refresh":
                assert shell.state.active_window.has_user_choice
                shell.handle(InputEvent(kind="text", text="draft"))
                key(shell, "ctrl+b")
                key(shell, "q")
                await settle(shell)
                assert "Pick a direction" in view(shell)
                assert shell.screen.composer.value == "draft"
                assert calls[-1].attachment_id == "attachment-2"
                client.events = (approval(3, "q", "Review", attachment="attachment-2"),)
                await shell.poll()
                key(shell, "enter")
                assert "Question expired" in view(shell)
                assert shell.screen.composer.value == "draft"
                assert not any(k == "start" for k, _ in client.calls)
            if case == "missing":
                assert "No pending" in shell.notice
            assert not any(k == "interaction" for k, _ in client.calls)
        finally:
            await shell.close()

    asyncio.run(run())
