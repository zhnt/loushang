"""Coding task content over the original current-Session Goal/Work binding."""

from __future__ import annotations

import hashlib
import json as json
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace

from loushang.harness.policy import ToolPolicySubject
from loushang.harness.workspace.git import observe_workspace_inventory
from loushang.harnesswork.goal import (
    GoalBasis,
    GoalError,
)
from loushang.harnesswork.goal.records import canonical
from loushang.harnesswork.goal.tasks import (
    TASK_LIMITS,
    TASK_POLICY,
    GoalTask,
    TaskPolicy,
)
from loushang.harnesswork.integrations.planning import trusted_planning_material
from loushang.harnesswork.integrations.session_goal import InteractiveTaskWork
from loushang.method.runtime import (
    MethodDomainProfile,
    MethodDomainRequest,
    MethodDomainRuntime,
    MethodPolicy,
    resolve_method_policy,
)

from ._goal_planning_limits import PlanningCallAllowance
from ._goal_planning_shared import BatchPlanningPolicy
from ._goal_planning_work import PlanningToolPolicy, publish_report
from ._goal_proposal import Action, ProposalRejected, parse_proposal
from ._verification_work import (
    inspect_verification,
    prepare_coding_verification_command,
)
from .goal import CodingGoal, _ordinary_goal_transport, _validate_goal_session
from .harnesswork import _create_coding_turn_executor

ACTION_EVIDENCE = {
    "inspect": frozenset({"task_report"}),
    "execute": frozenset({"task_report"}),
    "verify": frozenset({"report", "validation"}),
    "request_review": frozenset(),
    "stop": frozenset(),
}


def workspace_snapshot(root: Path):
    """Bounded identity, including dirty and new files; never used by progress."""
    return observe_workspace_inventory(
        root,
        max_files=10000,
        max_bytes=128 * 1024 * 1024,
        ignored_directories=frozenset({".git", ".venv", "node_modules", "__pycache__"}),
        error_type=GoalError,
        submodule_error="interactive Goal snapshot does not support Git submodules",
        file_limit_error="workspace snapshot exceeds 10000 files",
        external_link_error="workspace snapshot contains an external link",
        byte_limit_error="workspace snapshot exceeds 128 MiB",
    )


class _TaskAllowance(PlanningCallAllowance):
    _work_limits = TASK_LIMITS
    _work_retry_attempts = 1


class _TaskTools(PlanningToolPolicy):
    def evaluate(self, subject, /):
        if self.verification is not None:
            return super().evaluate(subject)
        policy = PlanningToolPolicy(
            self.workspace,
            write_paths=[
                Path(p.resolved_path).resolve()
                for p in subject.paths
                if p.resolved_path is not None
            ]
            if isinstance(subject, ToolPolicySubject)
            else [],
        )
        policy.step = self.step
        return policy.evaluate(subject)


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
    _prepare_task_verification = staticmethod(prepare_coding_verification_command)
    _inspect_task_verification = staticmethod(inspect_verification)
    _create_task_turn_executor = staticmethod(_create_coding_turn_executor)
    _publish_task_report = staticmethod(publish_report)

    @staticmethod
    def _workspace_snapshot(root):
        return workspace_snapshot(root)

    def method_identity(self, name):
        if name is None:
            return None
        runtime = MethodDomainRuntime(profile=MethodDomainProfile("coding"))
        turns = runtime.prepare_turns(
            MethodDomainRequest(
                "task contract", self.root, method_policy=MethodPolicy.explicit(name)
            )
        )
        return hashlib.sha256(canonical([vars(t) for t in turns]).encode()).hexdigest()

    def task_proposal(self, raw, *, known_evidence, contract):
        checks = contract.get("checks", [])

        class TaskAction(Action):
            @classmethod
            def parse(cls, name, targets):
                if name not in ACTION_EVIDENCE or not isinstance(targets, list):
                    raise ProposalRejected("unknown task action")
                if name == "verify":
                    if len(targets) != 1 or targets[0] not in [
                        f"check-{i + 1}" for i in range(len(checks))
                    ]:
                        raise ProposalRejected(
                            "verify requires one configured check ID"
                        )
                elif targets:
                    raise ProposalRejected("task action requires empty targets")
                return cls(name, tuple(targets))

            @property
            def required_requirements(self):
                return frozenset({"R1"})

        return parse_proposal(
            raw,
            known_evidence=known_evidence,
            action_type=TaskAction,
            requirement_ids={"R1"},
            expected_evidence=ACTION_EVIDENCE,
        )

    def _prepare_task_turns(self, basis, proposal):
        request = (
            "Implement this development goal using the existing file tools. "
            "Do not alter the accepted goal/checks/Method, do not claim completion.\n"
            + basis.goal.requirements[0].text
            + "\nNext action: "
            + proposal.rationale
        )
        method = self.contract(basis)["method"]
        return MethodDomainRuntime(
            profile=MethodDomainProfile("coding")
        ).prepare_turns(
            MethodDomainRequest(
                request,
                self.root,
                method_policy=MethodPolicy.explicit(method)
                if method
                else MethodPolicy.off(),
            )
        )


class _Policy(TaskPolicy, BatchPlanningPolicy, _Domain):
    async def prepare(self, basis, facts):
        await self.refresh()
        return await super().prepare(basis, facts)

    async def assess(self, basis, facts):
        if not facts.busy and not facts.unresolved:
            await self.refresh()
        return await super().assess(basis, facts)

    action_evidence = {name: sorted(values) for name, values in ACTION_EVIDENCE.items()}
    make_prompt = staticmethod(_prompt)
    planning_context = _Domain.planning_context
    bind_planned_action = _Domain.bind_planned_action


_PROFILE = SimpleNamespace(
    policy_id=TASK_POLICY, policy=_Policy, tool_policy=_TaskTools
)


class InteractiveGoal(CodingGoal):
    """One retained current-Session binding, with explicit task creation."""

    _allowances: dict[str, _TaskAllowance]

    @staticmethod
    def require_session_tools(session, workspace: Path) -> None:
        _ordinary_goal_transport(session)
        _validate_goal_session(session, workspace, True, ordinary=True)

    @classmethod
    async def attach(cls, *, session, **limits):
        owner = await cls._attach(session=session, profile=_PROFILE, **limits)
        owner._allowances = {}
        owner._policy._facts = owner.controller.facts
        return owner

    async def create_task(
        self, task: GoalTask, *, check_current: Callable[[], None] | None = None,
    ) -> str:
        def resolve_method() -> str | None:
            policy = resolve_method_policy(
                explicit_method=task.method,
                disabled=False,
                settings_manager=self._session.settings_manager,
            )
            return policy.selected_method if policy.mode != "off" else None

        def retain_allowance(goal_id: str, allowance: _TaskAllowance) -> None:
            self._allowances[goal_id] = allowance
            self._allowance = self._policy.allowance = allowance

        return await self._create_interactive_task(
            task,
            check_current=check_current,
            resolve_method=resolve_method,
            new_allowance=lambda: _TaskAllowance.from_stream(
                self._ordinary_transport,
                total_limit=task.max_model_calls,
                max_output_tokens=4096,
                checkpoint=self._check_current_transport,
            ),
            retain_allowance=retain_allowance,
        )

    def _open_for_commands(self):
        if self._policy is not None and self._policy.pending_review is not None:
            if self._closing or self._closed or self.controller.fenced:
                raise GoalError("Goal binding closing or fenced")
            return
        super()._open_for_commands()

    async def advance(self, goal_id, **command):
        self._allowance = self._policy.allowance = self._allowances[goal_id]
        return await super().advance(goal_id, **command)

    async def review_basis(self, goal_id):
        def project(basis: GoalBasis) -> str:
            snapshot, _ = self._policy.planning_context(basis)
            return self._policy.action_identity(basis, snapshot)

        return await self._observe_review_basis(
            goal_id, refresh=lambda: self._policy.refresh(), project=project,
        )

    def review_check_status(self, goal_id, snapshot) -> tuple[int, bool]:
        """Observe exactly the required check evidence used by review admission."""
        basis = self.controller._basis(goal_id)
        return self._policy.review_check_status(basis, snapshot)

    async def accept(self, goal_id, identity):
        return await self.review(
            goal_id, identity, approved=True, reason="user accepted current result"
        )

    async def review(self, goal_id, identity, *, approved, reason):
        return await self._advance_task_review(
            goal_id, identity, approved=approved, reason=reason,
            read_basis=lambda key: self.review_basis(key),
        )


def read_task_history(session, *, missing_ok: bool = False):
    """Read the original store without obtaining a new execution owner."""
    from loushang.harnesswork.goal import GoalHeader
    from loushang.harnesswork.integrations.goal_store import _read_cold_goal_history

    from ._goal_store import GoalJournal

    header = GoalHeader(session.session_id, session.session_id, TASK_POLICY)
    store = GoalJournal(
        Path(session.session_manager.get_session_dir()), header, read_only=True
    )
    with _read_cold_goal_history(store, missing_ok=missing_ok) as history:
        return history
