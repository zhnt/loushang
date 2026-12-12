"""Coding-owned, inert activation attempt fact for a resumed user input.

An attempt records the activation selected by its owner. It is neither
current authority nor evidence that an effect or user input completed.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from functools import partial
from typing import Literal

from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.transcript import _resume_records as _records
from loushang.harness.transcript._coding_resume_binding import (
    _ANCESTRY_DOMAIN,
    coding_user_payload_digest,
    inspect_coding_runtime_binding,
)
from loushang.harness.transcript.types import AgentTranscriptRecord

CODING_ACTIVATION_ATTEMPT_EXTENSION_TYPE = "coding.activation-attempt/v1"
CODING_ACTIVATION_ATTEMPT_MAX_BYTES = 4096

@dataclass(frozen=True, slots=True)
class CodingActivationAttemptV1(_records._LegacyResumeAttemptWire):
    """Bounded historical intent, without approval or effect-settlement meaning."""

    attempt_id: str
    request_id: str
    session_id: str
    original_leaf_id: str | None
    ancestry_digest: str
    plan_fingerprint: str
    epoch_fingerprint: str
    subject_digest: str
    effect_classes: tuple[str, ...] = ()

    _legacy_attempt_limit = CODING_ACTIVATION_ATTEMPT_MAX_BYTES


@dataclass(frozen=True, slots=True)
class CodingActivationAttemptPathProjection:
    """Selected-path attempt state; absence is not a durable lookup receipt."""

    status: Literal["none", "pending", "unknown_version"]
    attempt: CodingActivationAttemptV1 | None = None
    record_id: str | None = None


class CodingResumeRecoveryRequired(RuntimeError):
    """An ordinary writable route reached unresolved historical activation."""

    def __init__(self, reason_code: str) -> None:
        self.reason_code = reason_code
        super().__init__(f"Coding Resume recovery required: {reason_code}")


def require_no_unsettled_coding_activation(
    records: Iterable[AgentTranscriptRecord], *, current_session_id: str,
) -> None:
    """Fence ordinary writes while an activation attempt needs reconciliation."""

    try:
        projection = project_coding_activation_attempt_path(
            records, current_session_id=current_session_id,
        )
    except ValueError as error:
        raise CodingResumeRecoveryRequired("history.activation_invalid") from error
    if projection.status != "none":
        raise CodingResumeRecoveryRequired(f"history.activation_{projection.status}")


def project_coding_activation_attempt_path(
    records: Iterable[AgentTranscriptRecord], *, current_session_id: str,
) -> CodingActivationAttemptPathProjection:
    """Detect an unbound attempt without interpreting it as settled authority.

    The caller supplies a complete selected root-to-leaf path. A source Session
    attempt copied by a fork remains historical origin, not target pending work.
    Any unknown attempt version on the path conservatively blocks planning.
    """

    return _records.project_legacy_activation_attempt(
        records,
        current_session_id=current_session_id,
        ancestry_domain=_ANCESTRY_DOMAIN,
        attempt_prefix="coding.activation-attempt/",
        legacy_attempts=_V1_ATTEMPT_RECORDS,
        inspect_binding=inspect_coding_runtime_binding,
        digest=coding_user_payload_digest,
        construct=CodingActivationAttemptPathProjection,
    )


_V1_ATTEMPT_RECORDS = _records._ResumeAttemptRecords(
    intent_type=CodingActivationAttemptV1, extension_type=CODING_ACTIVATION_ATTEMPT_EXTENSION_TYPE,
    type_error="activation attempt record requires a Coding attempt",
)


def prepare_coding_activation_attempt_record(
    attempt: CodingActivationAttemptV1, *, created_at: datetime,
) -> AgentTranscriptRecord:
    """Build a fixed-ID intent after admission; committing belongs to Transcript."""

    return _V1_ATTEMPT_RECORDS.prepare(attempt, created_at=created_at)


def validate_coding_activation_attempt_record(
    record: AgentTranscriptRecord,
) -> CodingActivationAttemptV1:
    """Decode an exact v1 selected-path fact; reject unknown or malformed intent."""

    return _V1_ATTEMPT_RECORDS.validate(record)


_encoded = partial(_records.canonical_binding_bytes, name="activation attempt")


__all__ = [
    "CODING_ACTIVATION_ATTEMPT_EXTENSION_TYPE",
    "CODING_ACTIVATION_ATTEMPT_MAX_BYTES",
    "CodingActivationAttemptPathProjection",
    "CodingActivationAttemptV1",
    "CodingResumeRecoveryRequired",
    "prepare_coding_activation_attempt_record",
    "project_coding_activation_attempt_path",
    "require_no_unsettled_coding_activation",
    "validate_coding_activation_attempt_record",
]


# Keep stored type identities and the published SDK pickle paths.
_legacy_seen: set[int] = set()
for _value in (
    CodingActivationAttemptV1,
    CodingActivationAttemptPathProjection,
    CodingResumeRecoveryRequired,
    require_no_unsettled_coding_activation,
    project_coding_activation_attempt_path,
    prepare_coding_activation_attempt_record,
    validate_coding_activation_attempt_record,
):
    _restore_identity(_value, __name__, "loushang.coding.resume_activation_attempt", _legacy_seen)
