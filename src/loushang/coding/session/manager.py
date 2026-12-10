from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Self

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
from loushang.foundation.json import JSONValue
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
    _CodingResumeTranscript[ResolvedRuntimeProfile, RuntimeProfileBinding, "SessionActivationPlanV1"]
):
    """Coding binding over the Harness-owned Agent transcript session API."""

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
