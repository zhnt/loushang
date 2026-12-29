"""Offline PPT-003 host probe with real AgentProductSession and local transport."""

import asyncio
from dataclasses import replace

import pytest

from loushang.ai.types import AssistantMessage, TextPart, ToolCall, UserMessage
from loushang.ppt.authoring import draft
from loushang.ppt.document import Section
from loushang.ppt.document.structured import Document
from tests.harness.session import test_agent_product_contract as fixture

SYSTEM = "PPT proposal"
BRIEF = "Help librarians plan a pilot on four Fridays."
ANSWER = (
    '{"version":"ppt.draft.v1","title":"Pilot","sections":'
    '[{"kind":"points","heading":"Hours","points":["Four Fridays"]}]}'
)


def _text(message):
    if isinstance(message, UserMessage) and isinstance(message.content, str):
        return message.content
    if not all(isinstance(part, TextPart) for part in message.content):
        raise ValueError("Non-text answer")
    return "".join(part.text for part in message.content)


class _Transport(fixture._CatalogEvidencePreparedAdapter):
    api = "ppt-offline-prepared"

    def __init__(self, mode):
        self.mode = mode
        self.prompt = None
        self.attempts = self.emissions = 0
        self.started = asyncio.Event()
        self.closed = asyncio.Event()

    async def invoke_prepared_raw(self, request, prepared):
        self.attempts += 1
        payload = prepared.payload_for_transport()
        messages = request.context.messages
        if self.attempts == 1:
            self.observed = _text(messages[0])
        if (
            self.attempts != 1
            or self.mode == "revoked"
            or request.context.tools
            or request.context.system_prompt != SYSTEM
            or payload["model"] != "ppt-model"
            or len(messages) != 1
            or not isinstance(messages[0], UserMessage)
            or _text(messages[0]) != self.prompt
            or payload["messages"] != [fixture.serialize_message(messages[0])]
        ):
            raise PermissionError("Unapproved transport")
        self.emissions += 1
        yield {"type": "response_start", "response_id": "invocation"}
        total = 0
        for chunk in (
            ANSWER[:30],
            ANSWER[30:],
            " " * 32768 if self.mode == "overflow" else "",
        ):
            total += len(chunk.encode())
            if total > 32768:
                raise ValueError("Response budget exceeded")
            if chunk:
                yield {"type": "text_delta", "text": chunk}
        if self.mode in ("cancel", "timeout", "abort_cleanup"):
            self.started.set()
            try:
                await asyncio.Event().wait()
            finally:
                self.closed.set()
        if self.mode == "fault":
            raise RuntimeError("Offline transport fault")
        if self.mode == "mixed":
            yield {"type": "tool_call_start", "id": "x", "name": "absent"}
            yield {"type": "tool_call_args_delta", "delta": "{}"}
            yield {"type": "tool_call_done"}
        reason = self.mode if self.mode in ("length", "error") else "stop"
        yield {"type": "stop_reason", "stop_reason": reason}
        yield {"type": "response_done"}


class _OfflineHost:
    """One host-owned turn. Keep test instrumentation outside the Product."""

    def __init__(self, mode, session, transcript, transport):
        self.mode = mode
        self.session = session
        self.transcript = transcript
        self.transport = transport
        self.cleanup_error = None
        self.calls = 0

    async def complete(self, prompt):
        self.calls += 1
        interrupted = None
        try:
            if self.mode == "deny" or self.calls != 1:
                raise PermissionError("Not admitted")
            self.transport.prompt = prompt
            async with asyncio.timeout(20) as deadline:
                self.deadline = deadline
                result = await self.session.execute_prompt(prompt)
            await self.session.settle_execution()
            messages = [
                e.payload
                for e in self.transcript.get_active_entries()
                if e.kind == "agent.message"
            ]
            if self.mode == "mixed":
                assert any(
                    isinstance(p, ToolCall)
                    for m in messages
                    if m.role == "assistant"
                    for p in m.content
                )
            expected_id = "other" if self.mode == "stale" else "ppt-session"
            if not (
                result.accepted
                and result.model_started
                and not result.failure_code
                and self.session.session_id == expected_id
                and not self.session.agent.is_streaming
                and len(messages) == 2
                and isinstance(messages[0], UserMessage)
                and _text(messages[0]) == prompt
                and isinstance(messages[1], AssistantMessage)
                and messages[1].stop_reason == "stop"
                and messages[1].error_message is None
                and self.transport.attempts == 1
                and self.transport.emissions == 1
            ):
                raise ValueError("Unconfirmed turn")
            return _text(messages[1])
        except (asyncio.CancelledError, TimeoutError) as error:
            interrupted = error
            self.session.abort()
            await self.session.settle_execution(interrupted=True)
            raise
        finally:
            # Dispose from the external owner. Cancellation during disposal
            # must wait for settlement and retain any other release error.
            cleanup = asyncio.create_task(self.session.dispose())
            while not cleanup.done():
                try:
                    await asyncio.shield(cleanup)
                except asyncio.CancelledError as error:
                    interrupted = error
                except Exception:
                    break
            try:
                cleanup.result()
            except Exception as error:
                self.cleanup_error = error
                if interrupted is None:
                    raise
            if interrupted is not None:
                raise interrupted


@pytest.mark.parametrize(
    "mode",
    [
        "stop",
        "deny",
        "revoked",
        "preflight",
        "length",
        "error",
        "fault",
        "mixed",
        "stale",
        "overflow",
        "timeout",
        "cancel",
        "cleanup",
        "cancel_cleanup",
        "abort_cleanup",
    ],
)
def test_session_source(tmp_path, mode, monkeypatch):
    async def run():
        released = []
        fixture._bind_transcript_factory(
            released,
            fail_release_once=mode in ("cleanup", "cancel_cleanup", "abort_cleanup"),
        )
        transcript = await fixture._ContractTranscriptSession.in_memory(
            cwd=tmp_path, session_id="ppt-session"
        )
        transport = _Transport(mode)
        registry = fixture.get_default_api_registry()
        registry.register_api_adapter(transport, source_id="ppt-probe")
        try:
            agent = fixture.Agent(
                initial_state={
                    "system_prompt": SYSTEM,
                    "thinking_level": "off",
                    "model": fixture.Model(
                        id="ppt-model",
                        name="PPT",
                        provider="test",
                        api=transport.api,
                        endpoint="test-endpoint",
                        base_url="https://provider.test/v1",
                        auth=fixture.Auth(kind="none"),
                        capabilities=fixture.Capabilities(
                            input=("text",),
                            output=("text",),
                            context_window=128_000,
                            stream=True,
                        ),
                    ),
                }
            )
            session = fixture._ContractProductSession(
                product_id="ppt",
                transcript=transcript,
                capability_runtime=fixture._capability_runtime("ppt"),
                reserve_tokens=1111,
                compact_percent=61.0,
                agent=agent,
            )
            assert not session.get_active_tool_names()
            host = _OfflineHost(mode, session, transcript, transport)
            binder = session._capability_graph_binder
            original = binder.bind
            binds = 0

            async def counted(*args, **kwargs):
                nonlocal binds
                binds += 1
                return await original(*args, **kwargs)

            monkeypatch.setattr(binder, "bind", counted)
            if mode == "preflight":
                controller = session._composition.session_runtime.prompt_controller
                preflight = controller.preflight_user_input_async

                async def transform(*args, **kwargs):
                    return replace(await preflight(*args, **kwargs), text="Replaced")

                monkeypatch.setattr(controller, "preflight_user_input_async", transform)

            if mode == "cancel_cleanup":
                disposing = asyncio.Event()
                resume = asyncio.Event()
                dispose = session.dispose

                async def pause():
                    disposing.set()
                    await resume.wait()
                    return await dispose()

                monkeypatch.setattr(session, "dispose", pause)

            task = asyncio.create_task(draft(BRIEF, source=host))
            if mode in ("cancel", "timeout", "abort_cleanup"):
                await transport.started.wait()
                if mode != "timeout":
                    task.cancel()
                else:
                    host.deadline.reschedule(asyncio.get_running_loop().time())
            if mode == "cancel_cleanup":
                await disposing.wait()
                task.cancel()
                resume.set()

            if mode == "stop":
                assert await task == Document(
                    "Pilot", (Section("Hours", ("Four Fridays",)),)
                )
            else:
                error = {
                    "cancel": asyncio.CancelledError,
                    "cancel_cleanup": asyncio.CancelledError,
                    "abort_cleanup": asyncio.CancelledError,
                    "timeout": TimeoutError,
                    "deny": PermissionError,
                    "cleanup": RuntimeError,
                }.get(mode, ValueError)
                with pytest.raises(error):
                    await task
            if mode in ("cleanup", "cancel_cleanup", "abort_cleanup"):
                assert isinstance(host.cleanup_error, RuntimeError)
                assert not released
                await session.dispose()
            assert len(released) == 1
            assert host.calls == 1
            assert binds == int(mode != "deny")
            assert transport.emissions == int(
                mode not in ("deny", "revoked", "preflight")
            )
            if mode in ("cancel", "timeout", "abort_cleanup"):
                assert transport.closed.is_set()
            if mode == "preflight":
                assert transport.observed == "Replaced"
            if mode == "mixed":
                assert transport.attempts == 2
        finally:
            registry.unregister_api_adapters("ppt-probe")

    async def bounded():
        async with asyncio.timeout(35):
            await run()

    asyncio.run(bounded())
