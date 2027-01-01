"""Opt-in 11G+ checks. No live provider or external management service."""

import asyncio
import sys
from dataclasses import replace
from unittest.mock import AsyncMock

import pytest

from loushang.appserver.protocol import (
    AppServiceError,
    InteractionOutcomeV1,
    InteractionRespondV1,
    MuxAttachV1,
    MuxCreateV1,
    MuxMemberOpenV1,
    MuxSelectorV1,
    SessionEventKindV1,
    SessionOpenSpecV1,
    SessionSnapshotRequestV1,
)
from loushang.appserver.protocol.codec import _decode_open_spec, _encode_open_spec
from loushang.appserver.protocol.errors import InvalidAppMessageError
from loushang.appservice.execution_contract import ExecutionStatusV1
from loushang.coding.composition.provenance import CODING_COMPOSITION_HEADER_KEY
from loushang.coding.composition.sets import resolve_coding_composition_set
from loushang.coding.hosted.bootstrap import create_coding_hosted_attempt
from loushang.coding.hosted.catalog import (
    CodingHostedCatalogError,
    CodingHostedSessionCatalogV1,
)
from loushang.coding.hosted.resume import CodingDeferredHostedSessionV1
from loushang.harness.session.composition_evidence import (
    CODING_COMPOSITION_STARTUP_EVIDENCE,
)
from loushang.harness.transcript.jsonl_file import (
    load_agent_transcript_file,
    write_agent_transcript_export,
)
from loushang.harness.transcript.resume_contracts import CodingResumeRecoveryRequired

from .probe_harness_consumers import _private_home
from .test_hosted_application import _environment, _spec
from .test_hosted_bootstrap import _launch
from .test_hosted_catalog import _intent, _scope
from .test_hosted_interactive_goal import _chat
from .test_hosted_session import _model, _stream

ARCH = "coding-architecture"


def test_exact_open_shape():
    previous = _encode_open_spec(_spec())
    assert set(previous) == {"scope", "scopeFingerprint", "productId", "continuityId", "title", "sessionId"}
    assert _decode_open_spec(previous) == _spec()
    selected = replace(_spec(), composition_set=ARCH)
    assert _encode_open_spec(selected) == {**previous, "compositionSet": ARCH}
    assert _decode_open_spec(_encode_open_spec(selected)) == selected
    for bad in (None, True, "", " x", "x" * 129, [], {}):
        with pytest.raises(InvalidAppMessageError):
            _decode_open_spec({**previous, "compositionSet": bad})
    for extra in ({"sessionId": "old"}, {"other": ARCH}):
        with pytest.raises(InvalidAppMessageError):
            _decode_open_spec({**previous, "compositionSet": ARCH, **extra})


def test_injected_owners_do_not_drop_choice(monkeypatch):
    async def run():
        env = await _environment()
        client = env.app.client
        find = AsyncMock()
        monkeypatch.setattr(env.sessions, "find_created_candidate", find)
        try:
            await client.create_mux(MuxCreateV1("new"))
            with pytest.raises(AppServiceError):
                await client.open_member(MuxMemberOpenV1(
                    MuxSelectorV1(name="new"), replace(_spec(), composition_set=ARCH),
                ))
            find.assert_not_called()
            assert not env.sessions.create_intents and not env.session_factory.bindings
        finally:
            await env.app.shutdown()

    asyncio.run(run())


def _change_header(path, **fields):
    header, records = load_agent_transcript_file(path, read_only=True)
    metadata = dict(header.metadata)
    metadata[CODING_COMPOSITION_HEADER_KEY] = {**metadata[CODING_COMPOSITION_HEADER_KEY], **fields}
    write_agent_transcript_export(path, replace(header, metadata=metadata), records)


def test_catalog_operation_replay(tmp_path):
    async def run():
        scope = _scope(tmp_path)
        original = _intent(scope)

        def request(choice):
            return replace(original.request, requested_composition_set=choice)

        def catalog():
            return CodingHostedSessionCatalogV1((scope,))

        async def conflict(choice):
            before = path.read_bytes()
            with pytest.raises(CodingHostedCatalogError):
                await catalog().find_created_candidate(request(choice))
            with pytest.raises(CodingHostedCatalogError):
                await catalog().create_candidate(replace(original, request=request(choice)))
            assert path.read_bytes() == before

        with pytest.raises(CodingHostedCatalogError):
            await catalog().create_candidate(replace(original, request=request("unknown")))
        assert not list(scope.session_dir.glob("*.jsonl"))
        created = await catalog().create_candidate(replace(original, request=request(ARCH)))
        await created.close()
        path, = scope.session_dir.glob("*.jsonl")
        recovered = await catalog().find_created_candidate(request(ARCH))
        assert recovered is not None
        await recovered.close()
        for choice in (None, "coding-standard", "coding-minimal"):
            await conflict(choice)
        _change_header(path, planFingerprint="a" * 64)
        await conflict(ARCH)

    asyncio.run(run())


@pytest.mark.skipif(sys.platform != "linux", reason="Owned transcript fixture")
@pytest.mark.parametrize("choice,drift", [
    ("coding-minimal", {}), (ARCH, {}), (ARCH, {"setId": "retired"}), (ARCH, {"planFingerprint": "b" * 64}),
])
def test_restart_and_first_input(standalone_workspace, monkeypatch, choice, drift):
    _private_home(standalone_workspace, monkeypatch)
    launch = _launch(standalone_workspace)
    scope = launch.scopes[0]
    scope.session_dir.mkdir(mode=0o700)
    selector = MuxSelectorV1(name="choices")

    async def visit(existing=None):
        attempt = create_coding_hosted_attempt(launch, model=_model(), stream_fn=_stream, owned_transcripts=True)
        app = await attempt.open()
        app.enable_client_scopes()
        client = app.open_client_scope()
        try:
            if existing is None:
                await client.create_mux(MuxCreateV1("choices"))
            attached = await client.attach_mux(MuxAttachV1(selector))
            if not attached.mux_space.members:
                await client.open_member(MuxMemberOpenV1(selector, SessionOpenSpecV1(
                    "coding", "selected", scope.scope, scope.fingerprint, "Selection", existing,
                    composition_set=choice if existing is None else None,
                )))
                attached = await client.attach_mux(MuxAttachV1(selector))
            member, = attached.mux_space.members
            address = SessionSnapshotRequestV1(attached.attachment_id, attached.controller_generation, member.member_id)
            owner = await client._session(address.attachment_id, address.controller_generation, address.member_id)
            binding = owner._port._product_binding
            if existing is None:
                if not drift:
                    await _chat(client, address, "first")
                    await binding.wait_for_title()
                return member.session.session_id
            assert member.session.session_id == existing
            assert isinstance(binding, CodingDeferredHostedSessionV1)
            if drift:
                with pytest.raises(CodingResumeRecoveryRequired):
                    await binding.control._open_detached_writer(lambda: None)
                with pytest.raises(CodingResumeRecoveryRequired):
                    await binding._current_plan()
                assert binding._active is None
            else:
                assert (await binding._current_plan()).composition_comparison.candidate_set_id == choice
            execution = client.execution_client
            instance = execution.service_instance_id
            submitted = await execution.submit_execution(address, instance, "second", "Resume selection")
            async with asyncio.timeout(10):
                while True:
                    for envelope in await client.read_events(
                        attachment_id=address.attachment_id, controller_generation=address.controller_generation,
                    ):
                        if envelope.event.kind is SessionEventKindV1.INTERACTION_REQUESTED:
                            assert not drift
                            await client.respond_interaction(InteractionRespondV1(
                                address.attachment_id, address.controller_generation, address.member_id,
                                envelope.event.interaction_id, InteractionOutcomeV1.APPROVE,
                            ))
                    result = await execution.get_execution(address, instance, submitted.state.execution_id)
                    if result.state.status.terminal:
                        break
                    await asyncio.sleep(0.01)
            if drift:
                assert result.state.status is ExecutionStatusV1.FAILED and binding._active is None
            else:
                assert result.state.status is ExecutionStatusV1.SUCCEEDED and binding._active is not None
            return existing
        finally:
            await client.close()
            await app.close()
            await attempt.close()

    async def run():
        session_id = await visit()
        path, = scope.session_dir.glob("*.jsonl")
        header, records = load_agent_transcript_file(path, read_only=True)
        pinned = header.metadata[CODING_COMPOSITION_HEADER_KEY]
        assert pinned["setId"] == choice
        assert pinned["planFingerprint"] == resolve_coding_composition_set(choice).fingerprint
        if not drift:
            receipt = CODING_COMPOSITION_STARTUP_EVIDENCE.read_receipt(records)
            assert receipt and receipt["setId"] == choice and receipt["planFingerprint"] == pinned["planFingerprint"]
        if drift:
            _change_header(path, **drift)
        before = path.read_bytes()
        await visit(session_id)
        if drift:
            assert path.read_bytes() == before
        else:
            assert path.read_bytes().startswith(before) and path.stat().st_size > len(before)

    asyncio.run(run())
