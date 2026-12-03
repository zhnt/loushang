"""Private local repository profile over the original Coding Goal owner and Work."""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from dataclasses import replace
from functools import partial
from pathlib import Path
from types import SimpleNamespace
from typing import cast
from uuid import uuid4

from loushang.foundation.platform_paths import (
    resolve_platform_home as resolve_platform_home,
)
from loushang.harness.transcript.source_reader import (
    TranscriptSourceReader as TranscriptSourceReader,
)
from loushang.harnesswork.goal import (
    GoalBasis,
    GoalError,
    GoalFacts,
    PolicyStop,
    WorkCandidate,
)
from loushang.harnesswork.goal.records import canonical, plain
from loushang.harnesswork.goal.tasks import (
    GoalPhaseBudget,
)
from loushang.harnesswork.goal.tasks import host_verification_intent as _host_intent
from loushang.harnesswork.goal.tasks import (
    host_verification_request as _host_request,  # noqa: F401
)
from loushang.harnesswork.integrations.agent_session import (
    first_agent_invocation_failure,
)
from loushang.harnesswork.integrations.planning import (
    observe_cold_planning_policy,
    read_planning_transcript,
    trusted_planning_material,
)
from loushang.harnesswork.integrations.session import (
    PreparedSessionWorkTurn,
    SessionWorkTurn,
    project_prepared_session_work_turns,
)
from loushang.harnesswork.integrations.session_goal import (
    RepositoryCloseoutPolicy,
    _RepositoryGoalLifetime,
    prepare_goal_report_work,
    publish_workspace_change_report,
    settle_goal_report_work,
)
from loushang.harnesswork.integrations.verification import (
    read_repository_check_result,
    validate_repository_check_result,
)
from loushang.harnesswork.ports import WorkExecutionBinding
from loushang.method.loader import MethodLoader
from loushang.method.runtime import (
    MethodDomainProfile,
    MethodDomainRequest,
    MethodDomainRuntime,
    MethodPolicy,
)
from loushang.method.types import MethodDescriptor

from ._goal_calculator import put, read
from ._goal_planning_shared import BatchPlanningPolicy
from ._goal_planning_work import PlanningToolPolicy, publish_report
from ._goal_proposal import LIMITS as DEFAULT_LIMITS
from ._goal_proposal import Action, ProposalRejected, _strings, parse_proposal
from ._goal_repository_review import REPOSITORY_REVIEW, review_candidate
from ._goal_repository_task import RepositoryTask, require_repository_closeout_budget
from ._goal_repository_task import digest as digest
from ._goal_store import open_goal_transcript_reader
from ._verification_work import (
    inspect_verification,
    prepare_coding_repository_check,
)
from .goal import CodingGoal, CodingGoalView, _inspect_goal, _view
from .harnesswork import _create_coding_turn_executor

LIMITS = {**DEFAULT_LIMITS, "planning_intents": 8}
_CLOSEOUT_BUDGET = GoalPhaseBudget(
    phases=("planning", "inspect", "repair", "verification", "review", "check"),
    required_phases={
        "planning": ("planning", "repair", "verification", "review"),
        "inspect": ("inspect", "planning", "repair", "verification", "review"),
        "repair": ("repair", "verification", "review"),
        "verification": ("verification", "review"),
        "review": ("review",),
    },
    blocked_by={"planning": ("repair",), "inspect": ("repair",)},
)


def _prepare_repository_repair_turn(
    task_path: Path,
    workspace: Path,
    make_prompt: Callable[[], str],
) -> SessionWorkTurn | None:
    """Compile the protected repository Method and verify its repair shape."""
    descriptor = MethodDescriptor(
        **json.loads((task_path.parent / "method.json").read_bytes())
    )
    turns = MethodDomainRuntime(
        profile=MethodDomainProfile(domain="coding"),
        method_loader=cast(
            MethodLoader, SimpleNamespace(discover_methods=lambda cwd: [descriptor])
        ),
    ).prepare_turns(
        MethodDomainRequest(
            make_prompt(), workspace, method_policy=MethodPolicy.explicit(descriptor.id)
        )
    )
    prepared = project_prepared_session_work_turns(
        cast(Sequence[PreparedSessionWorkTurn], turns), images=None, follow_up_messages=()
    )
    if len(prepared) != 1:
        return None
    turn = prepared[0]
    if turn.step_id != "repair" or turn.planned_constraint or turn.audit_policy:
        return None
    return turn


def _repository_limits(task: RepositoryTask):
    """Optional bounded host-closeout policy, frozen with the private task."""
    config = json.loads(task._read_manifest())
    if "closeout_budget" not in config:
        return dict(LIMITS)
    return {
        **LIMITS,
        **require_repository_closeout_budget(
            config["closeout_budget"],
            invalid="invalid repository closeout budget",
        ),
        "inspect_intents": 1,
        "repair_intents": 1,
        "verification_intents": 1,
        "review_intents": 1,
        "check_intents": 0,
    }


REQUIREMENTS = frozenset(f"RC-0{i}" for i in range(1, 7))
EVIDENCE = {
    "inspect": frozenset({"repository_report"}),
    "implement": frozenset({"method_execution"}),
    "check": frozenset({"report", "validation"}),
    "verify_all": frozenset({"report", "validation"}),
    "stop": frozenset(),
}


def validate_check_result(result, check):
    """Validate a Repository Goal check at the original import path."""
    return validate_repository_check_result(result, check)


class RepositoryAction(Action):
    @classmethod
    def parse(cls, name, targets):
        selected = tuple(sorted(_strings(targets)))
        if not isinstance(name, str) or name not in EVIDENCE:
            raise ProposalRejected("unknown repository action")
        allowed = {
            "inspect": {"reader", "operations", "tests"},
            "implement": {"reader", "tests"},
            "check": {"reader", "regression"},
        }
        if name in allowed:
            if (
                not selected
                or not set(selected) <= allowed[name]
                or (name == "check" and len(selected) != 1)
            ):
                raise ProposalRejected("invalid repository targets")
        elif selected:
            raise ProposalRejected("verify_all/stop require empty targets")
        return cls(name, selected)

    @property
    def required_requirements(self):
        return frozenset() if self.name == "stop" else REQUIREMENTS


parse_repository_proposal = partial(
    parse_proposal,
    action_type=RepositoryAction,
    requirement_ids=REQUIREMENTS,
    expected_evidence=EVIDENCE,
)


def prompt(operation_id, content):
    return (
        "Choose one next action and a revisable route for the supplied repository task from its frozen requirements and current facts. "
        "Return ONE JSON object, no fences/tools. Keys exactly: next_action, targets, "
        "requirement_ids, rationale, expected_evidence, remaining_route, change_reason, evidence_refs. "
        "rationale/change_reason are strings <=2048 UTF-8 bytes; change_reason may be empty. "
        "targets/requirement_ids/expected_evidence/evidence_refs are string arrays. "
        "remaining_route is 1-6 objects with action and targets, first matching next_action. "
        "inspect targets: nonempty subset of reader,operations,tests. implement targets: reader,tests. "
        "check targets: exactly one of reader,regression. All checks include the independent contract. "
        "verify_all and stop targets: []. Every non-stop action covers RC-01 through RC-06. "
        "An implement Work may edit only the files declared in allowed_files; targets describe focus. "
        "Use actual failures to adjust the plan. The initial defect is established; implementation need not wait "
        "for another failed test. Only verify_all and independent human review can support completion. "
        "Do not change requirements, protected verifier, Method, paths, permissions or limits. "
        "evidence_refs must use supplied evidence IDs. expected_evidence must match: "
        + canonical({key: sorted(value) for key, value in EVIDENCE.items()})
        + trusted_planning_material(operation_id, content)
    )


class RepositoryProfile:
    limits = LIMITS
    policy_id = RepositoryTask.policy_id
    system_prompt = (
        "Pursue the bounded repository task. Planning turns return only requested JSON without tools. "
        "Implementation turns follow the protected Method and use read/edit/write only on allowed files. "
        "Do not run commands, alter tests to hide failures, change requirements or claim Goal completion."
    )

    def __init__(self, task, execution_policy=None):
        from ._goal_execution_context import SessionExecutionPolicy

        if execution_policy is not None and not isinstance(
            execution_policy, SessionExecutionPolicy
        ):
            raise GoalError("invalid repository Session policy")
        self.execution_policy = execution_policy
        self.task, self.requirements = task, task.requirements
        self.limits = _repository_limits(task)

    def tool_policy(self, root):
        if root != self.task.root:
            raise GoalError("repository workspace mismatch")
        return PlanningToolPolicy(
            root,
            read_paths={root / n for n in self.task.readable},
            write_paths={root / n for n in self.task.allowed},
        )

    def initial_metadata(self, root, blobs):
        return {
            "profile": self.policy_id,
            "task_sha256": self.task.digest,
            "initial_inventory": self.task.snapshot(),
            "planning_limits": self.limits,
            "task_ref": put(blobs, self.task.path.read_bytes(), "repository-task.json"),
        }

    def policy(self, **kwargs):
        return RepositoryPolicy(task=self.task, **kwargs)

    def inspect(
        self,
        workspace,
        directory,
        history,
        basis: GoalBasis,
        facts: GoalFacts,
        log,
        blobs,
    ):
        if basis.header.policy_id != self.policy_id or workspace.resolve() != self.task.root:
            raise GoalError("repository cold read identity mismatch")
        session_id = basis.header.session_id
        state = basis.goal
        try:
            manager = read_planning_transcript(history, directory, session_id, blobs)
        except (ValueError, OSError, KeyError) as error:
            return CodingGoalView(
                state,
                "unknown",
                "planning_history_unavailable",
                facts.unresolved,
                {"status": "unknown", "reason": str(error)},
            )
        def project(policy):
            assessment = policy.assess_now(basis, facts)
            return replace(
                _view(state, assessment, unresolved=facts.unresolved),
                planning=policy.trace(basis, facts),
            )

        return observe_cold_planning_policy(
            self.policy, project, workspace=workspace, history=history, blobs=blobs, event_log=log,
            session=SimpleNamespace(
                session_id=session_id, session_manager=manager, pending_message_count=0
            ),
            source=(open_goal_transcript_reader, RepositorySourceCleanupError),
        )


class RepositorySourceCleanupError(RuntimeError):
    """Retain the independent cold reader; retry owner.close() on this object."""

    def __init__(self, owner, error):
        super().__init__("repository source reader cleanup pending")
        self.owner, self.error = owner, error


class RepositoryDomain(RepositoryCloseoutPolicy):
    """Bind the Coding task and product policy to Repository Goal closeout."""

    _repository_phase_budget = _CLOSEOUT_BUDGET
    _repository_review = REPOSITORY_REVIEW
    _read_repository_blob = staticmethod(read)

    def __init__(
        self,
        *,
        task,
        workspace,
        session,
        blobs,
        event_log,
        prepared,
        allowance,
        tool_policy,
        history,
        transcript_source=None,
        execution_session=None, execution=None,
    ):
        self.task, self.root, self.session, self.blobs = task, workspace, session, blobs
        self.limits = _repository_limits(task)
        self.log, self.prepared = event_log, prepared
        self.allowance, self.tool_policy, self.history = allowance, tool_policy, history
        super().__init__()
        self.transcript_source = transcript_source
        self.execution_session = execution_session or session
        self.execution = execution
        self.delegation = None
        self.source_reader = None

    def _confirm_repository_delegation(self, candidate):
        from ._goal_delegation import KEY

        return KEY not in candidate.source or (
            self.delegation is not None
            and plain(candidate.source[KEY]) == plain(candidate.operation.payload.get(KEY))
            and self.delegation.confirm(plain(candidate.source[KEY]))
        )

    def planning_material(self, snapshot):
        material = {
            "acceptance": self.task.config["requirements"],
            "allowed_files": self.task.allowed,
            "inspect_files": self.task.config["inspect_files"],
            # Persist guidance in new inputs: changing prompt() would invalidate
            # provenance checks that reconstruct prompts for historical batches.
            "response_guidance": (
                "Return a compact, complete JSON object with all required keys. "
                "Use at most one short sentence each for rationale and change_reason; "
                "use an empty change_reason when the route has not changed. "
                "Do not repeat requirements, file contents or implementation code. "
                "Keep remaining_route short; one selected action is sufficient "
                "when no later action needs to be proposed. "
                "evidence_refs may contain only exact id values from the top-level "
                "evidence array in this input. If that array is empty, return "
                "evidence_refs: []. The Trusted planning operation and input sha256 "
                "identify this request, not evidence; never cite them as evidence. "
                "requirement_ids identify requirements, and expected_evidence names "
                "future outputs; neither supplies evidence_refs."
            ),
        }
        if "inspect_intents" in self.limits:
            material["host_closeout"] = {
                "model_actions": ["inspect", "implement", "stop"],
                "work_routes": [
                    ["planning", "repair", "verification", "review"],
                    [
                        "planning",
                        "inspect",
                        "planning",
                        "repair",
                        "verification",
                        "review",
                    ],
                ],
                "instruction": "Work routes describe phases, not proposal action names. Use only model_actions in next_action and remaining_route. Phase slots also require sufficient total remaining Work/command budget; listed routes are not execution grants. Inspect only if needed and affordable; implementation receives the full allowed source. After one implement Work, the host selects full verification and independent review.",
            }
        return material

    def _verification(self, batch, run):
        evidence = inspect_verification(
            self.log.query(), run_id=run.run_id, blobs=self.blobs
        )
        return read_repository_check_result(
            evidence, self.blobs, batch, package_digest=self.task.digest, run_id=run.run_id,
        )

    async def assess(self, basis, facts):
        return self.assess_now(basis, facts)

    def assess_now(self, basis, facts):
        return REPOSITORY_REVIEW.assess_repository(
            basis, facts,
            read_inputs=partial(self._current_inputs, basis),
            read_observations=lambda: self._observations(basis, facts),
            read_review_identity=partial(self._review_identity, basis),
            read_coverage=lambda: tuple(r.id for r in self.task.requirements),
            invalid_limit=3,
            stalled_limit=2,
        )

    def confirm_current(self, assessment):
        try:
            return self._current_inputs(assessment.basis)[0] == plain(
                assessment.proof["inventory"]
            )
        except (ValueError, OSError, KeyError):
            return False

    def _verification_candidate(self, basis, snapshot, check, op_id):
        return prepare_coding_repository_check(
            basis, snapshot, operation_id=op_id, check=check,
            package=self.task.path, package_digest=self.task.digest, workspace=self.root,
            read_python=lambda: self.task.config["python"],
        )

    def _implementation(self, basis, proposal, snapshot, source, tests, code, evidence):
        action = proposal.action
        if action.name == "stop":
            return PolicyStop("model_requested_stop:" + proposal.rationale)
        if "inspect_intents" in self.limits and (
            action.name not in {"inspect", "implement"}
            or not self._closeout_admits(
                basis, "repair" if action.name == "implement" else "inspect"
            )
        ):
            return PolicyStop("repository_closeout_budget")
        op_id = "goal-op-" + uuid4().hex
        common = {"inventory": snapshot, "basis": basis.identity}
        if action.name in {"check", "verify_all"}:
            check = "all" if action.name == "verify_all" else action.targets[0]
            return self._verification_candidate(basis, snapshot, check, op_id)
        if action.name == "inspect":
            executor = RepositoryReport(self, snapshot, targets=action.targets)
            return prepare_goal_report_work(
                basis, prepared=self.prepared, operation_id=op_id,
                operation_kind="InspectRepository", domain="coding", plan_id="inspect:" + op_id,
                step_id="inspect", binding=WorkExecutionBinding(executor, cancellation=executor),
                source={**common, "phase": "inspect"},
            )
        repair_turn = _prepare_repository_repair_turn(
            self.task.path,
            self.root,
            lambda: "Implement the admitted action.\n"
            + canonical(
                {
                    "proposal": proposal.data(),
                    "material": self.task.material(),
                    "evidence": evidence,
                    **(self.allowance.model_budget() if self.allowance is not None else {}),
                }
            ),
        )
        if repair_turn is None:
            raise GoalError("protected repository Method changed")
        operation, spec, original = _create_coding_turn_executor(
            self.execution_session, turns=(repair_turn,),
        ).prepare_submission(
            session_id=basis.header.session_id, operation_id=op_id,
            source=self.transcript_source if self.delegation is None else None,
        )
        if self.delegation is not None:
            from loushang.harness.multiagent import MultiAgentError

            from ._goal_delegation import KEY

            try:
                operation, scoped, selection = self.delegation.prepare(
                    basis, operation, spec, repair_turn
                )
            except MultiAgentError as error:
                return PolicyStop("child_session_admission:" + error.code)
            common[KEY] = selection
        else:
            scoped = self._scope_session_work(original, phase="repair")
        executor = RepositoryReport(self, snapshot, scoped)
        self.prepared[op_id] = WorkExecutionBinding(executor, cancellation=executor)
        return WorkCandidate(
            basis,
            operation,
            spec,
            {**common, "phase": "repair" if action.name == "implement" else "inspect"},
        )


class RepositoryPolicy(BatchPlanningPolicy, RepositoryDomain):
    limits = LIMITS
    _observations = BatchPlanningPolicy._project_observations
    parse_proposal = staticmethod(parse_repository_proposal)
    make_prompt = staticmethod(prompt)
    planning_material = RepositoryDomain.planning_material

    def _planning_call_failure(self, batch, run):
        """Read existing Work facts; a failed call is not an invalid model plan."""
        return first_agent_invocation_failure(
            self.log.query(operation_id=batch.operation_id),
            run_id=run.run_id,
            session_id=self.session.session_id,
        )

    def _observation_runs(self, basis, facts):
        history = self.history()
        if "inspect_intents" in self.limits:
            remaining = _CLOSEOUT_BUDGET.remaining(self._goal_batches(basis, history), self.limits)
            if any(slots < 0 for slots in remaining.values()):
                raise GoalError("repository closeout history exceeds budget")

        from ._goal_delegation_report import observe_delegation

        delegated_reports = {}
        for batch in self._goal_batches(basis, facts):
            _host_intent(batch, history)
            run = self._run(batch, facts)
            delegated = (
                observe_delegation(self, batch, run, delegated_reports)
                if run is not None
                else None
            )
            yield batch, run, delegated

    def _observed_work(self, basis, batch, run, evidence, knowledge, context):
        return self._project_repository_work(
            batch, run, knowledge, context,
            read_verification=self._verification,
            require_review=lambda value: REPOSITORY_REVIEW.require_work_report(
                basis, batch, value, evidence,
                policy_id=self.task.policy_id, task_digest=self.task.digest,
            ),
        )

    def _planning_remaining(self, basis, batches):
        remaining = super()._planning_remaining(basis, batches)
        if "inspect_intents" in self.limits:
            closeout = _CLOSEOUT_BUDGET.remaining(batches, self.limits)
            del closeout["planning_intents"]
            remaining.update(closeout)
        return remaining

    def _planning(self, basis, snapshot, evidence, routes, rejections):
        if not self._closeout_admits(basis, "planning"):
            return PolicyStop("repository_closeout_budget")
        return super()._planning(basis, snapshot, evidence, routes, rejections)

    async def prepare(self, basis, work_facts):
        return await self._prepare_repository_command(
            basis, work_facts,
            prepare_review=partial(review_candidate, self),
            prepare_planning=super().prepare,
        )


class RepositoryReport:
    def __init__(self, policy, before, delegate=None, targets=()):
        self.policy, self.before, self.delegate = policy, before, delegate
        self.targets = targets

    async def execute(self, operation, context):
        def read_targets(after):
            names = {
                name for target in self.targets
                for name in self.policy.task.config["inspect_files"][target]
            }
            return self.policy.task.read_files(sorted(names), after)

        await publish_workspace_change_report(
            self, operation, context, observe=lambda: self.policy.task.snapshot(),
            read_targets=read_targets,
            publish=lambda report: publish_report(
                self.policy.blobs, operation, context, report, role="repository_report",
            ),
        )

    async def cancel_and_wait(self, operation, context):
        return await settle_goal_report_work(self.delegate, operation, context)


class _RepositoryGoal(_RepositoryGoalLifetime, CodingGoal):
    def execution_contexts(self):
        self._open_for_commands()
        return self._delegation.views() if self._delegation is not None else ()

    def set_execution_context(self, choice):
        self._open_for_commands()
        if self._goal_command_active or self._delegation is None:
            raise GoalError("delegated context selection unavailable")
        self._delegation.select(choice)

    async def release_execution_context(self, ref):
        with self._hold_goal_command(busy_error="delegated context release unavailable"):
            if self._delegation is None:
                raise GoalError("delegated context release unavailable")
            await self._delegation.release(ref)


async def open_repository_goal(
    *,
    task,
    data_root,
    model=None,
    transcript_retained_until=None,
    execution_policy=None,
):
    return await _RepositoryGoal._open(
        workspace=task.root,
        data_root=data_root,
        model=model,
        model_planning=True,
        profile=RepositoryProfile(task, execution_policy),
        transcript_retained_until=transcript_retained_until,
    )


def inspect_repository_goal(*, task, data_root, session_id, goal_id):
    return _inspect_goal(
        workspace=task.root,
        data_root=data_root,
        session_id=session_id,
        goal_id=goal_id,
        profile=RepositoryProfile(task),
    )
