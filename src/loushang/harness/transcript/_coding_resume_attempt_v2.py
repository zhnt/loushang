"""Explicit Coding v2 intent facts; no admission or effect-settlement authority."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from loushang.harness.resume_effects import (
    NativeResumeIntentEffects,
    ResumeEffectParentContextV1,
    _ResumeEffectOwnerFields,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.transcript import _resume_records as _records
from loushang.harness.transcript._coding_resume_attempt import CodingActivationAttemptV1
from loushang.harness.transcript.types import AgentTranscriptRecord

CODING_ACTIVATION_ATTEMPT_V2_EXTENSION_TYPE = "coding.activation-attempt/v2"
CODING_ACTIVATION_ATTEMPT_V2_MAX_BYTES = 8192


@dataclass(frozen=True, slots=True)
class CodingResumeEffectOwnerV1(_ResumeEffectOwnerFields):
    """Frozen lookup obligations, validated again by the selected original owner."""

    owner_id: str
    scope_digest: str
    contract_digest: str
    phases: tuple[str, ...]
    effect_classes: tuple[str, ...] = ()
    _effect_owner_label = "Coding Resume"


@dataclass(frozen=True, slots=True)
class CodingActivationAttemptV2(
    _records._VersionedResumeAttemptWire[CodingResumeEffectOwnerV1],
    CodingActivationAttemptV1,
):
    _effect_owner_type = CodingResumeEffectOwnerV1
    _effect_product_id = "coding"

    effect_owners: tuple[CodingResumeEffectOwnerV1, ...] = ()

    _versioned_attempt_limit = CODING_ACTIVATION_ATTEMPT_V2_MAX_BYTES
    _versioned_attempt_label = "Coding Resume intent"
    _versioned_attempt_digest_domain = b"loushang.coding.activation-attempt/v2\0"

    def parent_context(
        self, owner: CodingResumeEffectOwnerV1
    ) -> ResumeEffectParentContextV1:
        return NativeResumeIntentEffects.parent_context(self, owner)


_V2_ATTEMPT_RECORDS = _records._ResumeAttemptRecords(
    intent_type=CodingActivationAttemptV2, extension_type=CODING_ACTIVATION_ATTEMPT_V2_EXTENSION_TYPE,
    type_error="Coding Resume v2 record requires an exact v2 intent",
    decode_owner=CodingResumeEffectOwnerV1.from_data, label="Coding Resume",
)


def prepare_coding_activation_attempt_v2_record(
    attempt: CodingActivationAttemptV2,
    *,
    created_at: datetime,
) -> AgentTranscriptRecord:
    return _V2_ATTEMPT_RECORDS.prepare(attempt, created_at=created_at)


def validate_coding_activation_attempt_v2_record(
    record: AgentTranscriptRecord,
) -> CodingActivationAttemptV2:
    return _V2_ATTEMPT_RECORDS.validate(record)


# Keep stored type identities and the published SDK pickle paths.
_legacy_seen: set[int] = set()
for _value in (
    CodingResumeEffectOwnerV1,
    CodingActivationAttemptV2,
    prepare_coding_activation_attempt_v2_record,
    validate_coding_activation_attempt_v2_record,
):
    _restore_identity(_value, __name__, "loushang.coding.resume_activation_attempt_v2", _legacy_seen)
