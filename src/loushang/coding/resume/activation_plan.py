"""Coding-owned, data-only Resume activation Plan envelope.

The envelope records observed identity and owner selection references. It is
discardable and never constitutes Writer, Plugin, Approval, or Worker authority.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial

from loushang.coding.composition.sets import (
    CodingCompositionSetPlan,
)
from loushang.coding.composition.sets import (
    resolve_coding_composition_set as resolve_coding_composition_set,
)
from loushang.coding.resume.composition_comparison import (
    CodingResumeCompositionComparisonV1,
    _compare_composition,
)
from loushang.coding.resume.composition_comparison import (
    compare_coding_resume_composition as compare_coding_resume_composition,
)
from loushang.harness.session._coding_resume_history import (
    MAX_CODING_RESUME_HISTORY_BYTES,
    CodingResumeHistoryPreview,
    read_coding_resume_snapshot,
)
from loushang.harness.session._resume_continuation import (
    ResumeActivationPlanner,
    _ActivationOwnerInputRecord,
    _ActivationOwnerSelectionRecord,
    _SessionActivationPlanRecord,
)
from loushang.harness.session.agent_product_runtime import (
    _SessionPlanningConfiguration,
    _SessionPlanningSlot,
)
from loushang.harness.transcript._coding_resume_projection import (
    project_coding_activation_attempt_path_v2 as project_coding_activation_attempt_path_v2,
)

_ACTIVATION_PLAN_MAX_REFS = 64
_ACTIVATION_PLAN_MAX_BYTES = 32 * 1024
_POLICY_INPUT_OWNER = "coding.policy"
_SUBJECT_INPUT_OWNER = "coding.subject"


_PLAN_LABEL = "Coding activation Plan"
_PLAN_DIGEST_DOMAIN = b"loushang.coding.session-activation-plan/v1\0"


class ResumePlanStaleError(ValueError):
    """The selected source or current composition changed after planning."""


@dataclass(frozen=True, slots=True)
class ActivationOwnerSelectionRefV1(_ActivationOwnerSelectionRecord):
    """Redacted reference to a selection computed by its original owner."""


@dataclass(frozen=True, slots=True)
class ActivationOwnerInputRefV1(_ActivationOwnerInputRecord):
    """Redacted input dependency only; it cannot prove a selected Resource."""


@dataclass(frozen=True, slots=True)
class SessionActivationPlanV1(
    _SessionActivationPlanRecord[CodingResumeCompositionComparisonV1, ActivationOwnerInputRefV1, ActivationOwnerSelectionRefV1]
):
    """Immutable Plan evidence awaiting live owner validation and admission."""

    composition_comparison: CodingResumeCompositionComparisonV1
    owner_inputs: tuple[ActivationOwnerInputRefV1, ...]
    owner_selections: tuple[ActivationOwnerSelectionRefV1, ...]


_activation_planner: ResumeActivationPlanner[
    CodingResumeHistoryPreview, CodingCompositionSetPlan, ActivationOwnerInputRefV1, SessionActivationPlanV1
] = ResumeActivationPlanner(
    resolve=resolve_coding_composition_set, stale=ResumePlanStaleError,
    compare=_compare_composition, project_path=project_coding_activation_attempt_path_v2,
    plan_type=SessionActivationPlanV1, input_type=ActivationOwnerInputRefV1,
    read_history=read_coding_resume_snapshot, history_budget=MAX_CODING_RESUME_HISTORY_BYTES,
    selection_type=ActivationOwnerSelectionRefV1,
    policy_owner=_POLICY_INPUT_OWNER, subject_owner=_SUBJECT_INPUT_OWNER,
    digest_domain=_PLAN_DIGEST_DOMAIN, label=_PLAN_LABEL,
    max_bytes=_ACTIVATION_PLAN_MAX_BYTES, max_refs=_ACTIVATION_PLAN_MAX_REFS,
)


ResumePlanningConfiguration: partial[
    _SessionPlanningConfiguration[CodingResumeHistoryPreview, CodingCompositionSetPlan, SessionActivationPlanV1]
] = partial(_SessionPlanningConfiguration, resource_plan=_activation_planner.plan_async)


class ResumePlanningSlot(
    _SessionPlanningSlot[
        SessionActivationPlanV1, CodingResumeHistoryPreview,
        CodingCompositionSetPlan, ActivationOwnerInputRefV1,
    ],
):
    """Bind the shared planning waiter to Coding's original activation facts."""

    _error_prefix = "coding_resume_planning"
    _stale_plan = ResumePlanStaleError
    _planner = _activation_planner


build_session_activation_plan = _activation_planner.build
plan_coding_resume = _activation_planner.plan
plan_coding_resume_async = _activation_planner.plan_async
require_current_resume_plan_source = _activation_planner.require_current_source
require_current_resume_plan_inputs = _activation_planner.require_current_inputs


__all__ = [
    "ActivationOwnerInputRefV1",
    "ActivationOwnerSelectionRefV1",
    "ResumePlanStaleError",
    "SessionActivationPlanV1",
    "build_session_activation_plan",
    "plan_coding_resume",
    "plan_coding_resume_async",
    "require_current_resume_plan_inputs",
    "require_current_resume_plan_source",
]
