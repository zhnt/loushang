"""Prepare and verify fixed Goal evidence through its original Work run."""

from __future__ import annotations

import ast
import json
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any, ClassVar, Protocol, cast
from uuid import uuid4

from loushang.harness.artifacts import SessionBlobRef, SessionBlobStore
from loushang.harnesswork.goal import (
    GoalAssessment,
    GoalBasis,
    GoalError,
    GoalFacts,
    PolicyStop,
    Requirement,
    WorkCandidate,
)
from loushang.harnesswork.goal.records import canonical, document, plain
from loushang.harnesswork.integrations import _calculator_verifier as driver
from loushang.harnesswork.integrations.agent_session import (
    _create_agent_session_turn_executor,
)
from loushang.harnesswork.integrations.session import (
    PreparedSessionWorkTurn,
    SessionWorkProfile,
    project_prepared_session_work_turns,
)
from loushang.harnesswork.integrations.transcript import (
    CONTRACT_KEY,
    WorkTranscriptSource,
)
from loushang.harnesswork.integrations.verification import VerificationEvidence
from loushang.harnesswork.ports import WorkExecutionBinding
from loushang.harnesswork.types import WorkOperation, WorkRunSpec

_RESULT_KEYS = {
    "version",
    "identity",
    "input_bundle_sha256",
    "source_sha256",
    "tests_sha256",
    "driver_sha256",
    "results",
    "tests_run",
    "failures",
    "errors",
    "skipped",
}



def read_calculator_inspection(
    source: bytes, tests: bytes, *, targets: tuple[str, ...],
) -> dict[str, object]:
    """Project the validated calculator fixture without running its source."""
    tree = driver.validate_source(source)
    cases = driver.validate_tests(tests)
    names = {"subtract" if target == "subtraction" else "clamp" for target in targets}
    return {
        "source_sha256": driver.digest(source),
        "tests_sha256": driver.digest(tests),
        "targets": targets,
        "functions": {
            node.name: ast.get_source_segment(source.decode(), node)
            for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name in names
        },
        "tests": [case for case in cases if case["function"] in names],
    }


def put_goal_input(
    blobs: SessionBlobStore, content: bytes, name: str, *, kind: str, source: str,
) -> Mapping[str, object]:
    ref = blobs.put_bytes(
        content,
        logical_name=f"goal/{name}",
        kind=kind,
        media_type="application/octet-stream",
        source=source,
    )
    blobs.read_bytes(ref)
    return ref.manifest_entry()



class GoalEvidenceUnavailable(GoalError):
    def __init__(self, validity: str):
        super().__init__(f"required evidence is {validity}")
        self.validity = validity



def read_goal_input(blobs: SessionBlobStore, value: object) -> bytes:
    if not isinstance(value, Mapping):
        raise GoalError("missing Goal Blob reference")
    ref = SessionBlobRef.from_manifest_entry(cast(Mapping[str, object], plain(value)))
    health = blobs.inspect([ref])[0]
    if health.state != "available":
        raise GoalEvidenceUnavailable(health.state)
    return blobs.read_bytes(ref)



class FixedGoalVerificationDriver(Protocol):
    def digest(self, data: bytes, /) -> str: ...
    def strict_json(self, data: bytes | str, /) -> Any: ...
    def validate_source(self, data: bytes, /) -> object: ...
    def validate_tests(self, data: bytes, /) -> list[dict[str, Any]]: ...
    def content_entry(self, data: bytes, /) -> Mapping[str, object]: ...


class _FixedRepairTurn(PreparedSessionWorkTurn, Protocol):
    @property
    def plan_mode(self) -> str | None: ...


class _FixedRepairMethod(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def id(self) -> str: ...

    @property
    def source_path(self) -> str | Path | None: ...


@dataclass(frozen=True, slots=True)
class FixedGoalVerificationProfile:
    """Inputs and existing Work bindings for one Product verifier."""

    requirements: tuple[Requirement, ...]
    source_name: str
    tests_name: str
    inventory: Callable[[Path], dict[str, object]]
    method_name: str
    discover_methods: Callable[[Path], Sequence[_FixedRepairMethod]]
    prepare_method: Callable[[str, Path, str], Sequence[_FixedRepairTurn]]
    repair_prompt: str
    input_budget_error: str
    driver: FixedGoalVerificationDriver
    driver_path: Callable[[], Path]
    put_input: Callable[[SessionBlobStore, bytes, str], Mapping[str, object]]
    prepare_python_verification: Callable[..., tuple[WorkOperation, WorkRunSpec]]
    inspect_verification: Callable[..., VerificationEvidence]


class FixedVerificationGoalPolicy:
    """Bind fixed inputs, original verification Work and its completion evidence.

    Product bindings select the allowed source, the verifier and the repair
    operation. All conclusions use the current inventory and original Work log.
    """

    policy_id: str
    _fixed_verification: ClassVar[FixedGoalVerificationProfile]
    _repair_work_profile: ClassVar[SessionWorkProfile]

    def __init__(
        self,
        *,
        workspace: Path,
        session: Any,
        blobs: SessionBlobStore,
        event_log: Any,
        prepared: dict[str, WorkExecutionBinding],
        policy_id: str | None = None,
        transcript_source: WorkTranscriptSource | None = None,
        execution_session=None, execution=None,
    ):
        self.root, self.session, self.blobs = workspace, session, blobs
        self.log, self.prepared = event_log, prepared
        self.transcript_source = transcript_source
        self.execution_session = execution_session or session
        self.execution = execution
        if policy_id is not None:
            self.policy_id = policy_id

    @classmethod
    def capture_initial_metadata(
        cls, root: Path, blobs: SessionBlobStore,
    ) -> Mapping[str, object]:
        profile = cls._fixed_verification
        baseline = profile.inventory(root)
        tests = (root / profile.tests_name).read_bytes()
        profile.driver.validate_tests(tests)
        profile.driver.validate_source((root / profile.source_name).read_bytes())
        selected = [
            method for method in profile.discover_methods(root)
            if method.name == profile.method_name
        ]
        source_path = selected[0].source_path if len(selected) == 1 else None
        if source_path is None:
            raise GoalError(f"explicit {profile.method_name} Method required")
        method_path = Path(source_path).resolve().relative_to(root).as_posix()
        return {
            "profile": cls.policy_id,
            "baseline": baseline,
            "tests_ref": profile.put_input(blobs, tests, "fixed-tests.json"),
            "driver_ref": profile.put_input(blobs, profile.driver_path().read_bytes(), "fixed-driver.py"),
            "method_id": selected[0].id,
            "method_path": method_path,
            "method_sha256": profile.driver.digest((root / method_path).read_bytes()),
        }

    @classmethod
    def check_inventory(
        cls, root: Path, baseline: Mapping[str, object],
    ) -> dict[str, object]:
        profile = cls._fixed_verification
        current = profile.inventory(root)
        if set(current) != set(baseline):
            raise GoalError("project paths changed outside source contract")
        for name, value in current.items():
            if name != profile.source_name and value != plain(baseline[name]):
                raise GoalError(f"protected project entry changed: {name}")
        return current

    def _current_inputs(self, basis: GoalBasis):
        profile = self._fixed_verification
        meta = basis.goal.metadata
        if (
            basis.goal.requirements != profile.requirements
            or meta.get("profile") != self.policy_id
        ):
            raise GoalError("requirements need a supported domain acceptance mapping")
        snapshot = self.check_inventory(self.root, document(meta["baseline"]))
        tests = read_goal_input(self.blobs, meta["tests_ref"])
        code = read_goal_input(self.blobs, meta["driver_ref"])
        if (
            (self.root / profile.tests_name).read_bytes() != tests
            or profile.driver_path().read_bytes() != code
            or profile.driver.digest((self.root / str(meta["method_path"])).read_bytes())
            != meta["method_sha256"]
        ):
            raise GoalError("fixed tests, driver or Method changed")
        source = (self.root / profile.source_name).read_bytes()
        profile.driver.validate_source(source)
        profile.driver.validate_tests(tests)
        return snapshot, source, tests, code

    def confirm_resume(
        self, basis: GoalBasis, work_facts: GoalFacts
    ) -> bool | PolicyStop:
        try:
            self._current_inputs(basis)
            if self.session.pending_message_count:
                return PolicyStop("pending_input")
            return True
        except (ValueError, OSError, KeyError) as error:
            return PolicyStop(f"resume_contract:{error}")

    async def prepare(
        self, basis: GoalBasis, work_facts: GoalFacts
    ) -> WorkCandidate | PolicyStop:
        self.prepared.clear()  # Resolver already consumed all accepted bindings.
        if self.session.pending_message_count:
            return PolicyStop("pending_input")
        try:
            snapshot, source, tests, code = self._current_inputs(basis)
        except (ValueError, OSError, KeyError) as error:
            return PolicyStop(str(error))
        batches = [
            b
            for b in work_facts.batches
            if b.goal_id == basis.goal.id and not b.not_submitted
        ]
        latest = batches[-1] if batches else None
        # Only a current failed validation can justify a repair. A changed source
        # or revised requirement first needs its own real validation evidence.
        repair = False
        previous = None
        if latest and latest.source.get("phase") == "verification":
            try:
                previous = self._verification(latest, basis, snapshot)
                repair = previous is not None and not all(
                    r["passed"] for r in previous["result"]["results"]
                )
            except (ValueError, OSError, KeyError):
                return PolicyStop("verification_evidence_unavailable")
        if repair:
            try:
                return self.prepare_repair(basis, snapshot, previous)
            except (ValueError, OSError, KeyError) as error:
                return PolicyStop(str(error))
        return self.prepare_verification(basis, snapshot, source, tests, code)

    def _operation_inputs(self, basis, snapshot):
        return f"goal-op-{uuid4().hex}", {
            "inventory": snapshot,
            "method_sha256": basis.goal.metadata["method_sha256"],
        }

    def prepare_repair(self, basis: GoalBasis, snapshot, previous):
        """Compile, validate, and bind the Method against current verification."""
        op_id, common = self._operation_inputs(basis, snapshot)
        profile = self._fixed_verification
        request = profile.repair_prompt + canonical(
            {
                "requirements": [
                    {"id": r.id, "text": r.text} for r in basis.goal.requirements
                ],
                "revision": basis.goal.revision,
                "epoch": basis.goal.epoch,
                "evidence": previous,
            }
        )
        prepared = profile.prepare_method(request, self.root, profile.method_name)
        if not prepared or any(
            t.plan_mode != "fixed" or t.method_id != basis.goal.metadata["method_id"]
            for t in prepared
        ):
            return PolicyStop("unsupported Method or executor")
        if any(
            t.metadata.get("planned_constraint") or t.metadata.get("audit_policy")
            for t in prepared
        ):
            return PolicyStop(
                "Method constraint/audit execution is unsupported by this profile"
            )
        turns = project_prepared_session_work_turns(
            prepared,
            images=None,
            follow_up_messages=(),
        )
        operation, spec, executor = _create_agent_session_turn_executor(
            self.execution_session, profile=self._repair_work_profile, turns=turns,
        ).prepare_submission(
            session_id=basis.header.session_id, operation_id=op_id,
            planned=True, source=self.transcript_source,
        )
        self.prepared[op_id] = WorkExecutionBinding(executor, executor)
        return WorkCandidate(basis, operation, spec, {**common, "phase": "repair"})

    def prepare_verification(self, basis: GoalBasis, snapshot, source, tests, code):
        """Prepare the original fixed verifier; preparation performs no execution."""
        op_id, common = self._operation_inputs(basis, snapshot)
        profile = self._fixed_verification
        identity = basis.work_identity(op_id)
        bundle = json.dumps(
            {
                "version": 1,
                "identity": identity,
                "source": profile.driver.content_entry(source),
                "tests": profile.driver.content_entry(tests),
                "driver_sha256": profile.driver.digest(code),
            },
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode()
        if len(bundle) > 64 * 1024:
            return PolicyStop(profile.input_budget_error)
        bundle_ref = profile.put_input(self.blobs, bundle, f"{op_id}/input.json")
        source_ref = profile.put_input(self.blobs, source, f"{op_id}/{profile.source_name}")
        operation, spec = profile.prepare_python_verification(
            operation_id=op_id,
            session_id=basis.header.session_id,
            python=str(Path(sys.executable).resolve()),
            script=str(profile.driver_path().resolve()),
            stdin=bundle.decode(),
            cwd=str(self.root),
        )
        return WorkCandidate(
            basis,
            operation,
            spec,
            {
                **common,
                "phase": "verification",
                "input_ref": bundle_ref,
                "source_ref": source_ref,
                "input_sha256": profile.driver.digest(bundle),
            },
        )

    def confirm_candidate(self, candidate: WorkCandidate) -> bool:
        try:
            if CONTRACT_KEY in candidate.operation.payload:
                if self.transcript_source is None:
                    return False
                self.transcript_source.check()
            snapshot, _, _, _ = self._current_inputs(candidate.basis)
            return not self.session.pending_message_count and snapshot == plain(
                candidate.source["inventory"]
            )
        except (ValueError, OSError, KeyError):
            return False

    def _verification(self, batch, basis: GoalBasis, snapshot, *, phase="verification"):
        if (
            batch.revision != basis.goal.revision
            or batch.epoch != basis.goal.epoch
            or batch.source.get("phase") != phase
            or plain(batch.source.get("inventory")) != snapshot
        ):
            return None
        if batch.run_receipt is None:
            raise GoalError("verification has no original association")
        profile = self._fixed_verification
        view = profile.inspect_verification(
            self.log.query(), run_id=batch.run_receipt, blobs=self.blobs
        )
        if view.issues or view.support and any(s.target is None for s in view.support):
            bad = {item.state for item in view.health if item.state != "available"}
            if bad:
                raise GoalEvidenceUnavailable(
                    "corrupt"
                    if "corrupt" in bad
                    else "missing"
                    if "missing" in bad
                    else "unknown"
                )
            raise GoalError(f"verification evidence unresolved:{view.issues}")
        if view.passed is None:
            raise GoalError("verification command result unknown")
        report_ref, outputs = view.reopen_report_outputs(
            self.blobs, decode_report=profile.driver.strict_json, invalid=GoalError, stdout_only=True,
        )
        output = self.blobs.read_bytes(outputs[0])
        if len(output) > 64 * 1024:
            raise GoalError("verification result exceeds profile")
        result = profile.driver.strict_json(output)
        bundle_bytes = read_goal_input(self.blobs, batch.source["input_ref"])
        bundle = profile.driver.strict_json(bundle_bytes)
        tests = profile.driver.validate_tests(
            read_goal_input(self.blobs, basis.goal.metadata["tests_ref"])
        )
        if (
            not isinstance(result, dict)
            or set(result) != _RESULT_KEYS
            or type(result["version"]) is not int
            or result["version"] != 1
            or result["identity"] != basis.work_identity(batch.operation_id)
            or bundle["identity"] != result["identity"]
            or result["input_bundle_sha256"] != profile.driver.digest(bundle_bytes)
            or result["input_bundle_sha256"] != batch.source["input_sha256"]
            or result["source_sha256"]
            != profile.driver.digest(read_goal_input(self.blobs, batch.source["source_ref"]))
            or result["source_sha256"] != snapshot[profile.source_name]["sha256"]
            or result["tests_sha256"]
            != profile.driver.digest(read_goal_input(self.blobs, basis.goal.metadata["tests_ref"]))
            or result["driver_sha256"]
            != profile.driver.digest(read_goal_input(self.blobs, basis.goal.metadata["driver_ref"]))
        ):
            raise GoalError("domain result identity/input mismatch")
        rows = result["results"]
        if (
            not isinstance(rows, list)
            or len(rows) != len(tests)
            or any(
                not isinstance(row, dict)
                or set(row) != {"id", "passed"}
                or type(row["passed"]) is not bool
                or type(row["id"]) is not str
                for row in rows
            )
            or len({row["id"] for row in rows}) != len(tests)
            or {row["id"] for row in rows} != {c["id"] for c in tests}
            or any(
                type(result[key]) is not int or result[key] < 0
                for key in ["tests_run", "failures", "errors", "skipped"]
            )
            or result["tests_run"] != len(tests)
            or result["skipped"] != 0
            or result["failures"] + result["errors"]
            != sum(not row["passed"] for row in rows)
            or view.passed != all(row["passed"] for row in rows)
        ):
            raise GoalError("domain test coverage/result mismatch")
        return {
            "result": result,
            "report_ref": report_ref.manifest_entry(),
            "input_ref": plain(batch.source["input_ref"]),
            "batch_id": batch.id,
            "operation_id": batch.operation_id,
        }

    async def assess(self, basis: GoalBasis, work_facts: GoalFacts) -> GoalAssessment:
        return self.assess_now(basis, work_facts)

    @classmethod
    def assess_detached(
        cls, basis: GoalBasis, facts: GoalFacts, *, workspace: Path,
        blobs: SessionBlobStore, event_log: Any,
    ) -> GoalAssessment:
        """Recheck retained verification evidence without creating a live Session."""
        policy = cls(
            workspace=workspace.resolve(),
            session=SimpleNamespace(pending_message_count=0),
            blobs=blobs, event_log=event_log, prepared={}, policy_id=basis.header.policy_id,
        )
        return policy.assess_now(basis, facts)

    def assess_now(self, basis: GoalBasis, work_facts: GoalFacts) -> GoalAssessment:
        if self.session.pending_message_count:
            return GoalAssessment(basis, "needs_user", "pending_input")
        try:
            snapshot, _, _, _ = self._current_inputs(basis)
            batches = [
                b
                for b in work_facts.batches
                if b.goal_id == basis.goal.id and not b.not_submitted
            ]
            if not batches:
                return GoalAssessment(
                    basis, "more_evidence", "initial_verification_required"
                )
            latest = batches[-1]
            if latest.source.get("phase") != "verification":
                return GoalAssessment(
                    basis, "more_evidence", "verification_after_repair_required"
                )
            proof = self._verification(latest, basis, snapshot)
            if proof is None:
                return GoalAssessment(
                    basis, "more_evidence", "current_verification_required"
                )
            if not all(row["passed"] for row in proof["result"]["results"]):
                return GoalAssessment(
                    basis, "unmet", "actual_tests_failed", proof=proof
                )
            return GoalAssessment(
                basis,
                "satisfied",
                "fixed_tests_and_project_constraints_satisfied",
                tuple(r.id for r in basis.goal.requirements),
                (latest.operation_id,),
                {
                    **proof,
                    "inventory": snapshot,
                    "method_sha256": basis.goal.metadata["method_sha256"],
                },
            )
        except GoalEvidenceUnavailable as error:
            return GoalAssessment(
                basis, "needs_user", str(error), proof={"validity": error.validity}
            )
        except (ValueError, OSError, KeyError) as error:
            return GoalAssessment(basis, "needs_user", f"evidence_or_contract:{error}")

    def confirm_current(self, assessment: GoalAssessment) -> bool:
        try:
            snapshot, _, _, _ = self._current_inputs(assessment.basis)
            return not self.session.pending_message_count and snapshot == plain(
                assessment.proof["inventory"]
            )
        except (ValueError, OSError, KeyError):
            return False
