"""Hosted Resume history-first planning and in-place first-input activation."""

from __future__ import annotations

from loushang.apphost.integrations._session_projection import (
    CodingHostedEventProjectionV1,
    CodingHostedSnapshotProjectionV1,
)
from loushang.apphost.integrations.session_control import (
    _HostedDeferredSession,
    _HostedResumeActivation,
)
from loushang.coding.composition.sets import (
    CodingCompositionSetPlan,
    resolve_coding_composition_set,
)
from loushang.coding.hosted.catalog import (
    CodingHostedCatalogError,
    CodingHostedResumeSourceV1,
)
from loushang.coding.hosted.session import CodingRealHostedSessionV1
from loushang.coding.hosted_workspace import CodingHostedWorkspace
from loushang.coding.resume.activation_plan import (
    ResumePlanningConfiguration,
    ResumePlanningSlot,
    SessionActivationPlanV1,
)
from loushang.coding.session.agent_session import AgentSession
from loushang.coding.session.manager import SessionManager
from loushang.harness.session.resume_history import CodingResumeHistoryPreview
from loushang.harness.transcript.resume_contracts import (
    CodingResumeRecoveryRequired,
)


class CodingDeferredHostedSessionV1(
    _HostedDeferredSession[
        CodingHostedSnapshotProjectionV1, CodingHostedEventProjectionV1,
        CodingRealHostedSessionV1, SessionManager, SessionActivationPlanV1,
        AgentSession,
    ]
):
    """One AppHost binding from detached history through first activation."""

    _approval_action = "Resume approval"
    _approval_publish_rollback = False
    _event_type = CodingHostedEventProjectionV1
    _source: CodingHostedResumeSourceV1[SessionManager]
    _hosted_workspace: CodingHostedWorkspace | None
    _closed_message = "coding_hosted_session_closed"
    _invalid_activation = CodingHostedCatalogError
    _planning_slot = staticmethod(ResumePlanningSlot)
    _planning_configuration = staticmethod(ResumePlanningConfiguration)
    _planning_subject_namespace = "coding.hosted.resume-plan/v1"
    _recovery_error = CodingResumeRecoveryRequired

    @staticmethod
    def _read_composition(history: CodingResumeHistoryPreview) -> CodingCompositionSetPlan:
        origin = history.header_preview.composition
        if origin is not None:
            try:
                return resolve_coding_composition_set(origin.set_id)
            except ValueError:
                # A retired ID is comparable but must never activate the default.
                pass
        return resolve_coding_composition_set()

    async def _current_plan(self) -> SessionActivationPlanV1:
        plan = await super()._current_plan()
        comparison = plan.composition_comparison
        if comparison.status == "changed":
            raise CodingResumeRecoveryRequired(comparison.difference_codes[0])
        return plan

    @staticmethod
    def _load_resume_activation() -> _HostedResumeActivation[
        AgentSession, CodingRealHostedSessionV1,
    ]:
        from loushang.coding.resume.continuation import (
            prepare_coding_resume_continuation,
            prepare_first_input,
        )

        return _HostedResumeActivation(
            prepare_first_input=prepare_first_input,
            prepare_continuation=prepare_coding_resume_continuation,
            project=CodingRealHostedSessionV1,
        )


__all__ = ["CodingDeferredHostedSessionV1"]
