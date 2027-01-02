"""Public Session Resume contracts and Product composition entrypoints.

Re-exports the Resume planner, writer admission, continuation binding, and
extension base classes implemented in ``_resume_continuation``. Keeping the
implementation in its original module preserves class identities and existing
architecture invariants while giving Product code a stable public import path.
"""

from __future__ import annotations

from loushang.harness.session._resume_continuation import (
    CodingResumeCompositionComparisonV1,
    ResumeActivationPlanner,
    ResumeBootstrapAdmission,
    ResumeContinuationBinding,
    ResumeContinuationCleanupFailure,
    ResumePreparedContinuation,
    ResumeWriterAdmission,
    _ActivationOwnerInputRecord,
    _ActivationOwnerSelectionRecord,
    _ResumeContinuationSession,
    _SessionActivationPlanRecord,
    bind_coding_first_resume_input,
    compare_resume_composition,
)

__all__ = [
    "CodingResumeCompositionComparisonV1",
    "ResumeActivationPlanner",
    "ResumeBootstrapAdmission",
    "ResumeContinuationBinding",
    "ResumeContinuationCleanupFailure",
    "ResumePreparedContinuation",
    "ResumeWriterAdmission",
    "_ActivationOwnerInputRecord",
    "_ActivationOwnerSelectionRecord",
    "_ResumeContinuationSession",
    "_SessionActivationPlanRecord",
    "bind_coding_first_resume_input",
    "compare_resume_composition",
]
