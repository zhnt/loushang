"""Coding's initial Resume continuation sequence over existing owner entries.

The Product caller obtains current admission/confirmation before invoking this
entry. Owner callbacks remain mandatory; this coordinator issues no authority,
settles no external effects and supplies no restart or automatic replay grant.
"""

from __future__ import annotations

from loushang.coding.composition.bootstrap import (
    _PACKAGE_STARTUP,
)
from loushang.coding.composition.bootstrap import (
    create_resume_agent_session as _create_resume_agent_session,
)
from loushang.coding.composition.capability_plugins import (
    CodingResumePluginParents,
    prepare_coding_resume_plugin_effect_owners,
    require_coding_resume_plugin_effect_settlement,
)
from loushang.coding.composition.capability_specs import CODING_CAPABILITY_PLUGIN_IDS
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
    bind_coding_first_resume_input,
)
from loushang.harness.session._resume_continuation import (
    ResumePreparedContinuation as CodingResumePreparedContinuation,
)
from loushang.harness.transcript._coding_resume_input_lookup import (
    CodingResumeInputLookupQueryV1,
)

_CONTINUATION = ResumeContinuationBinding(
    product_label="Coding Resume",
    writer_admission=ResumeWriterAdmission.coding(
        writer_type=SessionManager,
        plan_type=SessionActivationPlanV1,
        plugin_parents=CodingResumePluginParents,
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


prepare_first_input = bind_coding_first_resume_input(
    _PACKAGE_STARTUP.resume_capability_startup(
        unsupported_composition="Coding Resume composition set is unsupported",
    ),
    bind_plugin_owners=prepare_coding_resume_plugin_effect_owners,
    capability_plugin_ids=CODING_CAPABILITY_PLUGIN_IDS,
    with_plugins=require_coding_resume_plugin_effect_settlement,
)
