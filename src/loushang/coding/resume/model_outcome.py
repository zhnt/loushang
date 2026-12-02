"""Bounded historical Model Outcome observation for one exact Resume input.

Observed facts never authorize retry, transport, activation or current effects.
Missing snapshots or outcomes remain unknown, including after a restart.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal as Literal
from typing import TypeAlias as TypeAlias

from loushang.coding.resume.activation_projection_v2 import _RESUME_RECORDS
from loushang.coding.resume.activation_projection_v2 import (
    find_legacy_model_input as find_legacy_model_input,
)
from loushang.coding.resume.history import CodingResumeHistoryPreview
from loushang.coding.resume.input_lookup import (
    CodingResumeInputLookupQueryV1,
    coding_resume_input_record_digest,
)
from loushang.harness.transcript._resume_records import (
    _OBSERVED_STATUS as _OBSERVED_STATUS,
)
from loushang.harness.transcript._resume_records import (
    ResumeModelOutcomeStatus as CodingResumeModelOutcomeStatus,
)
from loushang.harness.transcript.model_call import (
    ModelCallInvocationState as ModelCallInvocationState,
)
from loushang.harness.transcript.model_call import (
    find_initial_model_invocation as find_initial_model_invocation,
)


@dataclass(frozen=True, slots=True)
class CodingResumeModelOutcomeObservationV1:
    input_id: str
    input_record_id: str | None = None
    invocation_id: str | None = None
    model_input_snapshot_ids: tuple[str, ...] = ()
    status: CodingResumeModelOutcomeStatus = "unknown"


def observe_coding_resume_model_outcome(
    history: CodingResumeHistoryPreview, query: CodingResumeInputLookupQueryV1,
) -> CodingResumeModelOutcomeObservationV1:
    """Use original selected-path Model Input/Outcome facts, without a ledger.

    Only the first main invocation anchored to the exact bound UserMessage is
    observed. Compaction, other users, copied fork evidence and later tool-loop
    invocations cannot stand in for that initial invocation's terminal fact.
    Content, provider responses and failure details do not leave this projection.
    """

    if type(history) is not CodingResumeHistoryPreview or type(query) is not CodingResumeInputLookupQueryV1:
        raise TypeError("invalid Coding Resume outcome observation input")
    if len(history.records) > 65536 or history.binding_status in ("invalid", "unknown_version"):
        return CodingResumeModelOutcomeObservationV1(query.input_id)
    return _RESUME_RECORDS.observe_legacy_model_outcome(
        history.selected_records, session_id=history.header_preview.header.conversation_id,
        product_id="coding", input_id=query.input_id, expected_digest=query.record_digest,
        digest=coding_resume_input_record_digest, observation=CodingResumeModelOutcomeObservationV1,
    )
