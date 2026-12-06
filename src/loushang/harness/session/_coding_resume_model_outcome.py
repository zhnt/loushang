"""Bounded historical Model Outcome observation for one exact Resume input.

Observed facts never authorize retry, transport, activation or current effects.
Missing snapshots or outcomes remain unknown, including after a restart.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.session._coding_resume_history import CodingResumeHistoryPreview
from loushang.harness.transcript._coding_resume_input_lookup import (
    CodingResumeInputLookupQueryV1,
    coding_resume_input_record_digest,
)
from loushang.harness.transcript._coding_resume_projection import _RESUME_RECORDS
from loushang.harness.transcript._resume_records import (
    ResumeModelOutcomeStatus as CodingResumeModelOutcomeStatus,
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

    return _RESUME_RECORDS.observe_legacy_model_outcome(
        history, query, history_type=CodingResumeHistoryPreview,
        query_type=CodingResumeInputLookupQueryV1, product_id="coding",
        digest=coding_resume_input_record_digest, observation=CodingResumeModelOutcomeObservationV1,
    )


_seen: set[int] = set()
for _value in (
    CodingResumeModelOutcomeObservationV1,
    observe_coding_resume_model_outcome,
):
    _restore_identity(_value, __name__, "loushang.coding.resume_model_outcome", _seen)
