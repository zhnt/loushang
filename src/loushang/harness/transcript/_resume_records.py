"""Construct fixed Resume records and check shared historical identity."""

from __future__ import annotations

from collections.abc import Callable, Generator, Iterable, Mapping, Sequence
from dataclasses import dataclass, fields
from datetime import datetime
from functools import partial
from hashlib import sha256
from typing import (
    TYPE_CHECKING,
    Any,
    ClassVar,
    Generic,
    Literal,
    NamedTuple,
    Protocol,
    TypeAlias,
    TypeVar,
    cast,
)

from loushang.ai.types import ImagePart, UserMessage
from loushang.foundation.json import JSONValue, dump_json_value, require_json_mapping
from loushang.harness.conversation import ConversationRecord
from loushang.harness.conversation.jsonl_codec import ConversationJsonlRecordCodec
from loushang.harness.resume_effects import (
    NativeResumeIntentEffects,
    _ResumeEffectOwnerFields,
    is_resume_digest,
    is_resume_effect_code,
    is_resume_identifier,
    valid_resume_effect_codes,
)
from loushang.harness.runtime._owned_tasks import _finish_cooperative_scan
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.transcript.codecs import (
    STANDARD_PAYLOAD_VERSION,
    create_agent_transcript_payload_registry,
)
from loushang.harness.transcript.kinds import AGENT_MESSAGE_KIND, EXTENSION_DATA_KIND
from loushang.harness.transcript.model_call import (
    ModelCallInvocationState,
    find_initial_model_invocation,
)
from loushang.harness.transcript.types import (
    AgentTranscriptPayload,
    AgentTranscriptRecord,
    ExtensionData,
)
from loushang.harness.transcript.writer import AgentTranscriptRecordFactory

if TYPE_CHECKING:
    from loushang.harness.transcript._resume_continuation import (
        _ResumeIntentRead,
        _ResumePendingInput,
        _ResumeProjection,
    )
    from loushang.harness.transcript.session_catalog import _ResumeHistoryHeader


_MAX_RESUME_OBSERVATION_RECORDS = 65536


@dataclass(frozen=True, slots=True)
class CodingCompositionProvenanceV1:
    """Historical Session evidence, independent of the installed set registry."""

    set_id: str
    plan_fingerprint: str


_restore_identity(
    CodingCompositionProvenanceV1, __name__, "loushang.coding.composition_provenance", set()
)


class _ResumeInputQuery(Protocol):
    @property
    def input_id(self) -> str: ...

    @property
    def record_digest(self) -> str: ...


class _ResumeOutcomeHistory(Protocol):
    @property
    def header_preview(self) -> _ResumeHistoryHeader: ...

    @property
    def records(self) -> tuple[AgentTranscriptRecord, ...]: ...

    @property
    def selected_records(self) -> tuple[AgentTranscriptRecord, ...]: ...

    @property
    def binding_status(self) -> str: ...


@dataclass(frozen=True)
class _ResumeInputLookupQueryFields:
    __slots__ = ()

    input_id: str
    record_digest: str

    def __post_init__(self) -> None:
        if not is_resume_identifier(self.input_id):
            raise ValueError("Resume lookup input id is invalid")
        if not is_resume_digest(self.record_digest):
            raise ValueError("Resume lookup record digest is invalid")


@dataclass(frozen=True)
class _ResumeInputLookupResultFields:
    __slots__ = ()

    input_id: str
    record_id: str | None
    status: Literal["committed", "not_committed_verified", "unknown", "conflict"]


def make_resume_record(
    kind: str,
    payload: AgentTranscriptPayload,
    *,
    record_id: str,
    parent_id: str | None,
    created_at: datetime,
    metadata: Mapping[str, JSONValue] | None = None,
) -> AgentTranscriptRecord:
    """Build a fixed-ID record through the existing Transcript factory."""
    factory = AgentTranscriptRecordFactory(
        clock=lambda: created_at, id_factory=lambda: record_id
    )
    return factory.create(kind, payload, parent_id=parent_id, metadata=metadata)


class _ResumeMessageBinding(Protocol):
    @property
    def record_id(self) -> str: ...
    @property
    def payload_digest(self) -> str: ...

    def to_message_metadata(self) -> dict[str, JSONValue]: ...


def make_resume_user_record(
    message: UserMessage,
    binding: _ResumeMessageBinding,
    *,
    parent_id: str | None,
    created_at: datetime,
    resource_metadata: Mapping[str, JSONValue] | None,
    evidence_name: str,
    metadata_conflict: str,
    digest: Callable[[UserMessage], str],
    payload_error: str,
    validate: Callable[[AgentTranscriptRecord], object],
    reserved_prefix: str | None = None,
) -> AgentTranscriptRecord:
    """Build and verify one ordinary UserMessage with detached resource evidence."""
    if digest(message) != binding.payload_digest:
        raise ValueError(payload_error)
    evidence = require_json_mapping(
        {} if resource_metadata is None else dict(resource_metadata), name=evidence_name
    )
    if reserved_prefix is not None and any(
        key.startswith(reserved_prefix) for key in evidence
    ):
        raise ValueError(metadata_conflict)
    binding_metadata = binding.to_message_metadata()
    if reserved_prefix is None and evidence.keys() & binding_metadata.keys():
        raise ValueError(metadata_conflict)
    record = make_resume_record(
        AGENT_MESSAGE_KIND,
        message,
        record_id=binding.record_id,
        parent_id=parent_id,
        created_at=created_at,
        metadata={**evidence, **binding_metadata},
    )
    validate(record)
    return record


def freeze_user_message(message: UserMessage) -> UserMessage:
    """Detach mutable input through the Transcript payload codec."""
    if not isinstance(message, UserMessage):
        raise TypeError("Resume input requires a UserMessage")
    registry = create_agent_transcript_payload_registry()
    payload = registry.encode(AGENT_MESSAGE_KIND, STANDARD_PAYLOAD_VERSION, message)
    frozen = registry.decode(AGENT_MESSAGE_KIND, STANDARD_PAYLOAD_VERSION, payload)
    if not isinstance(frozen, UserMessage):
        raise TypeError("Resume input codec did not preserve UserMessage")
    return frozen


def user_message_digest(
    message: UserMessage, *, digest_domain: bytes, require_externalized_images: bool
) -> str:
    """Hash the exact Transcript payload with the caller's historical domain."""
    if not isinstance(message, UserMessage):
        label = (
            "RuntimeBinding payload" if require_externalized_images else "Resume input"
        )
        raise TypeError(f"{label} requires a UserMessage")
    if require_externalized_images:
        content = message.content
        if isinstance(content, list) and any(
            isinstance(part, ImagePart) for part in content
        ):
            raise ValueError("RuntimeBinding image payload must be externalized first")
    payload = create_agent_transcript_payload_registry().encode(
        AGENT_MESSAGE_KIND, STANDARD_PAYLOAD_VERSION, message
    )
    return sha256(digest_domain + canonical_binding_bytes(payload)).hexdigest()


def input_record_digest(record: AgentTranscriptRecord, *, digest_domain: bytes) -> str:
    """Hash the complete original binding record through the Transcript codec."""
    payload = ConversationJsonlRecordCodec(
        create_agent_transcript_payload_registry()
    ).encode_record(record)
    return sha256(
        digest_domain + canonical_binding_bytes(payload, name="Resume input lookup record")
    ).hexdigest()


def canonical_binding_bytes(value: object, *, name: str = "RuntimeBinding metadata") -> bytes:
    return dump_json_value(value, name=name, ensure_ascii=True, sort_keys=True).encode("utf-8")


class SelectedAncestry:
    def __init__(self, domain: bytes) -> None:
        self._digest = sha256(domain)
        self._parent_id: str | None = None
        self._seen: set[str] = set()

    def require_next(self, record: AgentTranscriptRecord, *, error: str) -> None:
        if record.parent_id != self._parent_id or record.record_id in self._seen:
            raise ValueError(error)
        self._seen.add(record.record_id)

    def advance(
        self, record: AgentTranscriptRecord, encode: Callable[[object], bytes]
    ) -> None:
        identity = encode({"recordId": record.record_id, "parentId": record.parent_id})
        self._digest.update(len(identity).to_bytes(4, "big"))
        self._digest.update(identity)
        self._parent_id = record.record_id

    def hexdigest(self) -> str:
        return self._digest.hexdigest()


class _HistoricalBinding(Protocol):
    @property
    def session_id(self) -> str: ...
    @property
    def input_id(self) -> str: ...


class _RuntimeBinding(_HistoricalBinding, _ResumeMessageBinding, Protocol):
    @property
    def attempt_id(self) -> str: ...
    @property
    def original_leaf_id(self) -> str | None: ...
    @property
    def ancestry_digest(self) -> str: ...
    @property
    def planned_fingerprint(self) -> str: ...
    @property
    def actual_fingerprint(self) -> str: ...
    @property
    def subject_digest(self) -> str: ...


_IntentT = TypeVar("_IntentT", bound="_ResumeIntentRead")
_BindingT = TypeVar("_BindingT", bound=_HistoricalBinding)
_LegacyBindingT = TypeVar("_LegacyBindingT", bound=_RuntimeBinding)
_LegacyBindingCo = TypeVar("_LegacyBindingCo", bound=_RuntimeBinding, covariant=True)
_ResultT = TypeVar("_ResultT")

ResumeModelOutcomeStatus: TypeAlias = Literal[
    "unknown", "conflict", "observed_completed", "observed_failed", "observed_cancelled",
]

_OBSERVED_STATUS: dict[ModelCallInvocationState, ResumeModelOutcomeStatus] = {
    "completed": "observed_completed", "failed": "observed_failed",
    "cancelled": "observed_cancelled", "unknown": "unknown",
}

_ProjectionT = TypeVar(
    "_ProjectionT", bound="_ResumeProjection[_ResumeIntentRead]", covariant=True,
)


class _LegacyBindingObservation(Protocol[_LegacyBindingCo]):
    @property
    def status(self) -> Literal["absent", "known", "unknown_version"]: ...
    @property
    def binding(self) -> _LegacyBindingCo | None: ...


class _ResumeCompositionFacts(Protocol):
    @property
    def origin(self) -> object: ...
    @property
    def difference_codes(self) -> tuple[str, ...]: ...


class _VersionedResumeIntent(Protocol):
    @property
    def digest(self) -> str: ...


def matches_intent(
    binding: _RuntimeBinding, attempt: _ResumeIntentRead, *, check_session: bool
) -> bool:
    """Compare a Binding to its intent after the caller checks version and parent."""
    return not (
        binding.attempt_id != attempt.attempt_id
        or binding.input_id != attempt.request_id
        or (check_session and binding.session_id != attempt.session_id)
        or binding.original_leaf_id != attempt.original_leaf_id
        or binding.ancestry_digest != attempt.ancestry_digest
        or binding.planned_fingerprint != attempt.plan_fingerprint
        or binding.actual_fingerprint != attempt.epoch_fingerprint
        or binding.subject_digest != attempt.subject_digest
    )


class _VersionedResumeBinding(_RuntimeBinding, Protocol):
    @property
    def intent_digest(self) -> str: ...


def require_versioned_resume_intent(
    binding: _VersionedResumeBinding,
    intent: _ResumeIntentRead,
    *,
    binding_type: type[_VersionedResumeBinding],
    intent_type: type[_ResumeIntentRead],
) -> None:
    """Match the exact versioned records before using their stored correspondence."""
    if type(binding) is not binding_type or type(intent) is not intent_type:
        raise TypeError("RuntimeBinding v2 requires exact v2 Binding and intent values")
    if binding.intent_digest != cast(_VersionedResumeIntent, intent).digest or not matches_intent(
        binding, intent, check_session=True
    ):
        raise ValueError("RuntimeBinding v2 does not match the exact frozen intent")
    if binding.record_id == intent.attempt_id:
        raise ValueError("RuntimeBinding v2 input and intent require distinct record ids")


_BINDING_ID_FIELDS = (
    ("attemptId", "attempt_id"),
    ("inputId", "input_id"),
    ("recordId", "record_id"),
    ("sessionId", "session_id"),
    ("originalLeafId", "original_leaf_id"),
    ("ancestryDigest", "ancestry_digest"),
    ("subjectDigest", "subject_digest"),
)
_BINDING_DIGEST_FIELDS = (
    ("plannedFingerprint", "planned_fingerprint"),
    ("actualFingerprint", "actual_fingerprint"),
    ("payloadDigest", "payload_digest"),
)
RESUME_BINDING_FIELDS = frozenset({
    "version", "originEvidence", "differenceCodes",
    *(wire for wire, _ in _BINDING_ID_FIELDS + _BINDING_DIGEST_FIELDS),
})

_ATTEMPT_FIELDS = (
    ("attemptId", "attempt_id"),
    ("requestId", "request_id"),
    ("sessionId", "session_id"),
    ("originalLeafId", "original_leaf_id"),
    ("ancestryDigest", "ancestry_digest"),
    ("planFingerprint", "plan_fingerprint"),
    ("epochFingerprint", "epoch_fingerprint"),
    ("subjectDigest", "subject_digest"),
)
ACTIVATION_ATTEMPT_FIELDS = frozenset({
    "version", "effectClasses", *(wire for wire, _ in _ATTEMPT_FIELDS),
})


class _ResumeCompositionOrigin(Protocol):
    @property
    def set_id(self) -> str: ...
    @property
    def plan_fingerprint(self) -> str: ...


def encode_resume_binding_document(
    binding: object, *, version: int, origin: _ResumeCompositionOrigin | None,
) -> dict[str, JSONValue]:
    origin_evidence: dict[str, JSONValue] = (
        {"kind": "legacy_unknown"} if origin is None else {
            "kind": "composition",
            "setId": origin.set_id,
            "planFingerprint": origin.plan_fingerprint,
        }
    )
    return {
        "version": version,
        **{wire: getattr(binding, attr) for wire, attr in _BINDING_ID_FIELDS},
        "originEvidence": origin_evidence,
        **{wire: getattr(binding, attr) for wire, attr in _BINDING_DIGEST_FIELDS},
        "differenceCodes": list(getattr(binding, "difference_codes")),
    }


def encode_attempt_document(attempt: object) -> dict[str, JSONValue]:
    return {
        "version": 1,
        **{wire: getattr(attempt, attr) for wire, attr in _ATTEMPT_FIELDS},
        "effectClasses": list(getattr(attempt, "effect_classes")),
    }


def require_legacy_resume_identity(record: object, *, kind: Literal["intent", "binding"]) -> None:
    """Validate the shared v1 fields used by both current wire versions."""
    identifiers: tuple[str, ...]
    digests: tuple[str, ...]
    if kind == "intent":
        label, leaf_label = "activation attempt", "original leaf"
        identifiers = ("attempt_id", "request_id", "session_id")
        digests = ("ancestry_digest", "plan_fingerprint", "epoch_fingerprint", "subject_digest")
    else:
        label, leaf_label = "RuntimeBinding", "original leaf id"
        identifiers = ("attempt_id", "input_id", "record_id", "session_id")
        digests = (
            "ancestry_digest", "subject_digest", "planned_fingerprint",
            "actual_fingerprint", "payload_digest",
        )
    for name in identifiers:
        if not is_resume_identifier(getattr(record, name)):
            raise ValueError(f"{label} {name} is invalid")
    leaf = getattr(record, "original_leaf_id")
    if leaf is not None and not is_resume_identifier(leaf):
        raise ValueError(f"{label} {leaf_label} is invalid")
    for name in digests:
        if not is_resume_digest(getattr(record, name)):
            raise ValueError(f"{label} {name} is invalid")
    if kind == "intent" and not valid_resume_effect_codes(getattr(record, "effect_classes")):
        raise ValueError("activation attempt effect classes are invalid")


def require_resume_binding_fields(
    binding: object, *, origin_type: type[_ResumeCompositionOrigin],
) -> None:
    """Validate the shared fields that are present in both Binding schemas."""
    require_legacy_resume_identity(binding, kind="binding")
    origin = getattr(binding, "origin_composition")
    if origin is not None:
        if not isinstance(origin, origin_type):
            raise TypeError("RuntimeBinding origin composition is invalid")
        if not is_resume_identifier(origin.set_id):
            raise ValueError("RuntimeBinding origin composition set is invalid")
        if not is_resume_digest(origin.plan_fingerprint):
            raise ValueError("RuntimeBinding origin plan fingerprint is invalid")
    difference_codes = getattr(binding, "difference_codes")
    if type(difference_codes) is not tuple or len(difference_codes) > 16:
        raise ValueError("RuntimeBinding difference codes exceed the limit")
    if difference_codes != tuple(sorted(set(difference_codes))):
        raise ValueError("RuntimeBinding difference codes must be sorted and unique")
    if not all(is_resume_effect_code(code) for code in difference_codes):
        raise ValueError("RuntimeBinding difference codes must be redacted identifiers")


def _require_wire_size(data: bytes, maximum: int, error: str) -> None:
    if len(data) > maximum:
        raise ValueError(error)


class _LegacyResumeAttemptWire:
    """V1 intent wire behavior for a concrete Product record."""

    __slots__ = ()
    _legacy_attempt_limit: ClassVar[int]

    def __post_init__(self) -> None:
        self._validate_v1_fields()
        self._require_legacy_attempt_size(self.to_data())

    def _validate_v1_fields(self) -> None:
        require_legacy_resume_identity(self, kind="intent")

    def _require_legacy_attempt_size(self, document: dict[str, JSONValue]) -> None:
        _require_wire_size(
            canonical_binding_bytes(document, name="activation attempt"),
            self._legacy_attempt_limit,
            "activation attempt exceeds its byte budget",
        )

    def to_data(self) -> dict[str, JSONValue]:
        return encode_attempt_document(self)


_EffectOwnerT = TypeVar("_EffectOwnerT", bound=_ResumeEffectOwnerFields)


class _VersionedResumeAttemptWire(_LegacyResumeAttemptWire, NativeResumeIntentEffects[_EffectOwnerT]):
    """Validate the common envelope, then freeze and encode native obligations."""

    __slots__ = ()
    _versioned_attempt_limit: ClassVar[int]
    _versioned_attempt_digest_domain: ClassVar[bytes]
    _versioned_attempt_label: ClassVar[str]

    def __post_init__(self) -> None:
        _LegacyResumeAttemptWire._validate_v1_fields(self)
        self._require_legacy_attempt_size(_LegacyResumeAttemptWire.to_data(self))
        self._require_frozen_owners()
        _require_wire_size(
            self._versioned_attempt_bytes(),
            self._versioned_attempt_limit,
            f"{self._versioned_attempt_label} exceeds its 8 KiB byte budget",
        )

    def to_data(self) -> dict[str, JSONValue]:
        document = _LegacyResumeAttemptWire.to_data(self)
        document["version"] = 2
        document["effectOwners"] = [owner.to_data() for owner in self.effect_owners]
        return document

    def _versioned_attempt_bytes(self) -> bytes:
        return canonical_binding_bytes(self.to_data(), name=f"{self._versioned_attempt_label} v2")

    @property
    def digest(self) -> str:
        return sha256(self._versioned_attempt_digest_domain + self._versioned_attempt_bytes()).hexdigest()


_OriginT = TypeVar("_OriginT", bound=_ResumeCompositionOrigin)


class _LegacyRuntimeBindingWire(Generic[_OriginT]):
    """V1 message metadata for a concrete Product record."""

    __slots__ = ()
    _origin_type: type[_OriginT]
    origin_composition: _OriginT | None
    _legacy_binding_key: ClassVar[str]
    _legacy_binding_limit: ClassVar[int]

    def __post_init__(self) -> None:
        self._validate_v1_fields()
        self._require_legacy_binding_size(self._document())

    def _validate_v1_fields(self) -> None:
        require_resume_binding_fields(self, origin_type=self._origin_type)

    def _require_legacy_binding_size(self, document: dict[str, JSONValue]) -> None:
        _require_wire_size(
            canonical_binding_bytes(document),
            self._legacy_binding_limit,
            "RuntimeBinding metadata exceeds its byte budget",
        )

    def _document(self) -> dict[str, JSONValue]:
        return encode_resume_binding_document(self, version=1, origin=self.origin_composition)

    def to_message_metadata(self) -> dict[str, JSONValue]:
        return {self._legacy_binding_key: self._document()}


class _VersionedRuntimeBindingWire(_LegacyRuntimeBindingWire[_OriginT]):
    """Extend the v1 fields with the exact digest of a stored v2 intent."""

    __slots__ = ()
    intent_digest: str
    _versioned_binding_key: ClassVar[str]
    _versioned_binding_limit: ClassVar[int]
    _versioned_binding_label: ClassVar[str]

    def __post_init__(self) -> None:
        _LegacyRuntimeBindingWire._validate_v1_fields(self)
        self._require_legacy_binding_size(_LegacyRuntimeBindingWire._document(self))
        if not is_resume_digest(self.intent_digest):
            raise ValueError("RuntimeBinding v2 requires the exact stored intent digest")
        _require_wire_size(
            canonical_binding_bytes(self._document(), name=self._versioned_binding_label),
            self._versioned_binding_limit,
            "RuntimeBinding v2 exceeds its 8 KiB byte budget",
        )

    def _document(self) -> dict[str, JSONValue]:
        document = _LegacyRuntimeBindingWire._document(self)
        document["version"] = 2
        document["intentDigest"] = self.intent_digest
        return document

    def to_message_metadata(self) -> dict[str, JSONValue]:
        return {self._versioned_binding_key: self._document()}


def _binding_text(document: Mapping[str, object], key: str) -> str:
    value = document[key]
    if type(value) is not str:
        raise ValueError(f"RuntimeBinding {key} is invalid")
    return value


def decode_resume_binding_document(
    raw: Mapping[str, object],
    *,
    construct: Callable[..., _LegacyBindingT],
    construct_origin: Callable[[str, str], object],
) -> _LegacyBindingT:
    """Read the shared fields after the Product selects its historical wire schema."""
    if set(raw) != RESUME_BINDING_FIELDS:
        raise ValueError("RuntimeBinding metadata fields are invalid")
    document = require_json_mapping(dict(raw), name="RuntimeBinding metadata")
    origin = document["originEvidence"]
    if not isinstance(origin, dict):
        raise ValueError("RuntimeBinding origin evidence is invalid")
    if origin == {"kind": "legacy_unknown"}:
        provenance = None
    elif set(origin) == {"kind", "setId", "planFingerprint"} and origin.get("kind") == "composition":
        provenance = construct_origin(
            _binding_text(origin, "setId"), _binding_text(origin, "planFingerprint")
        )
    else:
        raise ValueError("RuntimeBinding origin evidence is invalid")
    differences = document["differenceCodes"]
    if not isinstance(differences, list) or any(
        type(value) is not str for value in differences
    ):
        raise ValueError("RuntimeBinding difference codes are invalid")
    return construct(
        **{
            attr: None if wire == "originalLeafId" and document[wire] is None
            else _binding_text(document, wire)
            for wire, attr in _BINDING_ID_FIELDS
        },
        origin_composition=provenance,
        **{attr: _binding_text(document, wire) for wire, attr in _BINDING_DIGEST_FIELDS},
        difference_codes=tuple(differences),
    )


def inspect_legacy_resume_binding(
    metadata: Mapping[str, object],
    *,
    metadata_prefix: str,
    metadata_key: str,
    version: int,
    observe: Callable[..., _ResultT],
    decode: Callable[[Mapping[str, object]], _LegacyBindingT],
) -> _ResultT:
    """Read one known legacy envelope while preserving unknown future facts."""
    if any(key.startswith(metadata_prefix) and key != metadata_key for key in metadata):
        return observe("unknown_version")
    if metadata_key not in metadata:
        return observe("absent")
    raw = metadata[metadata_key]
    if not isinstance(raw, Mapping):
        raise ValueError("RuntimeBinding metadata is malformed")
    observed_version = raw.get("version")
    if type(observed_version) is int and observed_version > version:
        return observe("unknown_version")
    if type(observed_version) is not int or observed_version != version:
        raise ValueError("RuntimeBinding metadata version is invalid")
    return observe("known", decode(raw))


def decode_versioned_resume_binding(
    metadata: Mapping[str, object],
    *,
    metadata_prefix: str,
    metadata_key: str,
    decode_legacy: Callable[[Mapping[str, object]], _LegacyBindingT],
    construct: Callable[..., _BindingT],
) -> _BindingT:
    """Require an exact v2 envelope, then validate its common fields as v1."""
    reserved = {key for key in metadata if key.startswith(metadata_prefix)}
    if reserved != {metadata_key}:
        raise ValueError("RuntimeBinding v2 requires one explicit metadata version")
    raw = metadata[metadata_key]
    if not isinstance(raw, Mapping) or set(raw) != RESUME_BINDING_FIELDS | {"intentDigest"}:
        raise ValueError("RuntimeBinding v2 fields are invalid")
    if type(raw.get("version")) is not int or raw["version"] != 2:
        raise ValueError("RuntimeBinding v2 version is unsupported")
    common = {key: value for key, value in raw.items() if key != "intentDigest"}
    common["version"] = 1
    base = decode_legacy(common)
    digest = raw["intentDigest"]
    if type(digest) is not str:
        raise ValueError("RuntimeBinding v2 intent digest is invalid")
    return construct(
        **{member.name: getattr(base, member.name) for member in fields(cast(Any, base))},
        intent_digest=digest,
    )


def require_legacy_resume_user_payload(
    record: AgentTranscriptRecord, *, error: str = "RuntimeBinding requires an agent UserMessage record"
) -> UserMessage:
    payload = record.payload
    if record.kind != AGENT_MESSAGE_KIND or not isinstance(payload, UserMessage):
        raise ValueError(error)
    return payload


def require_versioned_resume_user_payload(record: AgentTranscriptRecord) -> UserMessage:
    if record.kind != AGENT_MESSAGE_KIND or type(record.payload) is not UserMessage:
        raise ValueError("RuntimeBinding v2 requires one ordinary UserMessage record")
    return record.payload


def require_resume_binding(
    record: AgentTranscriptRecord,
    binding: _RuntimeBinding,
    *,
    payload: UserMessage,
    expected_session_id: str,
    digest: Callable[[UserMessage], str],
    expected_parent_id: str | None = None,
    identity_error: str = "RuntimeBinding record or Session identity differs",
    payload_error: str = "RuntimeBinding payload digest differs from the message",
) -> None:
    if (
        binding.record_id != record.record_id
        or binding.session_id != expected_session_id
        or (expected_parent_id is not None and record.parent_id != expected_parent_id)
    ):
        raise ValueError(identity_error)
    if binding.payload_digest != digest(payload):
        raise ValueError(payload_error)


@dataclass(frozen=True, slots=True)
class _LegacyResumeInputRecords(Generic[_LegacyBindingT]):
    """Write and strictly re-read a first input with historical V1 metadata."""

    binding_type: type[_LegacyBindingT]
    inspect_binding: Callable[[Mapping[str, object]], _LegacyBindingObservation[_LegacyBindingT]]
    digest: Callable[[UserMessage], str]
    binding_type_error: str

    def validate(self, record: AgentTranscriptRecord, *, expected_session_id: str) -> _LegacyBindingT:
        payload = require_legacy_resume_user_payload(record)
        observation = self.inspect_binding(record.metadata)
        binding = observation.binding
        if observation.status != "known" or binding is None:
            raise ValueError("RuntimeBinding metadata is absent or unsupported")
        require_resume_binding(
            record, binding, payload=payload, expected_session_id=expected_session_id, digest=self.digest,
        )
        return binding

    def prepare(
        self, binding: _LegacyBindingT, message: UserMessage, *, commit_parent_id: str | None,
        created_at: datetime, resource_metadata: Mapping[str, JSONValue] | None = None,
    ) -> AgentTranscriptRecord:
        if not isinstance(binding, self.binding_type):
            raise TypeError(self.binding_type_error)
        return make_resume_user_record(
            message, binding, parent_id=commit_parent_id, created_at=created_at,
            resource_metadata=resource_metadata, digest=self.digest,
            evidence_name="Resume resource evidence metadata",
            metadata_conflict="Resume metadata key conflict",
            payload_error="RuntimeBinding payload digest does not match the message",
            validate=lambda record: self.validate(record, expected_session_id=binding.session_id),
        )


_VersionedBindingT = TypeVar("_VersionedBindingT", bound=_VersionedResumeBinding)


@dataclass(frozen=True, slots=True)
class _VersionedResumeInputRecords(Generic[_VersionedBindingT, _IntentT]):
    """Write and re-read the first message against its exact persisted intent."""

    binding_type: type[_VersionedBindingT]
    intent_type: type[_IntentT]
    metadata_prefix: str
    decode: Callable[[Mapping[str, object]], _VersionedBindingT]
    digest: Callable[[UserMessage], str]

    def require_intent(self, binding: _VersionedBindingT, intent: _IntentT) -> None:
        require_versioned_resume_intent(
            binding, intent, binding_type=self.binding_type, intent_type=self.intent_type,
        )

    def require_decoded(
        self, record: AgentTranscriptRecord, binding: _VersionedBindingT,
        *, payload: UserMessage, intent: _IntentT,
    ) -> None:
        self.require_intent(binding, intent)
        require_resume_binding(
            record, binding, payload=payload, expected_session_id=intent.session_id,
            expected_parent_id=intent.attempt_id, digest=self.digest,
            identity_error="RuntimeBinding v2 stored record identity or parent differs",
            payload_error="RuntimeBinding v2 stored user payload differs",
        )

    def validate(self, record: AgentTranscriptRecord, *, intent: _IntentT) -> _VersionedBindingT:
        payload = require_versioned_resume_user_payload(record)
        binding = self.decode(record.metadata)
        self.require_decoded(record, binding, payload=payload, intent=intent)
        return binding

    def prepare(
        self, binding: _VersionedBindingT, message: UserMessage, *, intent: _IntentT,
        created_at: datetime, resource_metadata: Mapping[str, JSONValue] | None = None,
    ) -> AgentTranscriptRecord:
        self.require_intent(binding, intent)
        return make_resume_user_record(
            freeze_user_message(message), binding, parent_id=intent.attempt_id,
            created_at=created_at, resource_metadata=resource_metadata,
            reserved_prefix=self.metadata_prefix, digest=self.digest,
            evidence_name="Resume v2 resource evidence",
            metadata_conflict="Resume resource metadata conflicts with Binding version",
            payload_error="RuntimeBinding v2 payload digest differs from the user message",
            validate=partial(self.validate, intent=intent),
        )


def read_legacy_runtime_binding(
    record: AgentTranscriptRecord,
    *,
    inspect_binding: Callable[[Mapping[str, object]], _LegacyBindingObservation[_LegacyBindingT]],
    digest: Callable[[UserMessage], str],
    payload_error: str = "RuntimeBinding requires an agent UserMessage record",
    missing_error: str | None = "RuntimeBinding known schema has no binding",
) -> _LegacyBindingT | Literal["unknown_version"] | None:
    observation = inspect_binding(record.metadata)
    if observation.status == "absent":
        return None
    payload = require_legacy_resume_user_payload(record, error=payload_error)
    if observation.status == "unknown_version":
        return "unknown_version"
    binding = observation.binding
    if binding is None:
        if missing_error is not None:
            raise ValueError(missing_error)
        return None
    require_resume_binding(
        record, binding, payload=payload, expected_session_id=binding.session_id, digest=digest,
    )
    return binding


def read_legacy_attempt_binding(
    record: AgentTranscriptRecord,
    pending: Mapping[str, _IntentT],
    *,
    inspect_binding: Callable[[Mapping[str, object]], _LegacyBindingObservation[_LegacyBindingT]],
    digest: Callable[[UserMessage], str],
    legacy_intent_type: type[_IntentT] | None = None,
    product_label: str = "Product",
) -> _LegacyBindingT | Literal["unknown_version"] | None:
    """Read V1 correspondence under the legacy or versioned history rules."""
    versioned = legacy_intent_type is not None
    binding = read_legacy_runtime_binding(
        record, inspect_binding=inspect_binding, digest=digest,
        payload_error=(
            "RuntimeBinding requires an agent UserMessage record"
            if versioned else "activation Binding requires a user message"
        ),
        missing_error=None if versioned else "activation Binding known schema is missing",
    )
    if binding is None or isinstance(binding, str):
        return binding
    attempt = pending.get(binding.session_id)
    if attempt is not None:
        if versioned and type(attempt) is not legacy_intent_type:
            raise ValueError(f"{product_label} Binding v1 cannot close a v2 intent")
        if record.parent_id != attempt.attempt_id or not matches_intent(
            binding, attempt, check_session=False
        ):
            raise ValueError(
                f"{product_label} Binding v1 does not match its intent"
                if versioned else "activation Binding does not match intent"
            )
    return binding


def project_legacy_runtime_binding(
    records: Iterable[AgentTranscriptRecord],
    *,
    current_session_id: str,
    ancestry_domain: bytes,
    inspect_binding: Callable[
        [Mapping[str, object]], _LegacyBindingObservation[_LegacyBindingT]
    ],
    digest: Callable[[UserMessage], str],
    construct: Callable[..., _ResultT],
) -> _ResultT:
    """Verify all legacy bindings and retain only the current Session's epoch."""
    if not is_resume_identifier(current_session_id):
        raise ValueError("RuntimeBinding current Session id is invalid")
    ancestry = SelectedAncestry(ancestry_domain)
    status: Literal["none", "bound", "unknown_version"] = "none"
    selected_binding: _LegacyBindingT | None = None
    selected_record_id: str | None = None
    for record in records:
        ancestry.require_next(
            record, error="RuntimeBinding projection requires a complete parent-linked path"
        )
        ancestry.advance(record, canonical_binding_bytes)
        binding = read_legacy_runtime_binding(record, inspect_binding=inspect_binding, digest=digest)
        if binding is None:
            continue
        if isinstance(binding, str):
            status, selected_binding, selected_record_id = "unknown_version", None, record.record_id
            continue
        if binding.session_id == current_session_id and status != "unknown_version":
            status, selected_binding, selected_record_id = "bound", binding, record.record_id
    return construct(
        status, ancestry.hexdigest(), binding=selected_binding, record_id=selected_record_id
    )


class _ResumeAttemptDocument(Protocol):
    @property
    def attempt_id(self) -> str: ...
    @property
    def original_leaf_id(self) -> str | None: ...

    def to_data(self) -> dict[str, JSONValue]: ...


_StoredIntentCo = TypeVar("_StoredIntentCo", bound="_ResumeIntentRead", covariant=True)


@dataclass(frozen=True, slots=True)
class _ResumeAttemptRecords(Generic[_StoredIntentCo]):
    """Own the stored intent format used by both the Writer and history reader."""

    intent_type: type[_StoredIntentCo]
    extension_type: str
    type_error: str
    decode_owner: Callable[[object], object] | None = None
    label: str = "Resume"

    def prepare(self, attempt: object, *, created_at: datetime) -> AgentTranscriptRecord:
        legacy = self.decode_owner is None
        admitted = isinstance(attempt, self.intent_type) if legacy else type(attempt) is self.intent_type
        if not admitted:
            raise TypeError(self.type_error)
        document = cast(_ResumeAttemptDocument, attempt)
        data = document.to_data()
        record = make_resume_record(
            EXTENSION_DATA_KIND, ExtensionData(self.extension_type, data),
            record_id=document.attempt_id, parent_id=document.original_leaf_id, created_at=created_at,
        )
        if legacy:
            self.validate(record)
        return record

    def validate(self, record: AgentTranscriptRecord) -> _StoredIntentCo:
        decode_owner = self.decode_owner
        version = 1 if decode_owner is None else 2
        intent_label = "activation attempt" if version == 1 else f"{self.label} v2 intent"
        payload = record.payload
        if record.kind != EXTENSION_DATA_KIND or not isinstance(payload, ExtensionData):
            if version == 1:
                raise ValueError("activation attempt requires an extension data record")
            raise ValueError(f"{intent_label} requires the exact extension record")
        if version == 2 and (type(payload) is not ExtensionData or payload.extension_type != self.extension_type):
            raise ValueError(f"{intent_label} requires the exact extension record")
        if payload.extension_type != self.extension_type:
            raise ValueError("activation attempt extension type is invalid")
        raw = payload.data
        fields = ACTIVATION_ATTEMPT_FIELDS if version == 1 else ACTIVATION_ATTEMPT_FIELDS | {"effectOwners"}
        if not isinstance(raw, dict) or (version == 2 and type(raw) is not dict) or set(raw) != fields:
            raise ValueError(f"{intent_label} fields are invalid")
        data = require_json_mapping(raw, name="activation attempt") if version == 1 else raw
        if type(data["version"]) is not int or data["version"] != version:
            raise ValueError(f"{intent_label} version is invalid")
        effects = data["effectClasses"]
        construct: Callable[..., _StoredIntentCo] = self.intent_type
        if decode_owner is None:
            if not isinstance(effects, list):
                raise ValueError("activation attempt effect classes are invalid")
            identity_error = "activation attempt record identity or parent differs"
        else:
            owners = data["effectOwners"]
            if type(owners) is not list or type(effects) is not list:
                raise ValueError(f"{intent_label} lists are invalid")
            construct = partial(construct, effect_owners=tuple(map(decode_owner, owners)))
            identity_error = f"{self.label} v2 record identity or parent differs"
        attempt = construct(
            **{attr: data[wire] for wire, attr in _ATTEMPT_FIELDS},
            effect_classes=tuple(effects),
        )
        if (
            record.record_id != attempt.attempt_id
            or record.parent_id != attempt.original_leaf_id
        ):
            raise ValueError(identity_error)
        return attempt


class _ActivationHistory(NamedTuple, Generic[_IntentT, _BindingT]):
    status: Literal["none", "pending", "unknown_version"]
    attempt: _IntentT | None
    ancestry_digest: str
    binding: _BindingT | None
    binding_record_id: str | None


def scan_activation_history(
    records: Iterable[AgentTranscriptRecord],
    *,
    current_session_id: str,
    ancestry: SelectedAncestry,
    encode: Callable[[object], bytes],
    attempt_prefix: str,
    attempt_readers: Mapping[str, Callable[[AgentTranscriptRecord], _IntentT]],
    read_binding: Callable[
        [AgentTranscriptRecord, Mapping[str, _IntentT]],
        _BindingT | Literal["unknown_version"] | None,
    ],
    path_error: str,
    ancestry_error: str,
    duplicate_error: str,
    track_other_sessions: bool = True,
    input_id: str | None = None,
) -> Generator[AgentTranscriptRecord | None, None, _ActivationHistory[_IntentT, _BindingT]]:
    """Observe the complete selected path through the Product's historical codecs."""
    pending: dict[str, _IntentT] = {}
    unknown = False
    selected_binding: _BindingT | None = None
    selected_record_id: str | None = None
    for record in records:
        ancestry.require_next(record, error=path_error)
        payload = record.payload
        if isinstance(payload, ExtensionData) and payload.extension_type.startswith(attempt_prefix):
            reader = attempt_readers.get(payload.extension_type)
            if reader is None:
                unknown = True
            else:
                attempt = reader(record)
                if attempt.ancestry_digest != ancestry.hexdigest():
                    raise ValueError(ancestry_error)
                if track_other_sessions or attempt.session_id == current_session_id:
                    if attempt.session_id in pending:
                        raise ValueError(duplicate_error)
                    pending[attempt.session_id] = attempt
        binding = read_binding(record, pending)
        match = None
        if isinstance(binding, str):
            unknown = True
        elif binding is not None:
            pending.pop(binding.session_id, None)
            if binding.session_id == current_session_id and not unknown:
                selected_binding = binding
                selected_record_id = record.record_id
                if binding.input_id == input_id:
                    match = record
        ancestry.advance(record, encode)
        yield match
    current = pending.get(current_session_id)
    if unknown:
        return _ActivationHistory(
            "unknown_version", None, ancestry.hexdigest(), None, selected_record_id
        )
    return _ActivationHistory(
        "pending" if current is not None else "none",
        current, ancestry.hexdigest(), selected_binding, selected_record_id,
    )


def project_legacy_activation_attempt(
    records: Iterable[AgentTranscriptRecord],
    *,
    current_session_id: str,
    ancestry_domain: bytes,
    attempt_prefix: str,
    legacy_attempts: _ResumeAttemptRecords[_IntentT],
    inspect_binding: Callable[[Mapping[str, object]], _LegacyBindingObservation[_LegacyBindingT]],
    digest: Callable[[UserMessage], str],
    construct: Callable[..., _ResultT],
) -> _ResultT:
    """Scan the selected path through the legacy attempt and Binding readers."""
    if not is_resume_identifier(current_session_id):
        raise ValueError("activation attempt current Session id is invalid")
    result = finish_history_scan(scan_activation_history(
        records,
        current_session_id=current_session_id,
        ancestry=SelectedAncestry(ancestry_domain),
        encode=partial(canonical_binding_bytes, name="activation attempt"),
        attempt_prefix=attempt_prefix,
        attempt_readers={legacy_attempts.extension_type: legacy_attempts.validate},
        read_binding=partial(read_legacy_attempt_binding, inspect_binding=inspect_binding, digest=digest),
        path_error="activation attempt projection requires a complete path",
        ancestry_error="activation attempt ancestry does not match history",
        duplicate_error="activation attempt precedes unresolved intent",
        track_other_sessions=False,
    ))
    attempt = result.attempt
    return construct(
        result.status, attempt=attempt, record_id=None if attempt is None else attempt.attempt_id,
    )


@dataclass(frozen=True, slots=True)
class _ResumeRecordCodec(Generic[_IntentT, _LegacyBindingT, _ProjectionT]):
    """Select exact intent and Binding versions for first input and history."""

    product_label: str
    legacy_attempts: _ResumeAttemptRecords[_IntentT]
    versioned_attempts: _ResumeAttemptRecords[_IntentT]
    intent_extension_prefix: str
    legacy_binding_type: type[_LegacyBindingT]
    versioned_binding_type: type[_LegacyBindingT]
    binding_key_prefix: str
    legacy_binding_key: str
    versioned_binding_key: str
    inspect_legacy_binding: Callable[[Mapping[str, object]], _LegacyBindingObservation[_LegacyBindingT]]
    decode_versioned_binding: Callable[[Mapping[str, object]], _LegacyBindingT]
    prepare_legacy_input: Callable[..., AgentTranscriptRecord]
    prepare_versioned_input: Callable[..., AgentTranscriptRecord]
    payload_digest: Callable[[UserMessage], str]
    verify_versioned_binding: Callable[..., None]
    ancestry_domain: bytes
    encode_history: Callable[[object], bytes]
    make_projection: Callable[..., _ProjectionT]

    def is_neutral_record(self, record: AgentTranscriptRecord) -> bool:
        """Only native envelopes without intent or Binding markers may extend a proof."""
        if type(record) is not ConversationRecord:
            return False
        payload = record.payload
        if isinstance(payload, ExtensionData) and (
            type(payload) is not ExtensionData
            or payload.extension_type.startswith(self.intent_extension_prefix)
        ):
            return False
        return not any(key.startswith(self.binding_key_prefix) for key in record.metadata)

    def validate_attempt(self, record: AgentTranscriptRecord) -> _IntentT:
        if getattr(record.payload, "extension_type", None) == self.versioned_attempts.extension_type:
            return self.versioned_attempts.validate(record)
        return self.legacy_attempts.validate(record)

    def input_binding_identity(
        self, metadata: Mapping[str, JSONValue]
    ) -> tuple[str, str] | None:
        binding = self.inspect_legacy_binding(metadata).binding
        if binding is None and self.versioned_binding_key in metadata:
            binding = self.decode_versioned_binding(metadata)
        return None if binding is None else (binding.session_id, binding.input_id)

    def writer_for(self, attempt: object) -> _ResumeAttemptRecords[_IntentT] | None:
        """Return the exact writer admitted for both live startup and record creation."""
        if type(attempt) is self.versioned_attempts.intent_type:
            return self.versioned_attempts
        if type(attempt) is self.legacy_attempts.intent_type:
            return self.legacy_attempts
        return None

    def prepare_attempt(
        self, attempt: _IntentT, *, created_at: datetime
    ) -> AgentTranscriptRecord:
        writer = self.writer_for(attempt)
        if writer is None:
            raise TypeError(f"{self.product_label} Resume requires an exact supported intent version")
        return writer.prepare(attempt, created_at=created_at)

    def bind_first_input(
        self,
        attempt: _IntentT,
        persisted: UserMessage,
        *,
        record_id: str,
        comparison: _ResumeCompositionFacts,
    ) -> _LegacyBindingT:
        """Bind the persisted input bytes to the same intent used by the Writer."""
        payload_digest = self.payload_digest(persisted)
        construct: Callable[..., _LegacyBindingT] = self.legacy_binding_type
        if type(attempt) is self.versioned_attempts.intent_type:
            construct = partial(
                cast(Callable[..., _LegacyBindingT], self.versioned_binding_type),
                intent_digest=cast(_VersionedResumeIntent, attempt).digest,
            )
        return construct(
            attempt_id=attempt.attempt_id,
            input_id=attempt.request_id,
            record_id=record_id,
            session_id=attempt.session_id,
            original_leaf_id=attempt.original_leaf_id,
            ancestry_digest=attempt.ancestry_digest,
            subject_digest=attempt.subject_digest,
            origin_composition=comparison.origin,
            planned_fingerprint=attempt.plan_fingerprint,
            actual_fingerprint=attempt.epoch_fingerprint,
            payload_digest=payload_digest,
            difference_codes=comparison.difference_codes,
        )

    def prepare_first_input_record(
        self,
        pending: _ResumePendingInput[_IntentT, _LegacyBindingT],
        persisted: UserMessage,
        *,
        read_session_id: Callable[[], str],
        resource_metadata: dict[str, JSONValue],
    ) -> AgentTranscriptRecord:
        binding = pending.prepare_binding(persisted)
        if type(binding) not in {self.legacy_binding_type, self.versioned_binding_type}:
            raise TypeError(f"{self.product_label} Resume activation returned an invalid binding")
        if binding.session_id != read_session_id() or not matches_intent(
            binding, pending.attempt, check_session=False
        ):
            raise ValueError(f"{self.product_label} Resume binding differs from selected history")
        if type(binding) is self.versioned_binding_type:
            if type(pending.attempt) is not self.versioned_attempts.intent_type:
                raise ValueError("RuntimeBinding v2 requires its v2 intent")
            return self.prepare_versioned_input(
                binding,
                persisted,
                intent=pending.attempt,
                created_at=pending.created_at,
                resource_metadata=resource_metadata,
            )
        if type(pending.attempt) is not self.legacy_attempts.intent_type:
            raise ValueError("RuntimeBinding v1 cannot close a v2 intent")
        return self.prepare_legacy_input(
            binding,
            persisted,
            commit_parent_id=pending.commit_parent_id,
            created_at=pending.created_at,
            resource_metadata=resource_metadata,
        )

    def _read_historical_binding(
        self, record: AgentTranscriptRecord, pending: Mapping[str, _IntentT]
    ) -> _LegacyBindingT | Literal["unknown_version"] | None:
        reserved = {key for key in record.metadata if key.startswith(self.binding_key_prefix)}
        if not reserved:
            return None
        require_legacy_resume_user_payload(
            record, error=f"{self.product_label} RuntimeBinding requires a UserMessage record"
        )
        if reserved == {self.versioned_binding_key}:
            raw = record.metadata[self.versioned_binding_key]
            version = raw.get("version") if isinstance(raw, Mapping) else None
            if type(version) is int and version > 2:
                return "unknown_version"
            binding = self.decode_versioned_binding(record.metadata)
            attempt = pending.get(binding.session_id)
            if type(attempt) is not self.versioned_attempts.intent_type:
                raise ValueError(f"{self.product_label} Binding v2 lacks its exact persisted v2 intent")
            self.verify_versioned_binding(
                record, binding, payload=require_versioned_resume_user_payload(record),
                intent=attempt,
            )
            return binding
        if reserved != {self.legacy_binding_key}:
            return "unknown_version"
        return read_legacy_attempt_binding(
            record, pending, inspect_binding=self.inspect_legacy_binding, digest=self.payload_digest,
            legacy_intent_type=self.legacy_attempts.intent_type, product_label=self.product_label,
        )

    def project(
        self, records: Iterable[AgentTranscriptRecord], *, current_session_id: str,
    ) -> _ProjectionT:
        return finish_history_scan(
            self._project_history_steps(records, current_session_id=current_session_id)
        )

    async def project_async(
        self, records: Iterable[AgentTranscriptRecord], *, current_session_id: str,
    ) -> _ProjectionT:
        return await _finish_cooperative_scan(
            self._project_history_steps(records, current_session_id=current_session_id)
        )

    def find_input_records(
        self, records: Iterable[AgentTranscriptRecord], *, current_session_id: str, input_id: str,
    ) -> list[AgentTranscriptRecord] | None:
        steps = self._project_history_steps(
            records, current_session_id=current_session_id, input_id=input_id
        )
        matches: list[AgentTranscriptRecord] = []
        history = finish_history_scan(steps, matches)
        # A later unknown version invalidates even an earlier known input.
        return None if history.status == "unknown_version" else matches

    def observe_legacy_model_outcome(
        self, history: _ResumeOutcomeHistory, query: _ResumeInputQuery, *,
        history_type: type[_ResumeOutcomeHistory], query_type: type[_ResumeInputQuery],
        product_id: str, digest: Callable[[AgentTranscriptRecord], str],
        observation: Callable[[str, str | None, str | None, tuple[str, ...], ResumeModelOutcomeStatus], _ResultT],
    ) -> _ResultT:
        """Correlate the exact V1 input and its first main invocation on the same path."""
        if type(history) is not history_type or type(query) is not query_type:
            raise TypeError(f"invalid {self.product_label} Resume outcome observation input")
        if (
            len(history.records) > _MAX_RESUME_OBSERVATION_RECORDS
            or history.binding_status in ("invalid", "unknown_version")
        ):
            return observation(query.input_id, None, None, (), "unknown")
        path = history.selected_records
        session_id = history.header_preview.header.conversation_id
        input_id = query.input_id
        selected = find_legacy_bound_input(
            path, current_session_id=session_id, input_id=input_id, expected_digest=query.record_digest,
            digest=digest, inspect_binding=self.inspect_legacy_binding, payload_digest=self.payload_digest,
        )
        if isinstance(selected, str):
            return observation(input_id, None, None, (), selected)
        index, record = selected
        invocation = find_initial_model_invocation(path, index=index, session_id=session_id, product_id=product_id)
        if invocation is None or invocation == "conflict":
            return observation(input_id, record.record_id, None, (), "unknown" if invocation is None else "conflict")
        return observation(
            input_id, record.record_id, invocation.invocation_id,
            invocation.model_input_snapshot_ids, _OBSERVED_STATUS[invocation.state],
        )

    def _project_history_steps(
        self,
        records: Iterable[AgentTranscriptRecord],
        *,
        current_session_id: str,
        input_id: str | None = None,
    ) -> Generator[AgentTranscriptRecord | None, None, _ProjectionT]:
        label = self.product_label
        if not is_resume_identifier(current_session_id):
            raise ValueError(f"{label} activation projection Session id is invalid")
        history = yield from scan_activation_history(
            records,
            current_session_id=current_session_id,
            ancestry=SelectedAncestry(self.ancestry_domain),
            encode=self.encode_history,
            attempt_prefix=self.intent_extension_prefix,
            attempt_readers={
                self.legacy_attempts.extension_type: self.legacy_attempts.validate,
                self.versioned_attempts.extension_type: self.versioned_attempts.validate,
            },
            read_binding=self._read_historical_binding,
            path_error=f"{label} activation projection requires a complete selected path",
            ancestry_error=f"{label} activation intent ancestry differs",
            duplicate_error=f"{label} activation intent precedes unresolved intent",
            input_id=input_id,
        )
        binding_status: Literal["none", "bound", "unknown_version"] = (
            "unknown_version" if history.status == "unknown_version"
            else "bound" if history.binding is not None
            else "none"
        )
        attempt = history.attempt
        return self.make_projection(
            history.status, attempt, None if attempt is None else attempt.attempt_id,
            history.ancestry_digest, binding_status, history.binding, history.binding_record_id,
        )


def finish_history_scan(
    steps: Generator[AgentTranscriptRecord | None, None, _ResultT],
    matches: list[AgentTranscriptRecord] | None = None,
) -> _ResultT:
    while True:
        try:
            match = next(steps)
        except StopIteration as complete:
            return complete.value
        if matches is not None and match is not None:
            matches.append(match)


def select_input_record(
    candidates: Sequence[AgentTranscriptRecord],
    *,
    expected_digest: str,
    digest: Callable[[AgentTranscriptRecord], str],
    duplicate: Literal["unknown", "conflict"] = "conflict",
) -> AgentTranscriptRecord | Literal["unknown", "conflict"]:
    """Require one candidate and the exact bytes fixed for that input."""
    if not candidates:
        return "unknown"
    if len(candidates) != 1:
        return duplicate
    record = candidates[0]
    return record if digest(record) == expected_digest else "conflict"


def find_legacy_bound_input(
    records: Iterable[AgentTranscriptRecord],
    *,
    current_session_id: str,
    input_id: str,
    expected_digest: str,
    digest: Callable[[AgentTranscriptRecord], str],
    inspect_binding: Callable[[Mapping[str, object]], _LegacyBindingObservation[_LegacyBindingT]],
    payload_digest: Callable[[UserMessage], str],
) -> tuple[int, AgentTranscriptRecord] | Literal["unknown", "conflict"]:
    """Find a verified V1 input and its position in the selected path."""
    matches: list[AgentTranscriptRecord] = []
    first_index = 0
    try:
        for index, record in enumerate(records):
            binding = inspect_binding(record.metadata).binding
            if binding is None or binding.session_id != current_session_id or binding.input_id != input_id:
                continue
            require_resume_binding(
                record, binding, payload=require_legacy_resume_user_payload(record),
                expected_session_id=current_session_id, digest=payload_digest,
            )
            if not matches:
                first_index = index
            matches.append(record)
    except ValueError:
        return "unknown"
    selected = select_input_record(matches, expected_digest=expected_digest, digest=digest)
    return selected if isinstance(selected, str) else (first_index, selected)
