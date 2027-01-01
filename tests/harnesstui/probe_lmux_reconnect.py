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
    AppServiceError,
    AttachmentEventV1,
    SessionEventKindV1,
    SessionEventV1,
    SessionSubmissionModeV1,
)
from loushang.harnesstui.mux import reduce_events
from loushang.tui import RenderConstraints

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
