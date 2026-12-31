"""Explicit offline 11B and 11F checks. No installed service or live model required."""

from __future__ import annotations

import asyncio
import json
import sys
from dataclasses import replace

import pytest

from loushang.appserver.execution.model import (
    ExecutionServiceErrorV1,
    ExecutionStatusV1,
)
from loushang.appserver.execution.session_commands import SessionCommandInvocationV1
from loushang.appserver.protocol import (
    AppServiceError,
    InteractionOutcomeV1,
    InteractionRespondV1,
    MuxAttachV1,
    SessionEventKindV1,
)
from loushang.harness.approval import DenyApprovalResolver, InteractiveApprovalResolver
from loushang.harness.session.approval_interaction import bind_resume_permissions
from loushang.harness.session.bootstrap_services import (
    construction_cleanup_for_manager,
    retain_session_disposal,
)
from loushang.harness.transcript.resume_contracts import (
    CodingResumeInputLookupQueryV1,
    observe_coding_resume_input,
)

from .test_hosted_interactive_goal import _chat, _managed


def test_exact_cleanup_and_retry():
    from loushang.harness.session._cleanup import retain_session_construction_failure

    class Manager:
        def __eq__(self, other):
            return True

    class Candidate:
        session_manager = Manager()
        calls = 0

        async def dispose(self):
            self.calls += 1
            if self.calls == 1:
                raise RuntimeError("not settled")

    async def exercise():
        for handoff in (False, True):
            candidate = Candidate()
            if handoff:
                retry = retain_session_disposal(candidate)
            else:
                error = retain_session_construction_failure(ValueError("failed"), candidate)
                assert construction_cleanup_for_manager(error, Manager()) is None
                retry = construction_cleanup_for_manager(error, candidate.session_manager)
                assert retry is not None
            with pytest.raises(RuntimeError, match="not settled"):
                await retry()
            await asyncio.gather(retry(), retry())
            await retry()
            assert candidate.calls == 2

    asyncio.run(exercise())


def test_detached_read_observes_once_without_a_writer():
    query = CodingResumeInputLookupQueryV1("one", "1" * 64)
    changed = replace(query, record_digest="2" * 64)
    calls = []

    def read():
        calls.append(None)
        return ()

    def observe(reader, retained):
        return observe_coding_resume_input(
            reader, query, current_session_id="session", retained=retained,
        ).status

    assert observe(read, query) == "unknown"
    assert observe(read, changed) == "conflict"
    assert len(calls) == 2

    def fail():
        raise ValueError("ambiguous")

    def interrupted():
        raise OSError("reader failed")

    assert observe(fail, changed) == "unknown"
    with pytest.raises(OSError, match="reader failed"):
        observe(interrupted, None)


def test_resume_permission_write_failure_never_changes_session():
    calls = []

    class Settings:
        def get_permission_profile_snapshot(self):
            return "unchanged"

        def set_permission_profile(self, profile_id, *, scope):
            calls.append((profile_id, scope))
            raise OSError("write failed")

    resolver = InteractiveApprovalResolver(fallback=DenyApprovalResolver())
    profile, apply = bind_resume_permissions(resolver, Settings())
    assert profile() == "unchanged"
    with pytest.raises(OSError, match="write failed"):
        asyncio.run(apply("set-profile:user:cautious"))
    assert profile() == "unchanged"
    assert calls == [("cautious", "user")]


def _private_home(standalone_workspace, monkeypatch):
    for key, folder in (
        ("HOME", "home"), ("USERPROFILE", "home"), ("LOUSHANG_HOME", "platform"),
        ("LOUSHANG_TMPDIR", "scratch"),
    ):
        monkeypatch.setenv(key, str(standalone_workspace / folder))
    (standalone_workspace / "home").mkdir()


@pytest.mark.skipif(sys.platform != "linux", reason="Managed transcript fixture")
@pytest.mark.parametrize("blocked", [False, True])
def test_managed_first_turn_tools(standalone_workspace, monkeypatch, blocked):
    """Contrast a cold catalog with the actual first model input and file effect."""
    _private_home(standalone_workspace, monkeypatch)

    async def probe():
        async with _managed(standalone_workspace, blocked=blocked) as managed:
            _, client, _, address, hosted, adapter, _ = managed
            target = adapter.workspace / "first.txt"
            execution = client.execution_client
            session = hosted._product_binding.control
            requests = []
            results = {}
            path = str(target)
            root = str(adapter.workspace)
            actions = [
                ("write", {"path": path, "content": "first turn\n"}),
                ("read", {"path": path}),
                ("ls", {"path": root}),
                ("find", {"path": root, "pattern": "first.txt"}),
                ("grep", {"path": root, "pattern": "first turn"}),
                ("edit", {"path": path, "edits": [{"oldText": "first turn", "newText": "verified"}]}),
                ("bash", {"cwd": root, "command": "cat first.txt"}),
            ]
            if blocked:
                actions = actions[:1]

            async def catalog():
                previous = session.get_active_tool_names()
                result = await execution.session_command_catalog(
                    address, execution.service_instance_id, "",
                )
                assert previous == session.get_active_tool_names()
                return {entry.name for entry in result.commands}

            async def scripted_turn(request, prepared):
                prepared.payload_for_transport()
                names = {tool.name for tool in request.context.tools or ()}
                requests.append(names)
                for message in request.context.messages:
                    if message.role == "toolResult":
                        results[message.tool_name] = (
                            message.is_error,
                            "".join(getattr(part, "text", "") for part in message.content),
                        )
                yield {"type": "response_start", "response_id": f"reply-{len(requests)}"}
                if len(requests) <= len(actions):
                    name, args = actions[len(requests) - 1]
                    assert name in names
                    yield {"type": "tool_call_start", "id": f"call-{name}", "name": name}
                    yield {"type": "tool_call_args_delta", "delta": json.dumps(args)}
                    yield {"type": "tool_call_done"}
                    yield {"type": "stop_reason", "stop_reason": "toolUse"}
                else:
                    yield {"type": "text_delta", "text": "observed"}
                    yield {"type": "stop_reason", "stop_reason": "stop"}
                yield {"type": "response_done"}

            adapter.invoke_prepared_raw = scripted_turn
            instance = execution.service_instance_id
            tools = SessionCommandInvocationV1("tools")
            change = SessionCommandInvocationV1("tools", "reset")
            current = session.get_active_tool_names()
            controller = session._composition.command_controller
            with monkeypatch.context() as guard:
                def unexpected(*args, **kwargs):
                    pytest.fail("passive tool observation crossed into preparation or discovery")

                guard.setattr(session, "_describe_deferred_tools", unexpected)
                guard.setattr(session, "prepare_model_call_runtime", unexpected)
                for _ in range(2):
                    cold = await catalog()
                    assert "tools" in cold
                    snapshot = await execution.read_session_command(address, instance, tools)
                    assert snapshot.data["toolsPending"] is True
                    assert snapshot.data["active_tools"] == current
                    registered = session._composition.tool_controller.get_available_tool_infos()
                    assert {row["name"] for row in snapshot.data["available_tools"]} == {
                        row["name"] for row in registered
                    }
                pending = controller.pending_tool_reader()
                assert pending is not None
                choices = await execution.session_command_catalog(address, instance, "/tools reset")
                entry, = (entry for entry in choices.commands if entry.name == "tools")
                assert entry.unavailable_reason and not choices.completions
                with pytest.raises((AppServiceError, ExecutionServiceErrorV1)):
                    await execution.read_session_command(address, instance, change)
                for key, invocation in (("cold-read", tools), ("cold-change", change)):
                    with pytest.raises((AppServiceError, ExecutionServiceErrorV1)):
                        await execution.submit_session_command(address, instance, key, invocation)
                assert session.get_active_tool_names() == current
            assert not requests
            await _chat(client, address, "11B-file")
            await hosted._product_binding.wait_for_title()
            warm = await catalog()
            print("tools command before/after", "tools" in cold, "tools" in warm)
            assert {"read", "write", "edit", "bash", "find", "grep", "ls"} <= requests[0]
            assert "tools" in warm
            assert controller.pending_tool_reader() is None
            assert await pending() is None
            active = await execution.read_session_command(address, instance, tools)
            assert "toolsPending" not in active.data
            assert set(active.data["active_tools"]) == set(session.get_active_tool_names())
            assert target.exists() is not blocked
            assert set(results) == {name for name, _ in actions}
            if blocked:
                assert results["write"][0]
            else:
                for name, (error, output) in results.items():
                    assert not error, (name, output[:200])
                for name in ("read", "grep"):
                    assert "first turn" in results[name][1]
                for name in ("find", "ls"):
                    assert "first.txt" in results[name][1]
                assert target.read_bytes() == b"verified\n"
                assert "verified" in results["bash"][1]

    asyncio.run(probe())


@pytest.mark.skipif(sys.platform != "linux", reason="Managed transcript fixture")
@pytest.mark.parametrize("choice", ["approve", "deny", "disconnect"])
def test_managed_tool_approval_and_reconnect(standalone_workspace, monkeypatch, choice):
    """Count a real append and recover its original execution through a fresh controller."""
    _private_home(standalone_workspace, monkeypatch)

    async def probe():
        async with _managed(
            standalone_workspace, settings_data={"tools": {"ask_tools": ["bash"]}}, interactive=True,
        ) as managed:
            app, client, selector, address, hosted, adapter, _ = managed
            binding = hosted._product_binding
            target = adapter.workspace / "effects.txt"
            results = []
            settled = asyncio.Event()
            finish = asyncio.Event()

            async def scripted(request, prepared):
                prepared.payload_for_transport()
                adapter.chat_calls += 1
                yield {"type": "response_start", "response_id": f"reply-{adapter.chat_calls}"}
                if adapter.chat_calls == 1:
                    args = {"cwd": str(adapter.workspace), "command": "printf x >> effects.txt"}
                    yield {"type": "tool_call_start", "id": "append", "name": "bash"}
                    yield {"type": "tool_call_args_delta", "delta": json.dumps(args)}
                    yield {"type": "tool_call_done"}
                    yield {"type": "stop_reason", "stop_reason": "toolUse"}
                else:
                    results.extend(
                        msg.is_error for msg in request.context.messages if msg.role == "toolResult"
                    )
                    settled.set()
                    await finish.wait()
                    yield {"type": "text_delta", "text": "append observed"}
                    yield {"type": "stop_reason", "stop_reason": "stop"}
                yield {"type": "response_done"}

            adapter.invoke_prepared_raw = scripted
            port = client.execution_client
            instance = port.service_instance_id
            record = await port.submit_execution(address, instance, "once", "append once")
            identity = record.state.execution_id
            try:
                async with asyncio.timeout(60):
                    interaction = None
                    while interaction is None:
                        for envelope in await client.read_events(
                            attachment_id=address.attachment_id,
                            controller_generation=address.controller_generation,
                        ):
                            if envelope.event.kind is SessionEventKindV1.INTERACTION_REQUESTED:
                                interaction = envelope.event.interaction_id
                        assert not settled.is_set(), results
                        await asyncio.sleep(0.01)
                    assert not target.exists()
                    answer = InteractionRespondV1(
                        address.attachment_id, address.controller_generation,
                        address.member_id, interaction,
                        InteractionOutcomeV1.DENY if choice == "deny" else InteractionOutcomeV1.APPROVE,
                    )
                    if choice != "disconnect":
                        await client.respond_interaction(answer)
                        await settled.wait()
                    await client.close()
                    second = app.open_client_scope()
                    attached = await second.attach_mux(MuxAttachV1(selector))
                    current = replace(
                        address, attachment_id=attached.attachment_id,
                        controller_generation=attached.controller_generation,
                    )
                    with pytest.raises(AppServiceError):
                        await second.respond_interaction(answer)
                    with pytest.raises((AppServiceError, ExecutionServiceErrorV1)):
                        await second.execution_client.read_session_command(
                            address, instance, SessionCommandInvocationV1("tools"),
                        )
                    await settled.wait()
                    finish.set()
                    while True:
                        found = await second.execution_client.find_execution_by_submission(
                            current, instance, "once",
                        )
                        assert found.state.execution_id == identity
                        if found.state.status.terminal:
                            assert found.state.status is ExecutionStatusV1.SUCCEEDED
                            break
                        await asyncio.sleep(0.01)
                    await binding.wait_for_title()
                    snapshot = await second.snapshot_session(current)
                    texts = [row.text for row in snapshot.records]
                    assert texts.count("append once") == texts.count("append observed") == 1
                    assert results == [choice != "approve"]
                    if choice == "approve":
                        assert target.read_bytes() == b"x"
                    else:
                        assert not target.exists()
                    await second.close()
            finally:
                finish.set()

    asyncio.run(probe())


@pytest.mark.skipif(sys.platform != "linux", reason="Managed transcript fixture")
def test_registered_tools_only(standalone_workspace, monkeypatch):
    from loushang.apphost.integrations._session_commands import HostedSessionCommands
    from loushang.harness.commands import CommandDescriptor

    _private_home(standalone_workspace, monkeypatch)

    async def probe():
        async with _managed(
            standalone_workspace, settings_data={"capabilities": {"coding.lsp": "on_demand"}},
        ) as managed:
            _, client, _, address, hosted, _, _ = managed
            session = hosted._product_binding.control
            slot = session._deferred_tool_slot
            assert slot is not None and slot.state == "dormant"
            commands = hosted._require_session_commands()
            assert HostedSessionCommands(session)._catalog().lookup("tools") is None
            execution = client.execution_client
            instance = execution.service_instance_id
            invocation = SessionCommandInvocationV1("tools")
            tool_controller = session._composition.tool_controller
            inactive = session.get_active_tool_names()[0]
            with monkeypatch.context() as guard:
                guard.setattr(session, "_describe_deferred_tools", lambda: pytest.fail("dormant"))
                guard.setattr(tool_controller, "is_tool_allowed", lambda name: name != inactive)
                result = await execution.read_session_command(address, instance, invocation)
                tools = {row["name"]: row for row in result.data["available_tools"]}
                assert tools[inactive]["allowed"] is False
                assert not {"inspect_symbol", "document_outline"}.intersection(tools)
                assert slot.state == "dormant"
                guard.setattr(tool_controller, "get_available_tool_infos", lambda: [
                    {"name": "a" * 200 + str(i)} for i in range(100)
                ])
                large = await execution.read_session_command(address, instance, invocation)
                assert large.data["truncated"] and "available_tools" not in large.data
                collision = CommandDescriptor("existing", "", "extension", aliases=("tools",))
                guard.setattr(session, "list_commands", lambda: [collision])
                assert commands._catalog().lookup("tools") is collision
                with pytest.raises(AppServiceError):
                    await commands.read(invocation)
            await _chat(client, address, "prepare")
            await hosted._product_binding.wait_for_title()
            warm = await execution.read_session_command(address, instance, invocation)
            assert {"inspect_symbol", "document_outline"} <= {
                row["name"] for row in warm.data["available_tools"]
            }
            assert slot.state == "dormant"

    asyncio.run(probe())


def test_no_cold_fallback_after_registration_failure():
    from loushang.harness.session.command_controller import (
        SessionCommandGenerationRegistry,
    )

    registry = SessionCommandGenerationRegistry()
    assert not registry.tools_pending
    registry.select_standard_tools()
    assert registry.tools_pending and not registry.contains("tools")
    with pytest.raises(RuntimeError, match="identities"):
        registry.stage_standard_pack_scope(
            None, scope_id="example", pack_id="example", expected_names=(), label="example",
        )
    registry.select_standard_tools()
    assert not registry.tools_pending and not registry.contains("tools")
