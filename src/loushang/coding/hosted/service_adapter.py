"""Coding-owned hosted Session adapter for the G11 AppService boundary."""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, cast

from loushang.ai.model import ModelSelection
from loushang.apphost import SessionDiscoveryScope, SessionIdentityEnvelopeV1
from loushang.apphost.integrations._canonical_transcript_catalog import (
    session_identity_matches_open,
)
from loushang.apphost.integrations.session_control import (
    _HostedBinding,
    _SessionServiceAdapter,
    read_hosted_interactive_goal_recovery,
    unavailable_goal_recovery,
)
from loushang.appserver.execution.model import InteractiveGoalRecoveryV1
from loushang.appserver.protocol import (
    AppErrorCodeV1,
    AppServiceError,
    SessionEventKindV1,
    SessionEventV1,
    SessionIdentityV1,
    SessionModelsV1,
    SessionOpenSpecV1,
    SessionScopeV1,
    TranscriptRecordV1,
    UserChoicePromptV1,
)
from loushang.appservice import HostedSessionPortV1
from loushang.appservice.resume_ports import (
    ResumeInputLookupQueryV1,
    ResumeInputLookupResultV1,
)
from loushang.coding.composition.plan import CODING_PRODUCT_ID
from loushang.foundation.reasoning import ThinkingLevel
from loushang.harness.config.agent import SettingsManager
from loushang.harness.journal._owned_io import settled_io


@dataclass(frozen=True, slots=True)
class CodingHostedSnapshotProjectionV1:
    """Client-safe Product projection captured without exposing Product state."""

    title: str
    revision: int
    running: bool
    records: tuple[TranscriptRecordV1, ...] = ()
    truncated: bool = False
    user_choice: UserChoicePromptV1 | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("Coding hosted snapshot title is invalid")
        if type(self.revision) is not int or self.revision < 0:
            raise ValueError("Coding hosted snapshot revision is invalid")
        if type(self.running) is not bool:
            raise TypeError("Coding hosted snapshot running state is invalid")
        if type(self.truncated) is not bool:
            raise TypeError("Coding hosted snapshot omission flag is invalid")
        if any(type(item) is not TranscriptRecordV1 for item in self.records):
            raise TypeError("Coding hosted snapshot records are invalid")


@dataclass(frozen=True, slots=True)
class CodingHostedEventProjectionV1:
    """One bounded Product projection of a public Harness runtime event."""

    kind: SessionEventKindV1
    text: str | None = None
    interaction_id: str | None = None
    truncated: bool = False

    def __post_init__(self) -> None:
        if type(self.kind) is not SessionEventKindV1:
            raise TypeError("Coding hosted event kind is invalid")
        if type(self.truncated) is not bool:
            raise TypeError("Coding hosted event omission flag is invalid")
        SessionEventV1(
            session_id="projection",
            cursor=1,
            kind=self.kind,
            text=self.text,
            interaction_id=self.interaction_id,
        )


class CodingHostedSessionBindingV1(
    _HostedBinding[CodingHostedSnapshotProjectionV1, CodingHostedEventProjectionV1],
    Protocol,
):
    """Owned Product binding returned by canonical create/resume composition."""


CodingHostedOpen = Callable[
    [SessionOpenSpecV1], Awaitable[CodingHostedSessionBindingV1]
]


class CodingHostedSessionV1(
    _SessionServiceAdapter[CodingHostedSnapshotProjectionV1, CodingHostedEventProjectionV1]
):
    """Product identity/projections over the existing Session control bridge."""

    __slots__ = ()
    _product_id = CODING_PRODUCT_ID
    _product_label = "Coding"
    _snapshot_type = CodingHostedSnapshotProjectionV1
    _event_type = CodingHostedEventProjectionV1

    def __init__(self, binding: CodingHostedSessionBindingV1, *,
        execution_submission: bool = False,
    ) -> None:
        super().__init__(binding, execution_submission=execution_submission)

    async def _select_model(self, model_id: str, thinking_level: str | None) -> SessionModelsV1:
        result = await super()._select_model(model_id, thinking_level)
        settings = getattr(self._binding.control, "settings_manager", None)
        if isinstance(settings, SettingsManager) and result.current_id == model_id:
            choice = next(model for model in result.models if model.id == model_id)
            selection = ModelSelection(choice.provider, choice.endpoint_id, choice.model_id)
            level = cast(ThinkingLevel | None, result.thinking.current_level if result.thinking else None)
            try:
                await settled_io(settings.update_settings, scope="global", default_model=selection, thinking_level=level)
            except Exception:
                # The Session's model and transcript already changed. A
                # preference write failure cannot undo that confirmed state.
                logging.getLogger(__name__).warning("Could not save the default model preference")
        return result

    async def lookup_resume_input(
        self, query: ResumeInputLookupQueryV1,
    ) -> ResumeInputLookupResultV1:
        """Adapt the optional Product observation; scoped service owns reads."""

        from loushang.coding.hosted.session import _lookup_coding_resume_input

        if self._close_task is not None:
            raise AppServiceError(AppErrorCodeV1.SESSION_UNAVAILABLE)
        return await _lookup_coding_resume_input(cast(CodingHostedSessionBindingV1, self._binding), query)


def coding_hosted_identity_from_envelope(
    envelope: SessionIdentityEnvelopeV1,
    *,
    discovery_scope: SessionDiscoveryScope,
    scope_fingerprint: str,
) -> SessionIdentityV1:
    """Project a canonical path-free AppHost envelope into the App Contract."""

    if type(envelope) is not SessionIdentityEnvelopeV1 or envelope.product_id != (
        CODING_PRODUCT_ID
    ):
        raise ValueError("Coding hosted Session envelope is invalid")
    if type(discovery_scope) is not SessionDiscoveryScope:
        raise TypeError("Coding hosted discovery scope is invalid")
    scope = (
        SessionScopeV1.CWD
        if discovery_scope is SessionDiscoveryScope.CURRENT_DIRECTORY
        else SessionScopeV1.USER_HOME
    )
    return SessionIdentityV1(
        product_id=envelope.product_id,
        continuity_id=envelope.continuity_id,
        session_id=envelope.session_id,
        scope=scope,
        scope_fingerprint=scope_fingerprint,
    )


class CodingHostedSessionResolverV1:
    """Route explicit canonical create/resume requests to owned Coding bindings."""

    __slots__ = ("_create", "_resume")

    def __init__(self, *, create: CodingHostedOpen, resume: CodingHostedOpen) -> None:
        if not callable(create) or not callable(resume):
            raise TypeError("Coding hosted resolver callbacks must be callable")
        self._create = create
        self._resume = resume

    async def open_session(self, request: SessionOpenSpecV1) -> HostedSessionPortV1:
        return await CodingHostedSessionV1.open_product_request(
            request, create=self._create, resume=self._resume, matches=self._matches,
        )

    _matches = staticmethod(session_identity_matches_open)


_MAX_JOURNAL_BYTES = 64 * 1024 * 1024
unavailable_recovery = unavailable_goal_recovery


def read_interactive_goal_recovery(directory: Path, session_id: str) -> InteractiveGoalRecoveryV1:
    from loushang.coding.adapters._goal_store import (
        _GOAL_STORE_OWNER_ID,
        goal_journal_path,
    )

    return read_hosted_interactive_goal_recovery(
        directory, session_id, path_for=goal_journal_path,
        owner_id=_GOAL_STORE_OWNER_ID, max_bytes=_MAX_JOURNAL_BYTES,
    )


__all__ = [
    "CodingHostedEventProjectionV1",
    "CodingHostedSessionBindingV1",
    "CodingHostedSessionResolverV1",
    "CodingHostedSessionV1",
    "CodingHostedSnapshotProjectionV1",
    "coding_hosted_identity_from_envelope",
]
