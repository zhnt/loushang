"""Coding task content over the original current-Session Goal/Work binding."""

from __future__ import annotations

import json as json
from functools import partial
from pathlib import Path
from types import SimpleNamespace

from loushang.coding.domain.app import CodingDomainApp
from loushang.harnesswork.goal.tasks import (
    TASK_LIMITS,
    TASK_POLICY,
)
from loushang.harnesswork.goal.tasks import (
    GoalTask as GoalTask,
)
from loushang.harnesswork.integrations.goal_store import read_session_goal_history
from loushang.harnesswork.integrations.planning import (
    WorkspaceTaskToolPolicy,
    trusted_planning_material,
)
from loushang.harnesswork.integrations.session_goal import (
    InteractiveSessionTaskPolicy,
    InteractiveTaskWork,
    _InteractiveGoalLifetime,
)
from loushang.harnesswork.integrations.session_goal import (
    observe_interactive_task_inventory as workspace_snapshot,  # noqa: F401
)
from loushang.method.runtime import resolve_method_policy

from ._goal_planning_limits import PlanningCallAllowance
from ._goal_planning_shared import BatchPlanningPolicy
from ._goal_planning_work import publish_report
from ._goal_proposal import ProposalRejected, parse_proposal
from ._verification_work import (
    inspect_verification,
    prepare_coding_verification_command,
)
from .goal import CodingGoal, _ordinary_goal_transport, _validate_goal_session
from .harnesswork import _create_coding_turn_executor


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
        "which requires one configured check ID. expected_evidence must match actions in material. "
        "Do not change the requirement, checks, Method or budget. Request review when ready; "
        "a model cannot approve completion. Explain material route changes using evidence IDs. "
        + trusted_planning_material(operation_id, content)
    )


class _Domain(InteractiveTaskWork):
    _task_domain = "coding"
    _decode_task_proposal = staticmethod(parse_proposal)
    _task_proposal_rejection = ProposalRejected
    _prepare_task_verification = staticmethod(prepare_coding_verification_command)
    _inspect_task_verification = staticmethod(inspect_verification)
    _create_task_turn_executor = staticmethod(_create_coding_turn_executor)
    _publish_task_report = staticmethod(publish_report)
    _prepare_task_method = staticmethod(CodingDomainApp().prepare_selected_turns)

    @staticmethod
    def _task_repair_prompt(basis, proposal):
        return (
            "Implement this development goal using the existing file tools. "
            "Do not alter the accepted goal/checks/Method, do not claim completion.\n"
            + basis.goal.requirements[0].text
            + "\nNext action: "
            + proposal.rationale
        )


class _Policy(InteractiveSessionTaskPolicy, BatchPlanningPolicy, _Domain):
    make_prompt = staticmethod(_prompt)
    planning_context = _Domain.planning_context
    bind_planned_action = _Domain.bind_planned_action


_PROFILE = SimpleNamespace(
    policy_id=TASK_POLICY, policy=_Policy, tool_policy=WorkspaceTaskToolPolicy
)


class InteractiveGoal(_InteractiveGoalLifetime, CodingGoal):
    """One retained current-Session binding, with explicit task creation."""

    _task_allowance_type = _TaskAllowance

    @staticmethod
    def _select_task_method(explicit: str | None, settings_manager: object) -> str | None:
        policy = resolve_method_policy(
            explicit_method=explicit, disabled=False, settings_manager=settings_manager,
        )
        return policy.selected_method if policy.mode != "off" else None

    @staticmethod
    def require_session_tools(session, workspace: Path) -> None:
        _ordinary_goal_transport(session)
        _validate_goal_session(session, workspace, True, ordinary=True)

    @classmethod
    async def attach(cls, *, session, **limits):
        owner = await cls._attach(session=session, profile=_PROFILE, **limits)
        owner._initialize_task_history()
        return owner


def read_task_history(session, *, missing_ok: bool = False):
    """Read the original store without obtaining a new execution owner."""
    from loushang.harnesswork.integrations.goal_store import GoalJournal

    return read_session_goal_history(
        session_id=session.session_id,
        session_directory=Path(session.session_manager.get_session_dir()),
        policy_id=TASK_POLICY,
        new_read_only_store=partial(GoalJournal, read_only=True),
        missing_ok=missing_ok,
    )
