"""Explicit v2 Binding facts for one ordinary UserMessage record.

These checks establish historical correspondence, not current admission or
native effect settlement. Transcript still owns the durable commit.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, fields
from datetime import datetime
from functools import partial

from loushang.ai.types import UserMessage
from loushang.coding.resume.activation_attempt_v2 import CodingActivationAttemptV2
from loushang.coding.resume.binding import (
    CodingRuntimeBindingV1,
    _decode_runtime_binding_fields,
    _require_v1_budget,
    coding_user_payload_digest,
)
from loushang.coding.resume.binding import (
    freeze_coding_user_input as freeze_coding_user_input,
)
from loushang.foundation.json import JSONValue
from loushang.harness.resume_effects import is_resume_digest
from loushang.harness.transcript import _resume_records as _records
from loushang.harness.transcript.types import AgentTranscriptRecord

CODING_RUNTIME_BINDING_V2_METADATA_KEY = "coding.runtimeBindingV2"
CODING_RUNTIME_BINDING_V2_MAX_BYTES = 8192


_encoded = partial(_records.canonical_binding_bytes, name="Coding RuntimeBinding v2")


@dataclass(frozen=True, slots=True)
class CodingRuntimeBindingV2(CodingRuntimeBindingV1):
    intent_digest: str = ""

    def __post_init__(self) -> None:
        CodingRuntimeBindingV1._validate_v1_fields(self)
        _require_v1_budget(CodingRuntimeBindingV1._document(self))
        if not is_resume_digest(self.intent_digest):
            raise ValueError(
                "RuntimeBinding v2 requires the exact stored intent digest"
            )
        if len(_encoded(self._document())) > CODING_RUNTIME_BINDING_V2_MAX_BYTES:
            raise ValueError("RuntimeBinding v2 exceeds its 8 KiB byte budget")

    def _document(self) -> dict[str, JSONValue]:
        document = CodingRuntimeBindingV1._document(self)
        document["version"] = 2
        document["intentDigest"] = self.intent_digest
        return document

    def to_message_metadata(self) -> dict[str, JSONValue]:
        return {CODING_RUNTIME_BINDING_V2_METADATA_KEY: self._document()}


def decode_coding_runtime_binding_v2(
    metadata: Mapping[str, object],
) -> CodingRuntimeBindingV2:
    return _records.decode_versioned_resume_binding(
        metadata,
        metadata_prefix="coding.runtimeBinding",
        metadata_key=CODING_RUNTIME_BINDING_V2_METADATA_KEY,
        decode_legacy=_decode_runtime_binding_fields,
        bind_intent=lambda base, digest: CodingRuntimeBindingV2(
            **{item.name: getattr(base, item.name) for item in fields(base)},
            intent_digest=digest,
        ),
    )


_V2_INPUT_RECORDS = _records._VersionedResumeInputRecords(
    binding_type=CodingRuntimeBindingV2, intent_type=CodingActivationAttemptV2,
    metadata_prefix="coding.runtimeBinding", decode=decode_coding_runtime_binding_v2,
    digest=coding_user_payload_digest,
)
_require_intent = partial(
    _records.require_versioned_resume_intent,
    binding_type=CodingRuntimeBindingV2, intent_type=CodingActivationAttemptV2,
)


def prepare_coding_resume_v2_user_record(
    binding: CodingRuntimeBindingV2,
    message: UserMessage,
    *,
    intent: CodingActivationAttemptV2,
    created_at: datetime,
    resource_metadata: Mapping[str, JSONValue] | None = None,
) -> AgentTranscriptRecord:
    return _V2_INPUT_RECORDS.prepare(
        binding, message, intent=intent, created_at=created_at, resource_metadata=resource_metadata,
    )


def validate_coding_resume_v2_user_record(
    record: AgentTranscriptRecord,
    *,
    intent: CodingActivationAttemptV2,
) -> CodingRuntimeBindingV2:
    return _V2_INPUT_RECORDS.validate(record, intent=intent)


_require_v2_user_payload = _records.require_versioned_resume_user_payload
def _require_decoded_v2_binding(
    record: AgentTranscriptRecord,
    binding: CodingRuntimeBindingV2,
    *,
    payload: UserMessage,
    intent: CodingActivationAttemptV2,
) -> None:
    _V2_INPUT_RECORDS.require_decoded(record, binding, payload=payload, intent=intent)
