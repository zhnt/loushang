"""One bounded, disposable Product planning slot over Resource-owned work."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from weakref import ref as ref

from loushang.coding.composition.sets import CodingCompositionSetPlan
from loushang.coding.resume.activation_plan import (
    ActivationOwnerInputRefV1,
    SessionActivationPlanV1,
    _resume_domain_input_refs,
)
from loushang.coding.resume.activation_plan import (
    ResumePlanStaleError as ResumePlanStaleError,
)
from loushang.coding.resume.activation_plan import (
    build_session_activation_plan as build_session_activation_plan,
)
from loushang.coding.resume.activation_plan import (
    plan_coding_resume_async as plan_coding_resume_async,
)
from loushang.coding.resume.activation_plan import (
    require_current_resume_plan_inputs as require_current_resume_plan_inputs,
)
from loushang.coding.resume.activation_plan import (
    require_current_resume_plan_source as require_current_resume_plan_source,
)
from loushang.coding.resume.history import CodingResumeHistoryPreview
from loushang.harness.resources.loader import ResourceLoader
from loushang.harness.session.agent_product_runtime import (
    _SessionPlanningConfiguration,
    _SessionPlanningSlot,
)


@dataclass(frozen=True, slots=True)
class ResumePlanningConfiguration(
    _SessionPlanningConfiguration[
        CodingResumeHistoryPreview, CodingCompositionSetPlan, SessionActivationPlanV1
    ]
):
    """Observe the same Product-owned inputs for background and foreground planning."""

    current_composition: CodingCompositionSetPlan
    workspace_root: Path
    resource_loader: ResourceLoader
    subject_digest: Callable[[], str]
    policy_digest: Callable[[], str]
    max_work_units: int = 200
    time_budget_seconds: float = 5.0

    async def foreground(self, history: CodingResumeHistoryPreview) -> SessionActivationPlanV1:
        from loushang.coding.resume.activation_plan import plan_coding_resume_async

        return await self.plan(partial(plan_coding_resume_async, priority="foreground"), history)


class ResumePlanningSlot(
    _SessionPlanningSlot[
        SessionActivationPlanV1, CodingResumeHistoryPreview,
        CodingCompositionSetPlan, ActivationOwnerInputRefV1,
    ]
):
    """Retain at most one waiter and one completed data-only Plan.

    Resource retains native work and capacity after a waiter leaves. This slot
    owns only its reference; it never closes a shared ResourceLoader or retains
    selected Packages, receipts, journals, approval facts or Runtime authority.
    """

    _error_prefix = "coding_resume_planning"
    _stale_plan = ResumePlanStaleError

    _baseline_plan = property(lambda self: build_session_activation_plan)
    _resource_plan = property(lambda self: plan_coding_resume_async)
    _domain_plan_inputs = staticmethod(_resume_domain_input_refs)

    def _require_current_plan(
        self,
        plan: SessionActivationPlanV1,
        history: CodingResumeHistoryPreview,
        owner_inputs: Sequence[ActivationOwnerInputRefV1],
    ) -> None:
        require_current_resume_plan_source(plan, history)
        require_current_resume_plan_inputs(plan, owner_inputs)
