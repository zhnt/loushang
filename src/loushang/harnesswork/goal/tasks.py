"""Small task contracts and policies over the existing Goal batch selector.

Domain code supplies snapshots, action bindings and evidence readers. This
module never opens a Session, reads files, calls a model or executes a tool.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from hashlib import sha256

from .batch_planning import BatchPlanningPolicy
from .contracts import GoalAssessment, PolicyStop
from .records import GoalError, canonical, plain

TASK_POLICY = "interactive-task/v1"
TASK_LIMITS = {
    "work_intents": 24,
    "planning_intents": 8,
    "invalid_proposals": 3,
    "no_progress": 2,
    "planning_calls": 1,
    "repair_calls": 8,
    "provider_attempts": 1,
}


@dataclass(frozen=True)
class GoalTask:
    """Accepted content; requirements themselves remain in GoalState."""

    text: str
    checks: tuple[str, ...] = ()
    method: str | None = None
    max_model_calls: int = 8

    def __post_init__(self):
        if (
            not isinstance(self.text, str)
            or not self.text.strip()
            or len(self.text.encode()) > 16384
        ):
            raise GoalError("Goal text must contain 1–16384 UTF-8 bytes")
        object.__setattr__(self, "checks", tuple(self.checks))
        if (
            type(self.max_model_calls) is not int
            or not 1 <= self.max_model_calls <= 32
            or len(self.checks) > 8
            or any(
                not isinstance(c, str) or not c.strip() or len(c.encode()) > 4096
                for c in self.checks
            )
            or (
                self.method is not None
                and (not isinstance(self.method, str) or not self.method.strip())
            )
        ):
            raise GoalError("invalid Goal checks, method or call allowance")

    def data(self):
        return {
            "version": 1,
            "checks": list(self.checks),
            "method": self.method,
            "max_model_calls": self.max_model_calls,
            "acceptance": "human_required",
        }


_TRUSTED_REVIEW_IDENTITY = {
    "policy_id",
    "scope_id",
    "session_id",
    "goal_id",
    "revision",
    "epoch",
    "task_sha256",
    "inventory",
    "verification_operation_id",
    "verification_run_id",
}


@dataclass(frozen=True, slots=True)
class TrustedReviewRecord:
    """Freeze and validate the human decision attached to a verified snapshot."""

    requirements: frozenset[str]
    approval_coverage: frozenset[str]

    def validate(self, value):
        if not isinstance(value, dict) or set(value) != {
            "version",
            "command_id",
            "review_id",
            "identity",
            "decision",
            "reviewer",
            "reason",
            "coverage",
            "findings",
        }:
            raise GoalError("invalid review fields")
        if type(value["version"]) is not int or value["version"] != 1:
            raise GoalError("unsupported review version")
        for key in ("command_id", "review_id", "reviewer", "reason"):
            if not isinstance(value[key], str) or not value[key].strip():
                raise GoalError("invalid review text")
        if value["decision"] not in ("approved", "rejected"):
            raise GoalError("invalid review decision")
        identity = value["identity"]
        if not isinstance(identity, dict) or set(identity) != _TRUSTED_REVIEW_IDENTITY:
            raise GoalError("invalid review identity")
        for key in _TRUSTED_REVIEW_IDENTITY - {"inventory", "revision", "epoch"}:
            if not isinstance(identity[key], str) or not identity[key].strip():
                raise GoalError("invalid review identity text")
        if any(
            type(identity[k]) is not int or identity[k] < 1 for k in ("revision", "epoch")
        ):
            raise GoalError("invalid review revision")
        if not isinstance(identity["inventory"], dict) or not identity["inventory"]:
            raise GoalError("invalid review inventory")
        coverage = value["coverage"]
        if (
            not isinstance(coverage, list)
            or any(not isinstance(v, str) for v in coverage)
            or len(coverage) != len(set(coverage))
            or not set(coverage) <= self.requirements
        ):
            raise GoalError("invalid review coverage")
        findings = value["findings"]
        if not isinstance(findings, list):
            raise GoalError("invalid review findings")
        for finding in findings:
            if (
                not isinstance(finding, dict)
                or set(finding) != {"requirement_id", "evidence", "expected", "actual"}
                or any(not isinstance(v, str) or not v.strip() for v in finding.values())
                or finding["requirement_id"] not in coverage
            ):
                raise GoalError(
                    "review requires a covered requirement and concrete finding"
                )
        if value["decision"] == "approved":
            if findings or not self.approval_coverage <= set(coverage):
                raise GoalError(
                    "approval requires scope coverage and no unresolved findings"
                )
        elif not findings:
            raise GoalError("rejection requires concrete findings")
        if len(canonical(value).encode()) > 32 * 1024:
            raise GoalError("review exceeds bounded content size")


    def value(self, **fields):
        # Freeze the caller's mutable collections before any suspension.
        value = json.loads(canonical({"version": 1, **fields}))
        self.validate(value)
        return value

    @staticmethod
    def fingerprint(value):
        return sha256(canonical(value).encode()).hexdigest()


class TaskPolicy(BatchPlanningPolicy):
    """Domain mixin after BatchPlanningPolicy; no second proposal-selection loop."""

    limits = TASK_LIMITS
    _observations = BatchPlanningPolicy._project_observations

    def _observed_work(self, basis, batch, run, evidence, knowledge, context):
        if run.status == "cancelled":
            return None, None
        phase = batch.source["phase"]
        result = self.action_result(batch, run)
        item = {
            "id": batch.operation_id,
            "phase": phase,
            "status": run.status,
            "revision": batch.revision,
            "result": result,
        }
        progress = (
            result["inventory"] != plain(batch.source["inventory"])
            if phase == "repair"
            else None
        )
        return item, progress

    async def prepare(self, basis, facts):
        snapshot, _ = self.planning_context(basis)
        if self.pending_review is not None:
            return self.review_candidate(basis, snapshot)
        if (
            sum(b.goal_id == basis.goal.id for b in facts.batches)
            >= basis.goal.limit - 2
        ):
            return PolicyStop("closeout_capacity_reserved")
        return await super().prepare(basis, facts)

    def confirm_resume(self, basis, facts):
        return not facts.busy and not facts.unresolved

    async def assess(self, basis, facts):
        if facts.busy or facts.unresolved:
            return GoalAssessment(basis, "needs_user", "execution_unresolved")
        snapshot, _ = self.planning_context(basis)
        evidence, _, _, _, invalid, stalled = self._observations(basis, facts)
        for batch in reversed(facts.batches):
            if (
                batch.goal_id == basis.goal.id
                and batch.revision == basis.goal.revision
                and batch.epoch == basis.goal.epoch
                and batch.source.get("phase") == "review"
            ):
                run = self._run(batch, facts)
                if run is not None and run.status == "completed":
                    result = self.action_result(batch, run)
                    if (
                        result["inventory"] != snapshot
                        or result["approved"] is not True
                    ):
                        continue
                    try:
                        checks = self.review_dependencies(basis, snapshot)
                    except GoalError as error:
                        return GoalAssessment(basis, "needs_user", str(error))
                    if (
                        result["inventory"] == snapshot
                        and result["approved"]
                        and result.get("checks") == checks
                    ):
                        return GoalAssessment(
                            basis,
                            "satisfied",
                            "user_accepted_current_result",
                            coverage=tuple(r.id for r in basis.goal.requirements),
                            operations=(batch.operation_id,),
                            proof=result,
                        )
        if self.pending_review is not None:
            return GoalAssessment(basis, "more_evidence", "record_user_review")
        if (
            invalid >= self.limits["invalid_proposals"]
            or stalled >= self.limits["no_progress"]
        ):
            return GoalAssessment(basis, "needs_user", "planning_limit_or_no_progress")
        return GoalAssessment(basis, "more_evidence", "work_remaining")

    def confirm_current(self, assessment):
        try:
            return self.history().goal(
                assessment.basis.goal.id
            ) == assessment.basis.goal and self.planning_context(assessment.basis)[
                0
            ] == plain(assessment.proof["inventory"])
        except (ValueError, OSError, KeyError):
            return False

    def contract(self, basis):
        contract = plain(basis.goal.metadata["task_contract"])
        if (
            contract.get("version") != 1
            or contract.get("acceptance") != "human_required"
            or basis.header.policy_id != TASK_POLICY
        ):
            raise GoalError("unsupported interactive task contract")
        return contract

    def planning_material(self, snapshot):
        return {
            "task_contract": self.current_contract,
            "actions": self.action_evidence,
            "remaining_model_calls": self.allowance.total_limit
            - self.allowance.total_calls,
            "note": "Execute uses original file tools. Verify selects a check ID. Only user review completes.",
        }

    def action_identity(self, basis, snapshot):
        return canonical(
            {
                "scope": basis.header.scope_id,
                "session": basis.header.session_id,
                "goal_id": basis.goal.id,
                "revision": basis.goal.revision,
                "epoch": basis.goal.epoch,
                "contract": self.contract(basis),
                "inventory": snapshot,
            }
        )
