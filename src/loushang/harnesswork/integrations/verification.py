"""Read and publish verification evidence using the existing Session and Work owners."""

from __future__ import annotations

import json
import shlex
from collections.abc import Awaitable, Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Protocol, TypeVar
from uuid import uuid4

from loushang.harness.artifacts import (
    SessionBlobHealth,
    SessionBlobRef,
    SessionBlobStore,
)
from loushang.harness.artifacts.references import session_blob_authority_id
from loushang.harness.session.bash import (
    _execute_bash_with_complete_error,
    bash_verification_output_refs,
    build_bash_verification_report,
    check_bash_verification_report,
)
from loushang.harnesswork.event_log import EventLogBackend, EventLogEntry
from loushang.harnesswork.goal.contracts import GoalBasis, WorkCandidate
from loushang.harnesswork.goal.records import GoalBatch, GoalError, canonical, plain
from loushang.harnesswork.ports import WorkExecutionContext
from loushang.harnesswork.run_projection import project_work_runs
from loushang.harnesswork.runtime import UnknownWorkRunError, WorkRuntime
from loushang.harnesswork.types import (
    WorkCancellationOutcome,
    WorkOperation,
    WorkRun,
    WorkRunSpec,
    WorkStepSpec,
)

from .evidence import EvidenceRecord, SupportReference, WorkEvidenceCodec


class ScopedVerificationWork:
    """Authorize only the already admitted verifier's exact command and input."""

    def __init__(self, delegate, *, policy, session=None, execution=None):
        self.delegate, self.policy = delegate, policy
        self.session, self.execution = session, execution

    async def execute(self, operation, context):
        if self.policy.verification is not None or self.policy.step is not None:
            raise GoalError("overlapping Goal execution scope")
        self.policy.verification = operation.payload
        reservation = None
        try:
            reservation = self.execution() if self.execution is not None else None
            if reservation is not None:
                self.session.configure_execution(reservation, additional_policy=self.policy)
            return await self.delegate.execute(operation, context)
        finally:
            self.policy.verification = None
            if reservation is not None:
                self.session.runtime.execution_configuration.release_execution(reservation)

    async def cancel_and_wait(self, operation, context):
        return await self.delegate.cancel_and_wait(operation, context)


@dataclass(frozen=True)
class VerificationProfile:
    operation: str
    domain: str
    output_kind: str
    output_source: str
    evidence_kind_prefix: str
    evidence_source: str
    wrong_run: str
    invalid_document: str

    def prepare_python_script(
        self,
        *,
        operation_id: str,
        session_id: str,
        python: str,
        script: str,
        cwd: str,
        stdin: str,
    ) -> tuple[WorkOperation, WorkRunSpec]:
        """Bind an already selected verifier to its isolated Python invocation."""
        return self.prepare_command(
            operation_id=operation_id,
            session_id=session_id,
            command=shlex.join((python, "-I", "-S", script)),
            execution={
                "stdin": stdin,
                "cwd": cwd,
                "env": [["PYTHONDONTWRITEBYTECODE", "1"]],
            },
        )

    def prepare_repository_check(
        self,
        basis: GoalBasis, snapshot: Mapping[str, object], *,
        operation_id: str, check: str, package: Path, package_digest: str,
        workspace: Path, read_python: Callable[[], str],
    ) -> WorkCandidate:
        """Bind the frozen task package to a check and its original Work identity."""
        request = {
            "package": str(package),
            "package_sha256": package_digest,
            "inventory": snapshot,
            "check": check,
            "identity": basis.work_identity(operation_id),
        }
        operation, spec = self.prepare_python_script(
            operation_id=operation_id,
            session_id=basis.header.session_id,
            python=read_python(),
            script=str(package.parent / "driver.py"),
            stdin=canonical(request),
            cwd=str(workspace),
        )
        return WorkCandidate(
            basis,
            operation,
            spec,
            {
                "inventory": snapshot,
                "basis": basis.identity,
                "phase": "verification" if check == "all" else "check",
                "check": check,
            },
        )

    def prepare_command(
        self,
        *,
        operation_id: str,
        session_id: str | None,
        command: str,
        execution: Mapping[str, object] | None = None,
        run_id: str | None = None,
        plan_id: str | None = None,
    ) -> tuple[WorkOperation, WorkRunSpec]:
        """Bind a selected command to the existing report and validation steps."""
        payload: dict[str, object] = {"command": command}
        if execution is not None:
            payload["execution"] = execution
        return (
            WorkOperation(operation_id, self.operation, session_id, self.domain, payload),
            WorkRunSpec(
                run_id=run_id,
                plan_id=f"verification:{operation_id}" if plan_id is None else plan_id,
                steps=(WorkStepSpec("report"), WorkStepSpec("validation")),
            ),
        )


class _VerificationSession(Protocol):
    @property
    def session_id(self) -> str: ...

    async def execute_bash(
        self, command: str, **options: object
    ) -> dict[str, object]: ...


def _json_bytes(value: Mapping[str, object]) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, allow_nan=False
    ).encode("utf-8")


def _document(content: bytes, profile: VerificationProfile) -> dict[str, object]:
    value = json.loads(content)
    if (
        not isinstance(value, dict)
        or type(value.get("version")) is not int
        or value["version"] != 1
    ):
        raise ValueError(profile.invalid_document)
    return value


@dataclass(frozen=True)
class VerificationEvidence:
    run: WorkRun
    records: tuple[EvidenceRecord, ...]
    health: tuple[SessionBlobHealth, ...]
    support: tuple[SupportReference, ...]
    passed: bool | None
    issues: tuple[str, ...]

    def reopen_report_outputs(
        self,
        blobs: SessionBlobStore,
        *,
        decode_report: Callable[[bytes], dict[str, object]],
        invalid: type[Exception],
        stdout_only: bool = False,
    ) -> tuple[SessionBlobRef, tuple[SessionBlobRef, ...]]:
        """Reopen the original report before a domain interprets its output."""
        reports = [record.blob for record in self.records if record.role == "report"]
        if len(reports) != 1:
            raise invalid("verification report missing")
        report_ref = reports[0]
        report = decode_report(blobs.read_bytes(report_ref))
        outputs = bash_verification_output_refs(report)
        if stdout_only and report["output_basis"] != "sdk-text-view":
            outputs = tuple(ref for ref in outputs if "stdout" in ref.logical_name)
            if len(outputs) != 1:
                raise invalid("verification stdout stream ambiguous")
        return report_ref, outputs


def validate_repository_check_result(result: object, check: object) -> None:
    if (
        not isinstance(result, dict)
        or type(result.get("version")) is not int
        or result["version"] != 1
    ):
        raise GoalError("unsupported repository result version")
    rows = result.get("results")
    names = ["contract", "regression" if check == "all" else check]
    if (
        not isinstance(rows, list)
        or len(rows) != 2
        or [r.get("name") for r in rows if isinstance(r, dict)] != names
    ):
        raise GoalError("incomplete repository check coverage")
    for row in rows:
        if (
            set(row)
            != {
                "name",
                "exit_code",
                "collected",
                "skipped",
                "failed",
                "errors",
                "output",
            }
            or any(
                type(row[k]) is not int for k in ("exit_code", "collected", "skipped")
            )
            or row["exit_code"] not in {0, 1}
            or not 0 <= row["skipped"] < row["collected"]
            or not isinstance(row["failed"], list)
            or any(not isinstance(n, str) for n in row["failed"])
            or (row["exit_code"] == 1) != bool(row["failed"])
            or row["errors"] != []
            or not isinstance(row["output"], str)
            or (row["name"] == "contract" and row["skipped"] != 0)
        ):
            raise GoalError("repository check environment or collection unknown")


def read_repository_check_result(
    evidence: VerificationEvidence, blobs: SessionBlobStore, batch: GoalBatch, *,
    package_digest: str, run_id: str,
) -> dict[str, object]:
    """Reopen, validate and associate the original protected check output."""
    if evidence.passed is None:
        raise GoalError("repository verification evidence unknown")
    _, outputs = evidence.reopen_report_outputs(
        blobs, decode_report=json.loads, invalid=GoalError, stdout_only=True,
    )
    if len(outputs) != 1:
        raise GoalError("repository verification output unavailable")
    output = blobs.read_bytes(outputs[0])
    try:
        result = json.loads(output.decode("utf-8"))
    except ValueError as error:
        raise GoalError("repository verification output invalid") from error
    validate_repository_check_result(result, batch.source["check"])
    if (
        result["identity"] != batch.work_identity
        or result["package_sha256"] != package_digest
        or result["inventory"] != plain(batch.source["inventory"])
        or result["current"] is not True
        or result["check"] != batch.source["check"]
    ):
        raise GoalError("repository check identity mismatch")
    passed = not any(row["failed"] for row in result["results"])
    if passed != evidence.passed:
        raise GoalError("repository check outcome mismatch")
    return {**result, "passed": passed, "run_id": run_id}


VerificationEvidenceT = TypeVar("VerificationEvidenceT", bound=VerificationEvidence)


def inspect_verification(
    profile: VerificationProfile,
    codec: WorkEvidenceCodec,
    result_type: type[VerificationEvidenceT],
    entries: Iterable[EventLogEntry],
    *,
    run_id: str,
    blobs: SessionBlobStore,
    support_bindings: Mapping[str, tuple[str, int]] | None = None,
) -> VerificationEvidenceT:
    """Consume log associations and reread the retained documents and outputs.

    Missing bytes produce no verdict; a failed command produces False. Byte
    availability and document validity remain separate. Busy/I/O races propagate
    through the original store rather than turning a stale preview into success.
    """
    history = tuple(entries)
    runs = project_work_runs(history)
    run = next((item for item in runs if item.run_id == run_id), None)
    if run is None:
        raise UnknownWorkRunError(f"unknown work run: {run_id}")
    selected = tuple(entry for entry in history if entry.run_id == run_id)
    if selected[0].payload.get("kind") != profile.operation or run.domain != profile.domain:
        raise ValueError(profile.wrong_run)
    if blobs.session_id != session_blob_authority_id(run.session_id):
        raise ValueError("verification reader belongs to another Session")
    records = codec.project_work_evidence(selected)
    support = codec.deviation_support(selected, records, bindings=support_bindings)
    health = blobs.inspect(record.blob for record in records)
    roles = {
        role: tuple(r for r in records if r.role == role)
        for role in ("report", "validation")
    }
    issues = [
        f"{role}_missing_or_ambiguous"
        for role, values in roles.items()
        if len(values) != 1
    ]
    if any(item.state != "available" for item in health):
        issues.append("evidence_unavailable")
    if issues:
        return result_type(run, records, health, support, None, tuple(issues))
    report_ref, validation_ref = roles["report"][0].blob, roles["validation"][0].blob
    report_content = blobs.read_bytes(report_ref)
    validation_content = blobs.read_bytes(validation_ref)
    try:
        report = _document(report_content, profile)
        validation = _document(validation_content, profile)
        outputs = bash_verification_output_refs(report)
    except (ValueError, TypeError, KeyError):
        return result_type(
            run, records, health, support, None, ("invalid_verification_document",)
        )
    output_health = blobs.inspect(outputs)
    health = (*health, *output_health)
    if any(item.state != "available" for item in output_health):
        return result_type(
            run, records, health, support, None, ("output_unavailable",)
        )
    expected = check_bash_verification_report(blobs, report, outputs)
    operation_payload = selected[0].payload.get("payload")
    command = (
        operation_payload.get("command")
        if isinstance(operation_payload, Mapping)
        else None
    )
    consistent = (
        isinstance(command, str)
        and bool(command.strip())
        and report.get("command") == command
        and validation.get("report_sha256") == report_ref.sha256
        and type(validation.get("passed")) is bool
        and validation["passed"] == expected
    )
    if not consistent:
        return result_type(
            run, records, health, support, None, ("verification_mismatch",)
        )
    # A reported success before cancellation or a failed terminal is not success.
    passed = expected if not expected or run.status == "completed" else None
    return result_type(
        run,
        records,
        health,
        support,
        passed,
        () if passed is not None else ("work_not_completed",),
    )


class VerificationExecutor:
    """One explicitly bound Session/Blob authority and single Work log writer."""

    _profile: ClassVar[VerificationProfile]
    _evidence: ClassVar[WorkEvidenceCodec]
    _failure: ClassVar[type[RuntimeError]]

    @classmethod
    def bind_inspection(cls, result_type: type[VerificationEvidenceT]):
        """Read retained evidence with the same profile and codec as its executor."""
        def inspect(
            entries: Iterable[EventLogEntry],
            *,
            run_id: str,
            blobs: SessionBlobStore,
            support_bindings: Mapping[str, tuple[str, int]] | None = None,
        ) -> VerificationEvidenceT:
            return inspect_verification(
                cls._profile, cls._evidence, result_type, entries,
                run_id=run_id, blobs=blobs, support_bindings=support_bindings,
            )

        inspect.__name__ = "inspect_verification"
        return inspect

    def __init__(
        self,
        *,
        session: _VerificationSession,
        blobs: SessionBlobStore,
        event_log: EventLogBackend,
        cancel_command: Callable[[], Awaitable[None]] | None = None,
    ) -> None:
        if blobs.session_id != session_blob_authority_id(session.session_id):
            raise ValueError("verification writer belongs to another Session")
        self._session = session
        self._blobs = blobs
        self._log = event_log
        self._cancel_command = cancel_command

    async def cancel_and_wait(self, operation, context) -> WorkCancellationOutcome:
        if self._cancel_command is None:
            return WorkCancellationOutcome.unsupported()
        if operation.session_id != self._session.session_id:
            raise ValueError("verification cancellation Session changed")
        await self._cancel_command()
        return WorkCancellationOutcome.settled()

    async def execute(
        self, operation: WorkOperation, context: WorkExecutionContext
    ) -> None:
        if (
            operation.kind != self._profile.operation
            or operation.domain != self._profile.domain
            or operation.session_id != self._session.session_id
        ):
            raise ValueError("verification Session or operation changed")
        if context.step_id == "report":
            command = operation.payload["command"]
            if not isinstance(command, str):
                raise ValueError("invalid verification command")
            options = operation.payload.get("execution", {})
            if not isinstance(options, Mapping) or set(options) - {
                "stdin",
                "cwd",
                "env",
            }:
                raise ValueError("invalid verification execution options")
            result = await _execute_bash_with_complete_error(
                self._session, command, options
            )
            if operation.session_id != self._session.session_id:
                raise ValueError("verification Session changed during command")
            report = build_bash_verification_report(
                command,
                result,
                blobs=self._blobs,
                output_kind=self._profile.output_kind,
                output_source=self._profile.output_source,
            )
            self._publish(_json_bytes(report), "report", operation, context)
        elif context.step_id == "validation":
            reports = tuple(
                record
                for record in self._evidence.project_work_evidence(
                    self._log.query(run_id=context.run_id)
                )
                if record.role == "report"
            )
            if len(reports) != 1:
                raise self._failure(
                    "verification report is missing or ambiguous"
                )
            report_ref = reports[0].blob
            report = _document(self._blobs.read_bytes(report_ref), self._profile)
            passed = check_bash_verification_report(
                self._blobs, report, bash_verification_output_refs(report)
            )
            validation = {
                "version": 1,
                "report_sha256": report_ref.sha256,
                "passed": passed,
            }
            self._publish(_json_bytes(validation), "validation", operation, context)
            if not passed:
                raise self._failure(
                    "command or retained output did not pass verification"
                )
        else:
            raise ValueError("unknown verification step")

    def _publish(
        self,
        content: bytes,
        role: str,
        operation: WorkOperation,
        context: WorkExecutionContext,
    ) -> None:
        if operation.session_id != self._session.session_id:
            raise ValueError("verification Session changed during execution")
        blob = self._blobs.put_bytes(
            content,
            logical_name=f"verification/{role}.json",
            kind=f"{self._profile.evidence_kind_prefix}{role}",
            media_type="application/json",
            source=self._profile.evidence_source,
        )
        self._blobs.read_bytes(blob)
        self._evidence.publish_evidence(
            context, blob, role=role, session_id=operation.session_id,
        )


class StandaloneVerificationWork(VerificationExecutor):
    """Submit one verified command to a Work runtime using its original evidence log."""

    _operation_id_prefix: ClassVar[str]

    def __init__(
        self,
        *,
        session: _VerificationSession,
        blobs: SessionBlobStore,
        event_log: EventLogBackend,
    ) -> None:
        super().__init__(session=session, blobs=blobs, event_log=event_log)
        self.runtime = WorkRuntime(executor=self, event_log=event_log)

    async def run(
        self,
        command: str,
        *,
        operation_id: str | None = None,
        run_id: str | None = None,
    ) -> WorkRun:
        if not isinstance(command, str) or not command.strip():
            raise ValueError("verification command must be non-empty")
        operation_id = operation_id or f"{self._operation_id_prefix}{uuid4().hex}"
        operation, spec = self._profile.prepare_command(
            operation_id=operation_id,
            session_id=self._session.session_id,
            command=command,
            run_id=run_id,
        )
        run = await self.runtime.accept(operation, spec=spec)
        return await self.runtime.wait(run.run_id)
