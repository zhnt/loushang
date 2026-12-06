"""Private local repository profile over the original Coding Goal owner and Work."""

from __future__ import annotations

from functools import partial

from loushang.coding.domain.app import CodingDomainApp
from loushang.foundation.platform_paths import (
    resolve_platform_home as resolve_platform_home,
)
from loushang.harness.transcript.source_reader import (
    TranscriptSourceReader as TranscriptSourceReader,
)
from loushang.harnesswork.goal.proposal import canonical_action_targets
from loushang.harnesswork.goal.records import canonical
from loushang.harnesswork.goal.tasks import (
    GoalPhaseBudget,
)
from loushang.harnesswork.goal.tasks import (
    host_verification_request as _host_request,  # noqa: F401
)
from loushang.harnesswork.integrations.goal_store import open_goal_transcript_reader
from loushang.harnesswork.integrations.planning import (
    RepositoryBatchPlanningPolicy,
    RepositoryGoalProfile,
    trusted_planning_material,
)
from loushang.harnesswork.integrations.repository_task import (
    read_repository_planning_limits,
)
from loushang.harnesswork.integrations.session_goal import (
    RepositoryCloseoutPolicy,
    _RepositoryGoalLifetime,
)
from loushang.harnesswork.integrations.verification import (
    validate_repository_check_result,
)

from ._goal_calculator import put, read
from ._goal_planning_shared import BatchPlanningPolicy
from ._goal_planning_work import PlanningToolPolicy, publish_report
from ._goal_proposal import LIMITS as DEFAULT_LIMITS
from ._goal_proposal import Action, ProposalRejected, _strings, parse_proposal
from ._goal_repository_review import REPOSITORY_REVIEW
from ._goal_repository_task import REPOSITORY_REQUIREMENT_IDS as REQUIREMENTS
from ._goal_repository_task import RepositoryTask, require_repository_closeout_budget
from ._goal_repository_task import digest as digest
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


def _repository_limits(task: RepositoryTask):
    """Optional bounded host-closeout policy, frozen with the private task."""
    return read_repository_planning_limits(
        task._read_manifest,
        defaults=LIMITS,
        decode_closeout=partial(
            require_repository_closeout_budget, invalid="invalid repository closeout budget",
        ),
        closeout_phases={
            "inspect_intents": 1,
            "repair_intents": 1,
            "verification_intents": 1,
            "review_intents": 1,
            "check_intents": 0,
        },
    )


EVIDENCE = {
    "inspect": frozenset({"repository_report"}),
    "implement": frozenset({"method_execution"}),
    "check": frozenset({"report", "validation"}),
    "verify_all": frozenset({"report", "validation"}),
    "stop": frozenset(),
}
_INVALID_TARGETS = "invalid repository targets"
_NO_SCOPE: tuple[tuple[str, ...], str, int | None] = ((), "verify_all/stop require empty targets", 0)
_ACTION_SCOPES: dict[str, tuple[tuple[str, ...], str, int | None]] = {
    "inspect": (("reader", "operations", "tests"), _INVALID_TARGETS, None),
    "implement": (("reader", "tests"), _INVALID_TARGETS, None),
    "check": (("reader", "regression"), _INVALID_TARGETS, 1),
}


def validate_check_result(result, check):
    """Validate a Repository Goal check at the original import path."""
    return validate_repository_check_result(result, check)


class RepositoryAction(Action):
    @classmethod
    def parse(cls, name, targets):
        selected = _strings(targets)
        if not isinstance(name, str) or name not in EVIDENCE:
            raise ProposalRejected("unknown repository action")
        scope = _ACTION_SCOPES.get(name, _NO_SCOPE)
        return cls(name, canonical_action_targets(selected, *scope, rejection=ProposalRejected))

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


class RepositoryProfile(RepositoryGoalProfile):
    limits = LIMITS
    policy_id = RepositoryTask.policy_id
    system_prompt = (
        "Pursue the bounded repository task. Planning turns return only requested JSON without tools. "
        "Implementation turns follow the protected Method and use read/edit/write only on allowed files. "
        "Do not run commands, alter tests to hide failures, change requirements or claim Goal completion."
    )

    _read_repository_limits = staticmethod(_repository_limits)
    _make_repository_tool_policy = staticmethod(PlanningToolPolicy)
    _write_repository_task = staticmethod(put)
    _repository_view_type = CodingGoalView
    _render_repository_view = staticmethod(_view)
    _open_repository_reader = staticmethod(open_goal_transcript_reader)

    @staticmethod
    def _repository_read_cleanup_error(owner, error):
        return RepositorySourceCleanupError(owner, error)

    @staticmethod
    def _execution_policy_type() -> type:
        from ._goal_execution_context import SessionExecutionPolicy

        return SessionExecutionPolicy

    def policy(self, **kwargs):
        return RepositoryPolicy(task=self.task, **kwargs)


class RepositorySourceCleanupError(RuntimeError):
    """Retain the independent cold reader; retry owner.close() on this object."""

    def __init__(self, owner, error):
        super().__init__("repository source reader cleanup pending")
        self.owner, self.error = owner, error


class RepositoryDomain(RepositoryCloseoutPolicy):
    """Coding vocabulary and Method bindings for repository Work."""

    _repository_domain = "coding"
    _repository_phase_budget = _CLOSEOUT_BUDGET
    _repository_review = REPOSITORY_REVIEW
    _read_repository_blob = staticmethod(read)
    _repository_limits_for_task = staticmethod(_repository_limits)
    _inspect_repository_verification = staticmethod(inspect_verification)
    _prepare_repository_verification = staticmethod(prepare_coding_repository_check)
    _new_repository_turn_executor = staticmethod(_create_coding_turn_executor)
    _publish_repository_report = staticmethod(publish_report)
    _prepare_recorded_repository_method = staticmethod(CodingDomainApp().prepare_recorded_turns)

    @staticmethod
    def _repository_delegation_key() -> str:
        from ._goal_delegation import KEY

        return KEY

    def _observe_repository_delegation(self, batch, run, reports):
        from ._goal_delegation_report import observe_delegation

        return observe_delegation(self, batch, run, reports)

    def _repository_repair_prompt(self, proposal, evidence):
        return (
            "Implement the admitted action.\n"
            + canonical(
                {
                    "proposal": proposal.data(),
                    "material": self.task.material(),
                    "evidence": evidence,
                    **(self.allowance.model_budget() if self.allowance is not None else {}),
                }
            )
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


class RepositoryPolicy(RepositoryBatchPlanningPolicy, BatchPlanningPolicy, RepositoryDomain):
    limits = LIMITS
    _observations = BatchPlanningPolicy._project_observations
    parse_proposal = staticmethod(parse_repository_proposal)
    make_prompt = staticmethod(prompt)
    planning_material = RepositoryDomain.planning_material
    _planning_call_failure = RepositoryDomain._planning_call_failure
    _observation_runs = RepositoryDomain._observation_runs
    _observed_work = RepositoryDomain._observed_work


class _RepositoryGoal(_RepositoryGoalLifetime, CodingGoal):
    """Coding-bound Repository Goal entry point."""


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
