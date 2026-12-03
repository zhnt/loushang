"""Explicit Coding v2 intent facts; no admission or effect-settlement authority."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime
from functools import partial

from loushang.coding.resume.activation_attempt import (
    CodingActivationAttemptV1,
    _require_v1_budget,
)
from loushang.foundation.json import JSONValue
from loushang.harness.resume_effects import (
    NativeResumeIntentEffects,
    ResumeEffectParentContextV1,
    _ResumeEffectOwnerFields,
)
from loushang.harness.transcript import _resume_records as _records
from loushang.harness.transcript.types import AgentTranscriptRecord

CODING_ACTIVATION_ATTEMPT_V2_EXTENSION_TYPE = "coding.activation-attempt/v2"
CODING_ACTIVATION_ATTEMPT_V2_MAX_BYTES = 8192


_bytes = partial(_records.canonical_binding_bytes, name="Coding Resume intent v2")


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
class CodingActivationAttemptV2(CodingActivationAttemptV1, NativeResumeIntentEffects[CodingResumeEffectOwnerV1]):
    _effect_owner_type = CodingResumeEffectOwnerV1
    _effect_product_id = "coding"

    effect_owners: tuple[CodingResumeEffectOwnerV1, ...] = ()

    def __post_init__(self) -> None:
        CodingActivationAttemptV1._validate_v1_fields(self)
        _require_v1_budget(CodingActivationAttemptV1.to_data(self))
        self._require_frozen_owners()
        if len(_bytes(self.to_data())) > CODING_ACTIVATION_ATTEMPT_V2_MAX_BYTES:
            raise ValueError("Coding Resume intent exceeds its 8 KiB byte budget")

    def to_data(self) -> dict[str, JSONValue]:
        document = CodingActivationAttemptV1.to_data(self)
        document["version"] = 2
        document["effectOwners"] = [owner.to_data() for owner in self.effect_owners]
        return document

    @property
    def digest(self) -> str:
        return hashlib.sha256(
            b"loushang.coding.activation-attempt/v2\0" + _bytes(self.to_data())
        ).hexdigest()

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
