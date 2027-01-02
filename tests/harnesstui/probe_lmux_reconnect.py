"""Explicit offline 11H3 probe. No additional collection or CI route."""

import asyncio
from dataclasses import replace
from unittest.mock import AsyncMock, Mock

import pytest

from loushang.appserver.execution.client import SessionCommandClientV1
from loushang.appserver.execution.model import (
    ExecutionOutcomeV1,
    ExecutionRecordV1,
    ExecutionStateV1,
    ExecutionStatusV1,
)
from loushang.appserver.execution.session_commands import SessionCommandResultV1
from loushang.appserver.protocol import (
    AppErrorCodeV1,
    AppServiceError,
    AttachmentEventV1,
    SessionEventKindV1,
    SessionEventV1,
    SessionSubmissionModeV1,
)
from loushang.harnesstui.mux import reduce_events
from loushang.tui import RenderConstraints
from loushang.tui.input import InputEvent

from .test_hosted_mux_profile import _Client
from .test_hosted_mux_requests import _execution_shell, _ExecutionClient, send, settle
from .test_hosted_mux_shell import _shell


def _render(shell):
    shell.screen.render(RenderConstraints(width=160, max_height=24))
    return shell.screen.state.presentation_status_message


@pytest.mark.parametrize("terminal", [SessionEventKindV1.TURN_COMPLETED, SessionEventKindV1.TURN_INTERRUPTED])
def test_running_hint_tracks_only_the_joined_turn(terminal):
    async def scenario():
        client = _Client()
        attachment = client.attachments[0]
        first, second = attachment.sessions
        joined = replace(second, snapshot=replace(second.snapshot, running=True))
        client.attachments[0] = replace(attachment, sessions=(first, joined))
        shell = _shell(client)
        await shell.start()
        try:
            assert "earlier partial" not in _render(shell)
            shell._select(True)
            assert "earlier partial" in _render(shell)
            for cursor, kind in enumerate((terminal, SessionEventKindV1.TURN_STARTED), 3):
                event = SessionEventV1("session-2", cursor, kind)
                reduce_events(shell.state, (AttachmentEventV1("attachment-1", "member-2", event),))
                assert "earlier partial" not in _render(shell)
        finally:
            await shell.close()

    asyncio.run(scenario())


@pytest.mark.parametrize("direct", [True, False])
def test_unknown_delivery_cannot_fall_back_after_refresh(direct):
    async def scenario():
        client = _Client()
        legacy = client.attachments[1]
        execution = _ExecutionClient(client.attachments[0].sessions[0].member.session, fail_once=True)
        shell = _execution_shell(client, execution)
        client.attachments[1] = legacy
        client.start_turn = AsyncMock()
        await shell.start()
        try:
            if direct:
                shell._set_draft("original")
                with pytest.raises(RuntimeError):
                    await shell._controller.submit()
            else:
                send(shell, "original")
                await settle(shell)
            assert execution.calls[0][2] in _render(shell)
            await shell._controller.refresh_snapshot()
            shell._sync_editor()
            window = shell.state.active_window
            assert window.submission_mode is SessionSubmissionModeV1.LEGACY
            assert window.submission_id is None
            with pytest.raises(AppServiceError):
                if direct:
                    await shell._controller.submit()
                else:
                    shell._turn("original")
            assert window.draft == "original"
            client.start_turn.assert_not_called()
            assert len(execution.calls) == 1
        finally:
            await shell.close()

    asyncio.run(scenario())


def test_scope_change_discards_editor_even_for_reused_session_id():
    async def scenario():
        shell = _shell(_Client())
        await shell.start()
        try:
            shell._set_draft("private")
            old = shell.screen.composer
            source = shell.state.active_window
            source.identity = replace(source.identity, scope_fingerprint="a" * 64)
            shell._sync_editor()
            assert shell.screen.composer is not old
            await shell._controller.refresh_snapshot()
            shell._sync_editor()
            assert shell.state.active_window.draft == shell.screen.composer.value == ""
        finally:
            await shell.close()

    asyncio.run(scenario())


def _lookup():
    client = _Client()
    identity = client.attachments[0].sessions[0].member.session
    port = Mock(spec=SessionCommandClientV1, service_instance_id="instance")
    done = ExecutionStatusV1.SUCCEEDED
    terminal = ExecutionStateV1("original", done, 2, outcome=ExecutionOutcomeV1(done))
    record = ExecutionRecordV1("instance", identity, "receipt", terminal)
    port.find_execution_by_submission.return_value = record
    port.get_execution.return_value = record
    port.session_command_result.return_value = None
    return _execution_shell(client, port, deferred=False), client, port, record


@pytest.mark.parametrize("change", ["none", "execution", "instance", "sid", "identity", "gap", "window", "host"])
def test_lookup_fences_every_read(change):
    async def scenario():
        shell, client, port, record = _lookup()
        start = ExecutionStateV1("original", ExecutionStatusV1.ACCEPTED, 1)
        port.find_execution_by_submission.return_value = replace(record, state=start)
        if change == "execution":
            port.get_execution.return_value = replace(record, state=replace(record.state, execution_id="other"))
        if change == "instance":
            port.get_execution.return_value = replace(record, service_instance_id="other")
        if change == "sid":
            port.get_execution.return_value = replace(record, submission_id=None)
        if change == "identity":
            port.get_execution.return_value = replace(record, identity=replace(record.identity, scope_fingerprint="a" * 64))
        await shell.start()
        try:
            shell._session_commands.submit("/command-result receipt")
            async with asyncio.timeout(2):
                while not shell.state.active_window.lookup_status:
                    await asyncio.sleep(0)
            assert "Execution accepted" in _render(shell)
            if change == "window":
                shell._select(True)
                assert "Execution accepted" not in _render(shell)
            if change == "gap":
                event = SessionEventV1("session-1", 7, SessionEventKindV1.TURN_COMPLETED)
                reduce_events(shell.state, (AttachmentEventV1("attachment-1", "member-1", event),))
            if change == "host":
                port.service_instance_id = "other"
            await settle(shell)
            if change in {"window", "gap", "host"}:
                port.get_execution.assert_not_called()
            else:
                control = port.find_execution_by_submission.call_args.args[0]
                port.get_execution.assert_awaited_once_with(control, "instance", "original")
            if change == "none":
                port.session_command_result.assert_awaited_once_with(control, "instance", "original")
                assert shell.notice == "Execution succeeded"
            else:
                port.session_command_result.assert_not_called()
                assert "succeeded" not in shell.notice
            assert [name for name, _ in client.calls] == ["attach"]
            port.submit_execution.assert_not_called()
            port.submit_session_command.assert_not_called()
            port.snapshot_execution_session.assert_not_called()
        finally:
            await shell.close()

    asyncio.run(scenario())


@pytest.mark.parametrize("explicit", [True, False])
def test_only_explicit_navigation_opens_existing_sibling(explicit):
    async def scenario():
        shell, client, port, record = _lookup()
        await shell.start()
        try:
            ui = shell._session_commands
            ui.submit("/command-result")
            assert "ID required" in shell.notice
            port.find_execution_by_submission.assert_not_called()
            port.find_execution_by_submission.return_value = None
            ui.submit("/command-result missing")
            await settle(shell)
            assert "unavailable" in shell.notice
            port.find_execution_by_submission.return_value = record
            port.session_command_result.return_value = SessionCommandResultV1.from_data({
                "command": "tree", "status": "ok", "createdContinuityId": "copy", "createdSessionId": "existing",
            })
            if not explicit:
                shell.picker.remember("instance", record.identity, "receipt")
            ui.submit("/command-result receipt" if explicit else "/command-result")
            await settle(shell)
            opened = [request.session for op, request in client.calls if op == "open_member"]
            assert [(item.continuity_id, item.session_id) for item in opened] == [("copy", "existing")]
            port.submit_session_command.assert_not_called()
        finally:
            await shell.close()

    asyncio.run(scenario())


def test_acknowledged_receipt_survives_draft_clear_and_pins_execution():
    async def scenario():
        shell, client, port, record = _lookup()
        await shell.start()
        try:
            window = shell.state.active_window
            window.submission_mode = SessionSubmissionModeV1.EXECUTION

            async def accepted(control, instance, submission, text):
                return replace(record, submission_id=submission)

            port.submit_execution.side_effect = accepted
            send(shell, "new request")
            await settle(shell)
            sid = port.submit_execution.call_args.args[2]
            assert not window.draft and not shell._execution_submissions
            assert f"/command-result {sid}" in _render(shell)
            port.find_execution_by_submission.return_value = replace(
                record, submission_id=sid, state=replace(record.state, execution_id="other"),
            )
            shell._session_commands.submit(f"/command-result {sid}")
            await settle(shell)
            assert "identity mismatch" in shell.notice
            port.service_instance_id = "replacement"
            shell._session_commands.submit(f"/command-result {sid}")
            await settle(shell)
            assert "instance changed" in shell.notice
            port.find_execution_by_submission.assert_awaited_once()
            port.session_command_result.assert_not_called()
            port.submit_execution.assert_awaited_once()
            assert [op for op, _ in client.calls] == ["attach"]
        finally:
            await shell.close()

    asyncio.run(scenario())


@pytest.mark.parametrize("change", ["host", "window", "refresh"])
def test_late_result_cannot_open_a_session(change):
    async def scenario():
        shell, client, port, _ = _lookup()
        await shell.start()
        try:
            async def late(*args):
                if change == "host":
                    port.service_instance_id = "replacement"
                elif change == "refresh":
                    await shell._controller.refresh_snapshot()
                    shell._sync_editor()
                else:
                    shell._select(True)
                    shell._select(False)
                return SessionCommandResultV1.from_data({"createdContinuityId": "copy", "createdSessionId": "late"})

            port.session_command_result.side_effect = late
            shell._session_commands.submit("/command-result receipt")
            await settle(shell)
            port.session_command_result.assert_awaited_once()
            assert not any(op == "open_member" for op, _ in client.calls)
            assert "succeeded" not in shell.notice
        finally:
            await shell.close()

    asyncio.run(scenario())


def _frame(shell, width=80):
    result = shell.screen.render(RenderConstraints(width=width, max_height=24))
    return "\n".join(line.text for line in result.lines)


@pytest.mark.parametrize("cause", ["lag", "gap", "snapshot", "stale"])
def test_frozen_turn_keeps_next_draft_until_explicit_refresh_and_send(cause):
    async def scenario():
        client = _Client()
        release = asyncio.Event()
        execution = _ExecutionClient(client.attachments[0].sessions[0].member.session, wait=release)
        shell = _execution_shell(client, execution)
        await shell.start()

        def press(key):
            shell.handle(InputEvent(kind="key", key=key))

        try:
            send(shell, "first")
            await asyncio.sleep(0)
            window = shell.state.active_window
            window.running = True
            assert "request_pending" in _frame(shell, 160)
            press("ctrl+u")
            draft = "当前目录有什么文件"
            shell.handle(InputEvent(kind="text", text=draft))
            if cause == "gap":
                event = SessionEventV1("session-1", window.last_cursor + 2, SessionEventKindV1.TURN_COMPLETED)
                client.events = (AttachmentEventV1("attachment-1", "member-1", event),)
            elif cause == "lag":
                client.lag_once = True
            else:
                code = AppErrorCodeV1.SNAPSHOT_REQUIRED if cause == "snapshot" else AppErrorCodeV1.STALE_ATTACHMENT
                client.read_events = AsyncMock(side_effect=AppServiceError(code))
            await shell.poll()
            assert shell.state.snapshot_required
            client.read_events = AsyncMock(side_effect=AssertionError("read on frozen attachment"))
            press("enter")  # No intervening frame may be needed to block this key.
            await shell.poll()
            frame = _frame(shell)
            assert "Send blocked" in frame and "F5 refresh" in frame and "/refresh" in frame
            assert "request_pending" not in frame and "running" not in frame and "*1~" not in frame
            assert "F5 refresh" in _frame(shell, 24)
            assert len(execution.calls) == 1 and shell.screen.composer.value == draft
            assert not any(call in {"steer", "follow_up"} for call, _ in client.calls)
            assert window.running and window.request_presentation.state == "pending"
            press("f1")
            press("f5")
            assert shell.pending_actions == 1
            press("esc")
            press("f5")
            press("f5")
            assert "Refreshing" in _frame(shell)
            release.set()
            await settle(shell)
            client.read_events.assert_not_called()
            assert [op for op, _ in client.calls] == ["attach", "detach", "attach"]
            assert "Synced" in _frame(shell)
            assert shell.screen.composer.value == shell.state.active_window.draft == draft
            assert len(execution.calls) == 1
            press("enter")
            await settle(shell)
            assert [call[-1] for call in execution.calls] == ["first", draft]
            assert execution.calls[-1][0].attachment_id == "attachment-2"
            assert shell.screen.composer.value == ""
        finally:
            release.set()
            await shell.close()

    asyncio.run(scenario())


def test_refresh_failure_remains_visible_until_explicit_retry_and_identity_change():
    async def scenario():
        client = _Client()
        shell = _shell(client)
        await shell.start()
        try:
            client.lag_once = True
            await shell.poll()
            shell.handle(InputEvent(kind="text", text="private"))
            client.detach_failure = AppErrorCodeV1.OPERATION_UNAVAILABLE
            shell.handle(InputEvent(kind="key", key="f5"))
            await settle(shell)
            await shell.poll()
            assert "operation_unavailable" in _frame(shell, 160) and "F5 refresh" in _frame(shell)
            assert shell.screen.composer.value == "private"
            client.detach_failure = None
            window = shell.state.active_window
            window.identity = replace(window.identity, scope_fingerprint="a" * 64)
            shell.handle(InputEvent(kind="key", key="f5"))
            await settle(shell)
            assert not shell.state.snapshot_required
            assert shell.screen.composer.value == shell.state.active_window.draft == ""
            assert [op for op, _ in client.calls] == ["attach", "detach", "detach", "attach"]
        finally:
            await shell.close()

    asyncio.run(scenario())


@pytest.mark.parametrize("stale", [True, False])
def test_typed_refresh_still_consumes_the_command_once(stale):
    async def scenario():
        client = _Client()
        shell = _shell(client)
        await shell.start()
        try:
            shell.state.active_window.running = True
            client.lag_once = stale
            await shell.poll()
            send(shell, "/refresh")
            await settle(shell)
            assert [op for op, _ in client.calls] == ["attach", "detach", "attach"]
            assert shell.screen.composer.value == shell.state.active_window.draft == ""
            assert not shell.state.snapshot_required
            assert ("Synced" in _frame(shell)) is stale
        finally:
            await shell.close()

    asyncio.run(scenario())
