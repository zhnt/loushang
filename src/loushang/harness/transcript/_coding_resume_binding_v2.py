"""Explicit v2 Binding facts for one ordinary UserMessage record.

These checks establish historical correspondence, not current admission or
native effect settlement. Transcript still owns the durable commit.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

from loushang.ai.types import UserMessage
from loushang.foundation.json import JSONValue
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.session.composition_evidence import CodingCompositionProvenanceV1
from loushang.harness.transcript import _resume_records as _records
from loushang.harness.transcript._coding_resume_attempt_v2 import (
    CodingActivationAttemptV2,
)
from loushang.harness.transcript._coding_resume_binding import (
    CodingRuntimeBindingV1,
    _decode_runtime_binding_fields,
    coding_user_payload_digest,
)
from loushang.harness.transcript._coding_resume_binding import (
    freeze_coding_user_input as freeze_coding_user_input,
)
from loushang.harness.transcript.types import AgentTranscriptRecord

CODING_RUNTIME_BINDING_V2_METADATA_KEY = "coding.runtimeBindingV2"
CODING_RUNTIME_BINDING_V2_MAX_BYTES = 8192


@dataclass(frozen=True, slots=True)
class CodingRuntimeBindingV2(
    _records._VersionedRuntimeBindingWire[CodingCompositionProvenanceV1],
    CodingRuntimeBindingV1,
):
    intent_digest: str = ""

    _versioned_binding_key = CODING_RUNTIME_BINDING_V2_METADATA_KEY
    _versioned_binding_limit = CODING_RUNTIME_BINDING_V2_MAX_BYTES
    _versioned_binding_label = "Coding RuntimeBinding v2"


def decode_coding_runtime_binding_v2(
    metadata: Mapping[str, object],
) -> CodingRuntimeBindingV2:
    return _records.decode_versioned_resume_binding(
        metadata,
        metadata_prefix="coding.runtimeBinding",
        metadata_key=CODING_RUNTIME_BINDING_V2_METADATA_KEY,
        decode_legacy=_decode_runtime_binding_fields,
        construct=CodingRuntimeBindingV2,
    )


_V2_INPUT_RECORDS = _records._VersionedResumeInputRecords(
    binding_type=CodingRuntimeBindingV2, intent_type=CodingActivationAttemptV2,
    metadata_prefix="coding.runtimeBinding", decode=decode_coding_runtime_binding_v2,
    digest=coding_user_payload_digest,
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


# Keep stored type identities and the published SDK pickle paths.
_legacy_seen: set[int] = set()
for _value in (
    CodingRuntimeBindingV2,
    decode_coding_runtime_binding_v2,
    prepare_coding_resume_v2_user_record,
    validate_coding_resume_v2_user_record,
):
    _restore_identity(_value, __name__, "loushang.coding.resume_binding_v2", _legacy_seen)
