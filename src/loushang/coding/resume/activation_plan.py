"""Coding-owned, data-only Resume activation Plan envelope.

The envelope records observed identity and owner selection references. It is
discardable and never constitutes Writer, Plugin, Approval, or Worker authority.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from loushang.coding.composition.sets import (
    CodingCompositionSetPlan,
)
from loushang.coding.composition.sets import (
    resolve_coding_composition_set as resolve_coding_composition_set,
)
from loushang.coding.resume.activation_projection_v2 import (
    project_coding_activation_attempt_path_v2 as project_coding_activation_attempt_path_v2,
)
from loushang.coding.resume.composition_comparison import (
    CodingResumeCompositionComparisonV1,
)
from loushang.coding.resume.composition_comparison import (
    compare_coding_resume_composition as compare_coding_resume_composition,
)
from loushang.coding.resume.history import CodingResumeHistoryPreview
from loushang.harness.resources.loader import ResourceLoader
from loushang.harness.session._resume_continuation import (
    ResumeActivationPlanner,
    require_activation_owner_reference,
    require_current_activation_plan_inputs,
)
from loushang.harness.session._resume_continuation import (
    checked_activation_plan_owner_refs as checked_activation_plan_owner_refs,
)
from loushang.harness.session._resume_continuation import (
    project_activation_plan_identity as project_activation_plan_identity,
)
from loushang.harness.session._resume_continuation import (
    require_activation_plan_workspace_root as require_activation_plan_workspace_root,
)
from loushang.harness.session._resume_continuation import (
    resume_plan_matches_history as resume_plan_matches_history,
)

_GENERATION = re.compile(r"[A-Za-z0-9._:-]{1,128}\Z")


_ACTIVATION_PLAN_MAX_REFS = 64
_ACTIVATION_PLAN_MAX_BYTES = 32 * 1024
_POLICY_INPUT_OWNER = "coding.policy"
_SUBJECT_INPUT_OWNER = "coding.subject"


_PLAN_LABEL = "Coding activation Plan"
_PLAN_DIGEST_DOMAIN = b"loushang.coding.session-activation-plan/v1\0"


class ResumePlanStaleError(ValueError):
    """The selected source or current composition changed after planning."""


@dataclass(frozen=True, slots=True)
class ActivationOwnerSelectionRefV1:
    """Redacted reference to a selection computed by its original owner."""

    owner_id: str
    fingerprint: str
    generation: str

    def __post_init__(self) -> None:
        require_activation_owner_reference(self)
        if (
            type(self.generation) is not str
            or _GENERATION.fullmatch(self.generation) is None
        ):
            raise ValueError("activation owner generation is invalid")


@dataclass(frozen=True, slots=True)
class ActivationOwnerInputRefV1:
    """Redacted input dependency only; it cannot prove a selected Resource."""

    owner_id: str
    fingerprint: str

    def __post_init__(self) -> None:
        require_activation_owner_reference(self, input_only=True)


@dataclass(frozen=True, slots=True)
class SessionActivationPlanV1:
    """Immutable Plan evidence awaiting live owner validation and admission."""

    plan_id: str
    session_id: str
    selected_leaf_id: str | None
    source_fingerprint: str
    source_content_digest: str
    ancestry_digest: str | None
    workspace_root: str
    composition_comparison: CodingResumeCompositionComparisonV1
    owner_inputs: tuple[ActivationOwnerInputRefV1, ...]
    owner_selections: tuple[ActivationOwnerSelectionRefV1, ...]
    status: Literal["needs_final_validation", "unavailable"]
    schema_version: int = 1


_activation_planner: ResumeActivationPlanner[
    CodingResumeHistoryPreview, CodingCompositionSetPlan, ActivationOwnerInputRefV1, SessionActivationPlanV1
] = ResumeActivationPlanner(
    resolve=resolve_coding_composition_set, stale=ResumePlanStaleError,
    compare=compare_coding_resume_composition, project_path=project_coding_activation_attempt_path_v2,
    construct=SessionActivationPlanV1, input_type=ActivationOwnerInputRefV1,
    selection_type=ActivationOwnerSelectionRefV1,
    policy_owner=_POLICY_INPUT_OWNER, subject_owner=_SUBJECT_INPUT_OWNER,
    digest_domain=_PLAN_DIGEST_DOMAIN, label=_PLAN_LABEL,
    max_bytes=_ACTIVATION_PLAN_MAX_BYTES, max_refs=_ACTIVATION_PLAN_MAX_REFS,
)


def _resume_domain_input_refs(
    *, policy_digest: str, subject_digest: str
) -> tuple[ActivationOwnerInputRefV1, ...]:
    return _activation_planner.domain_inputs(policy_digest=policy_digest, subject_digest=subject_digest)


def build_session_activation_plan(
    history: CodingResumeHistoryPreview,
    current_composition: CodingCompositionSetPlan,
    *,
    workspace_root: Path,
    owner_inputs: Sequence[ActivationOwnerInputRefV1] = (),
    owner_selections: Sequence[ActivationOwnerSelectionRefV1] = (),
) -> SessionActivationPlanV1:
    """Aggregate historical facts and existing owner choices without effects."""

    return _activation_planner.build(
        history, current_composition, workspace_root=workspace_root,
        owner_inputs=owner_inputs, owner_selections=owner_selections,
    )


def plan_coding_resume(
    history: CodingResumeHistoryPreview,
    current_composition: CodingCompositionSetPlan,
    *,
    workspace_root: Path,
    resource_loader: ResourceLoader,
    work_probe: Callable[[], None] | None = None,
) -> SessionActivationPlanV1:
    """Plan from already displayed history through the original Resource owner.

    This synchronous entry is shared by foreground and future background
    callers. It retains a redacted input fingerprint, never a borrowed Package
    handle, Resource receipt, selected Runtime, or execution authority.
    """

    return _activation_planner.plan(
        history, current_composition, workspace_root=workspace_root,
        resource_loader=resource_loader, work_probe=work_probe,
    )


async def plan_coding_resume_async(
    history: CodingResumeHistoryPreview,
    current_composition: CodingCompositionSetPlan,
    *,
    workspace_root: Path,
    resource_loader: ResourceLoader,
    subject_digest: str,
    policy_digest: str,
    max_work_units: int,
    time_budget_seconds: float,
    priority: Literal["foreground", "background"] = "background",
) -> SessionActivationPlanV1:
    """Build the same Plan envelope using bounded Resource-owned native work.

    Subject and policy digests are caller-observed input dependencies, not
    permission evidence. The awaiting Product owns its reference and cancels
    that Task when it no longer needs the result. Resource owns native work
    settlement; no Runtime, Writer, or selected Package escapes this entry.
    """

    return await _activation_planner.plan_async(
        history, current_composition, workspace_root=workspace_root, resource_loader=resource_loader,
        subject_digest=subject_digest, policy_digest=policy_digest, max_work_units=max_work_units,
        time_budget_seconds=time_budget_seconds, priority=priority,
    )


def require_current_resume_plan_source(
    plan: SessionActivationPlanV1,
    history: CodingResumeHistoryPreview,
) -> None:
    """Reject stale read evidence; live Writer and owner checks are separate."""

    if not isinstance(plan, SessionActivationPlanV1):
        raise TypeError(f"invalid {_PLAN_LABEL}")
    _activation_planner.require_current_source(plan, history)


def require_current_resume_plan_inputs(
    plan: SessionActivationPlanV1,
    current_owner_inputs: Sequence[ActivationOwnerInputRefV1],
) -> None:
    """Reject a Plan whose owner-observed input dependencies have changed.

    The caller must obtain fresh references from each original owner. Matching
    references are only a cache-validity check; they do not admit execution.
    """

    if not isinstance(plan, SessionActivationPlanV1):
        raise TypeError(f"invalid {_PLAN_LABEL}")
    require_current_activation_plan_inputs(
        current_owner_inputs, ActivationOwnerInputRefV1,
        recorded=lambda: plan.owner_inputs, label=_PLAN_LABEL, stale=ResumePlanStaleError,
    )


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
