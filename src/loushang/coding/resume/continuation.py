"""Coding's initial Resume continuation sequence over existing owner entries.

The Product caller obtains current admission/confirmation before invoking this
entry. Owner callbacks remain mandatory; this coordinator issues no authority,
settles no external effects and supplies no restart or automatic replay grant.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.coding.composition.bootstrap import (
    create_resume_agent_session as _create_resume_agent_session,
)
from loushang.coding.composition.capability_plugins import CodingResumePluginParents
from loushang.coding.composition.sets import (
    resolve_coding_composition_set as resolve_coding_composition_set,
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
from loushang.coding.session.agent_session import AgentSession
from loushang.coding.session.manager import SessionManager
from loushang.harness.approval._plugin_resume_parents import (
    prepare_coding_product_approval_state_root as prepare_coding_product_approval_state_root,
)
from loushang.harness.approval._plugin_resume_parents import (
    prepare_coding_session_plugin_state_root,
)
from loushang.harness.session._resume_continuation import (
    ResumeContinuationBinding,
    ResumeWriterAdmission,
)
from loushang.harness.transcript._coding_resume_attempt import (
    CodingResumeRecoveryRequired as CodingResumeRecoveryRequired,
)
from loushang.harness.transcript._coding_resume_attempt import (
    prepare_coding_activation_attempt_record as prepare_coding_activation_attempt_record,
)
from loushang.harness.transcript._coding_resume_attempt_v2 import (
    prepare_coding_activation_attempt_v2_record as prepare_coding_activation_attempt_v2_record,
)
from loushang.harness.transcript._coding_resume_binding import (
    CodingRuntimeBindingV1 as CodingRuntimeBindingV1,
)
from loushang.harness.transcript._coding_resume_binding import (
    coding_user_payload_digest as coding_user_payload_digest,
)
from loushang.harness.transcript._coding_resume_binding import (
    inspect_coding_runtime_binding as inspect_coding_runtime_binding,
)
from loushang.harness.transcript._coding_resume_binding_v2 import (
    CODING_RUNTIME_BINDING_V2_METADATA_KEY as CODING_RUNTIME_BINDING_V2_METADATA_KEY,
)
from loushang.harness.transcript._coding_resume_binding_v2 import (
    CodingRuntimeBindingV2 as CodingRuntimeBindingV2,
)
from loushang.harness.transcript._coding_resume_binding_v2 import (
    decode_coding_runtime_binding_v2 as decode_coding_runtime_binding_v2,
)
from loushang.harness.transcript._coding_resume_input_lookup import (
    CodingResumeInputLookupQueryV1,
)
from loushang.harness.transcript._coding_resume_input_lookup import (
    coding_resume_input_record_digest as coding_resume_input_record_digest,
)
from loushang.harness.transcript._coding_resume_projection import (
    CODING_RESUME_WRITER_CAPABILITIES,
)


@dataclass(frozen=True, slots=True)
class CodingResumePreparedContinuation:
    """Original published Session awaiting its Product slot and model dispatch.

    The caller assumes the original Session's disposal responsibility on return.
    Adopting a Product slot still uses its existing lifecycle/Hosted binding owner.
    Input has been committed; callers must not resubmit it through normal prompt.
    """

    session: AgentSession
    attempt_id: str
    input_record_id: str
    input_lookup_query: CodingResumeInputLookupQueryV1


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
    deliver=CodingResumePreparedContinuation,
)

_WRITER_ADMISSION = _CONTINUATION.writer_admission
prepare_coding_resume_continuation = _CONTINUATION.prepare
