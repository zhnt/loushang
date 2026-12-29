from __future__ import annotations

import asyncio
import hashlib
import json
import shlex
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import pytest

from loushang.ai.model import Capabilities, Model
from loushang.ai.types import UserMessage
from loushang.appserver.connection import AppServerConnectionV1
from loushang.appserver.execution.model import (
    ExecutionErrorCodeV1,
    ExecutionServiceErrorV1,
    ExecutionStatusV1,
)
from loushang.appserver.execution.session_commands import SessionCommandInvocationV1
from loushang.appserver.framing import AppFramedStreamV1
from loushang.appserver.protocol import (
    AppErrorCodeV1,
    AppServiceError,
    MuxAttachV1,
    MuxCreateV1,
    MuxListV1,
    MuxMemberOpenV1,
    MuxReadV1,
    MuxSelectorV1,
    SessionModelSelectV1,
    SessionOpenSpecV1,
    SessionSnapshotRequestV1,
)
from loushang.appserver.protocol.connection_profile import AppConnectionProfileV1
from loushang.appserver.remote_client import RemoteAppClientV1
from loushang.appservice.client_scope import ScopedAppServiceV1
from loushang.appservice.runtime import AppServiceV1
from loushang.coding.control import CompactionSettings, ControlConfig, SettingsManager
from loushang.coding.hosted.execution import (
    CodingHostedExecutionSessionV1,
    create_coding_execution_service_binding,
)
from loushang.coding.session.manager import SessionManager
from loushang.harness.approval import ApprovalGrantProposal, ApprovalRequest
from loushang.harness.model_catalog import ModelCatalog
from loushang.harness.tools.core import ToolDefinition
from loushang.harness.tools.execution import direct_execution
from loushang.harness.transcript import CompactionResult
from loushang.harnesstui.mux.shell import HostedMuxShellV1
from loushang.tui.core import RenderConstraints
from loushang.tui.input import InputEvent
from tests.appserver.test_connection import _pair

from .lsp.test_fake_launcher_vertical_slice import FakeLauncher
from .lsp.test_fake_launcher_vertical_slice import _binding as _lsp_binding
from .test_agent_session import _ai_model_registry
from .test_hosted_execution import _binding, _message
from .test_hosted_execution import _private_home as _private_home


@asynccontextmanager
async def _remote(scope) -> AsyncIterator[RemoteAppClientV1]:
    left, right = _pair()
    profile = AppConnectionProfileV1.LOCAL_EXECUTION
    server = AppServerConnectionV1(
        scope,
        AppFramedStreamV1(right),
        profile=profile,
        execution=scope.execution_client,
    )
    serving = asyncio.create_task(server.serve())
    remote = RemoteAppClientV1(
        AppFramedStreamV1(left), profile=profile, session_thinking=True
    )
    try:
        await remote.start()
        yield remote
    finally:
        await remote.close()
        await serving


@asynccontextmanager
async def _service(binding):
    hosted = CodingHostedExecutionSessionV1(binding)
    identity = binding.identity

    class Resolver:
        async def open_session(self, request):
            assert request.session_id == identity.session_id
            return hosted

    service = AppServiceV1(
        product_id="coding",
        resolver=Resolver(),
        execution=create_coding_execution_service_binding(
            "application", service_instance_id="instance"
        ),
    )
    owner = ScopedAppServiceV1(service)
    scope = owner.open_client_scope()
    try:
        mux = await scope.create_mux(MuxCreateV1("commands"))
        selector = MuxSelectorV1(mux_space_id=mux.mux_space_id)
        await scope.attach_mux(MuxAttachV1(selector))
        mux = await scope.open_member(
            MuxMemberOpenV1(
                selector,
                SessionOpenSpecV1(
                    identity.product_id,
                    identity.continuity_id,
                    identity.scope,
                    identity.scope_fingerprint,
                    "commands",
                    identity.session_id,
                ),
            )
        )
        yield owner, scope, selector, mux.members[0].member_id
    finally:
        await service.close()


async def _submit(shell, text):
    shell.handle(InputEvent(kind="paste", text=text))
    shell.handle(InputEvent(kind="key", key="enter"))
    async with asyncio.timeout(3):
        while shell.pending_actions:
            await asyncio.sleep(0.01)


def _screen(shell) -> str:
    return "\n".join(
        line.text
        for line in shell.screen.render(
            RenderConstraints(width=120, max_height=64, visible_height=64),
        ).lines
    )


def _tool(name):
    async def invoke(_args, _ctx):
        pytest.fail("tool selection must never call a tool")

    return ToolDefinition(
        name=name,
        label=name,
        description=name,
        parameters={"type": "object"},
        execution=direct_execution(invoke),
    )


def test_directory_search_matches_only_admitted_session_text(tmp_path):
    """The search path uses the same directory and never opens a new Session."""
    async def scenario():
        binding, session = await _binding(tmp_path, persist=True)
        await session.prompt("A receipt for cashier Q789")
        async with _service(binding) as (_, scope, _, _):
            async with _remote(scope) as remote:
                original = await remote.list_muxes()
                page = await remote.list_muxes(MuxListV1("q789", (session.session_id, "missing")))
                assert page.matches == (session.session_id,)
                assert page.complete is False
                miss = await remote.list_muxes(MuxListV1("absent", (session.session_id,)))
                assert not miss.matches and miss.complete
                assert await remote.list_muxes() == original

    asyncio.run(scenario())


def test_permission_control_uses_current_session_without_submitting_a_turn(tmp_path):
    async def scenario():
        settings = SettingsManager(ControlConfig())
        binding, session = await _binding(tmp_path, settings_manager=settings)
        async with _service(binding) as (_, scope, selector, member):
            async with _remote(scope) as remote:
                attached = await remote.attach_mux(MuxAttachV1(selector))
                control = SessionSnapshotRequestV1(
                    attached.attachment_id, attached.controller_generation, member
                )

                async def permissions(action):
                    return await remote.execution_client.control_command(
                        control, "instance", SessionCommandInvocationV1("permissions", action)
                    )

                assert (await permissions("")).data["permissions"]["current"] == "standard"
                receipt = "12345678-1234-4321-8123-123456789abc"
                change = f"change:{receipt}:set-profile:session:cautious"
                changed = await permissions(change)
                assert (await permissions("")).data["permissions"]["changeId"] == receipt
                with pytest.raises(AppServiceError):
                    await permissions(change.replace("cautious", "standard"))
                assert changed.data["permissions"]["current"] == "cautious"
                assert session.get_permission_profile_snapshot().effective_profile.profile_id == "cautious"
                for invalid in ("inspect:stale", "set-profile:session:unknown", "reopen:unknown"):
                    with pytest.raises(AppServiceError):
                        await permissions(invalid)
                context = binding.permission_context()
                task = asyncio.create_task(context.resolver.resolve(ApprovalRequest(
                    tool_name="bash", arguments={"command": "git push origin main", "note": "x" * 15000},
                    reason="测试" * 3000,
                    action_id="private-action", actor_id="worker",
                    session_grant=ApprovalGrantProposal("git.push", (), "Push to origin"),
                )))
                async with asyncio.timeout(2):
                    while not context.pending:
                        if task.done():
                            await task
                            pytest.fail("approval was not presented")
                        await asyncio.sleep(0.01)
                alias, = context.pending
                # A full list would overflow the 16 KiB command and break approval recovery.
                for n in range(100):
                    context.resolver.grant_store.issue(ApprovalRequest(
                        tool_name="bash", arguments={}, action_id=f"grant-{n}",
                        session_grant=ApprovalGrantProposal("git.push", (("remote", str(n)),), "推送" * 200),
                    ))
                state = await permissions("")
                assert "grants" not in state.data["permissions"]
                first = (await permissions("inspect:grants:0")).data["grantPage"]
                assert first["total"] == 100 and len(first["items"]) == 10
                assert "private-action" not in state.data_json
                assert state.data["permissions"]["pending"] == [
                    {"id": alias, "actor": "worker", "capability": "git.push"}
                ]
                async def inspect(target):
                    reply = (await permissions("inspect:" + target)).data
                    if "part" not in reply:
                        return reply
                    parts = [reply["part"]]
                    while reply["more"]:
                        reply = (await permissions(f"inspect:part:{len(parts)}:{target}")).data
                        parts.append(reply["part"])
                    return json.loads("".join(parts))

                row = first["items"][0]
                assert row["truncated"]
                full = await inspect("grant:session:" + row["id"])
                assert full["grant"]["summary"] == "推送" * 200
                with pytest.raises(AppServiceError):
                    await permissions("inspect:grant:project:" + row["id"])
                detail = (await inspect(alias))["approval"]
                assert detail["risk"] == "测试" * 3000
                assert detail["actor"] == "worker" and detail["environment"] == "local"
                assert detail["tool"] == "bash"
                page = (await permissions(f"inspect:{alias}:0")).data
                assert "git push origin main" in page["approvalText"]
                assert "private-action" not in page["approvalText"]
                assert page["more"] is True
                end = (await permissions(f"inspect:{alias}:10")).data
                assert end["approvalText"].endswith('"}') and not end["more"]
                assert await binding.respond_interaction(alias, "allow_session")
                await task
                updated = (await permissions("")).data["permissions"]
                assert not updated["pending"]
                with pytest.raises(AppServiceError):
                    await permissions(f"inspect:{alias}:0")
                last = (await permissions("inspect:grants:10")).data["grantPage"]
                grant, = last["items"]
                assert grant["actor"] == "worker" and grant["capability"] == "git.push"
                revoke = "revoke:" + grant["id"]
                token = "22345678-1234-4321-8123-123456789abc"
                command = f"change:{token}:{revoke}"
                assert (await permissions(command)).data["permissions"]["revoked"]
                assert (await permissions(command)).data["permissions"]["revoked"]
                assert (await permissions("")).data["permissions"]["changeId"] == token
                last = (await permissions("inspect:grants:10")).data["grantPage"]
                assert last["page"] == 9 and last["total"] == 100
                assert (await permissions(revoke)).data["permissions"]["revoked"] is False
                assert not session.messages

    asyncio.run(scenario())


def test_model_free_session_and_governed_tool_selection_in_hosted_tui(tmp_path):
    async def scenario():
        binding, session = await _binding(
            tmp_path,
            model_available=False,
            tools=(_tool("one"), _tool("two"), _tool("denied")),
            allowed_tool_names=["one", "two"],
        )
        async with _service(binding) as (_, scope, selector, member):
            async with _remote(scope) as remote:
                shell = HostedMuxShellV1(
                    remote,
                    selector=selector,
                    product_id="coding",
                    scopes=(
                        (binding.identity.scope, binding.identity.scope_fingerprint),
                    ),
                )
                try:
                    await shell.start()
                    state = shell.state
                    control = SessionSnapshotRequestV1(
                        state.attachment_id, state.controller_generation, member
                    )
                    client = remote.execution_client
                    catalog = await client.session_command_catalog(
                        control, "instance", "/tools on "
                    )
                    entries = {item.name: item for item in catalog.commands}
                    assert entries["compact"].unavailable_reason == "model_required"
                    assert entries["session"].read_only
                    assert entries["reload"].unavailable_reason
                    assert set(catalog.completions) == {"on one", "on two"}
                    with pytest.raises(AppServiceError) as denied:
                        await client.read_session_command(
                            control,
                            "instance",
                            SessionCommandInvocationV1("tools", "off one"),
                        )
                    assert denied.value.code is AppErrorCodeV1.OPERATION_UNAVAILABLE

                    await _submit(shell, "/session")
                    assert session.session_id in _screen(shell)
                    shell.handle(InputEvent(kind="key", key="esc"))
                    await _submit(shell, "/tools only two")
                    assert shell.notice == "Session command succeeded"
                    assert session.get_active_tool_names() == ["two"]
                    assert '"allowed": false' in _screen(shell)
                    shell.handle(InputEvent(kind="key", key="esc"))
                    tools = await client.read_session_command(
                        control, "instance", SessionCommandInvocationV1("tools")
                    )
                    assert tools.data["active_tools"] == ["two"]
                    assert {"name": "denied", "description": "denied",
                            "active": False, "allowed": False} in tools.data["available_tools"]
                    await _submit(shell, "/tools")
                    assert '"active_tools"' in _screen(shell)
                    shell.handle(InputEvent(kind="key", key="esc"))
                    await _submit(shell, "/tools on denied")
                    assert "command_invalid_arguments" in shell.notice
                    assert session.get_active_tool_names() == ["two"]
                    assert session.messages == []
                finally:
                    await shell.close()

    asyncio.run(scenario())


def test_hosted_compaction_survives_detach_and_same_id_never_replays(
    tmp_path, monkeypatch
):
    async def scenario():
        started, release = asyncio.Event(), asyncio.Event()
        calls = []

        async def summarize(**kwargs):
            calls.append(kwargs["custom_instructions"])
            started.set()
            await release.wait()
            preparation = kwargs["preparation"]
            return CompactionResult(
                "summary", preparation.first_kept_entry_id, preparation.tokens_before
            )

        monkeypatch.setattr(
            "loushang.harness.transcript.summarization.TranscriptSummaryRuntime.compact",
            lambda _runtime, *args, **options: summarize(*args, **options),
        )
        manager = await SessionManager.new(
            session_dir=tmp_path, cwd=str(tmp_path), persist=False
        )
        for i in range(3):
            await manager.append_message(
                UserMessage(role="user", content=f"Previous context {i}", timestamp=i)
            )
            await manager.append_message(_message())
        settings = SettingsManager(
            ControlConfig(compaction=CompactionSettings(keep_recent_tokens=1))
        )
        binding, session = await _binding(
            tmp_path, manager=manager, settings_manager=settings
        )
        invocation = SessionCommandInvocationV1("compact", "preserve  design")
        async with _service(binding) as (owner, scope, selector, member):
            async with _remote(scope) as remote:
                shell = HostedMuxShellV1(
                    remote,
                    selector=selector,
                    product_id="coding",
                    scopes=(
                        (binding.identity.scope, binding.identity.scope_fingerprint),
                    ),
                )
                await shell.start()
                state = shell.state
                control = SessionSnapshotRequestV1(
                    state.attachment_id, state.controller_generation, member
                )
                client = remote.execution_client
                shell.handle(InputEvent(kind="paste", text="/compact preserve  design"))
                shell.handle(InputEvent(kind="key", key="enter"))
                await asyncio.wait_for(started.wait(), 2)
                submission_id = shell.notice.rsplit(" ", 1)[-1]
                first = await client.find_execution_by_submission(
                    control, "instance", submission_id
                )
                duplicate = await client.submit_session_command(
                    control, "instance", submission_id, invocation
                )
                assert duplicate.state.execution_id == first.state.execution_id
                with pytest.raises(ExecutionServiceErrorV1) as busy:
                    await client.submit_session_command(
                        control,
                        "instance",
                        "busy-tools",
                        SessionCommandInvocationV1("tools"),
                    )
                assert busy.value.code is ExecutionErrorCodeV1.BUSY
                view = await client.read_session_command(
                    control, "instance", SessionCommandInvocationV1("session")
                )
                assert view.data["session"]["is_compacting"] is True
                inventory = await client.read_session_command(
                    control, "instance", SessionCommandInvocationV1("tools")
                )
                assert isinstance(inventory.data["available_tools"], list)
                await shell.close()
            await scope.close()

            reconnect = owner.open_client_scope()
            async with _remote(reconnect) as remote:
                attach = await remote.attach_mux(MuxAttachV1(selector))
                current = SessionSnapshotRequestV1(
                    attach.attachment_id, attach.controller_generation, member
                )
                client = remote.execution_client
                with pytest.raises(AppServiceError):
                    await client.read_session_command(
                        control, "instance", SessionCommandInvocationV1("session")
                    )
                found = await client.find_execution_by_submission(
                    current, "instance", submission_id
                )
                assert found.state.execution_id == first.state.execution_id
                release.set()
                async with asyncio.timeout(3):
                    while not found.state.status.terminal:
                        await asyncio.sleep(0.01)
                        found = await client.get_execution(
                            current, "instance", found.state.execution_id
                        )
                assert found.state.status is ExecutionStatusV1.SUCCEEDED
                result = await client.session_command_result(
                    current, "instance", found.state.execution_id
                )
                assert result.data["result"]["summary"] == "summary"
                assert calls == ["preserve  design"]
                assert session.get_compaction_status().last_succeeded is True

    asyncio.run(asyncio.wait_for(scenario(), 10))


@pytest.mark.parametrize("terminal", ["failed", "interrupted", "short"])
def test_hosted_tui_reports_compaction_failure_and_targeted_interrupt(
    tmp_path, monkeypatch, terminal
):
    async def scenario():
        started = asyncio.Event()

        async def summarize(**_kwargs):
            started.set()
            if terminal == "failed":
                raise RuntimeError("private provider failure")
            await asyncio.Event().wait()
            raise AssertionError("unreachable")

        monkeypatch.setattr(
            "loushang.harness.transcript.summarization.TranscriptSummaryRuntime.compact",
            lambda _runtime, *args, **options: summarize(*args, **options),
        )
        manager = await SessionManager.new(
            session_dir=tmp_path, cwd=str(tmp_path), persist=False
        )
        await manager.append_message(
            UserMessage(role="user", content="Old context", timestamp=0)
        )
        await manager.append_message(_message())
        settings = SettingsManager(
            ControlConfig(compaction=CompactionSettings(keep_recent_tokens=10000 if terminal == "short" else 1))
        )
        binding, session = await _binding(
            tmp_path, manager=manager, settings_manager=settings
        )
        record_count = len(manager.get_entries())
        async with _service(binding) as (_, scope, selector, member):
            async with _remote(scope) as remote:
                shell = HostedMuxShellV1(
                    remote,
                    selector=selector,
                    product_id="coding",
                    scopes=(
                        (binding.identity.scope, binding.identity.scope_fingerprint),
                    ),
                )
                try:
                    await shell.start()
                    if terminal == "short":
                        await _submit(shell, "/compact")
                        assert "nothing_to_compact" in shell.notice
                        assert not started.is_set()
                        assert len(manager.get_entries()) == record_count
                        return
                    if terminal == "failed":
                        await _submit(shell, "/compact")
                    else:
                        shell.handle(InputEvent(kind="text", text="/compact"))
                        shell.handle(InputEvent(kind="key", key="enter"))
                        await asyncio.wait_for(started.wait(), 2)
                        # The receipt is published on this same connection.
                        submission_id = shell.notice.rsplit(" ", 1)[-1]
                        state = shell.state
                        control = SessionSnapshotRequestV1(
                            state.attachment_id, state.controller_generation, member
                        )
                        assert (
                            await remote.execution_client.find_execution_by_submission(
                                control, "instance", submission_id
                            )
                        )
                        await _submit(shell, "/interrupt")
                    assert shell.notice.startswith(f"Session command {terminal}")
                    assert "private provider failure" not in _screen(shell)
                    assert len(manager.get_entries()) == record_count
                    assert not session.get_compaction_status().is_compacting
                finally:
                    await shell.close()

    asyncio.run(asyncio.wait_for(scenario(), 10))


def test_phase_two_model_rename_and_extension_commands(tmp_path):
    async def scenario():
        first = Model(
            id="faux",
            provider="faux",
            endpoint="anthropic-messages",
            name="Faux",
            capabilities=Capabilities(input=("text",), context_window=128000),
        )
        second = Model(
            id="reasoner",
            provider="example",
            endpoint="responses",
            api="openai-responses",
            name="Reasoner",
            capabilities=Capabilities(
                input=("text",),
                context_window=64000,
                reasoning=True,
                reasoning_efforts=("low", "high"),
                reasoning_required=False,
            ),
        )
        catalog = ModelCatalog(ai_registry=_ai_model_registry(first, second))

        async def extension_command(args, context):
            pytest.fail("Inspecting an extension must not invoke one of its commands")

        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=True
        )
        await manager.append_message(
            UserMessage(role="user", content="Existing conversation", timestamp=0)
        )
        binding, session = await _binding(
            tmp_path,
            command=extension_command,
            model_registry=catalog,
            manager=manager,
        )
        async with _service(binding) as (owner, scope, selector, member):
            async with _remote(scope) as remote:
                shell = HostedMuxShellV1(
                    remote,
                    selector=selector,
                    product_id="coding",
                    scopes=(
                        (binding.identity.scope, binding.identity.scope_fingerprint),
                    ),
                )
                try:
                    await shell.start()
                    state = shell.state
                    control = SessionSnapshotRequestV1(
                        state.attachment_id, state.controller_generation, member
                    )

                    await _submit(shell, "/commands")
                    assert all(
                        f"/{name}" in _screen(shell)
                        for name in ("model", "models", "rename", "extensions", "lsp")
                    )
                    shell.handle(InputEvent(kind="key", key="esc"))
                    await _submit(shell, "/models")
                    assert "faux:anthropic-messages:faux" in _screen(shell)
                    assert "(current)" in _screen(shell)
                    assert "example:responses:reasoner" in _screen(shell)
                    shell.handle(InputEvent(kind="key", key="esc"))

                    await _submit(shell, "/model")
                    assert shell.screen._model_picker is not None
                    shell.handle(InputEvent(kind="text", text="reasoner"))
                    shell.handle(InputEvent(kind="key", key="enter"))
                    async with asyncio.timeout(3):
                        while shell.pending_actions:
                            await asyncio.sleep(0.01)
                    assert (
                        shell.state.active_window.model_label
                        == "example:responses:reasoner"
                    ), shell.notice
                    shell.handle(InputEvent(kind="key", key="esc"))
                    await _submit(shell, "/model --thinking high")
                    assert session.thinking_level == "high"
                    shell.handle(InputEvent(kind="key", key="esc"))
                    await _submit(shell, "/model --thinking medium")
                    assert session.thinking_level == "high"
                    shell.handle(InputEvent(kind="key", key="esc"))
                    await _submit(shell, "/model nonexistent")
                    assert "No models match" in _screen(shell)
                    assert session.agent.model.id == "reasoner"
                    shell.handle(InputEvent(kind="key", key="esc"))
                    with pytest.raises(AppServiceError):
                        await remote.select_session_model(
                            SessionModelSelectV1(
                                control.attachment_id,
                                control.controller_generation,
                                member,
                                "example:responses:reasoner",
                                "medium",
                            )
                        )
                    assert session.thinking_level == "high"

                    await _submit(shell, "/rename")
                    assert shell.screen.composer.value == "/rename "
                    await _submit(shell, "Saved title")
                    assert session.session_name == "Saved title"
                    await shell.poll()
                    assert shell.state.active_window.title == "Saved title"
                    assert (await remote.read_mux(MuxReadV1(selector))).members[
                        0
                    ].title == "Saved title"
                    assert (
                        await remote.snapshot_session(control)
                    ).title == "Saved title"
                    shell.handle(InputEvent(kind="key", key="esc"))

                    for prefix, expected in (
                        ("/extensions exec", "execution-test"),
                        ("/lsp sta", "status"),
                    ):
                        choices = await remote.execution_client.session_command_catalog(
                            control, "instance", prefix
                        )
                        assert expected in choices.completions

                    await _submit(shell, "/extensions execution-test")
                    assert "execution-test" in _screen(shell)
                    assert str(tmp_path) not in _screen(shell)
                    shell.handle(InputEvent(kind="key", key="esc"))
                    await _submit(shell, "/tree")
                    assert "nodes" in _screen(shell)
                    shell.handle(InputEvent(kind="key", key="esc"))
                    source_id = session.session_id
                    await _submit(shell, "/fork")
                    assert "createdSessionId" in _screen(shell), shell.notice
                    assert session.session_id == source_id
                    shell.handle(InputEvent(kind="key", key="esc"))
                    archive = tmp_path / "roundtrip.zip"
                    await _submit(shell, f"/export {tmp_path}/missing/report.zip")
                    assert shell.notice == "Session file operation failed"
                    await _submit(shell, f"/export {archive}")
                    assert archive.is_file(), shell.notice
                    shell.handle(InputEvent(kind="key", key="esc"))
                    await _submit(shell, f"/import {archive}")
                    assert "createdSessionId" in _screen(shell), shell.notice
                    shell.handle(InputEvent(kind="key", key="esc"))
                    await _submit(shell, "/extensions missing")
                    assert "Unknown extension" in _screen(shell)
                finally:
                    await shell.close()
            await scope.close()
            reconnect = owner.open_client_scope()
            async with _remote(reconnect) as remote:
                attached = await remote.attach_mux(MuxAttachV1(selector))
                assert attached.sessions[0].member.title == "Saved title"
                with pytest.raises(AppServiceError):
                    await remote.select_session_model(
                        SessionModelSelectV1(
                            control.attachment_id,
                            control.controller_generation,
                            member,
                            "faux:anthropic-messages:faux",
                        )
                    )
        saved = await SessionManager.open(session.get_session_file(), persist=True)
        try:
            assert saved.get_session_record().metadata.name == "Saved title"
        finally:
            await saved.dispose_runtime_profile()

    asyncio.run(asyncio.wait_for(scenario(), 15))


def test_phase_two_lsp_stop_uses_guard_and_session_owned_runtime(tmp_path):
    async def scenario():
        release, entered = asyncio.Event(), asyncio.Event()

        async def work(args, context):
            entered.set()
            await release.wait()

        binding, session = await _binding(tmp_path, command=work)
        (tmp_path / "pyproject.toml").touch()
        source = tmp_path / "main.py"
        source.touch()
        launcher = FakeLauncher(definition_result=None)
        lsp = _lsp_binding(tmp_path, launcher, {source.resolve(): "value = 1\n"})
        session._lsp_access = lsp
        await lsp.inspect_symbol(
            path="main.py", line=1, character=1, correlation_id="hosted-status"
        )
        try:
            async with _service(binding) as (_, scope, selector, member):
                async with _remote(scope) as remote:
                    shell = HostedMuxShellV1(
                        remote,
                        selector=selector,
                        product_id="coding",
                        scopes=(
                            (
                                binding.identity.scope,
                                binding.identity.scope_fingerprint,
                            ),
                        ),
                    )
                    try:
                        await shell.start()
                        state = shell.state
                        control = SessionSnapshotRequestV1(
                            state.attachment_id, state.controller_generation, member
                        )
                        client = remote.execution_client
                        await _submit(shell, "/lsp status")
                        assert '"ready_count": 1' in _screen(shell)
                        shell.handle(InputEvent(kind="key", key="esc"))
                        stop = f"stop fake-python {shlex.quote(str(tmp_path))}"
                        with pytest.raises(AppServiceError):
                            await client.read_session_command(
                                control,
                                "instance",
                                SessionCommandInvocationV1("lsp", stop),
                            )
                        running = await client.submit_execution(
                            control, "instance", "in-flight", "/work"
                        )
                        await asyncio.wait_for(entered.wait(), 3)
                        for command in (
                            SessionCommandInvocationV1("lsp", stop),
                            SessionCommandInvocationV1("rename", "Busy"),
                        ):
                            with pytest.raises(ExecutionServiceErrorV1) as busy:
                                await client.submit_session_command(
                                    control, "instance", command.name, command
                                )
                            assert busy.value.code is ExecutionErrorCodeV1.BUSY
                        with pytest.raises(AppServiceError) as busy_model:
                            await remote.select_session_model(
                                SessionModelSelectV1(
                                    control.attachment_id,
                                    control.controller_generation,
                                    member,
                                    "faux:anthropic-messages:faux",
                                )
                            )
                        assert (
                            busy_model.value.code
                            is AppErrorCodeV1.OPERATION_UNAVAILABLE
                        )
                        release.set()
                        async with asyncio.timeout(3):
                            while not (
                                await client.get_execution(
                                    control, "instance", running.state.execution_id
                                )
                            ).state.status.terminal:
                                await asyncio.sleep(0.01)
                        await _submit(
                            shell,
                            f"/lsp stop fake-python {shlex.quote(str(tmp_path.parent))}",
                        )
                        assert "must stay within" in _screen(shell)
                        assert lsp.status().ready_count == 1
                        shell.handle(InputEvent(kind="key", key="esc"))
                        await _submit(shell, f"/lsp {stop}")
                        assert '"stopped": true' in _screen(shell)
                        assert launcher.handles[0].server.methods()[-2:] == [
                            "shutdown",
                            "exit",
                        ]
                        shell.handle(InputEvent(kind="key", key="esc"))
                        await _submit(shell, "/lsp")
                        assert '"state": "stopped"' in _screen(shell)
                    finally:
                        release.set()
                        await shell.close()
        finally:
            await lsp.dispose()

    asyncio.run(asyncio.wait_for(scenario(), 15))


def test_hosted_command_control_targets_bound_session_only(tmp_path):
    async def scenario():
        binding, session = await _binding(tmp_path, model_available=False)
        async with _service(binding) as (_, scope, selector, member):
            async with _remote(scope) as remote:
                shell = HostedMuxShellV1(
                    remote, selector=selector, product_id="coding",
                    scopes=((binding.identity.scope, binding.identity.scope_fingerprint),),
                )
                try:
                    await shell.start()
                    state = shell.state
                    control = SessionSnapshotRequestV1(
                        state.attachment_id, state.controller_generation, member,
                    )
                    client = remote.execution_client
                    command = session.tools.command_scope.book.reserve("agent", "call", "digest", 30)
                    command.append("stdout", "test-output")
                    request = SessionCommandInvocationV1("jobs", f"stop {command.key}")
                    for instance, invocation in [
                        ("old-instance", request),
                        ("instance", SessionCommandInvocationV1("jobs", "stop unknown")),
                        ("instance", SessionCommandInvocationV1("jobs", "launch echo")),
                    ]:
                        with pytest.raises((AppServiceError, ExecutionServiceErrorV1)):
                            await client.control_command(control, instance, invocation)
                        assert not command.aborted
                    output = await client.control_command(
                        control, "instance", SessionCommandInvocationV1("jobs", f"output {command.key}"),
                    )
                    assert output.data["tail"] == "test-output"
                    await _submit(shell, "/jobs")
                    assert command.key in _screen(shell)
                    shell.handle(InputEvent(kind="key", key="esc"))
                    await _submit(shell, f"/jobs output {command.key}")
                    assert "test-output" in _screen(shell)
                    shell.handle(InputEvent(kind="key", key="esc"))
                    await _submit(shell, f"/jobs stop {command.key}")
                    assert command.aborted
                    result = await client.control_command(control, "instance", request)
                    assert command.aborted and result.data["commands"][0]["status"] == "stopping"
                    command.finish("cancelled", None)
                    repeated = await client.control_command(control, "instance", request)
                    assert repeated.data["commands"][0]["status"] == "cancelled"
                finally:
                    await shell.close()

    asyncio.run(scenario())


@pytest.mark.parametrize("mode", ["reconnect-stop", "application-exit", "steer", "interrupt"])
def test_hosted_agent_command_survives_observer_reconnect_and_can_be_stopped(tmp_path, mode):
    import sys
    from dataclasses import replace
    from functools import partial

    from loushang.agent import Agent, synthetic_model_transport
    from loushang.ai.types import ToolCall
    from loushang.harness.tools.workspace import (
        create_bash_tool_definition,
        create_shell_tool_definition,
    )
    from loushang.harness.transcript.profile import context_items_to_model_messages

    from .test_agent_session import _stream_with_assistant_message

    shutdown = mode == "application-exit"
    steering = mode in {"steer", "interrupt"}
    calls = []
    windows = sys.platform == "win32"
    definition = create_shell_tool_definition() if windows else create_bash_tool_definition()

    @synthetic_model_transport
    async def stream(model, context, options=None):
        calls.append(context)
        if len(calls) == 1:
            return _stream_with_assistant_message(replace(
                _message("tool_use"), content=[ToolCall(
                    type="toolCall", id="hosted-call", name=definition.name,
                    arguments={"command": (
                        "[Console]::WriteLine('reconnect-marker'); Start-Sleep 12"
                        if windows else "echo reconnect-marker && sleep 12"
                    )},
                )],
            ))
        return _stream_with_assistant_message(_message())

    async def scenario():
        binding, session = await _binding(
            tmp_path, stream_fn=stream, tools=(definition,),
            agent_factory=partial(
                Agent, deferred_tool_results=steering, convert_to_llm=context_items_to_model_messages,
            ),
        )
        async with _service(binding) as (owner, scope, selector, member):
            key = None
            for first in (True, False):
                if not first and mode == "steer":
                    assert key is not None
                    await scope.close()
                    await _observe_in_child(
                        tmp_path / "observer", owner, binding.identity, selector, member, key,
                    )
                async with _remote(scope if first else owner.open_client_scope()) as remote:
                    shell = HostedMuxShellV1(
                        remote, selector=selector, product_id="coding",
                        scopes=((binding.identity.scope, binding.identity.scope_fingerprint),),
                    )
                    try:
                        await shell.start()
                        state = shell.state
                        control = SessionSnapshotRequestV1(
                            state.attachment_id, state.controller_generation, member,
                        )
                        client = remote.execution_client
                        if first:
                            record = await client.submit_execution(control, "instance", "start", "run")
                            if windows:
                                async with asyncio.timeout(4):
                                    while not shell.state.active_window.pending_interaction_id:
                                        await shell.poll()
                                        await asyncio.sleep(0.01)
                                assert session.command_jobs()["commands"] == []
                                shell.handle(InputEvent(kind="key", key="f2"))
                                assert "reconnect-marker" in _screen(shell)
                                assert shell.screen.approval_presented()
                                shell.handle(InputEvent(kind="key", key="escape"))
                                await _submit(shell, "/approve")
                            async with asyncio.timeout(4):
                                while True:
                                    jobs = session.command_jobs()["commands"]
                                    if jobs and jobs[0]["cursor"]:
                                        break
                                    assert len(calls) <= 1, [
                                        str(m.content)[:250] for m in calls[-1].messages if m.role == "toolResult"
                                    ]
                                    await asyncio.sleep(0.02)
                            key = jobs[0]["id"]
                            if shutdown:
                                break
                            if steering:
                                await shell.poll()
                                if mode == "steer":
                                    await _submit(shell, "/followup after settlement")
                                await _submit(shell, "/steer review before exit")
                                async with asyncio.timeout(3):
                                    while len(calls) < 2:
                                        await asyncio.sleep(0.01)
                                assert "review before exit" in str(calls[1].messages)
                                assert "after settlement" not in str(calls[1].messages)
                                assert session.command_jobs()["commands"][0]["status"] == "running"
                            previous_control = control
                            async with _remote(owner.open_client_scope()) as other:
                                with pytest.raises(AppServiceError) as attached:
                                    await other.attach_mux(MuxAttachV1(selector))
                                assert attached.value.code is AppErrorCodeV1.ALREADY_ATTACHED
                                with pytest.raises((AppServiceError, ExecutionServiceErrorV1)):
                                    await other.execution_client.control_command(
                                        control, "instance",
                                        SessionCommandInvocationV1("jobs", f"stop {key}"),
                                    )
                        else:
                            with pytest.raises((AppServiceError, ExecutionServiceErrorV1)):
                                await client.control_command(
                                    previous_control, "instance",
                                    SessionCommandInvocationV1("jobs", f"stop {key}"),
                                )
                            recovered = await client.find_execution_by_submission(
                                control, "instance", "start",
                            )
                            assert recovered.state.execution_id == record.state.execution_id
                            replay = await client.submit_execution(control, "instance", "start", "run")
                            assert replay.state.execution_id == record.state.execution_id
                            with pytest.raises(ExecutionServiceErrorV1) as conflict:
                                await client.submit_execution(control, "instance", "start", "different")
                            assert conflict.value.code is ExecutionErrorCodeV1.SUBMISSION_CONFLICT
                            assert len(session.command_jobs()["commands"]) == 1
                            if mode == "steer":
                                pending = await client.control_command(
                                    control, "instance", SessionCommandInvocationV1("queue", ""),
                                )
                                assert pending.data["steering"] == []
                                assert pending.data["followUp"] == ["after settlement"]
                            invocation = SessionCommandInvocationV1("jobs", f"output {key}")
                            output = await client.control_command(control, "instance", invocation)
                            assert output.data["execution_elapsed"] >= output.data["commands"][0]["elapsed"]
                            assert output.data["tail"].strip() == "reconnect-marker"
                            assert output.data["commands"][0]["status"] == "running"
                            if mode == "interrupt":
                                await client.interrupt_execution(control, "instance", record.state.execution_id)
                                async with asyncio.timeout(4):
                                    while not (await client.get_execution(
                                        control, "instance", record.state.execution_id,
                                    )).state.status.terminal:
                                        await asyncio.sleep(0.02)
                                assert len(calls) == 2
                                assert session.command_jobs()["commands"][0]["status"] == "cancelled"
                                continue
                            start = asyncio.get_running_loop().time()
                            shell.handle(InputEvent(kind="paste", text="/jobs stop x"))
                            shell.handle(InputEvent(kind="key", key="backspace"))
                            assert shell.screen.composer.value == "/jobs stop "
                            assert "/jobs stop" in _screen(shell)
                            assert asyncio.get_running_loop().time() - start < 0.25
                            await _submit(shell, key)
                            async with asyncio.timeout(4):
                                while not (await client.get_execution(
                                    control, "instance", record.state.execution_id,
                                )).state.status.terminal:
                                    await asyncio.sleep(0.02)
                            assert session.command_jobs()["commands"][0]["status"] == "cancelled"
                            if steering:
                                assert len(calls) == 4
                                assert "cancelled" in str(calls[2].messages)
                                assert "after settlement" not in str(calls[2].messages)
                                assert "after settlement" in str(calls[3].messages)
                            else:
                                assert len(calls) == 2
                    finally:
                        await shell.close()

        if shutdown:
            from loushang.harness.session.execution_admission import (
                SessionExecutionUnavailable,
            )

            with pytest.raises(SessionExecutionUnavailable):
                session.command_jobs()
            assert session.tools.command_scope.book.read(key).status == "cancelled"
            assert len(calls) == 1

    asyncio.run(asyncio.wait_for(scenario(), 12))


async def _observe_in_child(root, owner, identity, selector, member, key):
    import os
    import subprocess
    import sys
    from pathlib import Path

    from loushang.appserver.local import LocalAppServerV1
    from loushang.appserver.local_record import (
        LocalConnectionDirectoryV1,
        LocalRecordScopeV1,
    )

    directory = LocalConnectionDirectoryV1(root)
    server = LocalAppServerV1(
        directory, "workspace", application_id="application", product_id="coding",
        scopes=(LocalRecordScopeV1(identity.scope, identity.scope_fingerprint),),
        scope_factory=owner.open_client_scope, execution_scope_factory=owner.open_client_scope,
        request_stop=lambda _: pytest.fail("observer disconnect must not stop the application"),
    )
    try:
        await server.start()
        script = Path(__file__).with_name("_command_observer.py")
        await asyncio.to_thread(
            subprocess.run,
            [sys.executable, str(script), str(root), selector.mux_space_id, member, key],
            env={**os.environ, "PYTHONPATH": str(script.resolve().parents[2] / "src")},
            stdin=subprocess.DEVNULL, timeout=10, check=True,
        )
        async with asyncio.timeout(3):
            while server.connection_counts != (0, 0):
                await asyncio.sleep(0.01)
    finally:
        await server.close()
        directory.close()


def test_hosted_queue_take_checks_pending_input_and_preserves_mailbox(tmp_path):
    """Only withdraw the user messages the controller actually inspected."""
    async def scenario():
        binding, session = await _binding(tmp_path)
        async with _service(binding) as (_, scope, selector, member):
            async with _remote(scope) as remote:
                attached = await remote.attach_mux(MuxAttachV1(selector))
                control = SessionSnapshotRequestV1(
                    attached.attachment_id, attached.controller_generation, member
                )

                async def queue(args=""):
                    result = await remote.execution_client.control_command(
                        control, "instance", SessionCommandInvocationV1("queue", args)
                    )
                    return result.data

                session.steer("now")
                first = await queue()
                assert first["steering"] == ["now"]
                session.follow_up("later")
                assert (await queue("take " + first["version"]))["changed"]
                current = await queue()
                assert current["followUp"] == ["later"]
                session.agent.enqueue_mailbox(UserMessage(role="user", content="system", timestamp=0))
                assert (await queue("take " + current["version"]))["taken"]
                assert (await queue())["steering"] == []
                assert not session.agent.steering_queue.has_items()
                assert not session.agent.follow_up_queue.has_items()
                assert session.agent.mailbox_queue.has_items()
                session.steer("already consumed")
                stale = await queue()
                session.agent.steering_queue.drain()
                assert (await queue("take " + stale["version"]))["changed"]

    asyncio.run(scenario())


@pytest.mark.parametrize("body", ["short", "汉" * 6000, "\n" * 9000 + "end"], ids=["short", "utf8", "escaped"])
def test_tree_restores_unabridged_input_in_hosted_editor(tmp_path, body):
    """Navigation must survive the command result limit without moving twice."""
    async def scenario():
        manager = await SessionManager.new(session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=True)
        for text in ("first", body, "last"):
            await manager.append_message(UserMessage(role="user", content=text, timestamp=0))
        first, target, _ = manager.get_entries()[-3:]
        binding, _ = await _binding(tmp_path, manager=manager)
        async with _service(binding) as (_, scope, selector, _):
            async with _remote(scope) as remote:
                shell = HostedMuxShellV1(remote, selector=selector, product_id="coding",
                                         scopes=((binding.identity.scope, binding.identity.scope_fingerprint),))
                try:
                    await shell.start()
                    await _submit(shell, "/tree " + target.record_id)
                    assert manager.get_leaf_id() == first.record_id
                    assert shell.screen.composer.value == body
                    assert shell.state.active_window.draft == body
                finally:
                    await shell.close()
    asyncio.run(scenario())


def test_tree_rejects_hidden_receipts_and_stale_draft_pages(tmp_path):
    async def scenario():
        manager = await SessionManager.new(session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=True)
        hidden = await manager.append_message(
            UserMessage(role="user", content="/restore", timestamp=0), metadata={"session.restore.v1": True}
        )
        visible = await manager.append_message(UserMessage(role="user", content="hello", timestamp=0))
        binding, _ = await _binding(tmp_path, manager=manager)
        async with _service(binding) as (_, scope, selector, member):
            async with _remote(scope) as remote:
                attached = await remote.attach_mux(MuxAttachV1(selector))
                control = SessionSnapshotRequestV1(attached.attachment_id, attached.controller_generation, member)
                for source, text, offset in ((hidden, "/restore", 0), (visible, "wrong", 0), (visible, "hello", 1)):
                    digest = hashlib.sha256(text.encode()).hexdigest()
                    page = SessionCommandInvocationV1("tree", f"draft-v1:{offset}:{digest}:{source}")
                    reply = await remote.execution_client.read_session_command(control, "instance", page)
                    assert reply.data["status"] == "error"
                    assert "chunk" not in reply.data
                assert manager.get_leaf_id() == visible

    asyncio.run(scenario())


def test_export_cleanup_failure_preserves_published_file(tmp_path):
    from loushang.harnesstui.conversation.session_exchange import SessionExchange

    async def exchange(channel, args):
        assert channel == "archive"
        if args == "end test":
            raise OSError("cleanup failed")
        return {"chunk": "YWJj"}

    files = SessionExchange(exchange, lambda: True)
    path = tmp_path / "save.zip"
    files.export_format(str(path))
    data = {"token": "test", "size": 3, "sha256": hashlib.sha256(b"abc").hexdigest()}
    assert "saved" in asyncio.run(files.save(data))
    assert path.read_bytes() == b"abc"
    with pytest.raises(ValueError, match="already exists"):
        files.export_format(str(path))


def test_hosted_export_retries_only_after_negative_lookup_with_same_id(tmp_path, monkeypatch):
    async def scenario():
        binding, _ = await _binding(tmp_path, persist=True)
        async with _service(binding) as (_, scope, selector, _):
            async with _remote(scope) as remote:
                shell = HostedMuxShellV1(remote, selector=selector, product_id="coding",
                                         scopes=((binding.identity.scope, binding.identity.scope_fingerprint),))
                client_type = type(remote.execution_client)
                submit = client_type.submit_session_command
                attempts = []

                async def lose_first(client, control, instance, sid, command):
                    attempts.append((sid, command))
                    if len(attempts) == 1:
                        raise OSError("not delivered")
                    return await submit(client, control, instance, sid, command)

                monkeypatch.setattr(client_type, "submit_session_command", lose_first)
                try:
                    await shell.start()
                    await _submit(shell, f"/export {tmp_path}/a.zip")
                    await _submit(shell, f"/export {tmp_path}/b.zip")
                    assert len(attempts) == 1
                    await _submit(shell, "/command-result " + attempts[0][0])
                    assert len(attempts) == 1
                    await _submit(shell, f"/export {tmp_path}/b.zip")
                    assert attempts == [attempts[0]] * 2
                    assert (tmp_path / "b.zip").is_file()
                finally:
                    await shell.close()

    asyncio.run(scenario())


def test_hosted_side_question_releases_host_on_view_change(tmp_path, monkeypatch):
    from loushang.coding.hosted.session_actions import CodingSessionActions
    from loushang.harnesstui.conversation.session_exchange import SessionExchange

    async def slow_answer(self, question):
        await asyncio.Event().wait()

    async def scenario():
        _, session = await _binding(tmp_path, persist=True)
        actions = CodingSessionActions(session)
        calls = []

        async def exchange(channel, args):
            calls.append(args)
            return actions.control(channel, args)

        try:
            first = await actions.dispatch("btw", "first")
            token = first["questionId"]
            await SessionExchange(exchange, lambda: not calls).answer(token)
            await asyncio.sleep(0)
            assert calls == [f"get {token}", f"cancel {token}"]
            assert "questionId" in await actions.dispatch("btw", "second")
        finally:
            await actions.close()

    monkeypatch.setattr(CodingSessionActions, "_ask", slow_answer)
    asyncio.run(scenario())


@pytest.mark.parametrize("end", ["late", "error", "interrupt"])
def test_steering_belongs_only_to_the_observed_run(tmp_path, end):
    """A delayed or unconsumed steer must never reach another model call."""
    from loushang.appserver.protocol import TurnTextV1

    from .test_hosted_execution import (
        AssistantMessageEventStream,
        _stream,
        synthetic_model_transport,
    )

    async def scenario():
        entered = [asyncio.Event(), asyncio.Event()]
        release = [asyncio.Event(), asyncio.Event()]
        inputs = []

        @synthetic_model_transport
        async def stream(model, context, options=None):
            index = len(inputs)
            inputs.append(str(context.messages))
            if index < 2:
                entered[index].set()
                await release[index].wait()
            if index == 0 and end == "error":
                events = AssistantMessageEventStream()
                events.push({"type": "error", "reason": "error", "error": _message("error")})
                return events
            return await _stream(model, context, options)

        binding, session = await _binding(tmp_path, stream_fn=stream)
        async with _service(binding) as (_, scope, selector, member), _remote(scope) as remote:
            shell = HostedMuxShellV1(
                remote, selector=selector, product_id="coding",
                scopes=((binding.identity.scope, binding.identity.scope_fingerprint),),
            )
            try:
                await shell.start()
                client = remote.execution_client
                key = (shell.state.attachment_id, shell.state.controller_generation, member)
                control = SessionSnapshotRequestV1(*key)

                async def start(index):
                    name = f"task-{index}"
                    record = await client.submit_execution(control, "instance", name, name)
                    await entered[index].wait()
                    await shell.poll()
                    return record.state.execution_id

                async def finish(index, execution):
                    release[index].set()
                    while True:
                        record = await client.get_execution(control, "instance", execution)
                        if record.state.status.terminal:
                            return record.state.status
                        await asyncio.sleep(.01)

                first = await start(0)
                cursor = shell.state.active_window.last_cursor
                if end != "late":
                    await _submit(shell, "/steer FIRST_ONLY")
                    assert session.get_steering_messages() == ["FIRST_ONLY"]
                    await _submit(shell, "/followup KEEP_NEXT")
                    if end == "interrupt":
                        await client.interrupt_execution(control, "instance", first)
                assert await finish(0, first) == {
                    "late": ExecutionStatusV1.SUCCEEDED,
                    "error": ExecutionStatusV1.FAILED,
                    "interrupt": ExecutionStatusV1.INTERRUPTED,
                }[end]
                assert session.get_steering_messages() == []
                assert not session.agent.steering_queue.has_items()
                if end == "late":
                    # The TUI has not polled the terminal event yet.
                    await _submit(shell, "FIRST_ONLY")
                    assert shell.screen.composer.value == "FIRST_ONLY"
                else:
                    assert session.get_follow_up_messages() == ["KEEP_NEXT"]
                second = await start(1)
                for observed in (None, cursor, shell.state.active_window.last_cursor + 999):
                    with pytest.raises(AppServiceError) as denied:
                        await remote.steer_turn(TurnTextV1(*key, "FIRST_ONLY", observed_cursor=observed))
                    assert denied.value.code == AppErrorCodeV1.OPERATION_UNAVAILABLE
                assert await finish(1, second) == ExecutionStatusV1.SUCCEEDED
                assert "task-1" in inputs[1]
                assert all("FIRST_ONLY" not in value for value in inputs)
                if end != "late":
                    assert "KEEP_NEXT" in inputs[-1]
            finally:
                for event in release:
                    event.set()
                await shell.close()

    asyncio.run(asyncio.wait_for(scenario(), timeout=10))


def test_queue_take_receipt_recovers_only_the_original_withdrawal(tmp_path):
    """A lost reply can be queried without taking a later queue or another client's text."""
    async def scenario():
        binding, session = await _binding(tmp_path)
        async with _service(binding) as (_, scope, selector, member):
            async with _remote(scope) as remote:
                attached = await remote.attach_mux(MuxAttachV1(selector))
                control = SessionSnapshotRequestV1(
                    attached.attachment_id, attached.controller_generation, member
                )

                async def queue(args=""):
                    result = await remote.execution_client.control_command(
                        control, "instance", SessionCommandInvocationV1("queue", args)
                    )
                    return result.data

                session.follow_up("keep this")
                original = (await queue())["version"]
                token = original + " " + "a" * 32
                await queue("take " + token)  # Drop the reply after Host commit.
                session.follow_up("later")
                assert (await queue("receipt " + token))["taken"]
                assert (await queue("take " + token))["taken"]
                assert (await queue("receipt " + original + " " + "b" * 32))["changed"]
                current = (await queue())["version"]
                assert (await queue("take " + current + " " + "a" * 32))["changed"]
                late = current + " " + "c" * 32
                assert (await queue("receipt " + late))["changed"]
                assert (await queue("take " + late))["changed"]
                assert (await queue())["followUp"] == ["later"]

    asyncio.run(scenario())


def test_hosted_alt_up_recovers_a_paged_queue_after_dropped_reply(tmp_path):
    """The real command-control bridge withdraws once and preserves local edits."""
    async def scenario():
        binding, session = await _binding(tmp_path)
        async with _service(binding) as (_, scope, selector, _):
            async with _remote(scope) as remote:
                shell = HostedMuxShellV1(remote, selector=selector, product_id="coding",
                                         scopes=((binding.identity.scope, binding.identity.scope_fingerprint),))
                try:
                    await shell.start()
                    client = remote.execution_client
                    perform = client.control_command
                    calls = []

                    async def drop_reply(control, instance, command):
                        result = await perform(control, instance, command)
                        if command.name == "queue":
                            calls.append(command.args)
                            if command.args.startswith("take "):
                                raise OSError("reply lost")
                        return result

                    client.control_command = drop_reply
                    text = "汉" * 6000
                    session.follow_up(text)
                    shell.handle(InputEvent(kind="text", text="editing"))
                    shell.handle(InputEvent(kind="key", key="alt+up"))
                    async with asyncio.timeout(3):
                        while shell.pending_actions:
                            await asyncio.sleep(0.01)
                    assert shell.screen.composer.value == text + "\n\nediting"
                    assert not session.agent.follow_up_queue.has_items()
                    assert calls[-1] == "receipt " + calls[-2].removeprefix("take ")
                finally:
                    await shell.close()

    asyncio.run(scenario())
