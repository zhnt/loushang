"""Prepare Session planning batches and hand off their original reply evidence."""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from functools import partial
from hashlib import sha256
from pathlib import Path
from types import MappingProxyType, SimpleNamespace
from typing import Any, TypeVar, cast
from uuid import uuid4

from loushang.harness.artifacts import SessionBlobRef, SessionBlobStore
from loushang.harness.effects import FilesystemEffect, ProcessEffect
from loushang.harness.events import RuntimeEvent
from loushang.harness.policy import PolicyDecision, ToolPolicySubject
from loushang.harness.session import response_proof as _proof
from loushang.harness.session.call_allowance import (
    ModelCallAllowance,
    bind_conforming_stream,
    conforming_default_stream,
)
from loushang.harness.session.response_proof import ResponseBoundary
from loushang.harness.transcript.jsonl_file import (
    AgentTranscriptFileLayout,
    create_agent_transcript_repository,
    load_agent_transcript_file,
)
from loushang.harness.transcript.model_input import rebuild_model_input
from loushang.harness.transcript.model_input_blobs import SessionModelInputBlobCodec
from loushang.harness.transcript.source_reader import TranscriptSourceReader
from loushang.harnesswork.goal.batch_planning import BatchPlanningPolicy
from loushang.harnesswork.goal.contracts import (
    GoalAssessment,
    GoalBasis,
    GoalFacts,
    PolicyStop,
    WorkCandidate,
)
from loushang.harnesswork.goal.records import (
    GoalError,
    GoalHeader,
    GoalHistory,
    canonical,
    plain,
)
from loushang.harnesswork.integrations.evidence import WorkEvidenceCodec
from loushang.harnesswork.integrations.fixed_verification_goal import (
    FixedVerificationGoalPolicy,
)
from loushang.harnesswork.integrations.goal_store import (
    JsonlGoalRecordStore,
    inspect_cold_goal,
    open_goal_transcript_reader,
)
from loushang.harnesswork.integrations.session import (
    SessionTurnExecutor,
    SessionWorkTurn,
    prepare_session_work_source,
)
from loushang.harnesswork.integrations.session_goal import (
    CheckedGoalReportWork,
    RepositoryCloseoutPolicy,
    build_goal_report_candidate,
    publish_goal_operation_report,
)
from loushang.harnesswork.integrations.transcript import WorkTranscriptSource
from loushang.harnesswork.ports import WorkExecutionBinding
from loushang.harnesswork.types import WorkRunSpec, WorkStepSpec


class PlanningModelAllowance(ModelCallAllowance):
    """Bind one host budget to the original Work-scoped model allowance."""

    hosted_limits: Mapping[str, object] | None = None
    _budget_snapshot: Callable[[], Mapping[str, int]] | None = None

    _work_limits: Mapping[str, int]
    _work_retry_attempts: int | None
    _work_error_type: type[Exception]
    _read_standard_stream: Callable[[], Callable]

    def __init__(self, *, total_limit: int | None = None, max_output_tokens: int | None = None) -> None:
        self._initialize(
            bind_conforming_stream(self._read_standard_stream),
            total_limit=total_limit,
            max_output_tokens=max_output_tokens,
        )

    @classmethod
    def from_stream(cls, delegate, *, total_limit=None, max_output_tokens=None, checkpoint=None):
        """Bind the existing Session transport without replacing its authority."""
        owner = cls.__new__(cls)
        owner._initialize(
            conforming_default_stream(delegate),
            total_limit=total_limit,
            max_output_tokens=max_output_tokens,
        )
        owner._checkpoint = checkpoint
        return owner

    def _initialize(self, delegate, *, total_limit, max_output_tokens):
        super().__init__(
            phase_limits={name: self._work_limits[f"{name}_calls"] for name in ("planning", "repair")},
            provider_attempts=self._work_limits["provider_attempts"],
            delegate=delegate,
            total_limit=total_limit,
            max_output_tokens=max_output_tokens,
            retry_attempts=1 if max_output_tokens is not None else self._work_retry_attempts,
            error_type=self._work_error_type,
        )

    def bind_hosted_budget(self, limits, snapshot, checkpoint):
        if self.hosted_limits is not None or self.total_calls:
            raise self._error("hosted budget already bound")
        self.hosted_limits = MappingProxyType(dict(limits))
        self._budget_snapshot = snapshot
        prior_checkpoint = self._checkpoint
        if prior_checkpoint is None:
            self._checkpoint = checkpoint
        else:
            def combined_checkpoint():
                prior_checkpoint()
                checkpoint()
            self._checkpoint = combined_checkpoint

    def model_budget(self):
        if self.hosted_limits is None:
            return {}
        assert self._budget_snapshot is not None
        return {"hosted_budget": {
            **self.hosted_limits, **self._budget_snapshot(),
            "total_calls": self.total_calls,
            "model_calls_remaining_including_next_call": max(0, self.total_limit - self.total_calls),
            "sample": "batch_preparation_including_next_call",
        }}

    def model_limits(self, profile):
        if self.hosted_limits is None:
            return profile
        result = dict(profile)
        for key in ("repair_calls", "planning_calls"):
            result[key] = min(result[key], self.total_limit)
        result["provider_attempts"] = 1
        result["work_intents"] = min(result["work_intents"], self.hosted_limits["max_advances"])
        return result


def trusted_planning_material(operation_id: str, content: bytes) -> str:
    """Bind a planning request to the exact input bytes sent to its model."""
    return (
        f"\nTrusted planning operation: {operation_id}; input sha256: {sha256(content).hexdigest()}\n"
        + content.decode("utf-8")
    )


class _PlanningTranscript:
    """Reopen original replies and model inputs without starting a Session."""

    def __init__(self, directory: Path, session_id: str, blobs: SessionBlobStore):
        layout = AgentTranscriptFileLayout(directory)
        paths = [
            path
            for path in layout.scan_paths(layout.namespace)
            if layout.key_for_path(layout.namespace, path).conversation_id == session_id
        ]
        if len(paths) != 1:
            raise GoalError("planning Transcript missing or ambiguous")
        self.session_file = paths[0]
        header, records = load_agent_transcript_file(self.session_file, read_only=True)
        if header.conversation_id != session_id:
            raise GoalError("planning Transcript identity changed")
        self.header = header
        self.repository = create_agent_transcript_repository(header=header, records=records)
        if self.repository.diagnostics:
            raise GoalError("planning Transcript graph incomplete")
        self.codec = SessionModelInputBlobCodec(blobs)

    def get_branch(self, leaf):
        return self.repository.records_to(leaf)

    def rebuild_model_input(self, snapshot_id):
        return rebuild_model_input(
            cast(Any, self.repository), snapshot_id, binary_codec=self.codec
        )


def read_planning_transcript(
    history: GoalHistory, directory: Path, session_id: str, blobs: SessionBlobStore,
) -> _PlanningTranscript | None:
    """Open a detached planning Transcript only if original planning Work used it."""
    if any(batch.source.get("phase") == "planning" for batch in history.batches):
        return _PlanningTranscript(directory, session_id, blobs)
    return None


_ObservationT = TypeVar("_ObservationT")


def observe_cold_planning_policy(
    factory, project: Callable[[Any], _ObservationT], *, session, workspace, history, blobs, event_log,
    source: tuple[
        Callable[[Path, str], TranscriptSourceReader],
        Callable[[TranscriptSourceReader, BaseException], BaseException],
    ] | None = None,
) -> _ObservationT:
    """Bind a detached policy to its original records for one observation."""
    manager, session_id = session.session_manager, session.session_id
    policy = factory(
        workspace=workspace, session=session, blobs=blobs, event_log=event_log,
        prepared={}, allowance=None, tool_policy=None, history=lambda: history,
    )
    if source is None or manager is None:
        return project(policy)
    open_reader, cleanup_error = source
    reader = open_reader(manager.session_file, session_id)
    policy.source_reader = reader
    try:
        return project(policy)
    finally:
        try:
            reader.close()
        except BaseException as error:
            raise cleanup_error(reader, error) from error


def observe_cold_planning_goal(
    factory,
    project: Callable[[Any], _ObservationT],
    *,
    directory: Path,
    read_workspace: Callable[[], Path],
    history: GoalHistory,
    blobs: SessionBlobStore,
    event_log,
    session_values: Mapping[str, object] | None = None,
    transcript_unavailable: Callable[[Exception], _ObservationT] | None = None,
    source: tuple[
        Callable[[Path, str], TranscriptSourceReader],
        Callable[[TranscriptSourceReader, BaseException], BaseException],
    ] | None = None,
) -> _ObservationT:
    """Reopen the planning transcript before constructing its detached policy."""
    session_id = history.header.session_id
    try:
        manager = read_planning_transcript(history, directory, session_id, blobs)
    except (ValueError, OSError, KeyError) as error:
        if transcript_unavailable is None:
            raise
        return transcript_unavailable(error)
    return observe_cold_planning_policy(
        factory, project, workspace=read_workspace(), history=history,
        blobs=blobs, event_log=event_log, source=source,
        session=SimpleNamespace(
            session_id=session_id, session_manager=manager, **(session_values or {}),
        ),
    )


def observe_cold_planning_trace(
    read_policy: Callable[[], Callable[..., Any]],
    basis: GoalBasis,
    facts: GoalFacts,
    *,
    directory: Path,
    workspace: Path,
    history: GoalHistory,
    blobs: SessionBlobStore,
    event_log,
) -> dict[str, object]:
    """Project an unavailable planning trace separately from fixed Goal evidence."""
    try:
        return observe_cold_planning_goal(
            read_policy(), lambda policy: policy.trace(basis, facts),
            directory=directory, read_workspace=workspace.resolve,
            history=history, blobs=blobs, event_log=event_log,
        )
    except (ValueError, OSError, KeyError) as error:
        return {"status": "unknown", "reason": str(error)}


def inspect_profile_goal(
    *,
    workspace: Path,
    data_root: Path,
    session_id: str,
    goal_id: str,
    session_directory: Path | None,
    profile: RepositoryGoalProfile | None,
    fixed_policy: type[FixedVerificationGoalPolicy],
    read_planning_contract: Callable[[], tuple[str, Mapping[str, int]]],
    read_planning_policy: Callable[[], Callable[..., Any]],
    new_read_only_store: Callable[[Path, GoalHeader], JsonlGoalRecordStore],
    make_view: Callable[..., _ObservationT],
    project_assessment: Callable[..., _ObservationT],
    apply_trace: Callable[[_ObservationT, dict[str, object]], _ObservationT],
) -> _ObservationT:
    """Reopen a fixed or model-planned Goal using its original store and Work authorities."""

    def reject(header, actual, state):
        planning_id, limits = read_planning_contract()
        if actual != header and actual != GoalHeader(session_id, session_id, planning_id):
            return make_view(state, "not_checked", "unsupported_policy")
        if actual.policy_id == planning_id and (
            plain(state.metadata.get("planning_limits")) != limits
            or state.limit != limits["work_intents"]
        ):
            return make_view(state, "not_checked", "unsupported_planning_limits")
        return None

    def project(directory, history, basis, facts, log, blobs):
        if profile is not None:
            return profile.inspect(workspace, directory, history, basis, facts, log, blobs)
        assessment = fixed_policy.assess_detached(
            basis, facts, workspace=workspace, blobs=blobs, event_log=log,
        )
        view = project_assessment(basis.goal, assessment, unresolved=facts.unresolved)
        planning_id, _ = read_planning_contract()
        if basis.header.policy_id != planning_id:
            return view
        trace = observe_cold_planning_trace(
            read_planning_policy, basis, facts, directory=directory,
            workspace=workspace, history=history, blobs=blobs, event_log=log,
        )
        return apply_trace(view, trace)

    return inspect_cold_goal(
        data_root=data_root, session_id=session_id, goal_id=goal_id,
        policy_id=profile.policy_id if profile is not None else fixed_policy.policy_id,
        new_read_only_store=new_read_only_store, reject=reject, project=project,
        session_directory=session_directory,
    )


@dataclass(frozen=True, slots=True)
class PlanningResponseProof:
    """Apply the same response proof policy at capture and replay."""

    max_attempts: Callable[[], int | None]
    proof_error: Callable[[_proof.ResponseProofError], Exception]

    def capture(
        self, manager, boundary: ResponseBoundary, *, session_id: str,
        prompt: str, events: Sequence[RuntimeEvent],
    ) -> tuple[bytes, dict[str, object]]:
        try:
            return _proof.capture_response(
                manager, boundary, session_id=session_id, prompt=prompt, events=events,
                max_attempts=self.max_attempts(),
            )
        except _proof.ResponseProofError as error:
            raise self.proof_error(error) from error

    def verify(
        self, manager, proof: Mapping[str, object], *, session_id: str, prompt: str, raw: bytes,
    ) -> None:
        try:
            _proof.verify_response(
                manager, proof, session_id=session_id, prompt=prompt, raw=raw,
                max_attempts=self.max_attempts(),
            )
        except _proof.ResponseProofError as error:
            raise self.proof_error(error) from error


class PlanningWork:
    def __init__(
        self, delegate, *, session, blobs: SessionBlobStore, allowance, prompt, input_ref,
        known_evidence, parser, response_proof: PlanningResponseProof,
        write_blob: Callable[[SessionBlobStore, bytes, str], Mapping[str, object]],
        evidence: WorkEvidenceCodec, rejection_error: type[Exception],
    ):
        self.delegate, self.session = delegate, session
        self.blobs, self.allowance = blobs, allowance
        self.prompt, self.input_ref = prompt, input_ref
        self.known_evidence, self.parser = tuple(known_evidence), parser
        self._proof, self._write_blob, self._evidence = response_proof, write_blob, evidence
        self.rejection_error = rejection_error

    async def execute(self, operation, context):
        manager = self.session.session_manager
        boundary = ResponseBoundary.capture(manager)
        events = []

        async def listen(event):
            if event.kind == "agent.message_end":
                events.append(event)

        unsubscribe = self.session.subscribe_runtime_events(listen)
        try:
            await self.delegate.execute(operation, context)
            await self.session.wait_for_idle()
        finally:
            unsubscribe()
        report: dict[str, object] = {
            "session_id": operation.session_id,
            "input_ref": self.input_ref,
        }
        try:
            if self.allowance.failed:
                raise self.rejection_error("planning model allowance failed")
            raw, proof = self._proof.capture(
                manager,
                boundary,
                session_id=operation.session_id,
                prompt=self.prompt,
                events=events,
            )
            report["response_ref"] = self._write_blob(
                self.blobs, raw, f"{operation.operation_id}/response.txt"
            )
            report["response_proof"] = proof
            proposal = self.parser(raw, known_evidence=self.known_evidence)
            report["proposal"] = proposal.data()
            report["rejection"] = None
        except self.rejection_error as error:
            report["proposal"] = None
            report["rejection"] = str(error)
        publish_goal_operation_report(
            self.blobs, operation, context, report, role="goal_planning_report",
            evidence=self._evidence, write_blob=self._write_blob,
        )

    async def cancel_and_wait(self, operation, context):
        return await self.delegate.cancel_and_wait(operation, context)


class WorkScopeToolPolicy:
    """Match a Work step or a verifier to the exact tool effects it admits."""

    filesystem_step_tools = MappingProxyType({
        "inspect": ("read",),
        "repair": ("read", "edit", "write"),
    })
    default_write_names: tuple[str, ...] = ()

    def __init__(self, workspace: Path, *, read_paths=None, write_paths=None):
        self.workspace = workspace.resolve()
        self.read_paths = None if read_paths is None else frozenset(read_paths)
        self.write_paths = (
            frozenset(write_paths)
            if write_paths is not None
            else {self.workspace / name for name in self.default_write_names}
        )
        self.step: str | None = None
        self.verification: Mapping[str, object] | None = None

    def evaluate(self, subject, /):
        deny = PolicyDecision.deny(
            "tool outside current Goal action", code="goal_action_scope"
        )
        if self.verification is not None and isinstance(subject, ToolPolicySubject):
            verifier = self.verification
            execution = verifier.get("execution", {})
            if (
                isinstance(execution, Mapping)
                and subject.tool_name == "bash"
                and subject.command is not None
                and subject.command.shell_payload == verifier.get("command")
                and subject.cwd == execution.get("cwd")
                and subject.arguments.get("stdin") == execution.get("stdin")
                and plain(subject.arguments.get("env")) == plain(execution.get("env"))
                and subject.effects == (ProcessEffect(subject.command.command),)
                and not subject.paths
            ):
                return PolicyDecision.allow()
            return deny
        if not isinstance(subject, ToolPolicySubject) or self.step is None:
            return deny
        names = self.filesystem_step_tools.get(self.step, ())
        if (
            subject.tool_name not in names
            or subject.command is not None
            or not subject.paths
            or not subject.effects
        ):
            return deny
        paths = set()
        for item in subject.paths:
            if item.resolved_path is None or not Path(item.resolved_path).is_absolute():
                return deny
            path = Path(item.resolved_path).resolve()
            if not path.is_relative_to(self.workspace) or (
                self.read_paths is not None and path not in self.read_paths
            ):
                return deny
            paths.add(path)
        expected = "read" if subject.tool_name == "read" else "write"
        effect_paths = set()
        for effect in subject.effects:
            if not isinstance(effect, FilesystemEffect) or effect.operation != expected:
                return deny
            for value in effect.paths:
                if not Path(value).is_absolute():
                    return deny
                effect_paths.add(Path(value).resolve())
        if paths != effect_paths or (
            expected == "write" and not paths <= self.write_paths
        ):
            return deny
        return PolicyDecision.allow()


class WorkspaceTaskToolPolicy(WorkScopeToolPolicy):
    """Bind write effects to the submitted paths inside the admitted workspace."""

    def evaluate(self, subject, /):
        if self.verification is not None:
            return super().evaluate(subject)
        policy = WorkScopeToolPolicy(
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


class ScopedSessionWork:
    """Retain an admitted model Work configuration until its Session is idle."""

    _scoped_phase = "repair"
    _step_tools = WorkScopeToolPolicy.filesystem_step_tools
    _binding_error = "Goal model Work requires a Session execution binding"
    _unsupported_step = "unsupported Method step in model-planning profile"
    _failed_allowance = "repair model allowance failed"

    def __init__(
        self,
        delegate,
        *,
        session,
        allowance,
        policy,
        phase,
        execution=None,
        step_aliases=None,
    ):
        self.delegate, self.session, self.allowance = delegate, session, allowance
        self.policy, self.phase = policy, phase
        self.step_aliases = dict(step_aliases or {})
        self.execution = execution

    async def execute(self, operation, context):
        if self.execution is None:
            raise GoalError(self._binding_error)
        reservation = self.execution()
        if reservation is None:
            raise GoalError(self._binding_error)
        self.allowance.enter(operation.operation_id, self.phase)
        step = context.step_id if self.phase == self._scoped_phase else None
        step = self.step_aliases.get(step, step)
        self.policy.step = step
        tools = next(
            (names for name, names in self._step_tools.items() if step == name), ()
        )
        try:
            if self.phase == self._scoped_phase and step not in self._step_tools:
                raise GoalError(self._unsupported_step)
            self.session.configure_execution(
                reservation,
                stream_fn=self.allowance.stream,
                tool_names=tuple(tools),
                additional_policy=self.policy,
            )
            result = await self.delegate.execute(operation, context)
            if self.phase == self._scoped_phase and self.allowance.failed:
                raise GoalError(self._failed_allowance)
            return result
        finally:
            # Do not end the phase while an original Session invocation is live.
            try:
                await self.session.wait_for_idle()
                self.policy.step = None
                self.session.runtime.execution_configuration.release_execution(
                    reservation
                )
            except BaseException:
                self.allowance.fenced = True
                raise
            finally:
                self.policy.step = None
                self.allowance.leave(operation.operation_id)

    async def cancel_and_wait(self, operation, context):
        return await self.delegate.cancel_and_wait(operation, context)


class SessionBatchPlanningPolicy(BatchPlanningPolicy):
    """Bind Goal plans to the admitted Session through the domain's Work ports."""

    transcript_source: WorkTranscriptSource | None = None
    _planning_response_proof: PlanningResponseProof

    def planning_material(self, snapshot):
        return {}

    def planning_session_id(self):
        return self.session.session_id

    def planning_input_pending(self):
        return self.session.pending_message_count

    def _publish_operation_report(self, operation, context, value, *, role):
        publish_goal_operation_report(
            self.blobs, operation, context, value, role=role,
            evidence=self._evidence_codec, write_blob=self._write_planning_blob,
        )

    def verify_planning_reply(self, batch, report, content, raw):
        self._planning_response_proof.verify(
            self.session.session_manager, report["response_proof"],
            session_id=self.session.session_id,
            prompt=self.make_prompt(batch.operation_id, content), raw=raw,
        )

    def _scope_session_work(self, executor, *, phase, step_aliases=None):
        return ScopedSessionWork(
            executor,
            session=self.session,
            allowance=self.allowance,
            policy=self.tool_policy,
            phase=phase,
            execution=self.execution,
            step_aliases=step_aliases,
        )

    def planning_report_records(self, operation_id, role):
        records = self._evidence_codec.project_work_evidence(
            self.log.query(operation_id=operation_id)
        )
        return [
            record for record in records
            if record.operation_id == operation_id and record.role == role
        ]

    def read_planning_blob(self, reference):
        if isinstance(reference, SessionBlobRef):
            return self.blobs.read_bytes(reference)
        return self._read_planning_manifest(self.blobs, reference)

    def _planning(self, basis, snapshot, evidence, routes, rejections):
        operation_id = f"goal-op-{uuid4().hex}"
        batches = list(self._goal_batches(basis, self.history()))
        budget = self.allowance.model_budget() if self.allowance is not None else {}
        remaining = self._planning_remaining(basis, batches)
        if budget:
            hosted = budget["hosted_budget"]
            remaining["model_calls_remaining_including_next_call"] = hosted["model_calls_remaining_including_next_call"]
            # The original Invocation already charged this command before
            # preparation; this planning Work is included in both quantities.
            remaining["work_intents_including_this_planning"] = min(
                remaining["work_intents_including_this_planning"],
                max(0, hosted["max_advances"] - hosted["advances_including_current_command"] + 1),
            )
        content = canonical(
            {
                "version": 1,
                "basis": basis.identity,
                "requirements": [
                    {"id": r.id, "text": r.text} for r in basis.goal.requirements
                ],
                "inventory": snapshot,
                "material": self.planning_material(snapshot),
                "evidence": evidence,
                "routes": routes,
                "rejections": rejections,
                "limits": self.allowance.model_limits(self.limits) if self.allowance is not None else self.limits,
                "remaining": remaining,
                **budget,
            }
        ).encode()
        input_ref = self._write_planning_blob(
            self.blobs, content, f"{operation_id}/planning-input.json"
        )
        prompt = self.make_prompt(operation_id, content)
        turn = SessionWorkTurn(
            prompt, plan_id=f"planning:{operation_id}", step_id="planning"
        )
        original = SessionTurnExecutor(
            session=self.execution_session,
            profile=self._work_profile,
            project_event_facts=self._project_event_facts,
            turns=(turn,),
        )
        operation = turn.to_operation(
            profile=self._work_profile,
            session_id=basis.header.session_id,
            operation_id=operation_id,
        )
        spec = WorkRunSpec(plan_id=turn.plan_id, steps=(WorkStepSpec("planning"),))
        operation, original = prepare_session_work_source(
            operation,
            spec=spec,
            session=self.execution_session,
            executor=original,
            source=self.transcript_source,
        )
        scoped = self._scope_session_work(original, phase="planning")
        executor = PlanningWork(
            scoped,
            session=self.session,
            blobs=self.blobs,
            allowance=self.allowance,
            prompt=prompt,
            input_ref=input_ref,
            known_evidence=[item["id"] for item in evidence],
            parser=self.parse_proposal,
            response_proof=self._planning_response_proof,
            write_blob=self._write_planning_blob,
            evidence=self._evidence_codec,
            rejection_error=self.rejection_error,
        )
        self.prepared[operation_id] = WorkExecutionBinding(executor, executor)
        return WorkCandidate(
            basis,
            operation,
            spec,
            {
                "phase": "planning",
                "inventory": snapshot,
                "basis": basis.identity,
                "input_ref": input_ref,
                "input_sha256": sha256(content).hexdigest(),
            },
        )


class RepositorySourceCleanupError(RuntimeError):
    """Retain the original cold reader for the caller to retry its close."""

    def __init__(self, owner: TranscriptSourceReader, error: BaseException):
        super().__init__("repository source reader cleanup pending")
        self.owner, self.error = owner, error


class RepositoryGoalProfile:
    """Retain one frozen task and rebuild its original Work authority for reads."""

    policy_id: str
    system_prompt: str
    _execution_policy_type: Callable[[], type]
    _read_repository_limits: Callable[..., dict[str, int]]
    _make_repository_tool_policy: Callable[..., WorkScopeToolPolicy]
    _write_repository_task: Callable[..., Mapping[str, object]]
    _repository_view_type: Callable[..., Any]
    _render_repository_view: Callable[..., Any]

    def policy(self, **kwargs):
        raise NotImplementedError

    def __init__(self, task, execution_policy=None):
        execution_policy_type = self._execution_policy_type()
        if execution_policy is not None and not isinstance(
            execution_policy, execution_policy_type
        ):
            raise GoalError("invalid repository Session policy")
        self.execution_policy = execution_policy
        self.task, self.requirements = task, task.requirements
        self.limits = self._read_repository_limits(task)

    def tool_policy(self, root):
        if root != self.task.root:
            raise GoalError("repository workspace mismatch")
        return self._make_repository_tool_policy(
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
            "task_ref": self._write_repository_task(blobs, self.task.path.read_bytes(), "repository-task.json"),
        }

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
        state = basis.goal

        def transcript_unavailable(error):
            return self._repository_view_type(
                state,
                "unknown",
                "planning_history_unavailable",
                facts.unresolved,
                {"status": "unknown", "reason": str(error)},
            )
        def project(policy):
            assessment = policy.assess_now(basis, facts)
            return replace(
                self._render_repository_view(state, assessment, unresolved=facts.unresolved),
                planning=policy.trace(basis, facts),
            )

        return observe_cold_planning_goal(
            self.policy, project, directory=directory, read_workspace=lambda: workspace,
            history=history, blobs=blobs, event_log=log,
            session_values={"pending_message_count": 0},
            transcript_unavailable=transcript_unavailable,
            source=(open_goal_transcript_reader, RepositorySourceCleanupError),
        )


class RepositoryBatchPlanningPolicy(SessionBatchPlanningPolicy):
    """Reserve and consume the repository closeout phases before model planning."""

    _repository_response_guidance: str
    _repository_closeout_instruction: str

    _observations = SessionBatchPlanningPolicy._project_observations
    _planning_call_failure = RepositoryCloseoutPolicy._planning_call_failure
    _observation_runs = RepositoryCloseoutPolicy._observation_runs
    _observed_work = RepositoryCloseoutPolicy._observed_work

    def planning_material(self, snapshot):
        material = {
            "acceptance": self.task.config["requirements"],
            "allowed_files": self.task.allowed,
            "inspect_files": self.task.config["inspect_files"],
            "response_guidance": self._repository_response_guidance,
        }
        if "inspect_intents" in self.limits:
            material["host_closeout"] = {
                "model_actions": ["inspect", "implement", "stop"],
                "work_routes": [
                    ["planning", "repair", "verification", "review"],
                    ["planning", "inspect", "planning", "repair", "verification", "review"],
                ],
                "instruction": self._repository_closeout_instruction,
            }
        return material

    def _planning_remaining(self, basis, batches):
        remaining = super()._planning_remaining(basis, batches)
        if "inspect_intents" in self.limits:
            closeout = self._repository_phase_budget.remaining(batches, self.limits)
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
            prepare_planning=super().prepare,
        )


class FixedVerificationBatchPlanningPolicy(SessionBatchPlanningPolicy, FixedVerificationGoalPolicy):
    """Select model-planned actions over the existing fixed verification Work."""

    _fixed_planning_limits: Mapping[str, int]
    _fixed_planning_repair_steps: tuple[str, ...]
    _fixed_planning_method_error: str
    _fixed_inspection_operation: str
    _fixed_inspection_domain: str
    _fixed_inspection_role: str
    _fixed_inspection_stale: str
    _read_fixed_inspection: Callable[..., Mapping[str, object]]

    def _current_inputs(self, basis):
        if (
            self.allowance.fenced
            or basis.goal.limit != self._fixed_planning_limits["work_intents"]
            or plain(basis.goal.metadata.get("planning_limits")) != self._fixed_planning_limits
        ):
            raise GoalError("planning owner fenced or profile limits unsupported")
        return super()._current_inputs(basis)

    def confirm_resume(self, basis, work_facts):
        ready = super().confirm_resume(basis, work_facts)
        if ready is not True:
            return ready
        try:
            _, _, _, count, invalid, stalled = self._observations(basis, work_facts)
            if (
                count >= self._fixed_planning_limits["planning_intents"]
                or invalid >= self._fixed_planning_limits["invalid_proposals"]
                or stalled >= self._fixed_planning_limits["no_progress"]
            ):
                return PolicyStop("planning_limits_exhausted")
            return True
        except (ValueError, OSError, KeyError) as error:
            return PolicyStop(f"planning_resume_contract:{error}")

    def prepare_repair(self, basis, snapshot, previous):
        candidate = super().prepare_repair(basis, snapshot, previous)
        if isinstance(candidate, PolicyStop):
            return candidate
        if tuple(step.step_id for step in candidate.spec.steps) != self._fixed_planning_repair_steps:
            self.prepared.pop(candidate.operation.operation_id, None)
            raise GoalError(
                self._fixed_planning_method_error
            )
        return candidate

    def assess_now(self, basis, work_facts):
        assessment = super().assess_now(basis, work_facts)
        if (
            assessment.status in {"satisfied", "needs_user"}
            or work_facts.busy
            or work_facts.unresolved
        ):
            return assessment
        try:
            _, _, _, _, invalid, stalled = self._observations(basis, work_facts)
            reason = (
                "planning_invalid_limit"
                if invalid >= self._fixed_planning_limits["invalid_proposals"]
                else "planning_no_progress_limit"
                if stalled >= self._fixed_planning_limits["no_progress"]
                else None
            )
            return GoalAssessment(basis, "needs_user", reason) if reason else assessment
        except (ValueError, OSError, KeyError) as error:
            return GoalAssessment(
                basis, "needs_user", f"planning_evidence_unknown:{error}"
            )

    def _validate_observed_proposal(self, batch, proposal, evidence):
        if proposal.action.name == "repair":
            self._repair_proof(
                batch.revision,
                batch.epoch,
                batch.source["inventory"][self._fixed_verification.source_name]["sha256"],
                evidence,
            )

    def _observed_work(self, basis, batch, run, evidence, knowledge, context):
        phase = batch.source.get("phase")
        item = self._implementation_observation(batch, run)
        progress = False
        if phase in {"verification", "check"}:
            historical = GoalBasis(
                basis.header,
                replace(basis.goal, revision=batch.revision, epoch=batch.epoch),
                basis.sequence,
            )
            proof = self._verification(
                replace(batch, run_receipt=run.run_id),
                historical,
                plain(batch.source["inventory"]),
                phase=phase,
            )
            if proof is None:
                raise GoalError("historical verification evidence missing")
            item["result"] = proof
            current_failures = frozenset(
                row["id"] for row in proof["result"]["results"] if not row["passed"]
            )
            previous = knowledge.get("check_all")
            progress = previous is None or current_failures < previous
            knowledge["check_all"] = current_failures
        elif phase == "inspect":
            report = self._report(batch, run, self._fixed_inspection_role)
            if (
                report["source_sha256"]
                != batch.source["inventory"][self._fixed_verification.source_name]["sha256"]
            ):
                raise GoalError("inspection source mismatch")
            item["result"] = report
            inspected = {f"inspect:{target}" for target in report["targets"]}
            progress = bool(inspected - knowledge.keys())
            knowledge.update(dict.fromkeys(inspected))
        elif phase != "repair":
            raise GoalError("unknown model-planning implementation phase")
        return item, progress

    @classmethod
    def _repair_proof(cls, revision, epoch, source_sha256, evidence):
        matches = [
            item
            for item in evidence
            if item["phase"] in {"check", "verification"}
            and item["revision"] == revision
            and item["epoch"] == epoch
            and item["result"]["result"]["source_sha256"] == source_sha256
            and any(not row["passed"] for row in item["result"]["result"]["results"])
        ]
        if not matches:
            raise cls.rejection_error(
                "repair requires current actual failing verification"
            )
        return matches[-1]["result"]

    def planning_context(self, basis):
        snapshot, source, tests, code = self._current_inputs(basis)
        return snapshot, (source, tests, code)

    def bind_planned_action(self, basis, proposal, snapshot, context, evidence):
        source, tests, code = context
        action = proposal.action
        if action.name == "stop":
            return PolicyStop(f"model_requested_stop:{proposal.rationale}")
        if action.name == "repair":
            proof = self._repair_proof(
                basis.goal.revision, basis.goal.epoch, self._fixed_verification.driver.digest(source), evidence
            )
            candidate = self.prepare_repair(basis, snapshot, proof)
            if isinstance(candidate, WorkCandidate):
                original = self.prepared[candidate.operation.operation_id]
                scoped = self._scope_session_work(original.executor, phase="repair")
                self.prepared[candidate.operation.operation_id] = WorkExecutionBinding(
                    scoped, scoped
                )
            return candidate
        if action.name in {"check", "verify_all"}:
            candidate = self.prepare_verification(basis, snapshot, source, tests, code)
            if isinstance(candidate, WorkCandidate) and action.name == "check":
                candidate = replace(
                    candidate, source={**candidate.source, "phase": "check"}
                )
            return candidate
        operation_id = f"goal-op-{uuid4().hex}"
        candidate = build_goal_report_candidate(
            basis, operation_id=operation_id, operation_kind=self._fixed_inspection_operation,
            domain=self._fixed_inspection_domain, plan_id=f"inspection:{operation_id}", step_id="inspect",
            source={"phase": "inspect", "inventory": snapshot},
        )
        executor = CheckedGoalReportWork(
            confirm=lambda: FixedVerificationGoalPolicy.confirm_candidate(self, candidate),
            read_report=partial(self._read_fixed_inspection, source, tests, targets=tuple(action.targets)),
            publish=partial(self._publish_operation_report, role=self._fixed_inspection_role),
            stale_message=self._fixed_inspection_stale,
        )
        self.prepared[operation_id] = WorkExecutionBinding(executor)
        return candidate
