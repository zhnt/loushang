from __future__ import annotations

from typing import TYPE_CHECKING

from loushang.coding.composition.plan import (
    CODING_CAPABILITY_PROFILE,
    CODING_CAPABILITY_PROFILE_METADATA_KEY,
    CODING_TRANSCRIPT_RUNTIME,
)
from loushang.coding.composition.provenance import composition_header_metadata
from loushang.coding.composition.sets import (
    CodingCompositionSetPlan,
    resolve_coding_composition_set,
)
from loushang.harness.runtime import (
    SIDE_QUESTION_PROVIDER_SLOT,
    ResolvedRuntimeProfile,
    RuntimeProfileBinding,
)
from loushang.harness.session.composition_evidence import (
    CODING_COMPOSITION_STARTUP_EVIDENCE as _COMPOSITION_STARTUP,
)
from loushang.harness.transcript import (
    AgentTranscriptSessionFactory,
)
from loushang.harness.transcript import (
    ProductTranscriptSession as ProductTranscriptSession,
)
from loushang.harness.transcript._coding_resume_projection import (
    _CodingResumeTranscript,
)

if TYPE_CHECKING:
    from loushang.coding.resume.activation_plan import (
        ActivationOwnerInputRefV1,
        SessionActivationPlanV1,
    )
    from loushang.harness.session._coding_resume_history import (
        CodingResumeHistoryPreview,
    )
    from loushang.harness.transcript._resume_continuation import _ResumeWriterPlanProof

_FACTORY = CODING_TRANSCRIPT_RUNTIME.create_session_factory(
    capability_profile=CODING_CAPABILITY_PROFILE,
    capability_metadata_key=CODING_CAPABILITY_PROFILE_METADATA_KEY,
    excluded_capability_slots=frozenset({SIDE_QUESTION_PROVIDER_SLOT.key}),
)


class SessionManager(
    _CodingResumeTranscript["SessionActivationPlanV1", CodingCompositionSetPlan]
):
    """Coding binding over the Harness-owned Agent transcript session API."""

    _validate_resume_writer_header = staticmethod(_FACTORY._validate_restored_header)

    _composition_startup = _COMPOSITION_STARTUP
    _resolve_new_composition = staticmethod(resolve_coding_composition_set)
    _build_composition_header = staticmethod(composition_header_metadata)

    @staticmethod
    def _load_resume_writer_plan_proof() -> _ResumeWriterPlanProof[
        SessionActivationPlanV1, CodingResumeHistoryPreview, ActivationOwnerInputRefV1
    ]:
        from loushang.coding.resume.activation_plan import _activation_planner

        return _activation_planner

    @classmethod
    def _session_factory(
        cls,
    ) -> AgentTranscriptSessionFactory[
        ResolvedRuntimeProfile,
        RuntimeProfileBinding,
    ]:
        return _FACTORY

    def bind_new_composition_plan(
        self, plan: CodingCompositionSetPlan
    ) -> CodingCompositionSetPlan:
        """Seal the canonical creation choice before the first durable record."""
        return super().bind_new_composition_plan(plan)


__all__ = ["SessionManager"]


# Hosted catalogs reuse the original transcript template.
CODING_SESSION_TRANSCRIPT_FACTORY = _FACTORY
