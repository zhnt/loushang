"""Coding's initial Resume continuation sequence over existing owner entries.

The Product caller obtains current admission/confirmation before invoking this
entry. Owner callbacks remain mandatory; this coordinator issues no authority,
settles no external effects and supplies no restart or automatic replay grant.
"""

from __future__ import annotations

from loushang.coding.composition.bootstrap import (
    create_resume_agent_session as _create_resume_agent_session,
)
from loushang.coding.composition.capability_plugins import CodingResumePluginParents
from loushang.coding.composition.sets import (
    resolve_coding_composition_set,
)
from loushang.coding.package.product_runtime import (
    CodingFencedProductApplicationSelection,
)
from loushang.coding.resume._cleanup import (
    CodingResumeContinuationCleanupFailure as CodingResumeContinuationCleanupFailure,
)
from loushang.coding.resume.activation_plan import (
    SessionActivationPlanV1,
)
from loushang.coding.session.manager import SessionManager
from loushang.harness.approval._plugin_resume_parents import (
    prepare_coding_session_plugin_state_root,
)
from loushang.harness.session._resume_continuation import (
    ResumeContinuationBinding,
    ResumeWriterAdmission,
)
from loushang.harness.session._resume_continuation import (
    ResumePreparedContinuation as CodingResumePreparedContinuation,
)
from loushang.harness.transcript._coding_resume_input_lookup import (
    CodingResumeInputLookupQueryV1,
)
from loushang.harness.transcript._coding_resume_projection import (
    CODING_RESUME_WRITER_CAPABILITIES,
)

_CONTINUATION = ResumeContinuationBinding(
    product_label="Coding Resume",
    writer_admission=ResumeWriterAdmission(
        writer_type=SessionManager,
        plan_type=SessionActivationPlanV1,
        plugin_parents=CodingResumePluginParents,
        required_capabilities=CODING_RESUME_WRITER_CAPABILITIES,
    ),
    require_selection=CodingFencedProductApplicationSelection.require_resume_selection,
    resolve_composition=resolve_coding_composition_set,
    build_session=_create_resume_agent_session,
    prepare_plugin_state_root=prepare_coding_session_plugin_state_root,
    input_query=CodingResumeInputLookupQueryV1,
    retained_cleanup_error=CodingResumeContinuationCleanupFailure,
)

__all__ = ["CodingResumePreparedContinuation", "prepare_coding_resume_continuation"]

_WRITER_ADMISSION = _CONTINUATION.writer_admission
prepare_coding_resume_continuation = _CONTINUATION.prepare
