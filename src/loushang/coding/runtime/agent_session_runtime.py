from __future__ import annotations

import asyncio as asyncio
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, TypeVar

from loushang.coding.package.product_runtime import (
    CodingFencedProductApplicationSelection,
)
from loushang.coding.resume._cleanup import (
    CodingResumeContinuationCleanupFailure as CodingResumeContinuationCleanupFailure,
)
from loushang.coding.resume._cleanup import (
    retain_resume_cleanup_failure as retain_resume_cleanup_failure,
)
from loushang.coding.resume.history import (
    MAX_CODING_RESUME_HISTORY_BYTES,
    CodingResumeHistoryPreview,
    CodingResumeRecentPage,
    read_coding_resume_recent_page,
    read_coding_resume_snapshot,
)
from loushang.coding.session import AgentSession
from loushang.coding.session.manager import SessionManager
from loushang.coding.session.manager import (
    bind_owned_coding_session_manager as _bind_owned_session_manager,
)
from loushang.coding.session.manager import (
    create_owned_coding_session_factory as _create_owned_session_factory,
)
from loushang.foundation.json import JSONValue
from loushang.harness.diagnostics.service import DiagnosticsService
from loushang.harness.runtime.session_operations import SessionOperationResult
from loushang.harness.session import AgentProductSessionRuntime
from loushang.harness.session.agent_product_runtime import (
    _ConfiguredSessionResumePlanning,
)
from loushang.harness.session.lifecycle import (
    PreparedSessionLifecycleOperation,
)
from loushang.harness.session.lifecycle import (
    SessionLifecycleTransition as SessionLifecycleTransition,
)
from loushang.harness.session.multiagent import compose_multiagent_before_release
from loushang.harness.session.transcript_lifecycle import ResolvedDiscoveredSessionFile
from loushang.harness.transcript.session_catalog import (
    read_transcript_history_or_recent,
)

from .resume_planning import ResumePlanningConfiguration, ResumePlanningSlot

_ResumePreview = TypeVar(
    "_ResumePreview", CodingResumeHistoryPreview, CodingResumeRecentPage
)

if TYPE_CHECKING:
    from loushang.agent import ThinkingLevel
    from loushang.ai.model import Model, ModelSelection
    from loushang.ai.types import ImagePart
    from loushang.coding.composition.bootstrap import BootstrapServices, NoToolsMode
    from loushang.coding.composition.sets import CodingCompositionSetPlan
    from loushang.coding.resume.activation_attempt import CodingActivationAttemptV1
    from loushang.coding.resume.activation_attempt_v2 import CodingResumeEffectOwnerV1
    from loushang.coding.resume.activation_plan import (
        ActivationOwnerInputRefV1,
        SessionActivationPlanV1,
    )
    from loushang.coding.resume.continuation import CodingResumePreparedContinuation
    from loushang.coding.resume.input_lookup import CodingResumeInputLookupQueryV1
    from loushang.harness.approval import InteractiveApprovalResolver
    from loushang.harness.policy import PolicyEvaluator

SessionFactory = Callable[..., AgentSession]


@dataclass(frozen=True, slots=True)
class CodingRuntimePreparedResume:
    """One original lifecycle operation and its already committed input."""

    _root: AgentSessionRuntime
    _operation: PreparedSessionLifecycleOperation[AgentSession, str]
    continuation: CodingResumePreparedContinuation

    @property
    def session(self) -> AgentSession:
        return self.continuation.session

    @property
    def consumed(self) -> bool:
        return self._operation.consumed

    async def consume(self) -> SessionOperationResult[AgentSession, str | None]:
        return await self._root._consume_resume_preparation(self)

    async def abort(self) -> None:
        await self._root._abort_resume_preparation(self)

    async def run_first_input(self) -> None:
        """Run the committed input after original lifecycle delivery, once."""
        await self._root._run_resume_first_input(self)


class AgentSessionRuntime(
    AgentProductSessionRuntime[AgentSession, SessionManager],
    _ConfiguredSessionResumePlanning[
        "SessionActivationPlanV1", CodingResumeHistoryPreview,
        "CodingCompositionSetPlan", "ActivationOwnerInputRefV1",
    ],
):
    """Coding type binding for the shared Agent Product runtime."""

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
        if type(owned_transcripts) is not bool or type(enroll_legacy_shared_store) is not bool:
            raise TypeError("invalid owned transcript activation")
        if type(materialize_new_transcript) is not bool:
            raise TypeError("Coding transcript materialization must be explicit")
        if materialize_new_transcript and not persist:
            raise ValueError("Coding Worker transcript materialization requires persistence")
        if owned_transcripts and current_session is not None:
            raise ValueError("owned runtime must construct its own initial Session")
        if store_state_root is not None and not owned_transcripts:
            raise ValueError("store admission requires owned transcripts")
        if enroll_legacy_shared_store and store_state_root is None:
            raise ValueError("legacy store enrollment requires store admission")
        if product_owner_selection is not None and not isinstance(
            product_owner_selection, CodingFencedProductApplicationSelection
        ):
            raise TypeError("Coding Product owner selection is invalid")
        self._owned_transcript_factory = (
            _create_owned_session_factory(
                store_state_root=store_state_root,
                enroll_legacy_shared_store=enroll_legacy_shared_store,
            ) if owned_transcripts else None
        )
        self._product_owner_selection: CodingFencedProductApplicationSelection | None = (
            product_owner_selection
        )
        self._initialize_session_history_reads()
        self._resume_planning: ResumePlanningSlot = ResumePlanningSlot()
        self._configured_resume_planning: ResumePlanningConfiguration | None = None
        transcript_type = (
            _bind_owned_session_manager(self._owned_transcript_factory)
            if self._owned_transcript_factory is not None else SessionManager
        )
        super().__init__(
            transcript_session_type=transcript_type,
            session_dir=session_dir,
            session_factory=session_factory,
            persist=persist,
            materialize_new_transcript=materialize_new_transcript,
            new_session_header_metadata=new_session_header_metadata,
            current_session=current_session,
            diagnostics_service=diagnostics_service,
            before_release=compose_multiagent_before_release(
                resolve_runtime=lambda session: getattr(
                    session,
                    "multiagent_runtime",
                    None,
                )
            ),
            auto_refresh_session_index=auto_refresh_session_index,
            session_index_refresh_interval=session_index_refresh_interval,
            session_index_flush_delay=session_index_flush_delay,
        )

    def embedded_resume_worker_effect_owner(
        self, workspace: Path
    ) -> CodingResumeEffectOwnerV1:
        """Freeze the current Product's original Worker settlement lookup."""

        self.embedded_resume_subject_digest()
        selection = self._product_owner_selection
        if selection is None:
            raise RuntimeError("Coding Resume Product owner is unavailable")
        owner = selection.resume_worker_effect_owner(workspace)
        self.embedded_resume_subject_digest()
        return owner

    async def prepare_resume_continuation(
        self,
        *,
        session_file: str | Path,
        plan: SessionActivationPlanV1,
        current_owner_inputs: Sequence[ActivationOwnerInputRefV1],
        attempt: CodingActivationAttemptV1,
        input_record_id: str,
        text: str,
        created_at: datetime,
        require_current_admission: Callable[[CodingActivationAttemptV1], None],
        require_current_epoch_settlement: Callable[
            [CodingActivationAttemptV1, Mapping[str, object]], None
        ],
        images: list[ImagePart] | None = None,
        services: BootstrapServices | None = None,
        model: Model | ModelSelection | None = None,
        thinking_level: ThinkingLevel | None = None,
        no_tools: NoToolsMode | bool | None = None,
        approval_resolver: InteractiveApprovalResolver | None = None,
        tool_policy_evaluator: PolicyEvaluator | None = None,
        observe_input_identity: Callable[[CodingResumeInputLookupQueryV1], None]
        | None = None,
        worker_candidates: bool = False,
        worker_candidate_plugin_id: str | None = None,
    ) -> CodingRuntimePreparedResume:
        """Retain native Resume preparation until original consume or abort.

        Live actor/policy and effect settlement remain mandatory owner inputs.
        An already selected native Product epoch must match the attempt before
        Writer acquisition and at every subsequent original admission check.
        This entry neither dispatches a model nor resubmits the committed input.
        """

        from loushang.coding.resume.activation_attempt import (
            CodingResumeRecoveryRequired,
        )
        from loushang.coding.resume.continuation import (
            prepare_coding_resume_continuation,
        )

        current_view = self._prepare_resume_history_view(session_file, plan)
        factory = self._owned_transcript_factory
        selection = self._product_owner_selection
        if factory is None or selection is None:
            raise RuntimeError('Coding Resume requires original application Transcript and Product owners')
        self.lifecycle.require_retained_preparation_idle(
            error_prefix='coding_resume'
        )
        admit_current = self._bind_embedded_resume_admission(
            selection,
            plan=plan,
            require_current_admission=require_current_admission,
            recovery_required=CodingResumeRecoveryRequired,
        )

        async def prepare(
            admit: Callable[[CodingActivationAttemptV1], None],
        ) -> tuple[AgentSession, CodingResumePreparedContinuation]:
            continuation = await prepare_coding_resume_continuation(
                manager_type=_bind_owned_session_manager(factory),
                session_file=session_file,
                plan=plan,
                current_owner_inputs=current_owner_inputs,
                attempt=attempt,
                input_record_id=input_record_id,
                text=text,
                created_at=created_at,
                require_current_admission=admit,
                require_current_epoch_settlement=require_current_epoch_settlement,
                images=images,
                services=services,
                model=model,
                no_tools=no_tools,
                thinking_level=thinking_level,
                approval_resolver=approval_resolver,
                tool_policy_evaluator=tool_policy_evaluator,
                observe_input_identity=observe_input_identity,
                product_owner_selection=selection,
                worker_candidates=worker_candidates,
                worker_candidate_plugin_id=worker_candidate_plugin_id,
            )
            return continuation.session, continuation

        return await self._prepare_retained_resume(
            session_file,
            transition_type=SessionLifecycleTransition,
            current_view=current_view,
            admit_current=admit_current,
            prepare=prepare,
            cleanup_error=CodingResumeContinuationCleanupFailure,
            deliver=lambda operation, continuation: CodingRuntimePreparedResume(
                self, operation, continuation
            ),
        )

    @staticmethod
    def _resume_delivery_error(reason_code: str) -> RuntimeError:
        from loushang.coding.resume.activation_attempt import (
            CodingResumeRecoveryRequired,
        )

        return CodingResumeRecoveryRequired(reason_code)

    async def preview_resume_history(
        self,
        session_id: str | Path,
        *,
        max_bytes: int = MAX_CODING_RESUME_HISTORY_BYTES,
        selected_leaf_id: str | None = None,
    ) -> CodingResumeHistoryPreview:
        """Observe discovered history without selecting a writable Session.

        The root retains cancelled waiters' native reads until completion. This
        is a data entry, not a lifecycle replacement or execution admission.
        """

        if (
            type(max_bytes) is not int
            or not 1 <= max_bytes <= MAX_CODING_RESUME_HISTORY_BYTES
        ):
            raise ValueError("invalid Coding Resume history byte budget")

        def read(source: ResolvedDiscoveredSessionFile) -> CodingResumeHistoryPreview:
            return read_coding_resume_snapshot(
                source.path, max_bytes=max_bytes, selected_leaf_id=selected_leaf_id,
                expected_source_fingerprint=source.authority_fingerprint,
            )

        return await self._preview_resume_data(session_id, read)

    async def preview_resume_startup(
        self, session_id: str | Path,
    ) -> CodingResumeHistoryPreview | CodingResumeRecentPage:
        """Load verified history, falling back to a bounded read-only page.

        A transcript above the selected-path budget remains viewable, but its
        tail is not sufficient evidence for selecting ancestry or acquiring a
        Writer. Other decode and identity failures remain errors.
        """

        return await read_transcript_history_or_recent(
            lambda: self.preview_resume_history(session_id),
            lambda: self.preview_resume_recent_page(session_id),
        )

    async def preview_resume_recent_page(
        self, session_id: str | Path, *, segment_bytes: int = 64 * 1024,
    ) -> CodingResumeRecentPage:
        """Observe bounded head/tail data through the original history owner.

        The page is an unverified display, not selected ancestry or activation
        input. It shares the original read capacity and native close settlement.
        """

        if type(segment_bytes) is not int or not 1 <= segment_bytes <= 1024 * 1024:
            raise ValueError("invalid Coding Resume history segment budget")

        def read(source: ResolvedDiscoveredSessionFile) -> CodingResumeRecentPage:
            return read_coding_resume_recent_page(source.path, segment_bytes=segment_bytes)

        return await self._preview_resume_data(session_id, read)

    async def _preview_resume_data(
        self,
        session_id: str | Path,
        reader: Callable[[ResolvedDiscoveredSessionFile], _ResumePreview],
    ) -> _ResumePreview:
        return await self._preview_session_history_data(
            session_id,
            reader,
            max_reads=2,
            error_prefix="coding_resume_history",
        )

    async def dispose_session_runtime(
        self,
        *,
        metadata: dict[str, object] | None = None,
    ) -> None:
        from loushang.coding.session.continuity import shutdown_coding_continuity

        await self._dispose_session_runtime_dependencies(
            shutdown_coding_continuity, metadata=metadata
        )
