"""Prepare Session planning batches and hand off their original reply evidence."""
from __future__ import annotations

from collections.abc import Callable, Mapping
from hashlib import sha256
from pathlib import Path
from types import MappingProxyType, SimpleNamespace
from typing import Any, TypeVar, cast
from uuid import uuid4

from loushang.harness.artifacts import SessionBlobRef, SessionBlobStore
from loushang.harness.effects import FilesystemEffect, ProcessEffect
from loushang.harness.policy import PolicyDecision, ToolPolicySubject
from loushang.harness.session.call_allowance import ModelCallAllowance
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
from loushang.harnesswork.goal.contracts import GoalBasis, GoalFacts, WorkCandidate
from loushang.harnesswork.goal.records import (
    GoalError,
    GoalHistory,
    canonical,
    plain,
)
from loushang.harnesswork.integrations.session import (
    SessionTurnExecutor,
    SessionWorkTurn,
    prepare_session_work_source,
)
from loushang.harnesswork.integrations.transcript import WorkTranscriptSource
from loushang.harnesswork.ports import WorkExecutionBinding
from loushang.harnesswork.types import WorkRunSpec, WorkStepSpec


class PlanningModelAllowance(ModelCallAllowance):
    """Bind one host budget to the original Work-scoped model allowance."""

    hosted_limits: Mapping[str, object] | None = None
    _budget_snapshot: Callable[[], Mapping[str, int]] | None = None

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


class PlanningWork:
    def __init__(
        self, delegate, *, session, read_transcript, model_failed, prompt, input_ref,
        known_evidence, parser, capture_response, write_response, publish_report,
        rejection_error,
    ):
        self.delegate, self.session = delegate, session
        self._read_transcript, self._model_failed = read_transcript, model_failed
        self.prompt, self.input_ref = prompt, input_ref
        self.known_evidence, self.parser = tuple(known_evidence), parser
        self._capture_response = capture_response
        self._write_response, self._publish_report = write_response, publish_report
        self.rejection_error = rejection_error

    async def execute(self, operation, context):
        manager = self._read_transcript()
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
            if self._model_failed():
                raise self.rejection_error("planning model allowance failed")
            raw, proof = self._capture_response(
                manager,
                boundary,
                session_id=operation.session_id,
                prompt=self.prompt,
                events=events,
            )
            report["response_ref"] = self._write_response(operation, raw)
            report["response_proof"] = proof
            proposal = self.parser(raw, known_evidence=self.known_evidence)
            report["proposal"] = proposal.data()
            report["rejection"] = None
        except self.rejection_error as error:
            report["proposal"] = None
            report["rejection"] = str(error)
        self._publish_report(operation, context, report)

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


class _ScopedSessionWork:
    """Retain an admitted model Work configuration until its Session is idle."""

    _scoped_phase: str
    _step_tools: Mapping[str, tuple[str, ...]]
    _error_type: type[Exception]
    _binding_error: str
    _unsupported_step: str
    _failed_allowance: str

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
            raise self._error_type(self._binding_error)
        reservation = self.execution()
        if reservation is None:
            raise self._error_type(self._binding_error)
        self.allowance.enter(operation.operation_id, self.phase)
        step = context.step_id if self.phase == self._scoped_phase else None
        step = self.step_aliases.get(step, step)
        self.policy.step = step
        tools = next(
            (names for name, names in self._step_tools.items() if step == name), ()
        )
        try:
            if self.phase == self._scoped_phase and step not in self._step_tools:
                raise self._error_type(self._unsupported_step)
            self.session.configure_execution(
                reservation,
                stream_fn=self.allowance.stream,
                tool_names=tuple(tools),
                additional_policy=self.policy,
            )
            result = await self.delegate.execute(operation, context)
            if self.phase == self._scoped_phase and self.allowance.failed:
                raise self._error_type(self._failed_allowance)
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

    def _scope_session_work(self, executor, *, phase, step_aliases=None):
        return self._scoped_work_type(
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
        executor = self._planning_work_type(
            scoped,
            session=self.session,
            blobs=self.blobs,
            allowance=self.allowance,
            prompt=prompt,
            input_ref=input_ref,
            known_evidence=[item["id"] for item in evidence],
            parser=self.parse_proposal,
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
