from __future__ import annotations

import asyncio as asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

from loushang.coding.composition.plan import CODING_PRODUCT_ID
from loushang.coding.package.product_runtime import (
    CodingFencedProductApplicationSelection,
)
from loushang.coding.resume._cleanup import (
    CodingResumeContinuationCleanupFailure as CodingResumeContinuationCleanupFailure,
)
from loushang.coding.session import AgentSession
from loushang.coding.session.manager import SessionManager
from loushang.foundation.json import JSONValue
from loushang.harness.diagnostics.service import DiagnosticsService
from loushang.harness.session import AgentProductSessionRuntime
from loushang.harness.session._coding_resume_history import CodingResumeHistoryPreview
from loushang.harness.session.agent_product_runtime import (
    _CodingRuntimeResumeHistory,
    _ConfiguredSessionResumePlanning,
    _PreparedAgentProductResume,
)
from loushang.harness.session.lifecycle import (
    PreparedSessionLifecycleOperation,
)
from loushang.harness.session.lifecycle import (
    SessionLifecycleTransition as SessionLifecycleTransition,
)

from .resume_planning import ResumePlanningConfiguration, ResumePlanningSlot

if TYPE_CHECKING:
    from loushang.coding.composition.sets import CodingCompositionSetPlan
    from loushang.coding.resume.activation_plan import (
        ActivationOwnerInputRefV1,  # noqa: F401 (runtime generic forward reference)
        SessionActivationPlanV1,  # noqa: F401 (runtime generic forward reference)
    )
    from loushang.coding.resume.continuation import CodingResumePreparedContinuation
    from loushang.harness.session._resume_continuation import (
        _PublishedResumeInput,
        _ResumeContinuationSession,
    )
    from loushang.harness.transcript._coding_resume_attempt_v2 import (
        CodingResumeEffectOwnerV1,
    )

SessionFactory = Callable[..., AgentSession]


@dataclass(frozen=True, slots=True)
class CodingRuntimePreparedResume(_PreparedAgentProductResume[AgentSession]):
    """Coding identity for the original retained Resume delivery."""

    _root: AgentSessionRuntime
    _operation: PreparedSessionLifecycleOperation[AgentSession, str]
    continuation: CodingResumePreparedContinuation


class AgentSessionRuntime(
    AgentProductSessionRuntime[AgentSession, SessionManager],
    _CodingRuntimeResumeHistory,
    _ConfiguredSessionResumePlanning[
        "SessionActivationPlanV1", CodingResumeHistoryPreview,
        "CodingCompositionSetPlan", "ActivationOwnerInputRefV1",
    ],
):
    """Coding type binding for the shared Agent Product runtime."""

    _product_owner_selection: CodingFencedProductApplicationSelection | None
    _resume_planning: ResumePlanningSlot

    _resume_shutdown_error_prefix = "coding_resume"
    _resume_view_label = "Coding Resume"
    _embedded_resume_label = "Coding Embedded Resume"
    _embedded_resume_subject_domain = b"loushang.coding.embedded-resume-subject/v1\0"
    _resume_history_type = CodingResumeHistoryPreview
    _resume_planning_configuration = ResumePlanningConfiguration

    @property
    def _resume_planning_composition_type(self) -> type[CodingCompositionSetPlan]:
        from loushang.coding.composition.sets import CodingCompositionSetPlan

        return CodingCompositionSetPlan

    def __init__(
        self,
        *,
        session_dir: Path,
        session_factory: SessionFactory,
        persist: bool = True,
        materialize_new_transcript: bool = False,
        new_session_header_metadata: dict[str, JSONValue] | None = None,
        current_session: AgentSession | None = None,
        diagnostics_service: DiagnosticsService | None = None,
        auto_refresh_session_index: bool = False,
        session_index_refresh_interval: float = 0.5,
        session_index_flush_delay: float = 0.25,
        owned_transcripts: bool = False,
        store_state_root: Path | None = None,
        enroll_legacy_shared_store: bool = False,
        product_owner_selection: CodingFencedProductApplicationSelection | None = None,
    ) -> None:
        self._initialize_application_runtime(
            product_id=CODING_PRODUCT_ID,
            product_label="Coding",
            session_dir=session_dir,
            session_factory=session_factory,
            persist=persist,
            materialize_new_transcript=materialize_new_transcript,
            new_session_header_metadata=new_session_header_metadata,
            owned_transcripts=owned_transcripts,
            enroll_legacy_shared_store=enroll_legacy_shared_store,
            store_state_root=store_state_root,
            current_session=current_session,
            legacy_manager=SessionManager,
            product_selection=product_owner_selection,
            product_selection_type=CodingFencedProductApplicationSelection,
            start_planning=lambda: self._initialize_application_planning(ResumePlanningSlot()),
            diagnostics_service=diagnostics_service,
            auto_refresh_session_index=auto_refresh_session_index,
            session_index_refresh_interval=session_index_refresh_interval,
            session_index_flush_delay=session_index_flush_delay,
        )

    def embedded_resume_worker_effect_owner(
        self, workspace: Path
    ) -> CodingResumeEffectOwnerV1:
        """Freeze the current Product's original Worker settlement lookup."""

        return cast("CodingResumeEffectOwnerV1", self._read_embedded_resume_worker_effect_owner(workspace))

    _resume_continuation_cleanup_error = CodingResumeContinuationCleanupFailure

    @staticmethod
    def _load_resume_continuation() -> Callable[..., Awaitable[CodingResumePreparedContinuation]]:
        from loushang.coding.resume.continuation import (
            prepare_coding_resume_continuation,
        )

        return prepare_coding_resume_continuation

    def _new_retained_resume(
        self,
        operation: PreparedSessionLifecycleOperation[AgentSession, str],
        continuation: _PublishedResumeInput[_ResumeContinuationSession[Any]],
    ) -> CodingRuntimePreparedResume:
        return CodingRuntimePreparedResume(
            self, operation, cast("CodingResumePreparedContinuation", continuation),
        )

    @staticmethod
    def _resume_delivery_error(reason_code: str) -> RuntimeError:
        from loushang.harness.transcript._coding_resume_attempt import (
            CodingResumeRecoveryRequired,
        )

        return CodingResumeRecoveryRequired(reason_code)

    async def dispose_session_runtime(
        self,
        *,
        metadata: dict[str, object] | None = None,
    ) -> None:
        from loushang.harness.session._coding_continuity_lifetime import (
            shutdown_coding_continuity,
        )

        await self._dispose_session_runtime_dependencies(
            shutdown_coding_continuity, metadata=metadata
        )
