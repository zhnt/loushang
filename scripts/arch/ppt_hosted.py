"""Offline Product journey through real foreground AppHost and Coding Sessions."""

import asyncio
from contextlib import AsyncExitStack, asynccontextmanager

import pytest

from loushang.agent import synthetic_model_transport
from loushang.ai.event_stream.stream import AssistantMessageEventStream
from loushang.ai.types import AssistantMessage, TextPart, UserMessage
from loushang.apphost import AppHostAdmissionSubjectKind, AppHostShutdownBudgetV1
from loushang.apphost.application import HostedApplicationActivationV1
from loushang.appserver.protocol import SessionScopeV1
from loushang.coding.composition.bootstrap import create_services
from loushang.coding.hosted.application import (
    CODING_HOSTED_APPLICATION_PROFILE_ID,
    CodingForegroundHostedApplicationRequestV1,
    create_coding_foreground_hosted_application,
)
from loushang.coding.hosted.catalog import (
    CODING_HOSTED_COMPATIBILITY_ID,
    CodingHostedCandidateValidatorV1,
    CodingHostedScopeV1,
    CodingHostedSessionCatalogV1,
)
from loushang.coding.hosted.session import CodingRealHostedSessionFactoryV1
from loushang.harness.config.agent import SettingsManager
from loushang.ppt.delegation.outline import suggest_outline
from loushang.ppt.delegation.ports import CodingScope
from loushang.ppt.presentation import render
from tests.coding.test_hosted_application import _AdmissionSource
from tests.coding.test_hosted_session import _model
from tests.coding.test_pr_smoke import _message

ANSWER = "Night reading\n\nPilot\nFour Fridays\nThirty seats"


def _text(message):
    if isinstance(message.content, str):
        return message.content
    return "".join(p.text for p in message.content if isinstance(p, TextPart))


class _Factory(CodingRealHostedSessionFactoryV1):
    binding = None

    async def create_session(self, *, binding_key, opaque_session_binding):
        assert self.binding is None
        self.binding = await super().create_session(
            binding_key=binding_key, opaque_session_binding=opaque_session_binding
        )
        return self.binding

    def confirm(self, identity, prompt, reply):
        if self.binding is None or self.binding.identity != identity:
            return False
        rows = self.binding.control.session_manager.get_entries()
        messages = [
            row.payload
            for row in rows
            if isinstance(row.payload, UserMessage | AssistantMessage)
        ]
        return (
            len(messages) == 2
            and isinstance(messages[0], UserMessage)
            and _text(messages[0]) == prompt
            and isinstance(messages[1], AssistantMessage)
            and messages[1].stop_reason == "stop"
            and not messages[1].error_message
            and _text(messages[1]) == reply
        )


@pytest.mark.parametrize("mode", ["success", "denied", "length", "error"])
def test_handoff(mode, tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir(mode=0o700)
    for key in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(key, str(home))
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "platform"))
    workspace = tmp_path / "coding"
    workspace.mkdir(mode=0o700)
    events = []
    prompts = []

    @synthetic_model_transport
    async def respond(model, context, options=None):
        assert not context.tools
        prompts.append(_text(context.messages[-1]))
        reason = mode if mode in ("length", "error") else "stop"
        message = _message([TextPart(type="text", text=ANSWER)], reason)
        stream = AssistantMessageEventStream()
        stream.push({"type": "start", "partial": message})
        if reason == "error":
            stream.push({"type": "error", "reason": reason, "error": message})
        else:
            stream.push({"type": "done", "reason": reason, "message": message})
        return stream

    @asynccontextmanager
    async def dedicated():
        async with AsyncExitStack() as cleanup:
            scope = CodingHostedScopeV1(
                SessionScopeV1.CWD, tmp_path / "sessions", workspace
            )
            catalog = CodingHostedSessionCatalogV1((scope,))
            cleanup.push_async_callback(catalog.close)
            factory = _Factory(
                services_factory=lambda cwd: create_services(
                    settings_manager=SettingsManager(
                        global_settings_path=home / "settings.json",
                        project_settings_path=cwd / ".loushang" / "settings.json",
                    )
                ),
                model=_model(),
                tools=[],
                session_active_tools=[],
                session_allowed_tools=[],
                stream_fn=respond,
            )
            cleanup.push_async_callback(factory.close)

            def source(kind, name):
                return _AdmissionSource(kind, name, events, generation_id="ppt-host")

            app = await create_coding_foreground_hosted_application(
                CodingForegroundHostedApplicationRequestV1(
                    activation=HostedApplicationActivationV1(),
                    generation_id="ppt-host",
                    product_version="1",
                    compatibility_id=CODING_HOSTED_COMPATIBILITY_ID,
                    product_admission_source=source(
                        AppHostAdmissionSubjectKind.PRODUCT, "coding"
                    ),
                    profile_admission_source=source(
                        AppHostAdmissionSubjectKind.PROFILE,
                        CODING_HOSTED_APPLICATION_PROFILE_ID,
                    ),
                    candidate_validator=CodingHostedCandidateValidatorV1(),
                    sessions=catalog,
                    session_factory=factory,
                    shutdown_budget=AppHostShutdownBudgetV1(10.0, 5.0),
                )
            )
            cleanup.push_async_callback(app.close)
            yield CodingScope(
                app.client,
                scope.fingerprint,
                lambda identity, text: mode != "denied",
                factory.confirm,
            )
        events.append("closed")

    async def exercise():
        request = suggest_outline("Plan a library pilot", dedicated)
        if mode == "success":
            suggestion = await request
            assert suggestion.session_id and suggestion.outline.text() == ANSWER
            assert render(suggestion.outline).startswith(b"PK")
        elif mode == "denied":
            with pytest.raises(PermissionError):
                await request
        else:
            with pytest.raises(ValueError, match="Unconfirmed|Incomplete"):
                await request
        assert len(prompts) == (0 if mode == "denied" else 1)
        assert "pin.close:coding" in events

    asyncio.run(exercise())
