"""Closed client-safe values for the G11 hosted application contract."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import ClassVar, TypeAlias

from loushang.foundation.reasoning import THINKING_LEVELS

from .errors import AppFailureV1
from .workspace_preview import (
    WorkspaceDirectoryPreviewV1,
    WorkspaceFilePreviewV1,
    WorkspacePreviewRequestV1,
    WorkspacePreviewV1,
)

APP_PROTOCOL_VERSION = "loushang.app/v1"
MAX_TEXT_CHARS = 262_144
MAX_TITLE_CHARS = 256
MAX_MEMBERS = 128
MAX_MUX_SPACES = 256
MAX_SNAPSHOT_RECORDS = 4_096
MAX_DISCOVERY_PAGE = 64
MAX_DISCOVERY_CANDIDATES = 256

_STABLE_ID = re.compile(r"[a-z0-9](?:[a-z0-9._-]{0,127})\Z")
_OPAQUE_ID = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._~-]{0,511})\Z")
_MUX_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z")
_FINGERPRINT = re.compile(r"[0-9a-f]{64}\Z")
_WINDOWS_DRIVE_PATH = re.compile(r"[A-Za-z]:[\\/]")


def _require_stable_id(value: str, *, field: str) -> None:
    if type(value) is not str or _STABLE_ID.fullmatch(value) is None:
        raise ValueError(f"invalid {field}")


def _require_opaque_id(value: str, *, field: str) -> None:
    if type(value) is not str or _OPAQUE_ID.fullmatch(value) is None:
        raise ValueError(f"invalid {field}")


def _require_positive(value: int, *, field: str) -> None:
    if type(value) is not int or value < 1:
        raise ValueError(f"invalid {field}")


def _require_text(value: str, *, field: str, maximum: int, empty: bool) -> None:
    if (
        type(value) is not str
        or len(value) > maximum
        or (not empty and not value.strip())
    ):
        raise ValueError(f"invalid {field}")


class SessionScopeV1(str, Enum):
    CWD = "cwd"
    USER_HOME = "user_home"


class TranscriptRecordKindV1(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    STATUS = "status"
    ERROR = "error"


class SessionEventKindV1(str, Enum):
    TURN_STARTED = "turn_started"
    USER_MESSAGE = "user_message"
    ASSISTANT_DELTA = "assistant_delta"
    ASSISTANT_MESSAGE = "assistant_message"
    STATUS = "status"
    ERROR = "error"
    TURN_COMPLETED = "turn_completed"
    TURN_INTERRUPTED = "turn_interrupted"
    INTERACTION_REQUESTED = "interaction_requested"
    INTERACTION_DISMISSED = "interaction_dismissed"


class SessionSubmissionModeV1(str, Enum):
    """Client delivery contract for the next user submission."""

    LEGACY = "legacy"
    EXECUTION = "execution"


class InteractionOutcomeV1(str, Enum):
    APPROVE = "approve"
    ALLOW_SESSION = "allow_session"
    ALLOW_PROJECT = "allow_project"
    ALLOW_USER = "allow_user"
    DENY = "deny"
    CANCEL = "cancel"


class AppOperationV1(str, Enum):
    MUX_CREATE = "mux/create"
    MUX_LIST = "mux/list"
    MUX_READ = "mux/read"
    MUX_ATTACH = "mux/attach"
    MUX_DETACH = "mux/detach"
    MUX_CLOSE = "mux/close"
    MEMBER_OPEN = "mux/member/open"
    MEMBER_CLOSE = "mux/member/close"
    SESSION_SNAPSHOT = "session/snapshot"
    SESSION_MODELS = "session/models"
    SESSION_MODEL_SELECT = "session/model/select"
    TURN_START = "turn/start"
    TURN_STEER = "turn/steer"
    TURN_FOLLOW_UP = "turn/follow_up"
    TURN_INTERRUPT = "turn/interrupt"
    INTERACTION_RESPOND = "interaction/respond"
    ATTACHMENT_READ_EVENTS = "attachment/read_events"
    SESSIONS_LIST = "sessions/list"
    WORKSPACE = "workspace/request"
    WORKSPACE_MODELS = "workspace/models"


@dataclass(frozen=True, slots=True)
class SessionIdentityV1:
    product_id: str
    continuity_id: str
    session_id: str
    scope: SessionScopeV1
    scope_fingerprint: str

    def __post_init__(self) -> None:
        _require_stable_id(self.product_id, field="product_id")
        _require_opaque_id(self.continuity_id, field="continuity_id")
        _require_opaque_id(self.session_id, field="session_id")
        if type(self.scope) is not SessionScopeV1:
            raise ValueError("invalid session scope")
        if (
            type(self.scope_fingerprint) is not str
            or _FINGERPRINT.fullmatch(self.scope_fingerprint) is None
        ):
            raise ValueError("invalid scope_fingerprint")


class SessionCompatibilityV1(str, Enum):
    COMPATIBLE = "compatible"
    UNSUPPORTED = "unsupported"


class SessionAvailabilityV1(str, Enum):
    AVAILABLE = "available"
    UNAVAILABLE = "unavailable"
    UNVERIFIED = "unverified"


def _require_discovery_scope(
    product_id: str, scope: SessionScopeV1, fingerprint: str
) -> None:
    _require_stable_id(product_id, field="product_id")
    if type(scope) is not SessionScopeV1:
        raise ValueError("invalid discovery scope")
    if type(fingerprint) is not str or _FINGERPRINT.fullmatch(fingerprint) is None:
        raise ValueError("invalid scope_fingerprint")


@dataclass(frozen=True, slots=True)
class SessionListV1:
    """A scope-bound discovery query, never a client filesystem path."""

    product_id: str
    scope: SessionScopeV1
    scope_fingerprint: str
    limit: int = 32
    continuation: str | None = None

    def __post_init__(self) -> None:
        _require_discovery_scope(self.product_id, self.scope, self.scope_fingerprint)
        if type(self.limit) is not int or not 1 <= self.limit <= MAX_DISCOVERY_PAGE:
            raise ValueError("invalid discovery page limit")
        if self.continuation is not None:
            _require_opaque_id(self.continuation, field="discovery continuation")


@dataclass(frozen=True, slots=True)
class SessionDiscoveryCandidateV1:
    """An observation of canonical identity, not a resume capability."""

    identity: SessionIdentityV1
    title: str
    compatibility: SessionCompatibilityV1
    availability: SessionAvailabilityV1

    def __post_init__(self) -> None:
        if type(self.identity) is not SessionIdentityV1:
            raise TypeError("invalid discovery identity")
        _require_text(self.title, field="candidate title", maximum=MAX_TITLE_CHARS,
                      empty=False)
        if type(self.compatibility) is not SessionCompatibilityV1:
            raise TypeError("invalid discovery compatibility")
        if type(self.availability) is not SessionAvailabilityV1:
            raise TypeError("invalid discovery availability")
        if (
            self.availability is SessionAvailabilityV1.AVAILABLE
            and self.compatibility is not SessionCompatibilityV1.COMPATIBLE
        ):
            raise ValueError("incompatible candidate cannot be available")


@dataclass(frozen=True, slots=True)
class SessionListResultV1:
    """A bounded page; complete describes the scan, not pagination exhaustion."""

    product_id: str
    scope: SessionScopeV1
    scope_fingerprint: str
    snapshot_id: str
    candidates: tuple[SessionDiscoveryCandidateV1, ...]
    complete: bool
    continuation: str | None = None
    omitted_count: int = 0
    omitted_count_exact: bool = True

    def __post_init__(self) -> None:
        _require_discovery_scope(self.product_id, self.scope, self.scope_fingerprint)
        _require_opaque_id(self.snapshot_id, field="discovery snapshot")
        if self.continuation is not None:
            _require_opaque_id(self.continuation, field="discovery continuation")
        if type(self.complete) is not bool or type(self.omitted_count_exact) is not bool:
            raise TypeError("invalid discovery completeness")
        if (
            type(self.omitted_count) is not int
            or not 0 <= self.omitted_count <= MAX_DISCOVERY_CANDIDATES
        ):
            raise ValueError("invalid discovery omission count")
        if not self.complete and self.omitted_count_exact:
            raise ValueError("incomplete scan cannot claim exact omissions")
        if (
            type(self.candidates) is not tuple
            or len(self.candidates) > MAX_DISCOVERY_PAGE
            or any(type(item) is not SessionDiscoveryCandidateV1 for item in self.candidates)
        ):
            raise ValueError("invalid discovery candidates")
        if self.continuation is not None and not self.candidates:
            raise ValueError("discovery continuation must make progress")
        identities = set()
        for candidate in self.candidates:
            identity = candidate.identity
            if (
                identity.product_id != self.product_id
                or identity.scope is not self.scope
                or identity.scope_fingerprint != self.scope_fingerprint
                or identity in identities
                or (
                    not self.complete
                    and candidate.availability is not SessionAvailabilityV1.UNVERIFIED
                )
            ):
                raise ValueError("inconsistent discovery candidate")
            identities.add(identity)


@dataclass(frozen=True, slots=True)
class SessionOpenSpecV1:
    product_id: str
    continuity_id: str
    scope: SessionScopeV1
    scope_fingerprint: str
    title: str
    session_id: str | None = None
    composition_set: str | None = field(default=None, kw_only=True)

    def __post_init__(self) -> None:
        _require_stable_id(self.product_id, field="product_id")
        if self.composition_set is not None:
            _require_stable_id(self.composition_set, field="composition_set")
            if self.session_id is not None:
                raise ValueError("composition selection requires a new session")
        _require_opaque_id(self.continuity_id, field="continuity_id")
        if self.session_id is not None:
            _require_opaque_id(self.session_id, field="session_id")
        if type(self.scope) is not SessionScopeV1:
            raise ValueError("invalid session scope")
        if (
            type(self.scope_fingerprint) is not str
            or _FINGERPRINT.fullmatch(self.scope_fingerprint) is None
        ):
            raise ValueError("invalid scope_fingerprint")
        _require_text(
            self.title,
            field="session title",
            maximum=MAX_TITLE_CHARS,
            empty=False,
        )


@dataclass(frozen=True, slots=True)
class TranscriptRecordV1:
    kind: TranscriptRecordKindV1
    text: str
    record_id: str | None = None
    resource_ids: tuple[str, ...] = ()
    submission_id: str | None = None

    def __post_init__(self) -> None:
        if type(self.kind) is not TranscriptRecordKindV1:
            raise ValueError("invalid transcript record kind")
        _require_text(
            self.text, field="transcript text", maximum=MAX_TEXT_CHARS, empty=True
        )
        if self.record_id is not None:
            _require_text(self.record_id, field="record ID", maximum=512, empty=False)
            if any(ord(ch) < 32 or 127 <= ord(ch) <= 159 for ch in self.record_id):
                raise ValueError("invalid record ID")
        if self.submission_id is not None:
            _require_opaque_id(self.submission_id, field="submission ID")
            if self.record_id is None or self.kind is not TranscriptRecordKindV1.USER:
                raise ValueError("invalid transcript submission")
        if (type(self.resource_ids) is not tuple or len(self.resource_ids) > 16
                or (self.resource_ids and (self.record_id is None or self.kind is not TranscriptRecordKindV1.USER))
                or any(type(id) is not str or _FINGERPRINT.fullmatch(id) is None for id in self.resource_ids)):
            raise ValueError("invalid transcript resources")


USER_CHOICE_MAX_OPTIONS = 5
USER_CHOICE_QUESTION_CHARS = 1024
USER_CHOICE_ID_CHARS = 64
USER_CHOICE_LABEL_CHARS = 160
USER_CHOICE_DESCRIPTION_CHARS = 512


@dataclass(frozen=True, slots=True)
class UserChoiceOptionV1:
    id: str
    label: str
    description: str | None = None

    def __post_init__(self) -> None:
        _require_opaque_id(self.id, field="option ID")
        if len(self.id) > USER_CHOICE_ID_CHARS:
            raise ValueError("invalid option ID")
        _require_text(self.label, field="option label", maximum=USER_CHOICE_LABEL_CHARS, empty=False)
        if self.description is not None:
            _require_text(
                self.description, field="option description",
                maximum=USER_CHOICE_DESCRIPTION_CHARS, empty=False,
            )


@dataclass(frozen=True, slots=True)
class UserChoicePromptV1:
    """A business question bound to the Session identity of its snapshot."""

    question_id: str
    question: str
    options: tuple[UserChoiceOptionV1, ...]

    def __post_init__(self) -> None:
        _require_opaque_id(self.question_id, field="question ID")
        _require_text(self.question, field="question", maximum=USER_CHOICE_QUESTION_CHARS, empty=False)
        if (
            type(self.options) is not tuple
            or not 2 <= len(self.options) <= USER_CHOICE_MAX_OPTIONS
            or any(type(option) is not UserChoiceOptionV1 for option in self.options)
            or len({option.id for option in self.options}) != len(self.options)
        ):
            raise ValueError("invalid choice options")


@dataclass(frozen=True, slots=True)
class SessionSnapshotV1:
    identity: SessionIdentityV1
    title: str
    cursor: int
    revision: int
    running: bool
    records: tuple[TranscriptRecordV1, ...] = ()
    submission_mode: SessionSubmissionModeV1 = SessionSubmissionModeV1.LEGACY
    user_choice: UserChoicePromptV1 | None = None

    def __post_init__(self) -> None:
        if type(self.identity) is not SessionIdentityV1:
            raise TypeError("invalid session identity")
        _require_text(
            self.title, field="session title", maximum=MAX_TITLE_CHARS, empty=False
        )
        if type(self.cursor) is not int or self.cursor < 0:
            raise ValueError("invalid session cursor")
        if type(self.revision) is not int or self.revision < 0:
            raise ValueError("invalid session revision")
        if type(self.running) is not bool:
            raise TypeError("invalid session running state")
        if type(self.submission_mode) is not SessionSubmissionModeV1:
            raise TypeError("invalid session submission mode")
        if self.user_choice is not None and type(self.user_choice) is not UserChoicePromptV1:
            raise TypeError("invalid session user choice")
        if (
            not isinstance(self.records, tuple)
            or len(self.records) > MAX_SNAPSHOT_RECORDS
            or any(type(item) is not TranscriptRecordV1 for item in self.records)
        ):
            raise ValueError("invalid session records")


@dataclass(frozen=True, slots=True)
class SessionEventV1:
    session_id: str
    cursor: int
    kind: SessionEventKindV1
    text: str | None = None
    interaction_id: str | None = None

    def __post_init__(self) -> None:
        _require_opaque_id(self.session_id, field="session_id")
        _require_positive(self.cursor, field="event cursor")
        if type(self.kind) is not SessionEventKindV1:
            raise ValueError("invalid session event kind")
        if self.text is not None:
            _require_text(
                self.text, field="event text", maximum=MAX_TEXT_CHARS, empty=True
            )
        if self.interaction_id is not None:
            _require_opaque_id(self.interaction_id, field="interaction_id")
        interaction_kind = self.kind in {
            SessionEventKindV1.INTERACTION_REQUESTED,
            SessionEventKindV1.INTERACTION_DISMISSED,
        }
        if interaction_kind != (self.interaction_id is not None):
            raise ValueError("invalid interaction event identity")


@dataclass(frozen=True, slots=True)
class MuxSelectorV1:
    mux_space_id: str | None = None
    name: str | None = None

    def __post_init__(self) -> None:
        if (self.mux_space_id is None) == (self.name is None):
            raise ValueError("exactly one mux selector is required")
        if self.mux_space_id is not None:
            _require_opaque_id(self.mux_space_id, field="mux_space_id")
        if self.name is not None and (
            type(self.name) is not str or _MUX_NAME.fullmatch(self.name) is None
        ):
            raise ValueError("invalid mux name")


@dataclass(frozen=True, slots=True)
class MuxSpaceMemberV1:
    member_id: str
    session: SessionIdentityV1
    title: str
    position: int

    def __post_init__(self) -> None:
        _require_opaque_id(self.member_id, field="member_id")
        if type(self.session) is not SessionIdentityV1:
            raise TypeError("invalid member session")
        _require_text(
            self.title, field="member title", maximum=MAX_TITLE_CHARS, empty=False
        )
        _require_positive(self.position, field="member position")


@dataclass(frozen=True, slots=True)
class MuxSpaceV1:
    mux_space_id: str
    name: str
    revision: int
    members: tuple[MuxSpaceMemberV1, ...] = ()

    def __post_init__(self) -> None:
        _require_opaque_id(self.mux_space_id, field="mux_space_id")
        if type(self.name) is not str or _MUX_NAME.fullmatch(self.name) is None:
            raise ValueError("invalid mux name")
        _require_positive(self.revision, field="mux revision")
        if (
            not isinstance(self.members, tuple)
            or len(self.members) > MAX_MEMBERS
            or any(type(item) is not MuxSpaceMemberV1 for item in self.members)
            or tuple(item.position for item in self.members)
            != tuple(range(1, len(self.members) + 1))
            or len({item.member_id for item in self.members}) != len(self.members)
            or len({item.session.session_id for item in self.members})
            != len(self.members)
        ):
            raise ValueError("invalid mux members")


@dataclass(frozen=True, slots=True)
class AttachedSessionV1:
    member: MuxSpaceMemberV1
    snapshot: SessionSnapshotV1

    def __post_init__(self) -> None:
        if (
            type(self.member) is not MuxSpaceMemberV1
            or type(self.snapshot) is not SessionSnapshotV1
        ):
            raise TypeError("invalid attached session")
        if self.member.session != self.snapshot.identity:
            raise ValueError("attached session identity mismatch")


@dataclass(frozen=True, slots=True)
class MuxAttachmentV1:
    attachment_id: str
    mux_space: MuxSpaceV1
    controller_generation: int
    sessions: tuple[AttachedSessionV1, ...]

    def __post_init__(self) -> None:
        _require_opaque_id(self.attachment_id, field="attachment_id")
        if type(self.mux_space) is not MuxSpaceV1:
            raise TypeError("invalid attachment mux")
        _require_positive(self.controller_generation, field="controller generation")
        if (
            not isinstance(self.sessions, tuple)
            or len(self.sessions) != len(self.mux_space.members)
            or tuple(item.member for item in self.sessions) != self.mux_space.members
        ):
            raise ValueError("invalid attachment sessions")


@dataclass(frozen=True, slots=True)
class AttachmentEventV1:
    attachment_id: str
    member_id: str
    event: SessionEventV1

    def __post_init__(self) -> None:
        _require_opaque_id(self.attachment_id, field="attachment_id")
        _require_opaque_id(self.member_id, field="member_id")
        if type(self.event) is not SessionEventV1:
            raise TypeError("invalid attachment event")


@dataclass(frozen=True, slots=True)
class MuxCreateV1:
    name: str

    def __post_init__(self) -> None:
        MuxSelectorV1(name=self.name)


@dataclass(frozen=True, slots=True)
class MuxListV1:
    """Optionally match a bounded page of existing directory members by visible text."""

    query: str | None = None
    session_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.query is None and self.session_ids == ():
            return
        if self.query is None:
            raise ValueError("missing search query")
        _require_text(self.query, field="query", maximum=128, empty=False)
        if type(self.session_ids) is not tuple or not 1 <= len(self.session_ids) <= 8:
            raise ValueError("invalid search page")
        for session_id in self.session_ids:
            _require_opaque_id(session_id, field="session_id")



@dataclass(frozen=True, slots=True)
class MuxReadV1:
    selector: MuxSelectorV1

    def __post_init__(self) -> None:
        if type(self.selector) is not MuxSelectorV1:
            raise TypeError("invalid mux selector")


@dataclass(frozen=True, slots=True)
class MuxAttachV1:
    selector: MuxSelectorV1
    mailbox_capacity: int = 256

    def __post_init__(self) -> None:
        if type(self.selector) is not MuxSelectorV1:
            raise TypeError("invalid mux selector")
        if (
            type(self.mailbox_capacity) is not int
            or not 8 <= self.mailbox_capacity <= 4096
        ):
            raise ValueError("invalid mailbox capacity")


@dataclass(frozen=True, slots=True)
class MuxDetachV1:
    attachment_id: str
    controller_generation: int

    def __post_init__(self) -> None:
        _require_opaque_id(self.attachment_id, field="attachment_id")
        _require_positive(self.controller_generation, field="controller generation")


@dataclass(frozen=True, slots=True)
class MuxCloseV1:
    selector: MuxSelectorV1

    def __post_init__(self) -> None:
        if type(self.selector) is not MuxSelectorV1:
            raise TypeError("invalid mux selector")


@dataclass(frozen=True, slots=True)
class MuxMemberOpenV1:
    selector: MuxSelectorV1
    session: SessionOpenSpecV1

    def __post_init__(self) -> None:
        if type(self.selector) is not MuxSelectorV1:
            raise TypeError("invalid mux selector")
        if type(self.session) is not SessionOpenSpecV1:
            raise TypeError("invalid session open specification")


@dataclass(frozen=True, slots=True)
class MuxMemberCloseV1:
    selector: MuxSelectorV1
    member_id: str
    close_session: bool = True
    delete_history: bool = False

    def __post_init__(self) -> None:
        if type(self.selector) is not MuxSelectorV1:
            raise TypeError("invalid mux selector")
        _require_opaque_id(self.member_id, field="member_id")
        if type(self.close_session) is not bool:
            raise TypeError("invalid close_session")
        if type(self.delete_history) is not bool or (self.delete_history and not self.close_session):
            raise ValueError("history deletion requires closing the session")


@dataclass(frozen=True, slots=True)
class SessionSnapshotRequestV1:
    attachment_id: str
    controller_generation: int
    member_id: str

    def __post_init__(self) -> None:
        _require_opaque_id(self.attachment_id, field="attachment_id")
        _require_positive(self.controller_generation, field="controller generation")
        _require_opaque_id(self.member_id, field="member_id")


@dataclass(frozen=True, slots=True)
class SessionModelChoiceV1:
    id: str
    provider: str
    endpoint_id: str
    model_id: str
    label: str
    supports_thinking: bool = False

    def __post_init__(self) -> None:
        _require_text(self.id, field="model id", maximum=512, empty=False)
        _require_stable_id(self.provider, field="model provider")
        _require_stable_id(self.endpoint_id, field="model endpoint")
        _require_text(self.model_id, field="model name", maximum=256, empty=False)
        _require_text(self.label, field="model label", maximum=512, empty=False)
        if type(self.supports_thinking) is not bool:
            raise TypeError("invalid model thinking support")


@dataclass(frozen=True, slots=True)
class SessionThinkingV1:
    current_level: str | None
    available_levels: tuple[str, ...]

    def __post_init__(self) -> None:
        levels = self.available_levels
        if (
            type(levels) is not tuple or not 1 <= len(levels) <= MAX_THINKING_LEVELS
            or any(type(level) is not str or level not in THINKING_LEVELS for level in levels)
            or len(set(levels)) != len(levels)
            or (self.current_level is not None and self.current_level not in levels)
        ):
            raise ValueError("invalid session thinking settings")


MAX_THINKING_LEVELS = len(THINKING_LEVELS)


@dataclass(frozen=True, slots=True)
class SessionModelsV1:
    current_id: str | None
    models: tuple[SessionModelChoiceV1, ...]
    thinking: SessionThinkingV1 | None = None

    def __post_init__(self) -> None:
        if self.current_id is not None:
            _require_text(self.current_id, field="current model id", maximum=512, empty=False)
        if type(self.models) is not tuple or len(self.models) > 256 or any(
            type(item) is not SessionModelChoiceV1 for item in self.models
        ):
            raise ValueError("invalid session models")
        ids = {item.id for item in self.models}
        if len(ids) != len(self.models) or (self.current_id is not None and self.current_id not in ids):
            raise ValueError("invalid current session model")
        if self.thinking is not None and (
            type(self.thinking) is not SessionThinkingV1 or self.current_id is None
        ):
            raise ValueError("thinking settings require a current session model")


@dataclass(frozen=True, slots=True)
class SessionModelSelectV1:
    attachment_id: str
    controller_generation: int
    member_id: str
    model_id: str
    thinking_level: str | None = None

    def __post_init__(self) -> None:
        SessionSnapshotRequestV1(
            self.attachment_id, self.controller_generation, self.member_id
        )
        _require_text(self.model_id, field="model id", maximum=512, empty=False)
        if self.thinking_level is not None and (
            type(self.thinking_level) is not str or self.thinking_level not in (*THINKING_LEVELS, "default")
        ):
            raise ValueError("invalid session thinking level")


@dataclass(frozen=True, slots=True)
class TurnTextV1:
    attachment_id: str
    controller_generation: int
    member_id: str
    text: str
    # The Session event seen when the user chose to steer, never a new snapshot.
    observed_cursor: int | None = None

    def __post_init__(self) -> None:
        _require_opaque_id(self.attachment_id, field="attachment_id")
        _require_positive(self.controller_generation, field="controller generation")
        _require_opaque_id(self.member_id, field="member_id")
        _require_text(self.text, field="turn text", maximum=MAX_TEXT_CHARS, empty=False)
        if self.observed_cursor is not None:
            _require_positive(self.observed_cursor, field="observed cursor")


@dataclass(frozen=True, slots=True)
class TurnInterruptV1:
    attachment_id: str
    controller_generation: int
    member_id: str

    def __post_init__(self) -> None:
        _require_opaque_id(self.attachment_id, field="attachment_id")
        _require_positive(self.controller_generation, field="controller generation")
        _require_opaque_id(self.member_id, field="member_id")


@dataclass(frozen=True, slots=True)
class InteractionRespondV1:
    attachment_id: str
    controller_generation: int
    member_id: str
    interaction_id: str
    outcome: InteractionOutcomeV1

    def __post_init__(self) -> None:
        _require_opaque_id(self.attachment_id, field="attachment_id")
        _require_positive(self.controller_generation, field="controller generation")
        _require_opaque_id(self.member_id, field="member_id")
        _require_opaque_id(self.interaction_id, field="interaction_id")
        if type(self.outcome) is not InteractionOutcomeV1:
            raise ValueError("invalid interaction outcome")


@dataclass(frozen=True, slots=True)
class AttachmentReadEventsV1:
    attachment_id: str
    controller_generation: int
    limit: int = 64

    def __post_init__(self) -> None:
        _require_opaque_id(self.attachment_id, field="attachment_id")
        _require_positive(self.controller_generation, field="controller_generation")
        if type(self.limit) is not int or not 1 <= self.limit <= 64:
            raise ValueError("invalid event limit")


@dataclass(frozen=True, slots=True)
class AttachmentEventsV1:
    events: tuple[AttachmentEventV1, ...]

    def __post_init__(self) -> None:
        if (
            type(self.events) is not tuple
            or len(self.events) > 64
            or any(type(item) is not AttachmentEventV1 for item in self.events)
        ):
            raise ValueError("invalid event batch")


_WORKSPACE_FIELDS = {
    "workspaces": (set(), set()),
    "create-workspace": ({"name"}, {"path", "alias"}),
    "open-workspace": ({"workspace_id"}, set()),
    "inspect-workspace": ({"workspace_id"}, set()),
    "preview-workspace": ({"workspace_id"}, set()),
    "rename-workspace": ({"workspace_id", "name"}, set()),
    "delete-workspace": ({"workspace_id"}, set()),
    "delete-workspace-with-history": ({"workspace_id"}, set()),
    "add-path": ({"workspace_id", "path", "alias"}, set()),
    "update-path": ({"workspace_id", "path_id", "path", "alias"}, set()),
    "remove-path": ({"workspace_id", "path_id"}, set()),
    "set-default-path": ({"workspace_id"}, {"path_id"}),
}


@dataclass(frozen=True, slots=True)
class WorkspaceRequestV1:
    action: str
    path: str | None = None
    session_id: str | None = None
    preview: WorkspacePreviewRequestV1 | None = None

    workspace_id: str | None = None
    name: str | None = None
    path_id: str | None = None
    alias: str | None = None

    scope_fingerprint: str | None = None

    logical_actions: ClassVar[frozenset[str]] = frozenset(_WORKSPACE_FIELDS)

    def __post_init__(self) -> None:
        if self.scope_fingerprint is not None and (
            self.action != "inspect-workspace" or type(self.scope_fingerprint) is not str
            or not _FINGERPRINT.fullmatch(self.scope_fingerprint)
        ):
            raise ValueError("invalid workspace inspection fingerprint")
        logical = {"workspace_id": self.workspace_id, "name": self.name,
                   "path_id": self.path_id, "alias": self.alias}
        if self.action in self.logical_actions:
            fields = {key for key, value in logical.items() if value is not None}
            if self.path is not None:
                fields.add("path")
            required, optional = _WORKSPACE_FIELDS[self.action]
            if not required <= fields <= required | optional:
                raise ValueError("invalid logical workspace request")
            if self.action == "create-workspace" and (self.path is None) != (self.alias is None):
                raise ValueError("linked workspace requires a path and alias")
            if self.session_id is not None:
                if self.action != "inspect-workspace":
                    raise ValueError("unexpected workspace inspection session")
                _require_opaque_id(self.session_id, field="session_id")
            self._require_preview("preview-workspace")
            for key, value in logical.items():
                if value is not None:
                    if key.endswith("_id"):
                        _require_opaque_id(value, field=key)
                    else:
                        _require_text(value, field=key, maximum=128, empty=False)
            if self.path is not None:
                WorkspaceRequestV1("open", self.path)
            return
        if any(value is not None for value in logical.values()):
            raise ValueError("unexpected logical workspace fields")
        if self.action not in {"list", "projects", "create", "register", "open", "unregister", "allocate-temporary", "inspect", "preview"}:
            raise ValueError("invalid workspace action")
        self._require_preview("preview")
        if self.session_id is not None:
            if self.action != "inspect":
                raise ValueError("invalid workspace inspection session")
            _require_opaque_id(self.session_id, field="session_id")
        if self.action in {"list", "projects", "allocate-temporary"}:
            if self.path is not None:
                raise ValueError("workspace action takes no path")
        elif (type(self.path) is not str or len(self.path) > 4096 or "\0" in self.path
              or not (self.path.startswith("/") or _WINDOWS_DRIVE_PATH.match(self.path))):
            raise ValueError("invalid workspace path")

    def _require_preview(self, action: str) -> None:
        if self.action == action and type(self.preview) is not WorkspacePreviewRequestV1:
            raise ValueError("missing workspace preview request")
        if self.action != action and self.preview is not None:
            raise ValueError("unexpected workspace preview request")


@dataclass(frozen=True, slots=True)
class WorkspaceModelsRequestV1:
    path: str | None = None
    model_id: str | None = None
    workspace_id: str | None = None

    def __post_init__(self) -> None:
        if self.workspace_id is not None:
            _require_opaque_id(self.workspace_id, field="workspace_id")
            if self.path is not None:
                raise ValueError("mixed workspace selectors")
        if self.path is not None:
            WorkspaceRequestV1("open", self.path)
        if self.model_id is not None:
            _require_text(self.model_id, field="model id", maximum=512, empty=False)


@dataclass(frozen=True, slots=True)
class WorkspaceInfoV1:
    path: str
    scope: SessionScopeV1
    scope_fingerprint: str
    inspection: dict[str, object] | None = None
    preview: WorkspacePreviewV1 | None = None

    workspace: dict[str, object] | None = None

    def __post_init__(self) -> None:
        WorkspaceRequestV1("open", self.path)
        if type(self.scope) is not SessionScopeV1 or type(self.scope_fingerprint) is not str or not _FINGERPRINT.fullmatch(self.scope_fingerprint):
            raise ValueError("invalid workspace scope")
        if self.inspection is not None and (
            type(self.inspection) is not dict
            or len(json.dumps(self.inspection, ensure_ascii=False, allow_nan=False).encode()) > 48_000
        ):
            raise ValueError("invalid workspace inspection")
        if self.preview is not None and (
            type(self.preview) not in (WorkspaceFilePreviewV1, WorkspaceDirectoryPreviewV1)
            or self.inspection is not None
        ):
            raise ValueError("invalid workspace preview")

        if self.workspace is not None and (
            type(self.workspace) is not dict or len(json.dumps(self.workspace, ensure_ascii=False).encode()) > 64_000
        ):
            raise ValueError("invalid logical workspace projection")


@dataclass(frozen=True, slots=True)
class WorkspaceResultV1:
    workspaces: tuple[WorkspaceInfoV1, ...]

    def __post_init__(self) -> None:
        if (type(self.workspaces) is not tuple or len(self.workspaces) > 129
                or any(type(item) is not WorkspaceInfoV1 for item in self.workspaces)
                or len({item.path for item in self.workspaces}) != len(self.workspaces)):
            raise ValueError("invalid workspace result")


AppRequestPayloadV1: TypeAlias = (
    WorkspaceRequestV1
    | WorkspaceModelsRequestV1
    | MuxCreateV1
    | MuxListV1
    | MuxReadV1
    | MuxAttachV1
    | MuxDetachV1
    | MuxCloseV1
    | MuxMemberOpenV1
    | MuxMemberCloseV1
    | SessionSnapshotRequestV1
    | SessionModelSelectV1
    | TurnTextV1
    | TurnInterruptV1
    | InteractionRespondV1
    | AttachmentReadEventsV1
    | SessionListV1
)


_PAYLOAD_TYPES: dict[AppOperationV1, type[object]] = {
    AppOperationV1.WORKSPACE: WorkspaceRequestV1,
    AppOperationV1.WORKSPACE_MODELS: WorkspaceModelsRequestV1,
    AppOperationV1.MUX_CREATE: MuxCreateV1,
    AppOperationV1.MUX_LIST: MuxListV1,
    AppOperationV1.MUX_READ: MuxReadV1,
    AppOperationV1.MUX_ATTACH: MuxAttachV1,
    AppOperationV1.MUX_DETACH: MuxDetachV1,
    AppOperationV1.MUX_CLOSE: MuxCloseV1,
    AppOperationV1.MEMBER_OPEN: MuxMemberOpenV1,
    AppOperationV1.MEMBER_CLOSE: MuxMemberCloseV1,
    AppOperationV1.SESSION_SNAPSHOT: SessionSnapshotRequestV1,
    AppOperationV1.SESSION_MODELS: SessionSnapshotRequestV1,
    AppOperationV1.SESSION_MODEL_SELECT: SessionModelSelectV1,
    AppOperationV1.TURN_START: TurnTextV1,
    AppOperationV1.TURN_STEER: TurnTextV1,
    AppOperationV1.TURN_FOLLOW_UP: TurnTextV1,
    AppOperationV1.TURN_INTERRUPT: TurnInterruptV1,
    AppOperationV1.INTERACTION_RESPOND: InteractionRespondV1,
    AppOperationV1.ATTACHMENT_READ_EVENTS: AttachmentReadEventsV1,
    AppOperationV1.SESSIONS_LIST: SessionListV1,
}


@dataclass(frozen=True, slots=True)
class AppRequestV1:
    request_id: str
    operation: AppOperationV1
    payload: AppRequestPayloadV1
    protocol_version: str = APP_PROTOCOL_VERSION

    def __post_init__(self) -> None:
        _require_opaque_id(self.request_id, field="request_id")
        if self.protocol_version != APP_PROTOCOL_VERSION:
            raise ValueError("unsupported app protocol version")
        if type(self.operation) is not AppOperationV1:
            raise ValueError("invalid app operation")
        if type(self.payload) is not _PAYLOAD_TYPES[self.operation]:
            raise ValueError("request payload does not match operation")


@dataclass(frozen=True, slots=True)
class AckV1:
    pass


@dataclass(frozen=True, slots=True)
class MuxListResultV1:
    mux_spaces: tuple[MuxSpaceV1, ...]
    matches: tuple[str, ...] = ()
    complete: bool | None = None

    def __post_init__(self) -> None:
        if self.complete is not None:
            if type(self.complete) is not bool or self.mux_spaces or len(self.matches) > 8:
                raise ValueError("invalid search result")
            for session_id in self.matches:
                _require_opaque_id(session_id, field="session_id")
        elif self.matches:
            raise ValueError("missing search status")
        if (
            not isinstance(self.mux_spaces, tuple)
            or len(self.mux_spaces) > MAX_MUX_SPACES
            or any(type(item) is not MuxSpaceV1 for item in self.mux_spaces)
        ):
            raise TypeError("invalid mux list")


AppResultPayloadV1: TypeAlias = (
    WorkspaceResultV1
    | AckV1
    | AppFailureV1
    | MuxSpaceV1
    | MuxListResultV1
    | MuxAttachmentV1
    | SessionSnapshotV1
    | SessionModelsV1
    | AttachmentEventsV1
    | SessionListResultV1
)


@dataclass(frozen=True, slots=True)
class AppResponseV1:
    request_id: str
    result: AppResultPayloadV1
    protocol_version: str = APP_PROTOCOL_VERSION

    def __post_init__(self) -> None:
        _require_opaque_id(self.request_id, field="request_id")
        if self.protocol_version != APP_PROTOCOL_VERSION:
            raise ValueError("unsupported app protocol version")
        if type(self.result) not in {
            WorkspaceResultV1,
            AckV1,
            AppFailureV1,
            MuxSpaceV1,
            MuxListResultV1,
            MuxAttachmentV1,
            SessionSnapshotV1,
            SessionModelsV1,
            AttachmentEventsV1,
            SessionListResultV1,
        }:
            raise TypeError("invalid app result")


__all__ = [
    "WorkspaceRequestV1", "WorkspaceModelsRequestV1", "WorkspaceInfoV1", "WorkspaceResultV1",
    "APP_PROTOCOL_VERSION",
    "MAX_MEMBERS",
    "MAX_MUX_SPACES",
    "MAX_DISCOVERY_PAGE",
    "MAX_DISCOVERY_CANDIDATES",
    "AckV1",
    "AppOperationV1",
    "AppRequestPayloadV1",
    "AppRequestV1",
    "AppResponseV1",
    "AppResultPayloadV1",
    "AttachedSessionV1",
    "AttachmentEventV1",
    "AttachmentEventsV1",
    "AttachmentReadEventsV1",
    "InteractionOutcomeV1",
    "InteractionRespondV1",
    "MuxAttachV1",
    "MuxAttachmentV1",
    "MuxCloseV1",
    "MuxCreateV1",
    "MuxDetachV1",
    "MuxListResultV1",
    "MuxListV1",
    "MuxMemberCloseV1",
    "MuxMemberOpenV1",
    "MuxReadV1",
    "MuxSelectorV1",
    "MuxSpaceMemberV1",
    "MuxSpaceV1",
    "SessionEventKindV1",
    "SessionEventV1",
    "SessionIdentityV1",
    "SessionAvailabilityV1",
    "SessionCompatibilityV1",
    "SessionDiscoveryCandidateV1",
    "SessionListV1",
    "SessionListResultV1",
    "SessionOpenSpecV1",
    "SessionScopeV1",
    "SessionSnapshotRequestV1",
    "SessionSnapshotV1",
    "UserChoiceOptionV1",
    "UserChoicePromptV1",
    "SessionModelChoiceV1",
    "SessionModelSelectV1",
    "SessionModelsV1",
    "SessionThinkingV1",
    "SessionSubmissionModeV1",
    "TranscriptRecordKindV1",
    "TranscriptRecordV1",
    "TurnInterruptV1",
    "TurnTextV1",
]
