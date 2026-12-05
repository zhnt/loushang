"""Narrow data contract for observing one admitted Resume input.

The digest describes the complete record fixed before commit, including its
Binding, resource evidence and target. It is an identity check, not admission.
Current read authorization remains with the calling Hosted service owner.
"""

from __future__ import annotations

from typing import Literal as Literal

from loushang.foundation.dataclass_records import compatibility_record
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
