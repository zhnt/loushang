"""Model selection through real AppHost owners and the scoped client."""

from __future__ import annotations

import asyncio
import json
import sys
from contextlib import asynccontextmanager
from pathlib import Path

import pytest

from loushang.ai.model import ModelSelection
from loushang.ai.model.selection import model_selection_ref
from loushang.apphost.integrations._coding_launch import (
    CodingManagedApplicationLaunchV1,
)
from loushang.appserver.execution.session_commands import SessionCommandInvocationV1
from loushang.appserver.protocol import (
    AppErrorCodeV1,
    AppServiceError,
    InteractionOutcomeV1,
    InteractionRespondV1,
    MuxAttachV1,
    MuxCreateV1,
    MuxMemberOpenV1,
    MuxSelectorV1,
    SessionEventKindV1,
    SessionModelSelectV1,
    SessionOpenSpecV1,
    SessionSnapshotRequestV1,
    WorkspaceModelsRequestV1,
    WorkspaceRequestV1,
)
from loushang.appservice.execution_contract import ExecutionStatusV1
from loushang.coding.control.settings_store import (
    default_global_settings_path,
    default_project_settings_path,
)
from loushang.coding.hosted.bootstrap import (
    create_coding_hosted_attempt,
    create_coding_managed_attempt,
)
from loushang.coding.hosted.resume import CodingDeferredHostedSessionV1
from loushang.harness.config.agent import SettingsManager
from loushang.harness.session import bootstrap_services
from loushang.harness.session._coding_resume_history import read_coding_resume_snapshot
from loushang.harness.transcript.kinds import (
    MODEL_SELECTION_KIND,
    THINKING_SELECTION_KIND,
)
from loushang.harness.transcript.profile import is_restore_receipt
from loushang.harness.transcript.session_catalog import (
    build_agent_transcript_session_context,
)

from .test_hosted_bootstrap import _launch
from .test_hosted_session import _stream

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="owned hosted transcript Writer")


@pytest.fixture
def tmp_path(standalone_workspace: Path) -> Path:
    return standalone_workspace


@pytest.mark.parametrize(
    ("managed", "restore_before_send"), [(True, False), (False, False), (False, True)],
    ids=["managed", "deferred", "restore"],
)
def test_apphost_models_restore_before_input_and_reject_without_consuming_submission(
    tmp_path, monkeypatch, managed, restore_before_send,
):
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "platform"))
    monkeypatch.setenv("LOUSHANG_RUNTIME_DIR", str(tmp_path / "runtime"))
    home = tmp_path / "user-home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    project_path = default_project_settings_path(tmp_path)
    global_path = default_global_settings_path()
    selection_a = ModelSelection("faux", "anthropic-messages", "first")
    selection_b = ModelSelection("faux", "anthropic-messages", "faux-model")
    first_id, second_id = model_selection_ref(selection_a), model_selection_ref(selection_b)
    available = {first_id, second_id}
    catalog_path = project_path.parent / "models" / "faux.json"
    catalog_path.parent.mkdir(parents=True)
    models = {
        model_id: {"displayName": model_id, "capabilities": {"input": ["text"], "stream": True}}
        for model_id in (selection_a.model_id, selection_b.model_id)
    }
    models[selection_b.model_id] = {
        "displayName": "Reasoning model",
        "capabilities": {
            "input": ["text"], "stream": True, "reasoning": True,
            "reasoningEfforts": ["low", "high"], "reasoningRequired": True,
        },
        "adapter": {"thinkingMode": "adaptive"},
    }

    def write_catalog():
        catalog_path.write_text(json.dumps({"providers": {"faux": {"endpoints": {
            "anthropic-messages": {
                "api": "anthropic-messages", "baseUrl": "https://models.example.invalid", "models": models,
            },
        }}}}), encoding="utf-8")

    write_catalog()

    def settings():
        return SettingsManager(global_settings_path=global_path, project_settings_path=project_path)

    launch = (
        CodingManagedApplicationLaunchV1(tmp_path, tmp_path / "application", "coding.models", tmp_path / "sessions")
        if managed else _launch(tmp_path)
    )
    scope = None if managed else launch.scopes[0]
    if scope is not None:
        scope.session_dir.mkdir(mode=0o700)

    @asynccontextmanager
    async def host():
        nonlocal scope
        if managed:
            attempt = create_coding_managed_attempt(launch, stream_fn=_stream, tools=[])
        else:
            attempt = create_coding_hosted_attempt(launch, stream_fn=_stream, tools=[], owned_transcripts=True)
        app = await attempt.open()
        app.enable_client_scopes()
        client = app.open_client_scope()
        try:
            if managed:
                registered = await client.workspace(WorkspaceRequestV1("register", str(tmp_path)))
                scope, = attempt._request.foreground.sessions.scopes
                assert registered.workspaces[0].scope_fingerprint == scope.fingerprint
            yield client
        finally:
            await client.close()
            await app.close()
            await attempt.close()

    async def open_session(client, continuity, *, create=False, session_id=None):
        selector = MuxSelectorV1(name="models")
        if create:
            await client.create_mux(MuxCreateV1("models"))
        attachment = await client.attach_mux(MuxAttachV1(selector))
        member = next((m for m in attachment.mux_space.members if m.session.continuity_id == continuity), None)
        if member is None:
            mux = await client.open_member(MuxMemberOpenV1(
                selector,
                SessionOpenSpecV1("coding", continuity, scope.scope, scope.fingerprint, continuity, session_id),
            ))
            member = next(m for m in mux.members if m.session.continuity_id == continuity)
            attachment = await client.attach_mux(MuxAttachV1(selector))
        return SessionSnapshotRequestV1(
            attachment.attachment_id, attachment.controller_generation, member.member_id,
        ), member.session.session_id

    async def select(client, control, model_id, level=None):
        return await client.select_session_model(SessionModelSelectV1(
            control.attachment_id, control.controller_generation, control.member_id, model_id, level,
        ))

    async def require_current(client, control, current):
        result = await client.list_session_models(control)
        assert {model.id for model in result.models if model.provider == "faux"} == available
        assert all(model.provider != "unknown" for model in result.models)
        assert result.current_id == current

    async def require_submission_rejected(client, control):
        execution = client.execution_client
        instance = execution.service_instance_id
        before = await client.snapshot_session(control)
        with pytest.raises(AppServiceError) as rejected:
            await execution.submit_execution(control, instance, "retry", "Keep this input")
        assert rejected.value.code is AppErrorCodeV1.OPERATION_UNAVAILABLE
        assert await execution.find_execution_by_submission(control, instance, "retry") is None
        assert await client.snapshot_session(control) == before

    def transcript(session_id):
        return read_coding_resume_snapshot(
            scope.session_dir / f"hosted-{session_id}.jsonl", max_bytes=1024 * 1024,
        )

    async def scenario():
        async with host() as client:
            if managed:
                settings().update_settings(scope="project", default_model=selection_b, thinking_level="low")
                before = await client.workspace(WorkspaceRequestV1("list"))
                def unexpected_session_service():
                    pytest.fail("workspace model preview constructed a Session service")

                with monkeypatch.context() as patch:
                    patch.setattr(bootstrap_services, "DiagnosticsService", unexpected_session_service)
                    patch.setattr(bootstrap_services, "ExecService", unexpected_session_service)
                    project_models = await client.workspace_models(
                        WorkspaceModelsRequestV1(str(tmp_path))
                    )
                assert project_models.current_id == second_id
                assert project_models.thinking is None
                reasoning_preview = await client.workspace_models(
                    WorkspaceModelsRequestV1(str(tmp_path), second_id)
                )
                assert reasoning_preview.thinking.available_levels == ("low", "high")
                assert reasoning_preview.thinking.current_level == "low"
                first_preview = await client.workspace_models(
                    WorkspaceModelsRequestV1(str(tmp_path), first_id)
                )
                assert first_preview.current_id == first_id
                assert first_preview.thinking is None
                assert settings().get_settings().default_model == selection_b
                assert {choice.id for choice in project_models.models if choice.provider == "faux"} == available
                assert (await client.workspace_models(WorkspaceModelsRequestV1())).current_id is None
                with pytest.raises(AppServiceError) as unknown:
                    await client.workspace_models(WorkspaceModelsRequestV1(str(home)))
                assert unknown.value.code is AppErrorCodeV1.NOT_FOUND
                assert await client.workspace(WorkspaceRequestV1("list")) == before
                assert not (await client.list_muxes()).mux_spaces
                assert not list(tmp_path.rglob("hosted-*.jsonl"))
                project_path.unlink()
            first, session_a = await open_session(client, "first", create=True)
            await require_current(client, first, None)
            await require_submission_rejected(client, first)
            assert (await select(client, first, first_id)).current_id == first_id
            assert settings().get_settings().default_model == selection_a

            second, session_b = await open_session(client, "second")
            await require_current(client, second, first_id)
            assert sum(record.kind == MODEL_SELECTION_KIND for record in transcript(session_b).records) == 1
            assert (await select(client, second, second_id)).current_id == second_id
            assert settings().get_settings().default_model == selection_b
            assert (await select(client, second, second_id, "high")).thinking.current_level == "high"
            assert settings().get_settings().thinking_level == "high"
            inherited, inherited_id = await open_session(client, "inherited")
            await require_current(client, inherited, second_id)
            assert (await client.list_session_models(inherited)).thinking.current_level == "high"
            assert transcript(inherited_id).records[-1].kind == THINKING_SELECTION_KIND
            first, _ = await open_session(client, "first")
            await require_current(client, first, first_id)

            settings().set_default_model(selection_a, scope="project")
            third, session_c = await open_session(client, "project-default")
            await require_current(client, third, first_id)
            settings().set_default_model(ModelSelection("missing", "endpoint", "model"), scope="project")
            invalid, _ = await open_session(client, "invalid-default")
            await require_current(client, invalid, None)

        # Existing selections outrank project and global settings on reopen.
        async with host() as client:
            first, _ = await open_session(client, "first", session_id=session_a)
            if not managed:
                execution = client.execution_client
                instance = execution.service_instance_id
                snapshot = await execution.snapshot_execution_session(first, instance)
                assert not snapshot.supports_interactive_goal
                with pytest.raises(AppServiceError) as rejected:
                    await execution.create_interactive_goal(first, instance, "Deferred target")
                assert rejected.value.code is AppErrorCodeV1.OPERATION_UNAVAILABLE
            await require_current(client, first, first_id)
            second, _ = await open_session(client, "second", session_id=session_b)
            await require_current(client, second, second_id)
            assert (await client.list_session_models(second)).thinking.current_level == "high"
            assert (await select(client, second, second_id, "default")).thinking.current_level is None
            assert transcript(session_b).records[-1].kind == THINKING_SELECTION_KIND
            assert settings().get_global_settings().get("thinking_level") is None
            inherited, _ = await open_session(client, "inherited", session_id=inherited_id)
            assert (await client.list_session_models(inherited)).thinking.current_level == "high"
            third, _ = await open_session(client, "project-default", session_id=session_c)
            await require_current(client, third, first_id)

        project_path.unlink()
        available.remove(first_id)
        del models[selection_a.model_id]
        write_catalog()
        async with host() as client:
            first, _ = await open_session(client, "first", session_id=session_a)
            await require_current(client, first, None)
            await require_submission_rejected(client, first)
            before = transcript(session_a)
            if not managed:
                owner = await client._session(first.attachment_id, first.controller_generation, first.member_id)
                product = owner._port._product_binding
                assert type(product) is CodingDeferredHostedSessionV1
                assert product._active is None
                execution = client.execution_client
                instance = execution.service_instance_id
                for name in ("session", "tree"):
                    result = await execution.read_session_command(
                        first, instance, SessionCommandInvocationV1(name),
                    )
                    assert result.data["detached"] and result.data["status"] == "ok"
                with pytest.raises(AppServiceError):
                    await execution.read_session_command(
                        first, instance, SessionCommandInvocationV1("tree", "switch-leaf"),
                    )
                assert product._active is None and transcript(session_a).records == before.records
                assert not hasattr(product, "create_interactive_goal")
                entered, release = asyncio.Event(), asyncio.Event()
                current_plan = CodingDeferredHostedSessionV1._current_plan

                async def pause_plan(binding):
                    entered.set()
                    await release.wait()
                    return await current_plan(binding)

                with monkeypatch.context() as patch:
                    patch.setattr(CodingDeferredHostedSessionV1, "_current_plan", pause_plan)
                    selecting = asyncio.create_task(select(client, first, second_id))
                    try:
                        await asyncio.wait_for(entered.wait(), 10)
                        first, _ = await open_session(client, "first", session_id=session_a)
                    finally:
                        release.set()
                    with pytest.raises(AppServiceError) as stale:
                        await selecting
                    assert stale.value.code is AppErrorCodeV1.STALE_ATTACHMENT
                assert transcript(session_a).records == before.records
            assert (await select(client, first, second_id)).current_id == second_id
            after = transcript(session_a)
            assert after.records[:-1] == before.records
            assert after.records[-1].kind == MODEL_SELECTION_KIND
            assert (await client.list_session_models(first)).thinking.available_levels == ("low", "high")
            assert (await select(client, first, second_id, "high")).thinking.current_level == "high"
            after_thinking = transcript(session_a)
            assert after_thinking.records[:-1] == after.records
            assert after_thinking.records[-1].kind == THINKING_SELECTION_KIND
            if not managed:
                assert product._active is None
                assert "Sending a message resumes" in (await client.snapshot_session(first)).records[-1].text

        # Selection survives an additional Host restart before the first send.
        async with host() as client:
            first, _ = await open_session(client, "first", session_id=session_a)
            await require_current(client, first, second_id)
            assert (await client.list_session_models(first)).thinking.current_level == "high"
            if managed:
                # The global model and effort persisted across Host restart.
                preview = await client.workspace_models(WorkspaceModelsRequestV1(str(tmp_path), second_id))
                assert preview.thinking.current_level == "high"
            execution = client.execution_client
            instance = execution.service_instance_id
            if restore_before_send:
                messages = build_agent_transcript_session_context(transcript(session_a).records).messages
                restore = SessionCommandInvocationV1("restore")
                catalog = await execution.session_command_catalog(first, instance, "/restore")
                assert any(item.name == "restore" and not item.read_only for item in catalog.commands)
                with pytest.raises(AppServiceError):
                    await execution.submit_session_command(
                        first, instance, "bad", SessionCommandInvocationV1("restore", "extra"),
                    )
                started = await execution.submit_session_command(first, instance, "wake", restore)
                while True:
                    restored = await execution.get_execution(first, instance, started.state.execution_id)
                    if restored.state.status.terminal:
                        break
                    await asyncio.sleep(0.01)
                assert restored.state.status is ExecutionStatusV1.SUCCEEDED, restored
                same = await execution.submit_session_command(first, instance, "wake", restore)
                assert same.state.execution_id == started.state.execution_id
                tools = await execution.read_session_command(
                    first, instance, SessionCommandInvocationV1("tools"),
                )
                assert "available_tools" in tools.data
                records = transcript(session_a).records
                assert sum(map(is_restore_receipt, records)) == 1
                assert build_agent_transcript_session_context(records).messages == messages
                assert not any(row.text == "/restore" for row in (await client.snapshot_session(first)).records)
                with pytest.raises(AppServiceError):
                    await execution.submit_session_command(first, instance, "again", restore)
            submitted = await execution.submit_execution(first, instance, "retry", "Keep this input")
            while True:
                for envelope in await client.read_events(
                    attachment_id=first.attachment_id, controller_generation=first.controller_generation,
                ):
                    if envelope.event.kind is SessionEventKindV1.INTERACTION_REQUESTED:
                        await client.respond_interaction(InteractionRespondV1(
                            first.attachment_id, first.controller_generation, first.member_id,
                            envelope.event.interaction_id, InteractionOutcomeV1.APPROVE,
                        ))
                record = await execution.get_execution(first, instance, submitted.state.execution_id)
                if record.state.status.terminal:
                    break
                await asyncio.sleep(0.01)
            assert record.state.status is ExecutionStatusV1.SUCCEEDED
            assert (await client.list_session_models(first)).thinking.current_level == "high"
            duplicate = await execution.submit_execution(first, instance, "retry", "Keep this input")
            assert duplicate.state.execution_id == record.state.execution_id
            snapshot = await client.snapshot_session(first)
            assert [item.text for item in snapshot.records].count("Keep this input") == 1

    asyncio.run(asyncio.wait_for(scenario(), 60))
