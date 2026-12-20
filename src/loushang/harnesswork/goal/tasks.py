"""Small task contracts and policies over the existing Goal batch selector.

Domain code supplies snapshots, action bindings and evidence readers. This
module never opens a Session, reads files, calls a model or executes a tool.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from hashlib import sha256
from types import MappingProxyType
from typing import Any

from .batch_planning import BatchPlanningPolicy
from .contracts import GoalAssessment, GoalBasis, GoalFacts, PolicyStop
from .proposal import PlanningAction, canonical_action_targets
from .records import GoalBatch, GoalError, GoalHistory, canonical, plain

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


INTERACTIVE_TASK_ACTION_EVIDENCE = MappingProxyType(
    {
        "inspect": frozenset({"task_report"}),
        "execute": frozenset({"task_report"}),
        "verify": frozenset({"report", "validation"}),
        "request_review": frozenset(),
        "stop": frozenset(),
    }
)


def decode_interactive_task_proposal(
    raw,
    *,
    known_evidence,
    contract,
    decode,
    rejection: type[GoalError],
):
    """Admit only actions and check IDs in the original interactive task contract."""
    checks = contract.get("checks", [])

    class TaskAction(PlanningAction):
        @classmethod
        def parse(cls, name, targets):
            if name not in INTERACTIVE_TASK_ACTION_EVIDENCE or not isinstance(
                targets, list
            ):
                raise rejection("unknown task action")
            if name == "verify":
                allowed = (
                    tuple(f"check-{index + 1}" for index in range(len(checks)))
                    if len(targets) == 1
                    else ()
                )
                message, count = "verify requires one configured check ID", 1
            else:
                allowed = ()
                message, count = "task action requires empty targets", 0
            return cls(
                name,
                canonical_action_targets(
                    targets, allowed, message, count, rejection=rejection
                ),
            )

        @property
        def required_requirements(self):
            return frozenset({"R1"})

    return decode(
        raw,
        known_evidence=known_evidence,
        action_type=TaskAction,
        requirement_ids={"R1"},
        expected_evidence=INTERACTIVE_TASK_ACTION_EVIDENCE,
    )


def review_identity_digest(identity: str) -> str:
    return sha256(identity.encode()).hexdigest()


def changed_review_paths(
    paths: Iterable[str],
    snapshot: Mapping[str, object],
    initial: Mapping[str, object],
) -> list[str]:
    return [path for path in sorted(paths) if snapshot.get(path) != initial.get(path)]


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
            type(identity[k]) is not int or identity[k] < 1
            for k in ("revision", "epoch")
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
                or any(
                    not isinstance(v, str) or not v.strip() for v in finding.values()
                )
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

    def value_from_response(
        self,
        response: object,
        *,
        command_id: str,
        review_id: str,
        identity: Mapping[str, Any],
        reviewer: str,
    ) -> dict[str, Any]:
        """Bind a reviewer's response to the host-owned command and evidence identity."""
        fields = ("decision", "reason", "coverage", "findings")
        if not isinstance(response, dict) or set(response) - {"reviewer"} != set(
            fields
        ):
            raise ValueError("invalid reviewer response")
        if response.get("reviewer", reviewer) != reviewer:
            raise ValueError("reviewer identity mismatch")
        return self.value(
            command_id=command_id,
            review_id=review_id,
            identity=identity,
            reviewer=reviewer,
            **{key: response[key] for key in fields},
        )

    @staticmethod
    def fingerprint(value):
        return sha256(canonical(value).encode()).hexdigest()

    def is_replay(
        self,
        history: GoalHistory,
        goal_id: str,
        value: Mapping[str, Any],
    ) -> bool:
        """Return only a replay of the exact recorded review, or reject reuse."""
        command_id, review_id = value["command_id"], value["review_id"]
        fingerprint = self.fingerprint(value)
        matches = [
            batch
            for batch in history.batches
            if batch.command_id == command_id
            or batch.source.get("review_id") == review_id
        ]
        if matches:
            if (
                len(matches) != 1
                or matches[0].goal_id != goal_id
                or matches[0].command_id != command_id
                or matches[0].source.get("review_sha256") != fingerprint
            ):
                raise GoalError("review id or command reused with different content")
            return True
        if command_id in history.commands:
            raise GoalError("command has no matching review intent")
        return False

    @staticmethod
    def current_verification(
        basis: GoalBasis,
        evidence: Iterable[Mapping[str, Any]],
        inventory: object,
    ) -> dict[str, Any] | None:
        """Select the last full verification for this revision and snapshot."""
        latest = None
        for row in evidence:
            if (
                row["phase"] == "verification"
                and row["revision"] == basis.goal.revision
                and row["epoch"] == basis.goal.epoch
                and row["result"]["inventory"] == inventory
            ):
                latest = row["result"]
        return latest

    @staticmethod
    def verification_identity(
        basis: GoalBasis,
        result: Mapping[str, Any],
        *,
        policy_id: str,
        task_digest: str,
        batch: GoalBatch | None = None,
    ) -> dict[str, Any]:
        return {
            "policy_id": policy_id,
            "scope_id": basis.header.scope_id,
            "session_id": basis.header.session_id,
            "goal_id": basis.goal.id if batch is None else batch.goal_id,
            "revision": basis.goal.revision if batch is None else batch.revision,
            "epoch": basis.goal.epoch if batch is None else batch.epoch,
            "task_sha256": task_digest,
            "inventory": result["inventory"],
            "verification_operation_id": result["identity"]["operation_id"],
            "verification_run_id": result["run_id"],
        }

    def require_work_report(
        self,
        basis: GoalBasis,
        batch: GoalBatch,
        value: dict[str, Any],
        evidence: Iterable[Mapping[str, Any]],
        *,
        policy_id: str,
        task_digest: str,
    ) -> None:
        """Rejoin the recorded review with its exact verification and intent."""
        self.validate(value)
        original = next(
            (
                row["result"]
                for row in evidence
                if row["phase"] == "verification"
                and row["id"] == value["identity"]["verification_operation_id"]
            ),
            None,
        )
        if original is None:
            raise GoalError("review verification missing")
        identity = self.verification_identity(
            basis, original, policy_id=policy_id, task_digest=task_digest, batch=batch
        )
        if (
            value["identity"] != identity
            or value["command_id"] != batch.command_id
            or self.fingerprint(value) != batch.source.get("review_sha256")
            or value["review_id"] != batch.source.get("review_id")
            or identity["inventory"] != plain(batch.source["inventory"])
            or (value["decision"] == "approved" and not original["passed"])
        ):
            raise GoalError("review identity or content mismatch")

    @staticmethod
    def require_work_basis(
        basis: GoalBasis, value: Mapping[str, Any], inventory: object
    ) -> None:
        """Require the fresh inventory and the current Goal revision and epoch."""
        identity = value["identity"]
        if (
            inventory != identity["inventory"]
            or identity["goal_id"] != basis.goal.id
            or identity["revision"] != basis.goal.revision
            or identity["epoch"] != basis.goal.epoch
        ):
            raise GoalError("review basis changed")

    def work_source(
        self,
        basis: GoalBasis,
        value: Mapping[str, Any],
        inventory: object,
    ) -> dict[str, object]:
        return {
            "phase": "review",
            "basis": basis.identity,
            "inventory": inventory,
            "review_id": value["review_id"],
            "review_sha256": self.fingerprint(value),
        }

    @staticmethod
    def require_unreviewed(
        history: GoalHistory,
        goal_id: str,
        identity: Mapping[str, Any],
    ) -> None:
        """Reject a second review of the same verified candidate."""
        for batch in history.batches:
            if (
                batch.goal_id == goal_id
                and batch.source.get("phase") == "review"
                and batch.revision == identity["revision"]
                and batch.epoch == identity["epoch"]
                and plain(batch.source["inventory"]) == identity["inventory"]
            ):
                raise GoalError("same candidate already reviewed; conflicting review")

    def assess_repository(
        self,
        basis: GoalBasis,
        facts: GoalFacts,
        *,
        read_inventory: Callable[[], Mapping[str, Any]],
        read_observations: Callable[
            [], tuple[list[dict[str, Any]], object, object, int, int, int]
        ],
        read_review_identity: Callable[[Mapping[str, Any]], Mapping[str, object]],
        read_coverage: Callable[[], tuple[str, ...]],
        invalid_limit: int,
        stalled_limit: int,
    ) -> GoalAssessment:
        """Assess only current verification and its exact review evidence."""
        try:
            snapshot = read_inventory()
            if facts.busy or facts.unresolved:
                return GoalAssessment(basis, "more_evidence", "work_busy_or_unresolved")
            evidence, _, _, _, invalid, stalled = read_observations()
            failures = [
                row
                for row in evidence
                if row["phase"] == "planning_call_failure"
                and row["revision"] == basis.goal.revision
                and row["epoch"] == basis.goal.epoch
            ]
            reason = (
                "planning_model_call_failed:" + failures[-1]["error_code"]
                if failures
                else basis.goal.reason
            )
            if failures or (
                basis.goal.status == "paused"
                and reason.startswith("planning_model_call_failed:")
            ):
                return GoalAssessment(
                    basis, "needs_user", reason, proof={"validity": "current"}
                )
            result = self.current_verification(basis, evidence, snapshot)
            reviews = [
                row
                for row in evidence
                if row["phase"] == "review"
                and row["revision"] == basis.goal.revision
                and row["epoch"] == basis.goal.epoch
                and row["result"]["identity"]["inventory"] == snapshot
            ]
            if any(row["result"]["decision"] == "rejected" for row in reviews):
                return GoalAssessment(basis, "more_evidence", "review_rejected")
            if result is not None and result["passed"]:
                identity = read_review_identity(result)
                approved = [
                    row
                    for row in reviews
                    if row["result"]["identity"] == identity
                    and row["result"]["decision"] == "approved"
                ]
                if not approved:
                    return GoalAssessment(
                        basis, "more_evidence", "review_required", proof=identity
                    )
                if len(approved) != 1:
                    raise GoalError("ambiguous review")
                return GoalAssessment(
                    basis,
                    "satisfied",
                    "repository_contract_and_review_satisfied",
                    coverage=read_coverage(),
                    operations=(result["identity"]["operation_id"], approved[0]["id"]),
                    proof={
                        **identity,
                        "review_operation_id": approved[0]["id"],
                        "review_id": approved[0]["result"]["review_id"],
                    },
                )
            if basis.goal.status == "completed":
                return GoalAssessment(
                    basis, "more_evidence", "repository_verification_required"
                )
            if invalid >= invalid_limit or stalled >= stalled_limit:
                return GoalAssessment(basis, "needs_user", "repository_planning_limit")
            return GoalAssessment(
                basis, "more_evidence", "repository_verification_required"
            )
        except (ValueError, OSError, KeyError, StopIteration) as error:
            return GoalAssessment(
                basis,
                "needs_user",
                f"repository_evidence_unknown:{error}",
                proof={"validity": "unknown"},
            )


def host_verification_request(goal_id, command_id, revision, epoch, expected_inventory):
    """Freeze the host-selected verification request before any Work is prepared."""
    if (
        any(not isinstance(v, str) or not v.strip() for v in (goal_id, command_id))
        or any(type(v) is not int or v < 1 for v in (revision, epoch))
        or not isinstance(expected_inventory, dict)
        or not expected_inventory
        or any(
            not isinstance(k, str) or not k or not isinstance(v, str) or not v
            for k, v in expected_inventory.items()
        )
    ):
        raise GoalError("invalid host verification request")
    return {
        "version": 1,
        "goal_id": goal_id,
        "command_id": command_id,
        "revision": revision,
        "epoch": epoch,
        "expected_inventory": dict(expected_inventory),
    }


def host_verification_intent(batch, history):
    if "host_verification" not in batch.source:
        return None
    value = plain(batch.source["host_verification"])
    if (
        not isinstance(value, dict)
        or set(value)
        != {
            "version",
            "goal_id",
            "command_id",
            "revision",
            "epoch",
            "expected_inventory",
        }
        or type(value["version"]) is not int
        or value["version"] != 1
    ):
        raise GoalError("unsupported host verification request")
    host_verification_request(
        value["goal_id"],
        value["command_id"],
        value["revision"],
        value["epoch"],
        value["expected_inventory"],
    )
    expected = host_verification_request(
        batch.goal_id,
        batch.command_id,
        batch.revision,
        batch.epoch,
        plain(batch.source.get("inventory")),
    )
    basis = plain(batch.source.get("basis", {}))
    if not 0 < batch.intent_sequence <= len(history.records):
        raise GoalError("host verification intent missing")
    intent = history.records[batch.intent_sequence - 1]
    if (
        value != expected
        or intent.kind != "batch_intent"
        or canonical(basis) != canonical(intent.data.get("basis"))
        or not isinstance(basis, dict)
        or batch.source.get("phase") != "verification"
        or batch.source.get("check") != "all"
        or "proposal_id" in batch.source
        or basis.get("goal_id") != batch.goal_id
        or basis.get("revision") != batch.revision
        or basis.get("epoch") != batch.epoch
        or any(type(basis.get(k)) is not int for k in ("revision", "epoch", "sequence"))
        or basis["sequence"] != batch.intent_sequence - 1
    ):
        raise GoalError("host verification intent mismatch")
    return value


def batches_before_pending_intent(
    basis: GoalBasis,
    history: GoalHistory,
    own_operation: str | None,
    matches: Callable[[GoalBatch], bool],
) -> list[GoalBatch] | None:
    """Exclude the caller's just-admitted intent after checking its identity."""
    batches = [batch for batch in history.batches if batch.goal_id == basis.goal.id]
    own = [batch for batch in batches if batch.operation_id == own_operation]
    if own:
        if (
            len(own) != 1
            or not matches(own[0])
            or own[0].intent_sequence != basis.sequence + 1
        ):
            return None
        batches.remove(own[0])
    return batches


def decode_closeout_budget_v1(
    value: object,
    *,
    max_work_intents: int,
    max_planning_intents: int,
    invalid: str,
) -> dict[str, int]:
    """Read the two configured limits without changing the stored task document."""
    if (
        not isinstance(value, dict)
        or set(value) != {"version", "work_intents", "planning_intents"}
        or type(value["version"]) is not int
        or value["version"] != 1
        or type(value["work_intents"]) is not int
        or not 1 <= value["work_intents"] <= max_work_intents
        or type(value["planning_intents"]) is not int
        or not 1 <= value["planning_intents"] <= max_planning_intents
    ):
        raise GoalError(invalid)
    return {
        "work_intents": value["work_intents"],
        "planning_intents": value["planning_intents"],
    }


@dataclass(frozen=True, slots=True)
class GoalPhaseBudget:
    """Account for persisted Work and reserve the remaining phases of a command."""

    phases: tuple[str, ...]
    required_phases: Mapping[str, tuple[str, ...]]
    blocked_by: Mapping[str, tuple[str, ...]]

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "required_phases", MappingProxyType(dict(self.required_phases))
        )
        object.__setattr__(self, "blocked_by", MappingProxyType(dict(self.blocked_by)))

    def remaining(
        self,
        batches: Iterable[GoalBatch],
        limits: Mapping[str, int],
    ) -> dict[str, int]:
        """Report the signed remainder, including overspent historical phases."""
        counts = dict.fromkeys(self.phases, 0)
        for batch in batches:
            phase = batch.source.get("phase")
            if isinstance(phase, str) and phase in counts:
                counts[phase] += 1
        return {
            f"{phase}_intents": limits[f"{phase}_intents"] - count
            for phase, count in counts.items()
        }

    def admits(
        self,
        basis: GoalBasis,
        history: GoalHistory,
        limits: Mapping[str, int],
        phase: str,
        own_operation: str | None = None,
    ) -> bool:
        batches = batches_before_pending_intent(
            basis,
            history,
            own_operation,
            lambda batch: (
                batch.source.get("phase") == phase
                and canonical(batch.source.get("basis")) == canonical(basis.identity)
            ),
        )
        if batches is None:
            return False
        remaining = self.remaining(batches, limits)
        if any(
            remaining[f"{p}_intents"] < limits[f"{p}_intents"]
            for p in self.blocked_by.get(phase, ())
        ):
            return False
        required = self.required_phases.get(phase, ())
        return (
            bool(required)
            and basis.goal.limit - len(batches) >= len(required)
            and all(
                remaining[f"{p}_intents"] >= count
                for p, count in Counter(required).items()
            )
        )


def host_verification_has_capacity(
    basis,
    history,
    request,
    *,
    own_operation=None,
    minimum_slots,
):
    batches = batches_before_pending_intent(
        basis,
        history,
        own_operation,
        lambda batch: (
            host_verification_intent(batch, history) == request
            and batch.source.get("basis") == basis.identity
        ),
    )
    return batches is not None and basis.goal.limit - len(batches) >= minimum_slots


def is_host_verification_replay(history, command_id, request):
    batches = [batch for batch in history.batches if batch.command_id == command_id]
    if len(batches) == 1 and host_verification_intent(batches[0], history) == request:
        return True
    if batches or command_id in history.commands:
        raise GoalError("command has no matching host verification intent")
    return False


class TaskPolicy(BatchPlanningPolicy):
    """Domain mixin after BatchPlanningPolicy; no second proposal-selection loop."""

    pending_review: tuple[str, bool, str] | None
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

    def review_dependencies(self, basis, snapshot):
        evidence = [
            e
            for e in self._observations(basis, self._facts())[0]
            if e["revision"] == basis.goal.revision
        ]
        checks = []
        for i in range(len(self.contract(basis)["checks"])):
            found = [
                e
                for e in evidence
                if e["phase"] == "verification"
                and e["result"]["check"] == f"check-{i + 1}"
                and e["result"]["inventory"] == snapshot
            ]
            if (
                not found
                or found[-1]["result"]["passed"] is not True
                or found[-1]["status"] != "completed"
            ):
                raise GoalError(
                    "required check missing or not passed for current files"
                )
            checks.append(found[-1]["id"])
        return checks

    def review_check_status(self, basis, snapshot) -> tuple[int, bool]:
        count = len(self.contract(basis)["checks"])
        try:
            self.review_dependencies(basis, snapshot)
        except GoalError:
            return count, False
        return count, True

    def review_report(self, basis, snapshot):
        expected, approved, reason = self.pending_review
        if self.action_identity(basis, snapshot) != expected:
            raise GoalError("review candidate changed")
        checks = self.review_dependencies(basis, snapshot) if approved else []
        return {
            "approved": approved,
            "reason": reason,
            "inventory": snapshot,
            "checks": checks,
        }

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
            "expected_evidence_by_action": self.action_evidence,
            "targets_rule": "targets must be [] except verify, which requires exactly one configured check ID.",
            "remaining_model_calls": self.allowance.total_limit
            - self.allowance.total_calls,
            "note": "The host records task_report automatically after each execute turn; never create a file named task_report. Verify selects a check ID. Only user review completes.",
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
