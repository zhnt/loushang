"""Coding task content over the original current-Session Goal/Work binding."""

from __future__ import annotations

from types import SimpleNamespace

from loushang.coding.domain.app import CodingDomainApp
from loushang.harnesswork.goal.tasks import (
    TASK_LIMITS,
    TASK_POLICY,
)
from loushang.harnesswork.integrations.planning import (
    WorkspaceTaskToolPolicy,
    trusted_planning_material,
)
from loushang.harnesswork.integrations.session_goal import (
    InteractiveSessionTaskPolicy,
    InteractiveTaskWork,
    _InteractiveGoalLifetime,
)
from loushang.method.runtime import resolve_method_policy

from ._goal_planning_limits import PlanningCallAllowance
from ._goal_planning_shared import BatchPlanningPolicy
from ._goal_proposal import ProposalRejected, parse_proposal
from ._verification_work import (
    inspect_verification,
    prepare_coding_verification_command,
)
from .goal import CodingGoal
from .harnesswork import CODING_WORK_PROFILE


class _TaskAllowance(PlanningCallAllowance):
    _work_limits = TASK_LIMITS
    _work_retry_attempts = 1


def _prompt(operation_id, content):
    return (
        "Choose the next bounded development action from actual evidence. Return only JSON: "
        "next_action, targets, requirement_ids, rationale, expected_evidence, remaining_route, "
        "change_reason, evidence_refs. requirement_ids must be [R1]. rationale is the specific "
        "instruction for this action (<=2048 UTF-8 bytes). remaining_route is 1-6 objects with "
        "action and targets, beginning with next_action/targets. Use [] targets except verify, "
        "which requires one configured check ID. expected_evidence must match expected_evidence_by_action in material. "
        "Do not change the requirement, checks, Method or budget. Request review when ready; "
        "a model cannot approve completion. Explain material route changes using evidence IDs. "
        "Preserve the full requested end state: never narrow the goal to an easier subset "
        "just to pass checks. Each repair step must change authoritative workspace state "
        "or produce new evidence; restating status without progress is not acceptable. "
        "If the same genuine blocker persists, explain the concrete missing input or "
        "external condition in rationale rather than inventing busywork. "
        + trusted_planning_material(operation_id, content)
    )


class _Domain(InteractiveTaskWork):
    _task_domain = "coding"
    _decode_task_proposal = staticmethod(parse_proposal)
    _task_proposal_rejection = ProposalRejected
    _prepare_task_verification = staticmethod(prepare_coding_verification_command)
    _inspect_task_verification = staticmethod(inspect_verification)
    _repair_work_profile = CODING_WORK_PROFILE
    _prepare_task_method = staticmethod(CodingDomainApp().prepare_selected_turns)

    @staticmethod
    def _task_repair_prompt(basis, proposal):
        return (
            "Pursue this development goal. For coding or file tasks, use the existing file tools; "
            "for pure calculation, analysis, or Q&A, answer directly in your final response "
            "without creating unnecessary workspace files (the host records task_report automatically). "
            "Do not alter the accepted goal/checks/Method, do not claim completion. "
            "Optimize for movement toward the requested end state, not the smallest "
            "stable-looking subset.\n"
            + basis.goal.requirements[0].text
            + "\nNext action: "
            + proposal.rationale
        )


class _Policy(InteractiveSessionTaskPolicy, BatchPlanningPolicy, _Domain):
    make_prompt = staticmethod(_prompt)


_PROFILE = SimpleNamespace(
    policy_id=TASK_POLICY, policy=_Policy, tool_policy=WorkspaceTaskToolPolicy
)


class InteractiveGoal(_InteractiveGoalLifetime, CodingGoal):
    """One retained current-Session binding, with explicit task creation."""

    _task_allowance_type = _TaskAllowance
    _task_profile = _PROFILE

    @staticmethod
    def _select_task_method(
        explicit: str | None, settings_manager: object
    ) -> str | None:
        policy = resolve_method_policy(
            explicit_method=explicit,
            disabled=False,
            settings_manager=settings_manager,
        )
        return policy.selected_method if policy.mode != "off" else None
