"""Goal-specific bridge into the original Session admission and Work resolver.

Domain planning, requirements and acceptance stay in their injected policies.
The Session scope owns invocation and outer retirement Tasks/stages. The
coordinator owns Goal reservation/Work association; the fixed lifetime base
owns concrete Goal dependency progress and unpublished-close retry.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import (
    AsyncIterator,
    Awaitable,
    Callable,
    Iterable,
    Iterator,
    Mapping,
    Sequence,
)
from contextlib import asynccontextmanager, contextmanager
from dataclasses import dataclass, replace
from datetime import datetime
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar, Protocol, Self, TypeVar, cast
from uuid import uuid4

from loushang.harness.artifacts import (
    SessionBlobRef,
    SessionBlobStore,
    resolve_session_blob_data_root,
)
from loushang.harness.journal._owned_io import settled_io
from loushang.harness.multiagent import MultiAgentError
from loushang.harness.policy import PolicyEvaluatorChain
from loushang.harness.session.call_allowance import read_standard_stream
from loushang.harness.session.execution_admission import (
    ExecutionReservation,
    SessionExecutionAdmission,
    SessionExecutionUnavailable,
)
from loushang.harness.session.execution_scope import (
    ExecutionObservations,
    ExecutionScopePorts,
    SessionExecutionScope,
)
from loushang.harness.workspace.git import observe_workspace_inventory
from loushang.harness.workspace.inspection import workspace_digest
from loushang.harnesswork.event_log import JsonlEventLogBackend
from loushang.harnesswork.goal import (
    GoalError,
    GoalHeader,
    GoalState,
    Requirement,
)
from loushang.harnesswork.goal.contracts import (
    GoalAcceptancePolicy,
    GoalAssessment,
    GoalBasis,
    GoalFacts,
    NextWorkPolicy,
    PolicyStop,
    WorkCandidate,
    goal_assessment_validity,
)
from loushang.harnesswork.goal.controller import GoalController
from loushang.harnesswork.goal.records import (
    canonical,
    freeze,
    goal_work_report_fields,
    plain,
)
from loushang.harnesswork.goal.tasks import (
    INTERACTIVE_TASK_ACTION_EVIDENCE,
    TASK_LIMITS,
    GoalPhaseBudget,
    GoalTask,
    TaskPolicy,
    decode_interactive_task_proposal,
    host_verification_has_capacity,
    host_verification_intent,
    host_verification_request,
    is_host_verification_replay,
)
from loushang.harnesswork.integrations.agent_session import (
    _create_agent_session_turn_executor,
    agent_provider_window_is_open,
    agent_stream_supports_prepared_requests,
    create_agent_session_work_runtime,
    first_agent_invocation_failure,
    read_agent_stream,
)
from loushang.harnesswork.integrations.goal_run import (
    ForegroundGoalProgress,
    control_observed_goal,
)
from loushang.harnesswork.integrations.session import (
    PreparedSessionWorkTurn,
    SessionWorkProfile,
    SessionWorkRuntime,
    SessionWorkTurn,
    project_prepared_session_work_turns,
)
from loushang.harnesswork.integrations.transcript import CONTRACT_KEY
from loushang.harnesswork.integrations.verification import (
    ScopedVerificationWork,
    VerificationExecutor,
    read_repository_check_result,
)
from loushang.harnesswork.ports import (
    WorkDomainCancellation,
    WorkExecutionBinding,
    WorkExecutionContext,
)
from loushang.harnesswork.types import (
    WorkCancellationOutcome,
    WorkOperation,
    WorkRecordingPolicy,
    WorkRunSpec,
    WorkStepSpec,
)

if TYPE_CHECKING:
    from loushang.harness.extensions.runner import ExtensionRunner
    from loushang.harness.policy import PolicyEvaluator
    from loushang.harness.session.agent_product import AgentProductSession
    from loushang.harness.transcript.source_reader import TranscriptSourceReader
    from loushang.harnesswork.goal.tasks import TrustedReviewRecord
    from loushang.harnesswork.integrations.agent_session import StreamFn
    from loushang.harnesswork.integrations.delegation import (
        DelegatedWorkEvidence,
        SessionGoalDelegation,
    )
    from loushang.harnesswork.integrations.evidence import WorkEvidenceCodec
    from loushang.harnesswork.integrations.fixed_verification_goal import (
        FixedVerificationGoalPolicy,
    )
    from loushang.harnesswork.integrations.goal_store import JsonlGoalRecordStore
    from loushang.harnesswork.integrations.planning import (
        PlanningModelAllowance,
        RepositoryGoalProfile,
    )
    from loushang.harnesswork.integrations.session import SessionPromptPort
    from loushang.harnesswork.integrations.transcript import WorkTranscriptSource
    from loushang.harnesswork.integrations.verification import _VerificationSession
    from loushang.harnesswork.runtime import WorkRuntime


def publish_goal_report(
    blobs: SessionBlobStore,
    context: WorkExecutionContext,
    value: object,
    *,
    role: str,
    session_id: str,
    evidence: WorkEvidenceCodec,
    write_blob: Callable[[SessionBlobStore, bytes, str], Mapping[str, object]],
) -> None:
    """Publish evidence for the same manifest verified by the Goal artifact writer."""
    blob = SessionBlobRef.from_manifest_entry(
        write_blob(blobs, canonical(value).encode(), f"{context.run_id}/{role}.json")
    )
    evidence.publish_evidence(context, blob, role=role, session_id=session_id)


def publish_goal_operation_report(
    blobs: SessionBlobStore,
    operation: WorkOperation,
    context: WorkExecutionContext,
    value: Mapping[str, object],
    *,
    role: str,
    evidence: WorkEvidenceCodec,
    write_blob: Callable[[SessionBlobStore, bytes, str], Mapping[str, object]],
) -> None:
    """Bind the report envelope to the Work that produced it."""
    publish_goal_report(
        blobs,
        context,
        {**value, **goal_work_report_fields(operation.operation_id, context.run_id)},
        # The evidence codec validates the actual Session authority.
        role=role,
        session_id=cast(str, operation.session_id),
        evidence=evidence,
        write_blob=write_blob,
    )


async def settle_goal_report_work(
    delegate: WorkDomainCancellation | None,
    operation: WorkOperation,
    context: WorkExecutionContext,
) -> WorkCancellationOutcome:
    """Report-only Work has no retained executor beyond its admitted invocation."""
    if delegate is None:
        return WorkCancellationOutcome.settled()
    return await delegate.cancel_and_wait(operation, context)


def build_goal_report_candidate(
    basis: GoalBasis,
    *,
    operation_id: str,
    operation_kind: str,
    domain: str,
    plan_id: str,
    step_id: str,
    source: Mapping[str, object],
) -> WorkCandidate:
    """Project a single admitted report step without starting execution."""
    return WorkCandidate(
        basis,
        WorkOperation(
            operation_id, operation_kind, basis.header.session_id, domain, {}
        ),
        WorkRunSpec(plan_id=plan_id, steps=(WorkStepSpec(step_id),)),
        source,
    )


def prepare_goal_report_work(
    basis: GoalBasis,
    *,
    prepared: dict[str, WorkExecutionBinding],
    operation_id: str,
    operation_kind: str,
    domain: str,
    plan_id: str,
    step_id: str,
    binding: WorkExecutionBinding,
    source: Mapping[str, object],
) -> WorkCandidate:
    """Retain the original report executor and its cancellation authority."""
    prepared[operation_id] = binding
    return build_goal_report_candidate(
        basis,
        operation_id=operation_id,
        operation_kind=operation_kind,
        domain=domain,
        plan_id=plan_id,
        step_id=step_id,
        source=source,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class CheckedGoalReportWork:
    """Recheck the accepted input before reading and publishing its Work report."""

    confirm: Callable[[], bool]
    read_report: Callable[[], Mapping[str, object]]
    publish: Callable[[WorkOperation, WorkExecutionContext, Mapping[str, object]], None]
    stale_message: str

    async def execute(
        self, operation: WorkOperation, context: WorkExecutionContext
    ) -> None:
        if not self.confirm():
            raise GoalError(self.stale_message)
        self.publish(operation, context, self.read_report())


async def publish_final_inventory_report(
    work,
    operation: WorkOperation,
    context: WorkExecutionContext,
    *,
    observe,
    publish,
) -> None:
    """Capture the final inventory or a failed step before propagating its error."""
    failure = None
    if work.delegate is not None:
        try:
            await work.delegate.execute(operation, context)
        except Exception as error:
            failure = error
    if (
        failure is None
        and work.final_step is not None
        and context.step_id != work.final_step
    ):
        return
    value = dict(work.value or {})
    if failure is not None:
        value["execution_error"] = str(failure)[:2048]
    inventory = await observe()
    if "inventory" in value and value["inventory"] != inventory:
        raise GoalError("review candidate changed after admission")
    value["inventory"] = inventory
    publish(value)
    if failure is not None:
        raise failure


async def publish_workspace_change_report(
    work,
    operation: WorkOperation,
    context: WorkExecutionContext,
    *,
    observe,
    read_targets,
    publish,
) -> None:
    """Recheck the admitted workspace before Work and capture evidence after success."""
    if observe() != work.before:
        raise GoalError("repository changed after admission")
    if work.delegate is not None:
        await work.delegate.execute(operation, context)
    report = {"before": work.before, "after": observe()}
    if work.targets:
        report["files"] = read_targets(report["after"])
    publish(report)


class _InteractiveTaskReportWork:
    def __init__(self, policy, *, delegate=None, value=None, final_step=None):
        self.policy, self.delegate, self.value = policy, delegate, value
        self.final_step = final_step

    async def execute(self, operation, context):
        await publish_final_inventory_report(
            self,
            operation,
            context,
            observe=self.policy._observe_inventory,
            publish=lambda value: self.policy._publish_operation_report(
                operation,
                context,
                value,
                role="task_report",
            ),
        )

    async def cancel_and_wait(self, operation, context):
        return await settle_goal_report_work(self.delegate, operation, context)


class InteractiveSessionTaskPolicy(TaskPolicy):
    """Refresh authoritative Session inventory before selecting or assessing Work."""

    if TYPE_CHECKING:

        async def refresh(self) -> None: ...

    async def prepare(self, basis, facts):
        await self.refresh()
        return await super().prepare(basis, facts)

    async def assess(self, basis, facts):
        if not facts.busy and not facts.unresolved:
            await self.refresh()
        return await super().assess(basis, facts)


def observe_interactive_task_inventory(root: Path):
    """Observe a bounded inventory including dirty and untracked files."""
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


class InteractiveTaskWork:
    """Build and retain Work for the existing interactive-task contract."""

    _task_domain: str
    _repair_work_profile: ClassVar[SessionWorkProfile]
    _decode_task_proposal: ClassVar[Callable[..., Any]]
    _task_proposal_rejection: ClassVar[type[GoalError]]
    _prepare_task_method: Callable[
        [str, Path, str | None], Sequence[PreparedSessionWorkTurn]
    ]
    action_evidence = {
        name: sorted(values)
        for name, values in INTERACTIVE_TASK_ACTION_EVIDENCE.items()
    }

    def __init__(
        self,
        *,
        workspace,
        session,
        blobs,
        event_log,
        prepared,
        allowance,
        tool_policy,
        history,
        execution_session,
        execution,
        **unused,
    ):
        self.root, self.session, self.blobs, self.log = (
            workspace,
            session,
            blobs,
            event_log,
        )
        self.prepared, self.allowance, self.tool_policy, self.history = (
            prepared,
            allowance,
            tool_policy,
            history,
        )
        self.execution_session, self.execution = execution_session, execution
        self.pending_review = None
        self.current_contract = {}
        self._snapshot = None

    async def _observe_inventory(self):
        return await settled_io(observe_interactive_task_inventory, self.root)

    async def refresh(self):
        self._snapshot = await self._observe_inventory()

    def task_proposal(self, raw, *, known_evidence, contract):
        return decode_interactive_task_proposal(
            raw,
            known_evidence=known_evidence,
            contract=contract,
            decode=self._decode_task_proposal,
            rejection=self._task_proposal_rejection,
        )

    def method_identity(self, name: str | None) -> str | None:
        if name is None:
            return None
        turns = self._prepare_task_method("task contract", self.root, name)
        return workspace_digest(canonical([vars(turn) for turn in turns]).encode())

    def planning_context(self, basis):
        self.current_contract = self.contract(basis)
        self.parse_proposal = cast(
            Any, partial(self.task_proposal, contract=self.current_contract)
        )
        expected = self.current_contract.get("method_identity")
        if expected != self.method_identity(self.current_contract.get("method")):
            raise GoalError("selected Method changed")
        if basis.goal.limit != TASK_LIMITS["work_intents"]:
            raise GoalError("task Work limit changed")
        if self._snapshot is None:
            raise GoalError("task snapshot not prepared")
        return dict(self._snapshot), None

    def confirm_candidate(self, candidate):
        try:
            return self.planning_context(candidate.basis)[0] == plain(
                candidate.source["inventory"]
            )
        except (ValueError, OSError):
            return False

    def action_result(self, batch, run):
        if batch.source["phase"] == "verification":
            proof = self._inspect_task_verification(
                self.log.query(run_id=run.run_id), run_id=run.run_id, blobs=self.blobs
            )
            return {
                "passed": proof.passed,
                "check": batch.source["check"],
                "inventory": plain(batch.source["inventory"]),
                "issues": list(proof.issues),
            }
        return self._report(batch, run, "task_report")

    def bind_planned_action(self, basis, proposal, snapshot, context, evidence):
        name, opid = proposal.action.name, f"goal-op-{uuid4().hex}"
        if name in {"request_review", "stop"}:
            return PolicyStop(
                "review_required" if name == "request_review" else proposal.rationale
            )
        if name == "verify":
            check = proposal.action.targets[0]
            command = self.contract(basis)["checks"][int(check.split("-")[1]) - 1]
            operation, spec = self._prepare_task_verification(
                operation_id=opid,
                session_id=basis.header.session_id,
                command=command,
                execution={"cwd": str(self.root)},
                plan_id=f"task:{opid}",
            )
            return WorkCandidate(
                basis,
                operation,
                spec,
                {"phase": "verification", "check": check, "inventory": snapshot},
            )
        if name == "inspect":
            return self._bind_report(
                basis,
                opid,
                "inspect",
                "InspectGoalTask",
                snapshot,
                {"files": list(snapshot)},
            )
        prompt = self._task_repair_prompt(basis, proposal)
        turns = self._prepare_task_method(
            prompt,
            self.root,
            self.contract(basis)["method"],
        )
        prepared = tuple(
            replace(
                t,
                plan_id=t.plan_id or f"task:{opid}",
                step_id=t.step_id or "repair",
            )
            for t in project_prepared_session_work_turns(
                turns, images=None, follow_up_messages=()
            )
        )
        original = _create_agent_session_turn_executor(
            self.execution_session,
            profile=self._repair_work_profile,
            turns=prepared,
        )
        scoped = self._scope_session_work(
            original,
            phase="repair",
            step_aliases={
                t.step_id: "inspect" if t.step_id == "inspect" else "repair"
                for t in prepared
            },
        )
        executor = _InteractiveTaskReportWork(
            self, delegate=scoped, final_step=prepared[-1].step_id
        )
        operation, spec, _ = original.prepare_submission(
            session_id=basis.header.session_id,
            operation_id=opid,
            planned=True,
            include_initial_scope=False,
        )
        self.prepared[opid] = WorkExecutionBinding(executor, executor)
        return WorkCandidate(
            basis, operation, spec, {"phase": "repair", "inventory": snapshot}
        )

    def review_candidate(self, basis, snapshot):
        value = self.review_report(basis, snapshot)
        return self._bind_report(
            basis, f"goal-op-{uuid4().hex}", "review", "ReviewGoalTask", snapshot, value
        )

    def _bind_report(self, basis, opid, phase, kind, snapshot, value):
        executor = _InteractiveTaskReportWork(self, value=value)
        return prepare_goal_report_work(
            basis,
            prepared=self.prepared,
            operation_id=opid,
            operation_kind=kind,
            domain=self._task_domain,
            plan_id=f"task:{opid}",
            step_id=phase,
            binding=WorkExecutionBinding(executor, cancellation=executor),
            source={"phase": phase, "inventory": snapshot},
        )


class _ReviewWorkspaceInputs(Protocol):
    @property
    def allowed(self) -> tuple[str, ...]: ...

    @property
    def initial(self) -> Mapping[str, str]: ...

    @property
    def config(self) -> Mapping[str, object]: ...

    def read_files(
        self,
        names: Iterable[str],
        snapshot: Mapping[str, str],
    ) -> dict[str, str]: ...


def capture_workspace_review_material(
    identity: Mapping[str, object],
    verification: Mapping[str, object],
    *,
    read_task: Callable[[], _ReviewWorkspaceInputs],
    maximum_bytes: int,
) -> tuple[dict[str, object], object]:
    """Freeze the reviewed files and the verification that authorized their capture."""
    if not verification["passed"]:
        raise ValueError("current full verification required")
    task = read_task()
    candidate = task.read_files(
        task.allowed, cast(Mapping[str, str], identity["inventory"])
    )
    initial = dict(task.initial)
    for name, value in initial.items():
        baseline = cast(Mapping[str, str], task.config["workspace_start"])
        if workspace_digest(value.encode()) != baseline[name]:
            raise ValueError("initial material changed")
    material = {
        "identity": identity,
        "requirements": task.config["requirements"],
        "initial": initial,
        "candidate": candidate,
        "verification": verification,
    }
    encoded = canonical(material).encode()
    if len(encoded) > maximum_bytes:
        raise ValueError("review material exceeds limit")
    return json.loads(canonical(identity)), freeze(json.loads(encoded))


class SnapshotReviewWork:
    """Publish immutable review evidence bracketed by the original inventory."""

    _record: TrustedReviewRecord
    _scope_label: str
    _report_role: str

    def __init__(self, policy, value):
        self.policy = policy
        self.value = self._record.value(
            **{k: v for k, v in value.items() if k != "version"}
        )

    def _snapshot(self):
        raise NotImplementedError

    def _publish_report(self, operation, context, value, *, role):
        raise NotImplementedError

    async def execute(self, operation, context):
        if self._snapshot() != plain(self.value["identity"]["inventory"]):
            raise GoalError(f"{self._scope_label} changed before review publication")
        self._publish_report(
            operation,
            context,
            {"review": self.value},
            role=self._report_role,
        )
        if self._snapshot() != self.value["identity"]["inventory"]:
            raise GoalError(f"{self._scope_label} changed during review publication")

    async def cancel_and_wait(self, operation, context):
        # The admitted executor joins its own invocation before settling Work.
        return WorkCancellationOutcome.settled()


class _AdmittedExecutor:
    def __init__(self, delegate, reservation: ExecutionReservation, cancellation=None):
        self._delegate, self._reservation = delegate, reservation
        self._cancellation = cancellation
        self._task: asyncio.Task | None = None
        self._done = asyncio.Event()
        self._done.set()
        self._error: BaseException | None = None

    async def execute(self, operation, context):
        if operation.operation_id != self._reservation.operation_id:
            raise GoalError("Session reservation and Work operation differ")
        if context.cancellation_requested:
            raise asyncio.CancelledError
        self._task, self._error = asyncio.current_task(), None
        self._done.clear()
        try:
            with self._reservation.executing():
                return await self._delegate.execute(operation, context)
        except BaseException as error:
            self._error = error
            raise
        finally:
            self._task = None
            self._done.set()

    async def cancel_and_wait(self, operation, context):
        outcome = await self._cancellation.cancel_and_wait(operation, context)
        if outcome.status == "settled":
            # Domain idle alone can precede execution (e.g. before a command
            # starts). Stop and join the original admitted invocation as well.
            # Its Work task catches cancellation and awaits this port, so join
            # the invocation boundary, never that entire Task.
            task = self._task
            if task is not None:
                task.cancel()
                await self._done.wait()
            if self._error is not None and not isinstance(
                self._error, asyncio.CancelledError
            ):
                raise self._error
        return outcome


class SessionGoalCoordinator:
    def __init__(
        self,
        *,
        admission: SessionExecutionAdmission,
        scope: SessionExecutionScope,
        work: SessionWorkRuntime,
        next_work: NextWorkPolicy,
        acceptance: GoalAcceptancePolicy,
        binding: Callable[[WorkCandidate, ExecutionReservation], WorkExecutionBinding],
        release_configuration: Callable[[ExecutionReservation], None],
        allow_queued_input: Callable[[WorkCandidate], bool],
        recording_policy: WorkRecordingPolicy | None = None,
    ) -> None:
        self.admission, self.scope, self.work = admission, scope, work
        self.next_work, self.acceptance = next_work, acceptance
        self._binding, self._release_configuration = binding, release_configuration
        self._allow_queued_input = allow_queued_input
        self._recording_policy = recording_policy
        self.reservation: ExecutionReservation | None = None
        self._assessment: tuple[GoalAssessment, tuple[int, int]] | None = None

    async def advance(
        self,
        controller: GoalController,
        goal_id: str,
        *,
        advance: Callable[..., Awaitable],
        **command,
    ):
        # Original idempotent command reads remain available while other Session
        # input is active; they never acquire new execution authority.
        if command.get("command_id") in controller.history.commands:
            return await advance(goal_id, **command)

        async def invoke():
            try:
                self.reservation = self.admission.reserve_candidate()
            except SessionExecutionUnavailable as error:
                raise GoalError(str(error)) from error
            try:
                return await advance(goal_id, **command)
            finally:
                self.release()

        return await self.scope.invoke(invoke)

    def current_execution(self) -> ExecutionReservation:
        reservation = self.reservation
        if reservation is None:
            raise GoalError("Goal has no Session execution reservation")
        self.admission.check_execution(reservation)
        return reservation

    async def prepare(
        self, basis: GoalBasis, facts: GoalFacts
    ) -> WorkCandidate | PolicyStop:
        reservation = self.reservation
        if reservation is None:
            raise GoalError("Goal preparation has no Session reservation")
        candidate = await self.next_work.prepare(basis, facts)
        if isinstance(candidate, PolicyStop):
            return candidate
        if self._recording_policy is not None:
            candidate = replace(
                candidate,
                spec=replace(candidate.spec, recording_policy=self._recording_policy),
            )
        try:
            reservation.bind_operation(candidate.operation.operation_id)
        except SessionExecutionUnavailable:
            return PolicyStop("session_input_or_identity_changed")
        if self._allow_queued_input(candidate):
            reservation.allow_queued_input()
        binding = self._binding(candidate, reservation)
        executor = _AdmittedExecutor(
            binding.executor, reservation, binding.cancellation
        )
        self.work.prepare_binding(
            candidate.operation.operation_id,
            replace(
                binding,
                executor=executor,
                cancellation=executor if binding.cancellation is not None else None,
            ),
            commit=reservation.commit,
        )
        return candidate

    def confirm_candidate(self, candidate: WorkCandidate) -> bool:
        if (
            self.reservation is None
            or self.reservation.operation_id != candidate.operation.operation_id
        ):
            return False
        try:
            self.admission.validate_reservation(self.reservation)
            valid = self.next_work.confirm_candidate(candidate)
            self.admission.validate_reservation(self.reservation)
            return valid
        except SessionExecutionUnavailable:
            return False

    def confirm_resume(self, basis: GoalBasis, facts: GoalFacts) -> bool | PolicyStop:
        try:
            reservation = self.admission.reserve_candidate()
        except SessionExecutionUnavailable:
            return PolicyStop("session_input_or_execution_pending")
        try:
            ready = self.next_work.confirm_resume(basis, facts)
            self.admission.validate_reservation(reservation, require_operation=False)
            return ready
        except SessionExecutionUnavailable:
            return PolicyStop("session_input_or_identity_changed")
        finally:
            reservation.release()

    async def assess(self, basis: GoalBasis, facts: GoalFacts) -> GoalAssessment:
        reservation = self.reservation
        if reservation is None:
            raise GoalError("Goal assessment has no Session reservation")
        self._assessment = None
        try:
            before = self.admission.observe_execution(reservation)
            assessment = await self.acceptance.assess(basis, facts)
            if self.admission.observe_execution(reservation) != before:
                raise SessionExecutionUnavailable("Session changed during assessment")
        except SessionExecutionUnavailable:
            return GoalAssessment(
                basis, "needs_user", "session_input_or_identity_changed"
            )
        self._assessment = assessment, before
        return assessment

    def confirm_current(self, assessment: GoalAssessment) -> bool:
        if (
            self.reservation is None
            or self._assessment is None
            or self._assessment[0] is not assessment
        ):
            return False
        try:
            valid = self.acceptance.confirm_current(assessment)
            return (
                valid
                and self.admission.observe_execution(self.reservation)
                == self._assessment[1]
            )
        except SessionExecutionUnavailable:
            return False

    def release(self) -> None:
        reservation = self.reservation
        if reservation is None:
            return
        operation_id = reservation.operation_id
        if operation_id is not None:
            self.work.discard_binding(operation_id)
        if reservation.state in {"committed", "settling"}:
            run = self.work.work_runtime.get_run_for_operation(operation_id or "")
            if run is None or run.status not in {"completed", "failed", "cancelled"}:
                raise GoalError("Session execution admission remains unresolved")
            cancellation = self.work.work_runtime.get_cancellation(run.run_id)
            if cancellation.basis != "journal" or cancellation.status not in {
                "not_requested",
                "settled",
            }:
                raise GoalError("Session execution settlement remains unresolved")
            self._release_configuration(reservation)
            reservation.begin_settling()
        reservation.release()
        self.reservation = None
        self._assessment = None


class SessionGoalController(GoalController):
    """Keep the original public controller's advance inside its Session bridge.

    Control, storage and execution remain the inherited canonical implementation.
    Both the Product facade and callers retaining its controller use this one
    reservation path, including cached command reads.
    """

    def __init__(self, *, coordinator: SessionGoalCoordinator, **kwargs):
        super().__init__(**kwargs)
        self._session_coordinator = coordinator
        self._cancellation_observations = ExecutionObservations()

    async def request_cancel(self, goal_id: str) -> tuple[object, ...]:
        if self._retired or self._quiescing:
            return await super().request_cancel(goal_id)
        return await self._cancellation_observations.invoke(
            lambda: super(SessionGoalController, self).request_cancel(goal_id),
        )

    async def quiesce(self) -> None:
        self.begin_close()
        try:
            await self._cancellation_observations.quiesce()
        except BaseException as error:
            if not isinstance(error, asyncio.CancelledError):
                self._quiescence_error = error
            raise
        await super().quiesce()

    async def advance(
        self, goal_id: str, *, command_id: str, revision: int, epoch: int
    ):
        return await self._session_coordinator.advance(
            self,
            goal_id,
            advance=super().advance,
            command_id=command_id,
            revision=revision,
            epoch=epoch,
        )


@dataclass(frozen=True, slots=True)
class SessionGoalExecutionProfile:
    """Admit the original Session and scope each Goal Work prompt."""

    label: str
    file_tools: tuple[str, ...]
    command_tool: str

    def require_session(
        self,
        session: AgentProductSession,
        workspace: Path,
        model_planning: bool,
        *,
        ordinary: bool = False,
    ) -> None:
        if Path(session.session_manager.get_cwd()).resolve() != workspace:
            raise GoalError("restored Session workspace mismatch")
        runner = cast("ExtensionRunner | None", session.extension_runner)
        hooks = (
            "user_bash",
            *(("input", "context") if model_planning else ()),
            "tool_call",
            "tool_result",
            "before_agent_start",
        )
        if runner is not None and any(runner.has_handlers(name) for name in hooks):
            raise GoalError(f"{self.label} does not support execution-replacing hooks")
        selected = set(session.get_active_tool_names())
        required = set(self.file_tools)
        if (ordinary and not required <= selected) or (
            not ordinary and selected != required
        ):
            raise GoalError(f"{self.label} requires original file tools")
        if runner is not None and any(
            runner.get_tool_extension_name(name) is not None
            for name in (*self.file_tools, self.command_tool)
        ):
            raise GoalError(f"{self.label} does not support replacement tool providers")
        if ordinary and agent_provider_window_is_open(session.runtime.agent):
            raise GoalError(
                "current Session Goal requires an available invocation tool prompt"
            )
        if model_planning and not ordinary:
            session.set_auto_retry_enabled(False)
            session.set_auto_compaction_enabled(False)
            if session.auto_retry_enabled or session.auto_compaction_enabled:
                raise GoalError(
                    "model planning requires Session retry and compaction disabled"
                )

    @staticmethod
    def ordinary_transport(
        session: AgentProductSession,
        *,
        standard_stream: StreamFn,
    ) -> StreamFn:
        delegate = read_agent_stream(session.runtime.agent)
        if (
            delegate is not standard_stream
            and not agent_stream_supports_prepared_requests(delegate)
        ):
            raise GoalError(
                "current Session planning requires a prepared-request transport"
            )
        return delegate

    def configure_prompt(
        self,
        session: AgentProductSession,
        execution: ExecutionReservation,
        *,
        model_planning: bool,
        planning_tool_policy: PolicyEvaluator | None,
    ) -> Callable[[], None] | None:
        configuration = session.runtime.execution_configuration
        if configuration.is_configured(execution):
            configuration.require(execution)
            return None
        handle = session.configure_execution(
            execution,
            tool_names=self.file_tools,
            suppress_recovery=model_planning,
            additional_policy=planning_tool_policy,
        )
        return handle.release

    @staticmethod
    def stop(session: AgentProductSession) -> None:
        session.abort_retry()
        session.abort_command()
        session.abort_compaction()


class SessionGoalPrompt:
    """Narrow prompt port: pass the accepted reservation explicitly."""

    def __init__(
        self,
        session,
        execution: Callable[[], ExecutionReservation],
        *,
        before_prompt: Callable[[ExecutionReservation], Callable[[], None] | None],
        stop: Callable[[], None],
    ):
        self._session, self._execution = session, execution
        self._before_prompt, self._stop = before_prompt, stop
        self._interrupted = False

    def subscribe_runtime_events(self, listener):
        return self._session.subscribe_runtime_events(listener)

    async def prompt(self, text, *, images=None, streaming_behavior=None, source=None):
        if streaming_behavior is not None:
            raise GoalError("bound Work cannot start a separate steering turn")
        execution = self._execution()
        cleanup = self._before_prompt(execution)
        try:
            try:
                await self._session.prompt_in_execution(
                    execution,
                    text,
                    images=list(images) if images else None,
                    source=source,
                )
            except BaseException:
                await self._session.settle_execution(interrupted=True)
                raise
            else:
                await self._session.settle_execution()
        finally:
            if cleanup is not None:
                cleanup()

    def abort(self):
        self._interrupted = True
        self._stop()
        return self._session.abort()

    async def wait_for_idle(self):
        await self._session.settle_execution(interrupted=self._interrupted)
        self._interrupted = False


class _RepositoryWorkReport:
    def __init__(self, policy, before, delegate=None, targets=()):
        self.policy, self.before, self.delegate = policy, before, delegate
        self.targets = targets

    async def execute(self, operation, context):
        def read_targets(after):
            names = {
                name
                for target in self.targets
                for name in self.policy.task.config["inspect_files"][target]
            }
            return self.policy.task.read_files(sorted(names), after)

        await publish_workspace_change_report(
            self,
            operation,
            context,
            observe=lambda: self.policy.task.snapshot(),
            read_targets=read_targets,
            publish=lambda report: self.policy._publish_operation_report(
                operation,
                context,
                report,
                role="repository_report",
            ),
        )

    async def cancel_and_wait(self, operation, context):
        return await settle_goal_report_work(self.delegate, operation, context)


class _RepositoryReviewWork(SnapshotReviewWork):
    _scope_label = "repository"
    _report_role = "repository_review"

    def __init__(self, policy, value):
        self._record = policy._repository_review
        super().__init__(policy, value)

    def _snapshot(self):
        return self.policy.task.snapshot()

    def _publish_report(self, operation, context, value, *, role):
        self.policy._publish_operation_report(
            operation,
            context,
            value,
            role=role,
        )


class RepositoryCloseoutPolicy:
    """Prepare, retain and verify repository Work under the original Goal admission."""

    _repository_phase_budget = GoalPhaseBudget(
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
    _repository_review: ClassVar[TrustedReviewRecord]
    _read_repository_blob: Callable[[SessionBlobStore, object], bytes]
    _repository_domain: ClassVar[str]
    _repair_work_profile: ClassVar[SessionWorkProfile]
    _repository_repair_heading: ClassVar[str]
    _prepare_recorded_repository_method: Callable[
        [Path, Path, Callable[[], str]], Sequence[PreparedSessionWorkTurn]
    ]
    _read_repository_delegation: staticmethod[[], DelegatedWorkEvidence]
    pending_review: Mapping[str, object] | None
    pending_verification: dict[str, object] | None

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
        execution_session=None,
        execution=None,
    ):
        self.task, self.root, self.session, self.blobs = task, workspace, session, blobs
        self.limits = self._repository_limits_for_task(task)
        self.log, self.prepared = event_log, prepared
        self.allowance, self.tool_policy, self.history = allowance, tool_policy, history
        self.pending_review = None
        self.pending_verification = None
        self.transcript_source = transcript_source
        self.execution_session = execution_session or session
        self.execution = execution
        self.delegation = None
        self.source_reader = None

    def _confirm_repository_delegation(self, candidate):
        key = self._read_repository_delegation().payload_key
        return key not in candidate.source or (
            self.delegation is not None
            and plain(candidate.source[key])
            == plain(candidate.operation.payload.get(key))
            and self.delegation.confirm(plain(candidate.source[key]))
        )

    def _verification(self, batch, run):
        evidence = self._inspect_repository_verification(
            self.log.query(), run_id=run.run_id, blobs=self.blobs
        )
        return read_repository_check_result(
            evidence,
            self.blobs,
            batch,
            package_digest=self.task.digest,
            run_id=run.run_id,
        )

    async def assess(self, basis, facts):
        return self.assess_now(basis, facts)

    def assess_now(self, basis, facts):
        return self._repository_review.assess_repository(
            basis,
            facts,
            read_inventory=partial(self._current_inventory, basis),
            read_observations=lambda: self._observations(basis, facts),
            read_review_identity=partial(self._review_identity, basis),
            read_coverage=lambda: tuple(r.id for r in self.task.requirements),
            invalid_limit=3,
            stalled_limit=2,
        )

    def confirm_current(self, assessment):
        try:
            return self._current_inventory(assessment.basis) == plain(
                assessment.proof["inventory"]
            )
        except (ValueError, OSError, KeyError):
            return False

    def _verification_candidate(self, basis, snapshot, check, op_id):
        return self._prepare_repository_verification(
            basis,
            snapshot,
            operation_id=op_id,
            check=check,
            package=self.task.path,
            package_digest=self.task.digest,
            workspace=self.root,
            read_python=lambda: self.task.config["python"],
        )

    @staticmethod
    def project_repair_turn(
        turns: Sequence[PreparedSessionWorkTurn],
    ) -> SessionWorkTurn | None:
        """Project the one supported repair turn for admission and execution."""
        prepared = project_prepared_session_work_turns(
            turns,
            images=None,
            follow_up_messages=(),
        )
        if len(prepared) != 1:
            return None
        turn = prepared[0]
        if turn.step_id != "repair" or turn.planned_constraint or turn.audit_policy:
            return None
        return turn

    @classmethod
    def prepare_repair_turn(
        cls,
        task_path: Path,
        workspace: Path,
        make_prompt: Callable[[], str],
    ) -> SessionWorkTurn | None:
        """Use the one protected repair plan for both admission and execution."""
        turns = cls._prepare_recorded_repository_method(
            task_path.parent / "method.json",
            workspace,
            make_prompt,
        )
        return cls.project_repair_turn(turns)

    def _repository_repair_prompt(self, proposal, evidence):
        return self._repository_repair_heading + canonical(
            {
                "proposal": proposal.data(),
                "material": self.task.material(),
                "evidence": evidence,
                **(self.allowance.model_budget() if self.allowance is not None else {}),
            }
        )

    def planning_context(self, basis):
        return self._current_inventory(basis), None

    def bind_planned_action(self, basis, proposal, snapshot, context, evidence):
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
            executor = _RepositoryWorkReport(self, snapshot, targets=action.targets)
            return prepare_goal_report_work(
                basis,
                prepared=self.prepared,
                operation_id=op_id,
                operation_kind="InspectRepository",
                domain=self._repository_domain,
                plan_id="inspect:" + op_id,
                step_id="inspect",
                binding=WorkExecutionBinding(executor, cancellation=executor),
                source={**common, "phase": "inspect"},
            )
        repair_turn = self.prepare_repair_turn(
            self.task.path,
            self.root,
            partial(self._repository_repair_prompt, proposal, evidence),
        )
        if repair_turn is None:
            raise GoalError("protected repository Method changed")
        operation, spec, original = _create_agent_session_turn_executor(
            self.execution_session,
            profile=self._repair_work_profile,
            turns=(repair_turn,),
        ).prepare_submission(
            session_id=basis.header.session_id,
            operation_id=op_id,
            source=self.transcript_source if self.delegation is None else None,
        )
        if self.delegation is not None:
            try:
                operation, scoped, selection = self.delegation.prepare(
                    basis, operation, spec, repair_turn
                )
            except MultiAgentError as error:
                return PolicyStop("child_session_admission:" + error.code)
            common[self._read_repository_delegation().payload_key] = selection
        else:
            scoped = self._scope_session_work(original, phase="repair")
        executor = _RepositoryWorkReport(self, snapshot, scoped)
        self.prepared[op_id] = WorkExecutionBinding(executor, cancellation=executor)
        return WorkCandidate(
            basis,
            operation,
            spec,
            {**common, "phase": "repair" if action.name == "implement" else "inspect"},
        )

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
            remaining = self._repository_phase_budget.remaining(
                self._goal_batches(basis, history), self.limits
            )
            if any(slots < 0 for slots in remaining.values()):
                raise GoalError("repository closeout history exceeds budget")

        delegated_reports = {}
        for batch in self._goal_batches(basis, facts):
            host_verification_intent(batch, history)
            run = self._run(batch, facts)
            delegated = (
                self._read_repository_delegation().observe(
                    self, batch, run, delegated_reports
                )
                if run is not None
                else None
            )
            yield batch, run, delegated

    def _observed_work(self, basis, batch, run, evidence, knowledge, context):
        return self._project_repository_work(
            batch,
            run,
            knowledge,
            context,
            read_verification=self._verification,
            require_review=lambda value: self._repository_review.require_work_report(
                basis,
                batch,
                value,
                evidence,
                policy_id=self.task.policy_id,
                task_digest=self.task.digest,
            ),
        )

    def _prepare_repository_review(self, basis, value):
        inventory = self._current_inventory(basis)
        self._repository_review.require_work_basis(basis, value, inventory)
        op_id = "goal-review-" + uuid4().hex
        executor = _RepositoryReviewWork(self, value)
        return prepare_goal_report_work(
            basis,
            prepared=self.prepared,
            operation_id=op_id,
            operation_kind="ReportRepositoryReview",
            domain=self._repository_domain,
            plan_id="review:" + op_id,
            step_id="review",
            binding=WorkExecutionBinding(executor, cancellation=executor),
            source=self._repository_review.work_source(basis, value, inventory),
        )

    def _current_inventory(self, basis):
        if (
            self.allowance is not None
            and self.allowance.hosted_limits is not None
            and canonical(plain(basis.goal.metadata.get("hosted_execution_limits")))
            != canonical(dict(self.allowance.hosted_limits))
        ):
            raise GoalError("hosted execution limits changed")
        if self.delegation is not None:
            self.delegation._available()
        if (
            basis.header.policy_id != self.task.policy_id
            or basis.goal.limit != self.limits["work_intents"]
            or basis.goal.metadata.get("task_sha256") != self.task.digest
            or plain(basis.goal.metadata.get("planning_limits")) != self.limits
            or tuple(basis.goal.requirements) != self.task.requirements
            or (self.allowance is not None and self.allowance.fenced)
        ):
            raise GoalError("repository task or limits changed")
        if (
            self._read_repository_blob(self.blobs, basis.goal.metadata["task_ref"])
            != self.task.path.read_bytes()
        ):
            raise GoalError("repository task evidence changed")
        return self.task.snapshot()

    def confirm_candidate(self, candidate):
        try:
            if not self._closeout_admits(
                candidate.basis,
                candidate.source.get("phase"),
                own_operation=candidate.operation.operation_id,
            ):
                return False
            if "host_verification" in candidate.source:
                value = candidate.source["host_verification"]
                if (
                    self.session.pending_message_count
                    or self.pending_verification is None
                    or plain(value) != self.pending_verification
                    or value["expected_inventory"] != candidate.source["inventory"]
                    or not self._host_capacity(
                        candidate.basis, candidate.operation.operation_id
                    )
                ):
                    return False
            if not self._confirm_repository_delegation(candidate):
                return False
            if CONTRACT_KEY in candidate.operation.payload:
                if self.transcript_source is None:
                    return False
                self.transcript_source.check()
            return self._current_inventory(candidate.basis) == plain(
                candidate.source["inventory"]
            )
        except (ValueError, OSError, KeyError):
            return False

    def _host_capacity(self, basis, own_operation=None):
        return host_verification_has_capacity(
            basis,
            self.history(),
            self.pending_verification,
            own_operation=own_operation,
            minimum_slots=2,
        )

    def confirm_resume(self, basis, work_facts):
        try:
            self._current_inventory(basis)
            _, _, _, count, invalid, stalled = self._observations(basis, work_facts)
            if invalid >= 3 or stalled >= 2:
                return False
            if "inspect_intents" in self.limits:
                # Resume changes epoch: host closeout needs a fresh verification,
                # but need not spend another planning intent after implementation.
                return self._closeout_admits(
                    basis, "planning"
                ) or self._closeout_admits(basis, "verification")
            return count < self.limits["planning_intents"]
        except (ValueError, OSError, KeyError):
            return False

    def _closeout_admits(self, basis, phase, own_operation=None):
        if "inspect_intents" not in self.limits:
            return True
        return self._repository_phase_budget.admits(
            basis,
            self.history(),
            self.limits,
            phase,
            own_operation,
        )

    def _review_identity(self, basis, result):
        return self._repository_review.verification_identity(
            basis, result, policy_id=self.task.policy_id, task_digest=self.task.digest
        )

    def _stage_verification(
        self, basis: GoalBasis, facts: GoalFacts, value: dict[str, object]
    ) -> None:
        if self._current_inventory(basis) != value["expected_inventory"]:
            raise GoalError("host verification inventory changed")
        if not self._host_capacity(basis):
            raise GoalError("host verification requires two Work slots")
        if not self._closeout_admits(basis, "verification"):
            raise GoalError("repository closeout verification budget exhausted")
        if self.assess_now(basis, facts).reason == "review_required":
            raise GoalError("review_required: supply a trusted review")
        self.pending_verification = value

    def _stage_review(self, basis: GoalBasis, value: Mapping[str, object]) -> None:
        if not self._closeout_admits(basis, "review"):
            raise GoalError("repository closeout review budget exhausted")
        self.pending_review = value

    async def _prepare_repository_command(self, basis, work_facts, *, prepare_planning):
        if self.pending_review is not None:
            if not self._closeout_admits(basis, "review"):
                raise GoalError("repository closeout review budget exhausted")
            return self._prepare_repository_review(basis, self.pending_review)
        if self.pending_verification is not None:
            if not self._closeout_admits(basis, "verification"):
                raise GoalError("repository closeout verification budget exhausted")
            snapshot = self._current_inventory(basis)
            if snapshot != self.pending_verification[
                "expected_inventory"
            ] or not self._host_capacity(basis):
                raise GoalError("host verification basis or capacity changed")
            candidate = self._verification_candidate(
                basis, snapshot, "all", "goal-op-" + uuid4().hex
            )
            return replace(
                candidate,
                source={
                    **candidate.source,
                    "host_verification": self.pending_verification,
                },
            )
        reason = self.assess_now(basis, work_facts).reason
        if reason == "review_required":
            raise GoalError("review_required")
        if reason.startswith("planning_model_call_failed:"):
            return PolicyStop(reason)
        return await prepare_planning(basis, work_facts)


class _SessionGoalPolicy(NextWorkPolicy, GoalAcceptancePolicy, Protocol):
    @property
    def blobs(self) -> SessionBlobStore: ...


class _DelegatedGoalPolicy(_SessionGoalPolicy, Protocol):
    delegation: SessionGoalDelegation
    source_reader: TranscriptSourceReader | None


class _TracedSessionGoalPolicy(Protocol):
    def trace(self, basis: GoalBasis, facts: GoalFacts) -> dict[str, object]: ...


class _InteractiveTaskPolicy(Protocol):
    _facts: Callable[[], GoalFacts]
    allowance: PlanningModelAllowance
    pending_review: tuple[str, bool, str] | None

    @property
    def _snapshot(self) -> Mapping[str, object]: ...

    def method_identity(self, name: str | None) -> str | None: ...

    async def refresh(self) -> None: ...
    def planning_context(
        self, basis: GoalBasis
    ) -> tuple[Mapping[str, object], object]: ...
    def action_identity(
        self, basis: GoalBasis, snapshot: Mapping[str, object]
    ) -> str: ...
    def review_check_status(
        self,
        basis: GoalBasis,
        snapshot: Mapping[str, object],
    ) -> tuple[int, bool]: ...


_GoalResultT = TypeVar("_GoalResultT")


def project_goal_view(
    make_view: Callable[[GoalState, str, str, bool], _GoalResultT],
    state: GoalState,
    assessment: GoalAssessment,
    *,
    unresolved: bool = False,
    busy: bool = False,
) -> _GoalResultT:
    """Use the same validity rules for live and detached Goal observations."""
    validity = goal_assessment_validity(
        state, assessment, unresolved=unresolved, busy=busy
    )
    return make_view(state, validity, assessment.reason, unresolved)


class _GoalSessionRuntime(Protocol):
    async def create_session(self, *, cwd: str) -> AgentProductSession: ...

    async def restore_session(self, session_id: str, /) -> AgentProductSession: ...

    # The runtime's concrete Session is the one returned to this Goal.
    async def dispose_bound_session(self, session: Any, /) -> None: ...

    async def dispose_session_runtime(self) -> None: ...


class _GoalSessionRuntimeFactory(Protocol):
    def __call__(
        self,
        *,
        session_dir: Path,
        stream_fn: StreamFn | None,
        active_tool_names: list[str],
        allowed_tool_names: list[str],
        enable_multiagent: bool,
        tool_policy_evaluator: PolicyEvaluator | None,
        system_prompt: str | None,
    ) -> _GoalSessionRuntime: ...


@dataclass(frozen=True, slots=True)
class _GoalSessionAssembly:
    """Product bindings used by the original Goal and Work assembly."""

    work_profile: SessionWorkProfile
    store_type: type[JsonlGoalRecordStore]
    open_reader: Callable[[Path, str], TranscriptSourceReader]
    transcript_namespace: str
    verification_type: type[VerificationExecutor]
    fixed_policy: type[FixedVerificationGoalPolicy]
    planning_policy: Callable[[], Callable[..., _SessionGoalPolicy]]
    planning_contract: Callable[[], tuple[str, Mapping[str, int]]]
    planning_tool_policy: Callable[[], Callable[[Path], PolicyEvaluator]]
    initial_metadata: Callable[[Path, SessionBlobStore], Mapping[str, object]]
    requirements: Callable[[], Sequence[Requirement]]
    default_limit: int
    default_planning_limit: int
    fixed_policy_id: str
    allowance_type: Callable[[], type[PlanningModelAllowance]]
    runtime_factory: Callable[[Any, Any], _GoalSessionRuntimeFactory]
    system_prompt: Callable[[bool], str | None]
    construction_error: Callable[[_SessionGoalLifetime, BaseException], BaseException]
    load_delegation: Callable[[], Callable[..., SessionGoalDelegation]]

    def inspect(
        self,
        *,
        workspace: Path,
        data_root: Path,
        session_id: str,
        goal_id: str,
        make_view: Callable[[GoalState, str, str, bool], _GoalResultT],
        apply_trace: Callable[[_GoalResultT, dict[str, object]], _GoalResultT],
        profile: RepositoryGoalProfile | None = None,
        session_directory: Path | None = None,
    ) -> _GoalResultT:
        """Reopen history using the same store and policy as the writable Goal."""
        from loushang.harnesswork.integrations.planning import inspect_profile_goal

        return inspect_profile_goal(
            workspace=workspace,
            data_root=data_root,
            session_id=session_id,
            goal_id=goal_id,
            session_directory=session_directory,
            profile=profile,
            fixed_policy=self.fixed_policy,
            read_planning_contract=self.planning_contract,
            read_planning_policy=self.planning_policy,
            new_read_only_store=partial(self.store_type, read_only=True),
            make_view=make_view,
            project_assessment=partial(project_goal_view, make_view),
            apply_trace=apply_trace,
        )


class _SessionGoalLifetime:
    """Keep Goal admission, Work commands and retirement with the Session.

    SessionExecutionScope retains invocation/outer-close Tasks and stages; this
    base retains the concrete Goal dependency progress for failed construction,
    normal attached close and same-owner retry. Subclasses bind the actual
    Session/SDK and two narrow SDK disposal leaves; no stage program is injected.
    """

    _goal_close_task_name: ClassVar[str]
    _goal_label: ClassVar[str]
    _goal_queued_input_phase: ClassVar[str]
    _goal_verification_operation: ClassVar[str]
    _goal_unprepared_error: ClassVar[str]
    _goal_execution_profile: ClassVar[SessionGoalExecutionProfile]
    _goal_assembly: ClassVar[_GoalSessionAssembly]
    _session: AgentProductSession
    workspace: Path
    data_root: Path
    _sdk: _GoalSessionRuntime | None
    _work: WorkRuntime
    _session_work: SessionWorkRuntime | None
    _policy: _SessionGoalPolicy
    _journal_directory: Path
    _ordinary_session: bool
    session_id: str

    def __init__(self, workspace: Path, data_root: Path) -> None:
        self.workspace = workspace
        self.data_root = data_root
        self._journal_directory = data_root / "sessions"
        self._ordinary_session = False
        self._ordinary_transport: StreamFn | None = None
        self.session_id = ""
        self._session = cast("AgentProductSession", None)
        self._policy = cast("_SessionGoalPolicy", None)
        self._work = cast("WorkRuntime", None)
        self._session_work = None
        self._sdk = None
        self._model_planning = False
        self._allowance: PlanningModelAllowance | None = None
        self._profile: Any = None
        self._store: JsonlGoalRecordStore | None = None
        self._core: GoalController | None = None
        self._closing = self._closed = False
        self._goal_command_active = False
        self._observations = ExecutionObservations()
        self._close_task: asyncio.Task[None] | None = None
        self._callbacks_quiet = self._work_settled = False
        self._session_retired = self._core_retired = self._writer_closed = False
        self._prepared: dict[str, WorkExecutionBinding] = {}
        self._execution_session: SessionGoalPrompt | None = None
        self._source_reader: TranscriptSourceReader | None = None
        self._source_retired = False
        self._delegation: SessionGoalDelegation | None = None
        self._scope: SessionExecutionScope | None = None
        self._coordinator: SessionGoalCoordinator | None = None
        self._dependents_released = False
        self._verification_executor: VerificationExecutor | ScopedVerificationWork

    @classmethod
    def _stage_goal(
        cls,
        workspace: Path,
        data_root: Path,
        *,
        profile: RepositoryGoalProfile | None,
    ) -> Self:
        """Choose the Goal policy before attaching a runtime or opening its journal."""
        owner = cls(workspace, data_root)
        owner._profile = profile
        return owner

    async def _dispose_bound_goal_session(self) -> None:
        assert self._sdk is not None
        await self._sdk.dispose_bound_session(self._session)

    async def _dispose_goal_runtime(self) -> None:
        assert self._sdk is not None
        await self._sdk.dispose_session_runtime()

    def _planning_policy_id(self) -> str:
        if self._profile is not None:
            return self._profile.policy_id
        return self._goal_assembly.planning_contract()[0]

    def _new_planning_tool_policy(self) -> PolicyEvaluator:
        default_factory = self._goal_assembly.planning_tool_policy()
        factory = (
            self._profile.tool_policy if self._profile is not None else default_factory
        )
        return factory(self.workspace)

    @classmethod
    async def _open(
        cls,
        *,
        workspace: Path,
        data_root: Path,
        model: Any = None,
        session_id: str | None = None,
        stream_fn: StreamFn | None = None,
        approval_resolver: object = None,
        tool_policy_evaluator: PolicyEvaluator | None = None,
        model_planning: bool = False,
        profile: Any = None,
        transcript_retained_until: datetime | None = None,
    ) -> Self:
        assembly = cls._goal_assembly
        allowance_type = assembly.allowance_type()
        new_runtime = assembly.runtime_factory(model, approval_resolver)
        policy_id = assembly.fixed_policy_id
        tool_policy = tool_policy_evaluator
        execution_profile = cls._goal_execution_profile
        if type(model_planning) is not bool:
            raise GoalError("model_planning must be an explicit boolean")
        if transcript_retained_until is not None and (
            not isinstance(transcript_retained_until, datetime)
            or transcript_retained_until.utcoffset() is None
        ):
            raise GoalError("Transcript retention requires a timezone-aware datetime")
        if model_planning and (stream_fn is not None or session_id is not None):
            raise GoalError(
                "model planning requires a fresh Session and the standard AI stream"
            )

        owner = cls._stage_goal(
            workspace.resolve(), data_root.resolve(), profile=profile
        )
        owner._model_planning = model_planning
        additional_tool_policy = tool_policy
        async with owner._guard_goal_construction(assembly.construction_error):
            planning_tool_policy = None
            if model_planning:
                allowance = allowance_type()
                owner._allowance = allowance
                planning_tool_policy = owner._new_planning_tool_policy()
                policies: tuple[PolicyEvaluator, ...] = (planning_tool_policy,)
                if tool_policy is not None:
                    policies += (tool_policy,)
                tool_policy = PolicyEvaluatorChain(
                    policies, strategy="most_restrictive"
                )
                stream_fn = allowance.stream
                policy_id = owner._planning_policy_id()

            sdk = new_runtime(
                session_dir=owner.data_root / "sessions",
                stream_fn=stream_fn,
                active_tool_names=list(execution_profile.file_tools),
                allowed_tool_names=[
                    *execution_profile.file_tools,
                    execution_profile.command_tool,
                ],
                enable_multiagent=False,
                tool_policy_evaluator=tool_policy,
                system_prompt=profile.system_prompt
                if profile is not None
                else assembly.system_prompt(model_planning),
            )
            owner._sdk = sdk
            owner._session = (
                await sdk.create_session(cwd=str(owner.workspace))
                if session_id is None
                else await sdk.restore_session(session_id)
            )
            await owner._initialize_goal_session(
                validate=partial(
                    owner._goal_execution_profile.require_session,
                    owner._session,
                    owner.workspace,
                    model_planning,
                ),
                assemble=partial(
                    owner._assemble_session,
                    policy_id=policy_id,
                    create=session_id is None,
                    planning_tool_policy=planning_tool_policy,
                    transcript_retained_until=transcript_retained_until,
                    approval_resolver=approval_resolver,
                    additional_tool_policy=additional_tool_policy,
                ),
            )
            return owner

    @classmethod
    def _read_ordinary_goal_transport(cls, session: AgentProductSession) -> StreamFn:
        return cls._goal_execution_profile.ordinary_transport(
            session,
            standard_stream=read_standard_stream(),
        )

    @classmethod
    async def _attach(
        cls,
        *,
        session: AgentProductSession,
        max_model_calls: int | None = None,
        max_output_tokens: int | None = None,
        profile: Any = None,
    ) -> Self:
        assembly = cls._goal_assembly
        allowance_type = assembly.allowance_type()
        manager = session.session_manager
        if manager.get_session_file() is None:
            raise GoalError("current Session Goal requires a persistent Transcript")
        directory = Path(manager.get_session_dir()).resolve()
        delegate = cls._read_ordinary_goal_transport(session)
        owner = cls._stage_goal(
            Path(manager.get_cwd()).resolve(),
            resolve_session_blob_data_root(directory),
            profile=profile,
        )
        owner._journal_directory = directory
        owner._ordinary_session = True
        owner._session, owner.session_id = session, session.session_id
        owner._model_planning = True
        owner._ordinary_transport = delegate
        owner._allowance = allowance_type.from_stream(
            delegate,
            total_limit=max_model_calls,
            max_output_tokens=max_output_tokens,
            checkpoint=owner._check_current_transport,
        )
        policy = owner._new_planning_tool_policy()
        async with owner._guard_goal_construction(assembly.construction_error):
            await owner._initialize_goal_session(
                validate=lambda: owner._goal_execution_profile.require_session(
                    session,
                    owner.workspace,
                    True,
                    ordinary=True,
                ),
                assemble=lambda: owner._assemble_session(
                    policy_id=owner._planning_policy_id(),
                    create=True,
                    planning_tool_policy=policy,
                ),
            )
            owner._finalize_attached_goal()
            return owner

    def _finalize_attached_goal(self) -> None:
        """Complete attachment-specific state before releasing construction custody."""

    async def _initialize_borrowed(
        self,
        session: AgentProductSession,
        allowance: PlanningModelAllowance,
        tool_policy: PolicyEvaluator,
    ) -> None:
        """Stage a Goal on the supplied Session while the caller owns cleanup."""
        if getattr(self, "_session", None) is not None or self._closing:
            raise GoalError("Goal already initialized or closing")
        self._session = session
        self._model_planning = True
        self._allowance = allowance
        await self._initialize_goal_session(
            validate=partial(
                self._goal_execution_profile.require_session,
                session,
                self.workspace,
                True,
            ),
            assemble=lambda: self._assemble_session(
                policy_id=self._planning_policy_id(),
                create=True,
                planning_tool_policy=tool_policy,
            ),
            staged=True,
        )

    def _check_current_transport(self) -> None:
        if (
            self._ordinary_session
            and read_agent_stream(self._session.runtime.agent)
            is not self._ordinary_transport
        ):
            raise GoalError(
                "Session transport changed; current Goal requires its original execution transport"
            )

    @asynccontextmanager
    async def _guard_goal_construction(
        self, error_type: Callable[[Self, BaseException], BaseException]
    ) -> AsyncIterator[None]:
        """Keep the failed owner reachable if unpublished cleanup also fails."""
        try:
            yield
        except BaseException as error:
            try:
                await self.close()
            except BaseException:
                raise error_type(self, error) from error
            raise

    def _attach_scope(self) -> None:
        if self._scope is not None:
            return
        scope = SessionExecutionScope(
            self._session.runtime.execution_admission,
            ExecutionScopePorts(
                self._begin_close,
                self._quiesce_goal,
                self._settle_goal_work,
                self._release_goal_resources,
                self._finalize_goal,
            ),
            close_parent=self._dispose_owned_session if self._sdk is not None else None,
        )
        self._session.attach_execution_scope(scope)
        self._scope = scope

    async def _admit_goal_candidate(
        self,
        prepare: Callable[[], Awaitable[None]],
        *,
        publish: Callable[[], _GoalResultT],
    ) -> _GoalResultT:
        """Run preparation and publish only while the borrowed Session is current."""
        assert self._scope is not None

        async def bind() -> _GoalResultT:
            admission = self._session.runtime.execution_admission
            reservation = admission.reserve_candidate()
            try:
                await prepare()
                admission.validate_reservation(reservation, require_operation=False)
                return publish()
            finally:
                reservation.release()

        return await self._scope.invoke(bind)

    async def _initialize_goal_session(
        self,
        *,
        validate: Callable[[], None],
        assemble: Callable[[], Awaitable[None]],
        staged: bool = False,
    ) -> None:
        """Run Goal binding on the original Session under its execution scope."""
        if not self._ordinary_session:
            self.session_id = self._session.session_id
        if not (self._ordinary_session or staged):
            validate()
        self._attach_scope()
        assert self._scope is not None

        async def prepare() -> None:
            if staged:
                await self._session.prepare_execution(start_extensions=True)
            self._journal_directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            validate()
            await assemble()

        if self._ordinary_session:
            await self._admit_goal_candidate(prepare, publish=lambda: None)
        else:
            await self._scope.invoke(prepare if staged else assemble)

    async def _assemble_session(
        self,
        *,
        policy_id: str,
        create: bool,
        planning_tool_policy: PolicyEvaluator | None = None,
        transcript_retained_until: datetime | None = None,
        approval_resolver: object = None,
        additional_tool_policy: PolicyEvaluator | None = None,
    ) -> None:
        """Bind the original Work writer, evidence and operation admission together."""
        assembly = self._goal_assembly
        profile = self._profile
        use_delegation = getattr(profile, "execution_policy", None) is not None
        header, log = self._open_goal_work_history(
            policy_id,
            create=create,
            profile=assembly.work_profile,
            new_store=assembly.store_type,
            planning_tool_policy=planning_tool_policy,
        )
        transcript_source = None
        if transcript_retained_until is not None or use_delegation:
            transcript_source = await self._open_goal_transcript(
                self._session.session_manager.get_session_file(),
                open_reader=assembly.open_reader,
                binding_namespace=assembly.transcript_namespace,
                retained_until=transcript_retained_until,
            )
        blobs = SessionBlobStore(self.data_root, self.session_id)
        if use_delegation:
            assert self._source_reader is not None
            identity = await self._source_reader.inspect_identity()
            self._delegation = assembly.load_delegation()(
                self,
                profile,
                blobs,
                self._source_reader,
                identity.store_identity,
                approval_resolver,
                additional_tool_policy,
            )
        executor = assembly.verification_type(
            session=cast("_VerificationSession", self._session),
            blobs=blobs,
            event_log=log,
            cancel_command=lambda: self._session.settle_command_execution(
                interrupted=True
            ),
        )
        self._verification_executor = executor
        if self._model_planning and planning_tool_policy is not None:
            self._verification_executor = ScopedVerificationWork(
                executor,
                policy=planning_tool_policy,
                session=self._session,
                execution=self._current_execution,
            )
        policy_factory: Callable[..., _SessionGoalPolicy] = assembly.fixed_policy
        if self._model_planning:
            default_policy = assembly.planning_policy()
            policy_factory = profile.policy if profile is not None else default_policy
        planning_inputs = (
            dict(
                allowance=self._allowance,
                tool_policy=planning_tool_policy,
                history=lambda: self.controller.history,
            )
            if self._model_planning
            else {}
        )
        self._policy = policy_factory(
            workspace=self.workspace,
            session=self._session,
            blobs=blobs,
            event_log=log,
            prepared=self._prepared,
            transcript_source=transcript_source,
            execution_session=self._execution_session,
            execution=self._current_execution,
            **planning_inputs,
        )
        if self._delegation is not None:
            delegated_policy = cast(_DelegatedGoalPolicy, self._policy)
            delegated_policy.delegation = self._delegation
            delegated_policy.source_reader = self._source_reader
        self._bind_goal_controller(
            header,
            next_work=self._policy,
            acceptance=self._policy,
            binding=self._goal_binding,
        )

    def _goal_binding(
        self,
        candidate: WorkCandidate,
        reservation: ExecutionReservation,
    ) -> WorkExecutionBinding:
        if candidate.operation.kind == self._goal_verification_operation:
            return WorkExecutionBinding(
                self._verification_executor, self._verification_executor
            )
        try:
            return self._prepared.pop(candidate.operation.operation_id)
        except KeyError as error:
            raise GoalError(self._goal_unprepared_error) from error

    def _open_goal_work_history(
        self,
        policy_id: str,
        *,
        create: bool,
        profile: SessionWorkProfile,
        new_store: Callable[[Path, GoalHeader], JsonlGoalRecordStore],
        planning_tool_policy: PolicyEvaluator | None,
    ) -> tuple[GoalHeader, JsonlEventLogBackend]:
        """Bind the original Work log before admitting the matching Goal writer."""
        from .goal_store import goal_journal_path, goal_work_log_path

        path = goal_work_log_path(
            goal_journal_path(self._journal_directory, self.session_id)
        )
        existing = self._session.work_execution_backend
        if existing is None:
            log = JsonlEventLogBackend(path)
            self._session_work = create_agent_session_work_runtime(
                session=cast("SessionPromptPort", self._session),
                event_log=log,
                profile=profile,
                recording_policy=WorkRecordingPolicy(),
                cancellation_timeout=30.0 if self._ordinary_session else None,
            )
        else:
            if (
                not isinstance(existing, SessionWorkRuntime)
                or existing.session is not self._session
                or existing.profile != profile
                or existing.recording_version != 1
                or not isinstance(existing.event_log, JsonlEventLogBackend)
                or existing.event_log.storage_path.resolve() != path.resolve()
            ):
                raise GoalError(
                    "existing Session Work backend is incompatible with this Goal history"
                )
            existing.require_goal_compatibility(
                require_unbounded_cancellation=not self._ordinary_session
            )
            self._session_work, log = existing, existing.event_log
        self._work = self._session_work.work_runtime

        def before_prompt(execution: ExecutionReservation) -> Callable[[], None] | None:
            self._check_current_transport()
            return self._goal_execution_profile.configure_prompt(
                self._session,
                execution,
                model_planning=self._model_planning,
                planning_tool_policy=planning_tool_policy,
            )

        self._execution_session = SessionGoalPrompt(
            self._session,
            self._current_execution,
            before_prompt=before_prompt,
            stop=lambda: self._goal_execution_profile.stop(self._session),
        )
        header = GoalHeader(self.session_id, self.session_id, policy_id)
        store = new_store(self._journal_directory, header)
        # Retain it first so failed admission still closes the original Writer.
        self._store = store
        store.open(create=create)
        if self._ordinary_session and store.load()[1]:
            raise GoalError(
                "current Session already has Goal history; retain its original execution owner"
            )
        return header, log

    async def _open_goal_transcript(
        self,
        session_file: Path | None,
        *,
        open_reader: Callable[[Path, str], TranscriptSourceReader],
        binding_namespace: str,
        retained_until: datetime | None,
    ) -> WorkTranscriptSource | None:
        if session_file is None:
            raise GoalError("Goal Transcript source requires a persistent Session")
        self._source_reader = open_reader(Path(session_file), self.session_id)
        if retained_until is None:
            return None
        from .transcript import WorkTranscriptSource

        return await WorkTranscriptSource.bind(
            self._source_reader,
            binding_id=f"{binding_namespace}:{self.session_id}",
            retained_until=retained_until,
        )

    def _bind_goal_controller(
        self,
        header: GoalHeader,
        *,
        next_work: NextWorkPolicy,
        acceptance: GoalAcceptancePolicy,
        binding: Callable[[WorkCandidate, ExecutionReservation], WorkExecutionBinding],
    ) -> None:
        assert (
            self._scope is not None
            and self._session_work is not None
            and self._store is not None
        )
        runtime = self._session.runtime
        coordinator = SessionGoalCoordinator(
            admission=runtime.execution_admission,
            scope=self._scope,
            work=self._session_work,
            next_work=next_work,
            acceptance=acceptance,
            binding=binding,
            release_configuration=runtime.execution_configuration.release_execution,
            allow_queued_input=lambda candidate: (
                candidate.source.get("phase") == self._goal_queued_input_phase
            ),
            recording_policy=WorkRecordingPolicy(require_persistence=True),
        )
        self._coordinator = coordinator
        self._core = SessionGoalController(
            coordinator=coordinator,
            header=header,
            store=self._store,
            work=self._work,
            next_work=coordinator,
            acceptance=coordinator,
        )

    @property
    def controller(self) -> GoalController:
        if self._core is None:
            raise GoalError("Goal not open")
        return self._core

    def _open_for_commands(self) -> None:
        if self._closing or self._closed or self.controller.fenced:
            raise GoalError(f"{self._goal_label} closing or fenced")
        if self._allowance is not None and self._allowance.fenced:
            raise GoalError(f"{self._goal_label} planning configuration fenced")

    def planning_trace(self, goal_id: str) -> dict[str, object]:
        """Inspect the original planning evidence for a live Goal."""
        if not self._model_planning:
            raise GoalError("this Goal does not use model planning")
        self._open_for_commands()
        core = self.controller
        state, facts = core.query(goal_id), core.facts()
        return cast(_TracedSessionGoalPolicy, self._policy).trace(
            GoalBasis(core.header, state, core.history.sequence),
            facts,
        )

    def create(self, goal_id: str, *, command_id: str, limit: int | None = None):
        """Validate and publish a Goal using the original durable create request on replay."""
        self._open_for_commands()
        profile, assembly = self._profile, self._goal_assembly
        planning_limit = (
            profile.limits["work_intents"]
            if self._model_planning and profile
            else assembly.default_planning_limit
        )
        if limit is None:
            limit = planning_limit if self._model_planning else assembly.default_limit
        if self._model_planning and limit != planning_limit:
            raise GoalError(
                f"model-planning profile fixes the total Work limit at {planning_limit}"
            )
        core = self.controller
        if self._delegation is not None and any(
            old != goal_id for old in core.history.goals
        ):
            raise GoalError("delegated profile requires a fresh owner for a new Goal")
        prior = core.history.commands.get(command_id)
        if prior is not None:
            metadata = json.loads(prior.request)["data"]["metadata"]
        else:
            make_metadata = (
                profile.initial_metadata
                if profile is not None
                else assembly.initial_metadata
            )
            metadata = make_metadata(self.workspace, self._policy.blobs)
            if self._model_planning:
                metadata = {
                    **metadata,
                    "profile": core.header.policy_id,
                    "planning_limits": (
                        profile.limits
                        if profile is not None
                        else assembly.planning_contract()[1]
                    ),
                }
            if (
                self._allowance is not None
                and self._allowance.hosted_limits is not None
            ):
                metadata = {
                    **metadata,
                    "hosted_execution_limits": dict(self._allowance.hosted_limits),
                }
        requirements = (
            profile.requirements if profile is not None else assembly.requirements()
        )
        return core.create(
            goal_id,
            requirements,
            command_id=command_id,
            limit=limit,
            metadata=metadata,
        )

    def _current_execution(self):
        if self._coordinator is None:
            raise GoalError("Goal Session binding is not initialized")
        return self._coordinator.current_execution()

    async def advance(
        self, goal_id: str, *, command_id: str, revision: int, epoch: int
    ):
        self._open_for_commands()
        assert self._coordinator is not None
        try:
            return await self.controller.advance(
                goal_id, command_id=command_id, revision=revision, epoch=epoch
            )
        finally:
            # Discard unsubmitted preparations. Work owns accepted bindings.
            for operation_id in tuple(self._prepared):
                if self._work.get_run_for_operation(operation_id) is None:
                    self._prepared.pop(operation_id, None)

    async def _observe_goal(
        self,
        goal_id: str,
        *,
        make_view: Callable[[GoalState, str, str, bool], _GoalResultT],
    ) -> _GoalResultT:
        core = self.controller
        state = core.query(goal_id)
        if self._closing or self._closed or core.fenced:
            return make_view(state, "not_checked", "closing_or_fenced", False)

        async def assess() -> _GoalResultT:
            facts = core.facts()
            assessment = await self._policy.assess(
                GoalBasis(core.header, state, core.history.sequence), facts
            )
            return project_goal_view(
                make_view,
                state,
                assessment,
                unresolved=facts.unresolved,
                busy=facts.busy,
            )

        return await self._observations.invoke(assess)

    def _admit_host_verification(
        self,
        goal_id: str,
        command_id: str,
        revision: int,
        epoch: int,
        request: Mapping[str, object],
    ) -> tuple[GoalBasis, GoalFacts] | None:
        """Reuse a durable command or admit only a current, idle Session basis."""
        core = self.controller
        if is_host_verification_replay(core.history, command_id, request):
            return None
        state = core.query(goal_id)
        if state.status != "active" or (state.revision, state.epoch) != (
            revision,
            epoch,
        ):
            raise GoalError("host verification requires current active Goal")
        facts = core.facts()
        if facts.busy or facts.unresolved or self._session.pending_message_count:
            raise GoalError("host verification execution unresolved")
        return GoalBasis(core.header, state, core.history.sequence), facts

    @contextmanager
    def _hold_goal_command(
        self,
        *,
        busy_error: str,
        clear_pending: Callable[[], None] | None = None,
    ) -> Iterator[None]:
        """Hold command admission across preflight, Work, and pending input cleanup."""
        self._open_for_commands()
        if self._goal_command_active:
            raise GoalError(busy_error)
        self._goal_command_active = True
        try:
            yield
        finally:
            try:
                if clear_pending is not None:
                    clear_pending()
            finally:
                self._goal_command_active = False

    def _new_ordinary_command(self, command_id: object) -> bool:
        """Keep typed verification and review replays on their original entry points."""
        history = self.controller.history
        if any(
            b.command_id == command_id and "host_verification" in b.source
            for b in history.batches
        ):
            raise GoalError("command belongs to host verification")
        if any(
            b.command_id == command_id and b.source.get("phase") == "review"
            for b in history.batches
        ):
            raise GoalError("command belongs to review")
        return command_id not in history.commands

    async def _advance_host_verification(
        self,
        goal_id: str,
        *,
        command_id: str,
        revision: int,
        epoch: int,
        expected_inventory: object,
        stage: Callable[[GoalBasis, GoalFacts, dict[str, object]], None],
    ) -> object:
        request = host_verification_request(
            goal_id, command_id, revision, epoch, expected_inventory
        )
        admitted = self._admit_host_verification(
            goal_id, command_id, revision, epoch, request
        )
        if admitted is not None:
            basis, facts = admitted
            stage(basis, facts, request)
        return await _SessionGoalLifetime.advance(
            self,
            goal_id,
            command_id=command_id,
            revision=revision,
            epoch=epoch,
        )

    async def _advance_trusted_review(
        self,
        goal_id: str,
        *,
        command_id: str,
        decision: object,
        record: TrustedReviewRecord,
        value: Mapping[str, object],
        read_basis: Callable[[str], tuple[Mapping[str, object], bool]],
        stage: Callable[[GoalBasis, Mapping[str, object]], None],
    ) -> object:
        core = self.controller
        identity = cast(Mapping[str, object], value["identity"])
        if not record.is_replay(core.history, goal_id, value):
            current, passed = read_basis(goal_id)
            if identity != current or (decision == "approved" and not passed):
                raise GoalError("review basis changed or verification not passed")
            record.require_unreviewed(core.history, goal_id, current)
            stage(core._basis(goal_id), value)
            identity = current
        return await _SessionGoalLifetime.advance(
            self,
            goal_id,
            command_id=command_id,
            revision=cast(int, identity["revision"]),
            epoch=cast(int, identity["epoch"]),
        )

    @staticmethod
    def _read_review_basis(
        core: GoalController,
        goal_id: str,
        *,
        busy_error: str,
    ) -> tuple[GoalBasis, GoalFacts]:
        basis = core._basis(goal_id)
        facts = core.facts()
        if facts.busy or facts.unresolved:
            raise GoalError(busy_error)
        return basis, facts

    def steer(self, goal_id: str, text: str, *, images=None) -> None:
        self._input(goal_id, "steer", text, images)

    def follow_up(self, goal_id: str, text: str, *, images=None) -> None:
        self._input(goal_id, "follow_up", text, images)

    def _require_direct_goal_input(self) -> None:
        self._open_for_commands()
        if self._delegation is not None:
            raise GoalError("direct input unsupported for delegated Goal")

    def clear_queue(self):
        self._require_direct_goal_input()
        return self._session.clear_queue()

    def _input(self, goal_id: str, method: str, text: str, images) -> None:
        self._require_direct_goal_input()
        core = self.controller
        state = core.query(goal_id)
        batch = next(
            (
                item
                for item in reversed(core.history.batches)
                if item.goal_id == goal_id and not item.not_submitted
            ),
            None,
        )
        run = self._work.get_run_for_operation(batch.operation_id) if batch else None
        if (
            state.status != "active"
            or batch is None
            or batch.source.get("phase") != self._goal_queued_input_phase
            or run is None
            or run.status != "running"
        ):
            raise GoalError(
                f"execution input unavailable outside running {self._goal_queued_input_phase}"
            )
        getattr(self._session, method)(text, images=images)

    def _begin_close(self) -> None:
        self._closing = True
        if self._core is not None:
            self._core.begin_close()

    async def close(self) -> None:
        self._begin_close()
        if self._closed:
            return
        if self._scope is not None:
            self._close_task = self._scope.close_handle()
        elif self._close_task is None or self._close_task.done():
            self._close_task = asyncio.create_task(
                self._close_unpublished(), name=self._goal_close_task_name
            )
        await asyncio.shield(self._close_task)

    async def _close_unpublished(self) -> None:
        await self._quiesce_goal()
        await self._settle_goal_work()
        await self._release_goal_resources()
        if not self._session_retired:
            if self._sdk is not None:
                await self._dispose_goal_runtime()
            self._session_retired = True
        await self._finalize_goal()

    async def _dispose_owned_session(self) -> None:
        await self._dispose_bound_goal_session()
        self._session_retired = True

    async def _quiesce_goal(self) -> None:
        if not self._callbacks_quiet:
            await self._observations.quiesce()
            if self._core is not None:
                await self._core.quiesce()
            self._callbacks_quiet = True

    async def _settle_goal_work(self) -> None:
        if not self._work_settled:
            if self._core is not None:
                await self._core.settle_work()
            self._work_settled = True

    async def _release_goal_resources(self) -> None:
        if self._coordinator is not None:
            self._coordinator.release()
        if not self._dependents_released:
            if self._delegation is not None:
                await self._delegation.close()
            if not self._source_retired:
                if self._source_reader is not None:
                    await self._source_reader.aclose()
                self._source_retired = True
            self._dependents_released = True

    async def _finalize_goal(self) -> None:
        self._session_retired = True
        if not self._core_retired:
            if self._core is not None:
                self._core.retire()
            self._core_retired = True
        if not self._writer_closed:
            if self._store is not None:
                self._store.close()
            self._writer_closed = True
        self._prepared.clear()
        self._closed = True


class _InteractiveGoalLifetime(_SessionGoalLifetime):
    """Retain one allowance per task and settle review on its original Session."""

    _allowances: dict[str, PlanningModelAllowance]
    _task_allowance_type: ClassVar[type[PlanningModelAllowance]]
    _task_profile: ClassVar[object]

    @classmethod
    def require_session_tools(cls, session, workspace: Path) -> None:
        cls._read_ordinary_goal_transport(session)
        cls._goal_execution_profile.require_session(
            session, workspace, True, ordinary=True
        )

    @classmethod
    async def attach(cls, *, session, **limits):
        return await cls._attach(session=session, profile=cls._task_profile, **limits)

    @staticmethod
    def _select_task_method(
        explicit: str | None, settings_manager: object
    ) -> str | None:
        raise NotImplementedError

    @property
    def _task_policy(self) -> _InteractiveTaskPolicy:
        return cast(_InteractiveTaskPolicy, self._policy)

    def _finalize_attached_goal(self) -> None:
        self._allowances = {}
        self._task_policy._facts = self.controller.facts

    def _select_task_allowance(self, goal_id: str) -> None:
        allowance = self._allowances[goal_id]
        self._allowance = self._task_policy.allowance = allowance

    def _open_for_commands(self) -> None:
        if self._policy is not None and self._task_policy.pending_review is not None:
            if self._closing or self._closed or self.controller.fenced:
                raise GoalError("Goal binding closing or fenced")
            return
        super()._open_for_commands()

    async def advance(self, goal_id, **command):
        self._select_task_allowance(goal_id)
        return await super().advance(goal_id, **command)

    def observe_goal_status(
        self,
        goal_id: str,
    ) -> tuple[GoalState, ForegroundGoalProgress | None]:
        """Read one Goal without resuming it or evaluating acceptance."""
        state = self.controller.query(goal_id)
        if self._closed:
            return state, None
        facts = self.controller.facts()
        allowance = self._allowances[goal_id]
        return state, ForegroundGoalProgress(
            allowance.total_calls,
            allowance.total_limit,
            sum(batch.goal_id == state.id for batch in facts.batches),
            facts.unresolved,
        )

    async def create_task(
        self,
        task: GoalTask,
        *,
        check_current: Callable[[], None] | None = None,
        replace_existing: bool = False,
    ) -> str:
        """Publish the task contract and install its allowance under Session admission."""

        def publish() -> str:
            if check_current is not None:
                check_current()
            if self._closing or self._closed or self.controller.fenced:
                raise GoalError("Goal binding closing or fenced")
            active = [
                goal
                for goal in self.controller.history.goals.values()
                if goal.status in {"active", "paused"}
            ]
            if active and replace_existing:
                if len(active) > 1 or self.controller.facts().busy:
                    raise GoalError("cannot replace a Goal with unresolved execution")
                previous = active[0]
                self.controller.control(
                    previous.id,
                    "abandon",
                    command_id=f"{previous.id}:replace-{uuid4().hex[:8]}",
                    revision=previous.revision,
                    epoch=previous.epoch,
                    reason="replaced_by_user",
                )
            elif active:
                raise GoalError(
                    "A Goal is already active. Use /goal run to continue, "
                    "/goal replace <target> to replace it, or /goal abandon to discard it."
                )
            contract = task.data()
            method = self._select_task_method(
                task.method, self._session.settings_manager
            )
            contract["method"] = method
            policy = self._task_policy
            contract["method_identity"] = policy.method_identity(method)
            snapshot = dict(policy._snapshot)
            allowance = self._task_allowance_type.from_stream(
                self._ordinary_transport,
                total_limit=task.max_model_calls,
                max_output_tokens=4096,
                checkpoint=self._check_current_transport,
            )
            goal_id = f"goal-{uuid4().hex[:12]}"
            self.controller.create(
                goal_id,
                (Requirement("R1", task.text),),
                command_id=f"{goal_id}:create",
                limit=TASK_LIMITS["work_intents"],
                metadata={"task_contract": contract, "initial_inventory": snapshot},
            )
            self._allowances[goal_id] = allowance
            self._select_task_allowance(goal_id)
            return goal_id

        return await self._admit_goal_candidate(
            lambda: self._task_policy.refresh(),
            publish=publish,
        )

    async def review_basis(self, goal_id):
        """Observe a review only while its Session and Goal evidence are current."""

        async def inspect() -> str:
            admission = self._session.runtime.execution_admission
            admission.require_current()
            core = self.controller
            basis, _ = self._read_review_basis(
                core,
                goal_id,
                busy_error="cannot review while execution is busy or unresolved",
            )
            await self._task_policy.refresh()
            self._session.runtime.execution_admission.require_current()
            if (
                core.query(goal_id) != basis.goal
                or core.history.sequence != basis.sequence
            ):
                raise GoalError("review basis changed")
            snapshot, _ = self._task_policy.planning_context(basis)
            return self._task_policy.action_identity(basis, snapshot)

        return await self._observations.invoke(inspect)

    def review_check_status(self, goal_id, snapshot) -> tuple[int, bool]:
        """Observe exactly the required check evidence used by review admission."""
        basis = self.controller._basis(goal_id)
        return self._task_policy.review_check_status(basis, snapshot)

    async def accept(self, goal_id, identity):
        return await self.review(
            goal_id, identity, approved=True, reason="user accepted current result"
        )

    async def review(self, goal_id, identity, *, approved, reason):
        """Revalidate the human decision across resume and settle its staged Work."""
        if (
            type(approved) is not bool
            or not isinstance(reason, str)
            or not reason.strip()
        ):
            raise GoalError("review requires a boolean decision and concrete reason")
        if await self.review_basis(goal_id) != identity:
            raise GoalError("review candidate changed; review again")
        state = self.controller.query(goal_id)
        if state.status == "paused":
            control_observed_goal(
                self,
                goal_id,
                state,
                "resume",
                command_id=f"review-resume-{uuid4().hex}",
                reason="user_review",
            )
        # Resume may change the epoch. All other reviewed facts must still match.
        state = self.controller.query(goal_id)
        current = await self.review_basis(goal_id)
        original, latest = json.loads(identity), json.loads(current)
        original["epoch"] = latest["epoch"]
        if original != latest:
            raise GoalError("review candidate changed; review again")
        self._task_policy.pending_review = (current, approved, reason)
        try:
            return await self.advance(
                goal_id,
                command_id=f"review-{uuid4().hex}",
                revision=state.revision,
                epoch=state.epoch,
            )
        finally:
            self._task_policy.pending_review = None


class _RepositoryGoalLifetime(_SessionGoalLifetime):
    """Use the original Session command scope for Repository verification and review."""

    def execution_contexts(self):
        self._open_for_commands()
        return self._delegation.views() if self._delegation is not None else ()

    def set_execution_context(self, choice):
        self._open_for_commands()
        if self._goal_command_active or self._delegation is None:
            raise GoalError("delegated context selection unavailable")
        self._delegation.select(choice)

    async def release_execution_context(self, ref):
        with self._hold_goal_command(
            busy_error="delegated context release unavailable"
        ):
            if self._delegation is None:
                raise GoalError("delegated context release unavailable")
            await self._delegation.release(ref)

    def review_basis(self, goal_id):
        identity, verification = self._review_evidence(goal_id)
        return identity, verification["passed"]

    def capture_review_request(
        self,
        goal_id: str,
    ) -> tuple[dict[str, object], object]:
        """Capture the original repository task under its current verified identity."""
        identity, verification = self._review_evidence(goal_id)
        return capture_workspace_review_material(
            identity,
            verification,
            read_task=lambda: self._profile.task,
            maximum_bytes=4 * 1024 * 1024,
        )

    def _review_evidence(self, goal_id):
        self._open_for_commands()
        basis, facts = self._read_review_basis(
            self.controller,
            goal_id,
            busy_error="review execution unresolved",
        )
        policy = cast(RepositoryCloseoutPolicy, self._policy)
        snapshot = policy._current_inventory(basis)
        evidence, *_ = policy._observations(basis, facts)
        result = policy._repository_review.current_verification(
            basis, evidence, snapshot
        )
        if result is None:
            raise GoalError("no current full verification")
        return policy._review_identity(basis, result), result

    async def advance(self, goal_id, **kwargs):
        with self._hold_goal_command(busy_error="repository Goal busy"):
            if self._new_ordinary_command(kwargs.get("command_id")):
                view = await self.query(goal_id)
                if view.reason == "review_required":
                    raise GoalError("review_required: supply a trusted review")
            return await super().advance(goal_id, **kwargs)

    async def verify_current(
        self,
        goal_id,
        *,
        command_id,
        revision,
        epoch,
        expected_inventory,
    ):
        """Trusted host selection of original full verification; never plans."""
        with self._hold_goal_command(
            busy_error="repository Goal busy",
            clear_pending=lambda: setattr(self._policy, "pending_verification", None),
        ):
            return await self._advance_host_verification(
                goal_id,
                command_id=command_id,
                revision=revision,
                epoch=epoch,
                expected_inventory=expected_inventory,
                stage=cast(RepositoryCloseoutPolicy, self._policy)._stage_verification,
            )

    async def submit_review(
        self,
        goal_id,
        *,
        command_id,
        review_id,
        expected_identity,
        decision,
        reviewer,
        reason,
        coverage,
        findings,
    ):
        """Trusted host only; one original Work, no background queue or model call."""
        with self._hold_goal_command(
            busy_error="repository Goal busy",
            clear_pending=lambda: setattr(self._policy, "pending_review", None),
        ):
            policy = cast(RepositoryCloseoutPolicy, self._policy)
            record = policy._repository_review
            value = record.value(
                command_id=command_id,
                review_id=review_id,
                identity=expected_identity,
                decision=decision,
                reviewer=reviewer,
                reason=reason,
                coverage=coverage,
                findings=findings,
            )
            return await self._advance_trusted_review(
                goal_id,
                command_id=command_id,
                decision=decision,
                record=record,
                value=value,
                read_basis=self.review_basis,
                stage=policy._stage_review,
            )
