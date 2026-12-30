"""Public Resume contract types for Product integrations.

These are the stable, inert historical intent and lookup types that a Product
runtime consumes when coordinating resume. Re-exporting them here avoids
coupling Product code to private ``_coding_*`` compatibility-anchor modules;
the underlying type identities and pickle paths remain unchanged.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

from loushang.harness.transcript._coding_resume_attempt import (
    CodingActivationAttemptV1,
    CodingResumeRecoveryRequired,
)
from loushang.harness.transcript._coding_resume_attempt_v2 import (
    CodingActivationAttemptV2,
    CodingResumeEffectOwnerV1,
)
from loushang.harness.transcript._coding_resume_input_lookup import (
    CodingResumeInputLookupQueryV1,
    CodingResumeInputLookupResultV1,
    coding_resume_input_record_digest,
)
from loushang.harness.transcript._coding_resume_projection import (
    project_coding_activation_attempt_path_v2,
)
from loushang.harness.transcript._resume_records import _ResumeInputQuery
from loushang.harness.transcript.types import AgentTranscriptRecord


def observe_coding_resume_input(
    read_records: Callable[[], Sequence[AgentTranscriptRecord]],
    query: CodingResumeInputLookupQueryV1,
    *,
    current_session_id: str,
    retained: _ResumeInputQuery | None,
) -> CodingResumeInputLookupResultV1:
    """Read one selected path without opening a writer or granting admission."""
    from loushang.harness.transcript._resume_continuation import (
        observe_detached_resume_input,
    )

    observation = observe_detached_resume_input(
        read_records, query, current_session_id=current_session_id,
        digest=coding_resume_input_record_digest,
        project=project_coding_activation_attempt_path_v2,
        retained=retained,
    )
    return CodingResumeInputLookupResultV1(query.input_id, *observation)


__all__ = [
    "observe_coding_resume_input",
    "CodingActivationAttemptV1",
    "CodingActivationAttemptV2",
    "CodingResumeEffectOwnerV1",
    "CodingResumeInputLookupQueryV1",
    "CodingResumeInputLookupResultV1",
    "CodingResumeRecoveryRequired",
    "project_coding_activation_attempt_path_v2",
]
