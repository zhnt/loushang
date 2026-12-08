from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Self

from loushang.ai.types import UserMessage
from loushang.coding.composition.plan import (
    CODING_CAPABILITY_PROFILE,
    CODING_CAPABILITY_PROFILE_METADATA_KEY,
    CODING_TRANSCRIPT_RUNTIME,
)
from loushang.coding.composition.provenance import (
    _COMPOSITION_STARTUP,
    composition_header_metadata,
)
from loushang.coding.composition.sets import (
    CodingCompositionSetPlan,
    resolve_coding_composition_set,
)
from loushang.foundation.json import JSONValue
from loushang.harness.runtime import (
    SIDE_QUESTION_PROVIDER_SLOT,
    ResolvedRuntimeProfile,
    RuntimeProfileBinding,
)
from loushang.harness.transcript import (
    AgentTranscriptRecord,
    AgentTranscriptSessionFactory,
)
from loushang.harness.transcript import (
    ProductTranscriptSession as ProductTranscriptSession,
)
from loushang.harness.transcript._coding_resume_attempt import (
    CodingActivationAttemptV1,
    CodingResumeRecoveryRequired,
)
from loushang.harness.transcript._coding_resume_binding import (
    CodingRuntimeBindingV1,
    coding_user_input_digest,
    freeze_coding_user_input,
)
from loushang.harness.transcript._coding_resume_binding_v2 import (
    CodingRuntimeBindingV2,
)
from loushang.harness.transcript._coding_resume_input_lookup import (
    CodingResumeInputLookupQueryV1,
    CodingResumeInputLookupResultV1,
    coding_resume_input_record_digest,
)
from loushang.harness.transcript._coding_resume_projection import _RESUME_RECORDS
from loushang.harness.transcript._resume_continuation import (
    _ResumeContinuationTranscript,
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

_RESUME_WRITER_CAPABILITIES = frozenset({"coding.resume-continuation/v2"})


class _CodingResumeMessages:
    @staticmethod
    def freeze_input(message: UserMessage) -> UserMessage:
        return freeze_coding_user_input(message)

    @staticmethod
    def input_digest(message: UserMessage) -> str:
        return coding_user_input_digest(message)

    @staticmethod
    def record_digest(record: AgentTranscriptRecord) -> str:
        return coding_resume_input_record_digest(record)


_FACTORY = CODING_TRANSCRIPT_RUNTIME.create_session_factory(
    capability_profile=CODING_CAPABILITY_PROFILE,
    capability_metadata_key=CODING_CAPABILITY_PROFILE_METADATA_KEY,
    excluded_capability_slots=frozenset({SIDE_QUESTION_PROVIDER_SLOT.key}),
)


class SessionManager(
    _ResumeContinuationTranscript[
        ResolvedRuntimeProfile,
        RuntimeProfileBinding,
        CodingActivationAttemptV1,
        CodingRuntimeBindingV1 | CodingRuntimeBindingV2,
        "SessionActivationPlanV1",
    ]
):
    """Coding binding over the Harness-owned Agent transcript session API."""

    _resume_messages = _CodingResumeMessages()
    _resume_records = _RESUME_RECORDS
    _resume_recovery_error = CodingResumeRecoveryRequired
    _resume_label = "Coding Resume"
    _resume_writer_capabilities = _RESUME_WRITER_CAPABILITIES
    _validate_resume_writer_header = staticmethod(_FACTORY._validate_restored_header)

    @staticmethod
    def _load_resume_writer_plan_proof() -> _ResumeWriterPlanProof[
        SessionActivationPlanV1, CodingResumeHistoryPreview, ActivationOwnerInputRefV1
    ]:
        from loushang.coding.resume.activation_plan import _activation_planner

        return _activation_planner

    def _require_ordinary_input_policy(self, message: object) -> None:
        _COMPOSITION_STARTUP.require_input_ready(self, message)

    @classmethod
    async def new_with_composition(
        cls,
        *,
        session_dir: Path,
        cwd: str,
        composition_set: str = "coding-standard",
        persist: bool = True,
        parent_session: str | None = None,
        session_id: str | None = None,
        defer_materialization: bool = True,
    ) -> Self:
        """Pin a canonical Coding choice before transcript materialization."""

        plan = resolve_coding_composition_set(composition_set)
        return await cls.new(
            session_dir=session_dir,
            cwd=cwd,
            persist=persist,
            parent_session=parent_session,
            session_id=session_id,
            additional_header_metadata=composition_header_metadata(plan),
            defer_materialization=defer_materialization,
        )

    async def lookup_resume_input(
        self,
        query: CodingResumeInputLookupQueryV1,
    ) -> CodingResumeInputLookupResultV1:
        """Observe a logical input using the existing Transcript authority owner.

        Selected ancestry includes records outside current model context. A
        missing local match remains unknown, including after service restart;
        only an exact staged record permits the original owner to prove absence.
        The caller must already hold current read authorization. No result
        admits retry, Runtime publication or model execution.
        """

        return await self._lookup_resume_input(
            query, query_type=CodingResumeInputLookupQueryV1, result=CodingResumeInputLookupResultV1,
        )

    @classmethod
    def _session_factory(
        cls,
    ) -> AgentTranscriptSessionFactory[
        ResolvedRuntimeProfile,
        RuntimeProfileBinding,
    ]:
        return _FACTORY

    @property
    def runtime_profile(self) -> ResolvedRuntimeProfile:
        return self._lifecycle_session.product_binding.profile

    def _fork_binding_input(self) -> ResolvedRuntimeProfile:
        return self.runtime_profile

    def _fork_header_metadata(self) -> Mapping[str, JSONValue] | None:
        return _COMPOSITION_STARTUP.fork_header(self.get_header().metadata)

    def get_runtime_capability(self, slot: str) -> object | tuple[object, ...]:
        return self._lifecycle_session.product_binding.value(slot)

    def bind_new_composition_plan(
        self, plan: CodingCompositionSetPlan
    ) -> CodingCompositionSetPlan:
        """Seal the canonical creation choice before the first durable record."""

        return _COMPOSITION_STARTUP.bind_choice(
            self, plan, build_header=composition_header_metadata
        )

    def mark_composition_startup_prepared(self) -> None:
        _COMPOSITION_STARTUP.mark_prepared(self)


__all__ = ["SessionManager"]


# Hosted catalogs reuse the original transcript template.
CODING_SESSION_TRANSCRIPT_FACTORY = _FACTORY
