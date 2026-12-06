"""Narrow data contract for observing one admitted Resume input.

The digest describes the complete record fixed before commit, including its
Binding, resource evidence and target. It is an identity check, not admission.
Current read authorization remains with the calling Hosted service owner.
"""

from __future__ import annotations

from loushang.foundation.dataclass_records import compatibility_record
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.transcript._resume_records import (
    _ResumeInputLookupQueryFields,
    _ResumeInputLookupResultFields,
    input_record_digest,
)
from loushang.harness.transcript.types import AgentTranscriptRecord

_INPUT_RECORD_DIGEST_DOMAIN = b"loushang.coding.resume-input-record/v1\0"


@compatibility_record
class CodingResumeInputLookupQueryV1(_ResumeInputLookupQueryFields):
    pass


@compatibility_record
class CodingResumeInputLookupResultV1(_ResumeInputLookupResultFields):
    pass


def coding_resume_input_record_digest(record: AgentTranscriptRecord) -> str:
    """Identify exact persisted payload, metadata, timestamp and branch parent."""

    return input_record_digest(record, digest_domain=_INPUT_RECORD_DIGEST_DOMAIN)


# Keep stored type identities and the published SDK pickle paths.
_legacy_seen: set[int] = set()
for _value in (
    CodingResumeInputLookupQueryV1,
    CodingResumeInputLookupResultV1,
    coding_resume_input_record_digest,
):
    _restore_identity(_value, __name__, "loushang.coding.resume_input_lookup", _legacy_seen)
