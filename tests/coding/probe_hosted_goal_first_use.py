"""11H4 explicit Managed Goal probes. No live model or automatic collection."""

import asyncio
import sys
from dataclasses import replace
from unittest.mock import AsyncMock

import pytest

from loushang.appserver.execution.model import InteractiveGoalCommandV1
from loushang.appserver.protocol import AppErrorCodeV1, AppServiceError, MuxAttachV1
from loushang.harness.events.session import ToolPolicyAuditEvent

from .test_hosted_interactive_goal import _managed
from .test_hosted_interactive_goal import _private_home as _private_home
from .test_hosted_interactive_goal import tmp_path as tmp_path

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="Managed transcript fixture")
TARGET = "Write a greeting in note.txt"


@pytest.mark.parametrize("blocked", [False, True])
def test_first_goal_without_chat_uses_original_tools_and_policy(tmp_path, monkeypatch, blocked):
    async def scenario():
        async with _managed(tmp_path, blocked=blocked) as (_, client, _, address, hosted, adapter, session_id):
            port = client.execution_client
            scope = address, port.service_instance_id
            session = hosted._product_binding.control
            prepare = AsyncMock(wraps=session.prepare_execution)
            monkeypatch.setattr(session, "prepare_execution", prepare)
            initial = tuple(session.session_manager.get_entries())
            assert "write" not in session.get_active_tool_names()
            for _ in range(2):
                assert (await port.interactive_goal_status(*scope)).availability == "not_ready"
            assert tuple(session.session_manager.get_entries()) == initial
            prepare.assert_not_awaited()
            created = await port.create_interactive_goal(*scope, TARGET)
            assert (created.availability, created.status) == ("present", "active")
            assert await port.create_interactive_goal(*scope, "second target") == created
            assert await port.interactive_goal_status(*scope) == created
            prepare.assert_awaited_once_with()
            assert adapter.chat_calls == adapter.calls == 0
            assert session.session_id == session_id
            assert {"read", "edit", "write"} <= set(session.get_active_tool_names())
            adapter.goal_mode = True
            events = []
            remove = session.subscribe_runtime_events(events.append)
            try:
                for index in (1, 2):
                    command = InteractiveGoalCommandV1(created.goal_id, f"step-{index}", "step")
                    await port.control_interactive_goal(*scope, command)
                    async with asyncio.timeout(20):
                        while True:
                            status = await port.interactive_goal_status(*scope)
                            if status.command.status not in {"running", "settling"}:
                                break
                            await asyncio.sleep(0.01)
                    assert (status.command.status, status.status) == ("finished", "active")
                    assert await port.control_interactive_goal(*scope, command) == status
                assert adapter.wrote and adapter.chat_calls == 0
                path = adapter.workspace / "note.txt"
                if blocked:
                    assert not path.exists()
                    assert any(isinstance(e.payload, ToolPolicyAuditEvent)
                               and e.payload.details.get("policy_code") == "tool_blocked" for e in events)
                else:
                    assert path.read_text() == "hello\n"
            finally:
                remove()
    asyncio.run(scenario())


def test_preparation_owns_original_slot_and_rechecks_controller(tmp_path, monkeypatch):
    async def scenario():
        async with _managed(tmp_path) as (app, client, selector, address, hosted, adapter, _):
            port = client.execution_client
            instance = port.service_instance_id
            session = hosted._product_binding.control
            original = session.prepare_execution
            entered, release = asyncio.Event(), asyncio.Event()

            async def hold():
                entered.set()
                await release.wait()
                await original()

            monkeypatch.setattr(session, "prepare_execution", hold)
            async with hosted._model_lock:
                assert (await port.create_interactive_goal(address, instance, TARGET)).availability == "not_ready"
            assert not entered.is_set()
            request = asyncio.create_task(port.create_interactive_goal(address, instance, TARGET))
            try:
                await asyncio.wait_for(entered.wait(), 10)
                assert hosted._product_binding.goal_busy and not hosted._product_binding.goal_command_running
                assert (await port.create_interactive_goal(address, instance, TARGET)).availability == "creating"
                with pytest.raises(AppServiceError) as busy:
                    await port.submit_execution(address, instance, "conflict", "ordinary")
                assert busy.value.code == AppErrorCodeV1.SESSION_UNAVAILABLE
                assert await port.find_execution_by_submission(address, instance, "conflict") is None
                with pytest.raises(AppServiceError) as model:
                    await hosted.select_model("other")
                assert model.value.code == AppErrorCodeV1.OPERATION_UNAVAILABLE
                with pytest.raises(AppServiceError) as permission:
                    await hosted.control_permissions("change:12345678-1234-4321-8123-123456789abc:set-profile:session:cautious")
                assert permission.value.code == AppErrorCodeV1.OPERATION_UNAVAILABLE
                await client.close()
                replacement = app.open_client_scope()
                attached = await replacement.attach_mux(MuxAttachV1(selector))
                other = replace(address, attachment_id=attached.attachment_id,
                                controller_generation=attached.controller_generation)
            finally:
                release.set()
            with pytest.raises(AppServiceError) as denied:
                await request
            assert denied.value.code in {AppErrorCodeV1.STALE_ATTACHMENT, AppErrorCodeV1.SERVICE_CLOSED}
            assert hosted._product_binding._goal._interactive_goal_owner is None
            assert (await replacement.execution_client.interactive_goal_status(other, instance)).availability == "ready"
            assert (await replacement.execution_client.create_interactive_goal(other, instance, TARGET)).status == "active"
            assert adapter.chat_calls == adapter.calls == 0
    asyncio.run(scenario())


@pytest.mark.parametrize("fault", ["failure", "cancel", "cleanup"])
def test_startup_record_failure_retires_session_even_after_tools_appear(tmp_path, monkeypatch, fault):
    async def scenario():
        async with _managed(tmp_path) as (_, client, _, address, hosted, adapter, _):
            port = client.execution_client
            scope = address, port.service_instance_id
            binding = hosted._product_binding
            session = binding.control
            original = session.settle_execution
            settlements = []

            async def record(**kwargs):
                assert "write" in session.get_active_tool_names()
                if fault == "cancel":
                    raise asyncio.CancelledError
                raise OSError("startup record failed")

            async def settle(*, interrupted):
                settlements.append(interrupted)
                if fault == "cleanup" and len(settlements) == 1:
                    raise RuntimeError("cleanup incomplete")
                await original(interrupted=interrupted)

            monkeypatch.setattr(session, "_record_session_startup", record)
            monkeypatch.setattr(session, "settle_execution", settle)
            expected = {"failure": OSError, "cancel": asyncio.CancelledError, "cleanup": RuntimeError}
            with pytest.raises(expected[fault]):
                await port.create_interactive_goal(*scope, TARGET)
            assert settlements == [True] and not session.execution_available
            assert binding._goal._interactive_goal_owner is None
            if fault == "cleanup":
                assert (await port.interactive_goal_status(*scope)).availability == "cleanup_pending"
                assert (await port.create_interactive_goal(*scope, TARGET)).availability == "cleanup_pending"
                await binding.close_interactive_goal()
                assert settlements == [True, True]
            assert (await port.interactive_goal_status(*scope)).availability == "not_ready"
            assert (await port.create_interactive_goal(*scope, TARGET)).availability == "not_ready"
            assert adapter.calls == adapter.chat_calls == 0
    asyncio.run(scenario())


def test_accepted_input_blocks_creation_before_product_entry(tmp_path, monkeypatch):
    async def scenario():
        async with _managed(tmp_path) as (_, client, _, address, hosted, adapter, _):
            port = client.execution_client
            scope = address, port.service_instance_id
            original = port._registry._drive
            entered, release = asyncio.Event(), asyncio.Event()

            async def delay(*args):
                entered.set()
                await release.wait()
                return await original(*args)

            monkeypatch.setattr(port._registry, "_drive", delay)
            record = await port.submit_execution(*scope, "accepted", "ordinary")
            try:
                await entered.wait()
                assert hosted._guard.state is None
                with pytest.raises(AppServiceError) as conflict:
                    await port.create_interactive_goal(*scope, TARGET)
                assert conflict.value.code == AppErrorCodeV1.SESSION_UNAVAILABLE
                assert "write" not in hosted._product_binding.control.get_active_tool_names()
                assert adapter.calls == adapter.chat_calls == 0
            finally:
                release.set()
            async with asyncio.timeout(20):
                while not (await port.get_execution(*scope, record.state.execution_id)).state.status.terminal:
                    await asyncio.sleep(.01)
            await hosted._product_binding.wait_for_title()
            session = hosted._product_binding.control
            await session.set_active_tools(["read", "edit"])
            assert (await port.create_interactive_goal(*scope, TARGET)).availability == "not_ready"
            assert "write" not in session.get_active_tool_names()
            assert hosted._product_binding._goal._interactive_goal_owner is None
    asyncio.run(scenario())
