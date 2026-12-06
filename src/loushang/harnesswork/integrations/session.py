"""Session-turn binding over the canonical :mod:`loushang.harnesswork` runtime."""

from __future__ import annotations

import asyncio
import inspect
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from functools import partial
from typing import (
    TYPE_CHECKING,
    Any,
    ClassVar,
    Literal,
    Protocol,
    TextIO,
    TypeVar,
    cast,
)
from uuid import uuid4

from loushang.foundation._owned_tasks import _join_for_execution_settlement
from loushang.harness.events import RuntimeEvent, project_session_runtime_event
from loushang.harness.session.bindings import prompt_session_id
from loushang.harnesswork.event_log import EventLogBackend
from loushang.harnesswork.integrations.transcript import (
    CONTRACT_KEY,
    WorkTranscriptError,
    WorkTranscriptSource,
)
from loushang.harnesswork.ports import WorkExecutionBinding, WorkExecutionContext
from loushang.harnesswork.recording import WorkRecordingUnavailable
from loushang.harnesswork.runtime import WorkRuntime
from loushang.harnesswork.types import (
    WorkCancellationOutcome,
    WorkEventFact,
    WorkOperation,
    WorkRecordingPolicy,
    WorkRun,
    WorkRunSpec,
    WorkStepSpec,
)

if TYPE_CHECKING:
    from loushang.harness.session.facade import SessionControlPort

_PlanResult = TypeVar("_PlanResult")


RuntimeEventListener = Callable[[object], Awaitable[None] | None]
SessionEventFactProjector = Callable[[object], Sequence[WorkEventFact]]
SessionIdReader = Callable[[], str]


class SessionPromptPort(Protocol):
    """Session operations required by the reusable Work binding.

    ``prompt`` returns after the submitted turn has settled. ``wait_for_idle``
    exists for independently initiated cancellation settlement, not as a
    second step after an ordinary prompt.
    """

    def subscribe_runtime_events(
        self,
        listener: RuntimeEventListener,
    ) -> Callable[[], None]: ...

    def prompt(
        self,
        text: str,
        *,
        images: Sequence[object] | None = None,
        streaming_behavior: str | None = None,
        source: str | None = None,
    ) -> Awaitable[None]: ...

    def abort(self) -> object: ...

    def wait_for_idle(self) -> Awaitable[None]: ...


class PreparedSessionWorkTurn(Protocol):
    """Domain turn fields projected into a shared session Work turn."""

    @property
    def prepared_prompt(self) -> str: ...
    @property
    def method_id(self) -> str | None: ...
    @property
    def plan_id(self) -> str | None: ...
    @property
    def step_id(self) -> str | None: ...
    @property
    def step_index(self) -> int | None: ...
    @property
    def step_title(self) -> str | None: ...
    @property
    def metadata(self) -> Mapping[str, object]: ...


@dataclass(frozen=True, slots=True)
class SessionWorkProfile:
    """Product vocabulary injected into the shared session Work binding."""

    domain: str
    operation_kind: str
    source_type: str = "work_shell"
    fallback_source: str = "channel"

    def __post_init__(self) -> None:
        if not self.domain.strip():
            raise ValueError("session Work profile domain must not be empty")
        if not self.operation_kind.strip():
            raise ValueError("session Work operation kind must not be empty")
        if not self.source_type.strip():
            raise ValueError("session Work source type must not be empty")
        if not self.fallback_source.strip():
            raise ValueError("session Work fallback source must not be empty")


@dataclass(frozen=True, slots=True)
class SessionWorkTurn:
    """One Product-neutral Agent session turn prepared for Work execution."""

    text: str
    images: Sequence[object] | None = None
    method_id: str | None = None
    plan_id: str | None = None
    step_id: str | None = None
    step_index: int | None = None
    step_title: str | None = None
    planned_constraint: Mapping[str, object] | None = None
    audit_policy: Mapping[str, object] | None = None
    plan_facts: Mapping[str, object] | None = None
    step_facts: Mapping[str, object] | None = None
    streaming_behavior: str | None = None
    source: str | None = None
    follow_up_messages: tuple[str, ...] = ()

    def for_prompt_message(self, text: str, index: int) -> SessionWorkTurn:
        """Keep images and Work metadata on the first message only."""
        if index:
            return SessionWorkTurn(text=text)
        return self if self.text is text else replace(self, text=text)

    def to_operation(
        self,
        *,
        profile: SessionWorkProfile,
        session_id: str,
        operation_id: str,
    ) -> WorkOperation:
        payload: dict[str, object] = {"text": self.text}
        if self.images is not None:
            payload["image_count"] = len(self.images)
        if self.method_id is not None:
            payload["method_id"] = self.method_id
        if self.plan_id is not None:
            payload["plan_id"] = self.plan_id
        if self.step_id is not None:
            payload["step_id"] = self.step_id
        if self.step_index is not None:
            payload["step_index"] = self.step_index
        if self.step_title is not None:
            payload["step_title"] = self.step_title
        if self.planned_constraint:
            payload["planned_constraint"] = dict(self.planned_constraint)
        if self.audit_policy:
            payload["audit_policy"] = dict(self.audit_policy)
        if self.plan_facts:
            payload["plan_facts"] = dict(self.plan_facts)
        if self.step_facts:
            payload["step_facts"] = dict(self.step_facts)
        if self.streaming_behavior is not None:
            payload["streaming_behavior"] = self.streaming_behavior
        if self.follow_up_messages:
            payload["follow_up_count"] = len(self.follow_up_messages)
        return WorkOperation(
            operation_id=operation_id,
            kind=profile.operation_kind,
            session_id=session_id,
            domain=profile.domain,
            payload=payload,
        )

    def to_run_spec(
        self,
        *,
        profile: SessionWorkProfile,
        run_id: str | None,
    ) -> WorkRunSpec:
        scope_payload: dict[str, object] = {"source_type": profile.source_type}
        if self.step_index is not None:
            scope_payload["step_index"] = self.step_index
        if self.step_title is not None:
            scope_payload["step_title"] = self.step_title
        if self.planned_constraint:
            scope_payload["planned_constraint"] = dict(self.planned_constraint)
        if self.audit_policy:
            scope_payload["audit_policy"] = dict(self.audit_policy)
        if self.plan_facts:
            scope_payload["plan_facts"] = dict(self.plan_facts)
        if self.step_facts:
            scope_payload["step_facts"] = dict(self.step_facts)
        return WorkRunSpec(
            run_id=run_id,
            method_id=self.method_id,
            plan_id=self.plan_id,
            step_id=self.step_id,
            run_event_payload={"source_type": profile.source_type},
            scope_event_payload=scope_payload,
        )

    def to_step_spec(self, *, profile: SessionWorkProfile) -> WorkStepSpec:
        if self.step_id is None:
            raise ValueError("a planned session turn requires step_id")
        return WorkStepSpec(
            step_id=self.step_id,
            payload=self.to_run_spec(
                profile=profile,
                run_id=None,
            ).scope_event_payload,
        )


def build_session_work_plan_spec(
    turns: Sequence[SessionWorkTurn],
    *,
    profile: SessionWorkProfile,
    run_id: str | None = None,
    include_initial_scope: bool = True,
) -> WorkRunSpec:
    """Capture a multi-step run and the first turn's original scope evidence."""
    if not turns:
        raise ValueError("a session plan requires at least one turn")
    first = turns[0]
    initial = (
        first.to_run_spec(profile=profile, run_id=run_id)
        if include_initial_scope else WorkRunSpec()
    )
    return WorkRunSpec(
        run_id=run_id,
        method_id=first.method_id,
        plan_id=first.plan_id,
        run_event_payload=initial.run_event_payload,
        scope_event_payload=initial.scope_event_payload,
        steps=tuple(turn.to_step_spec(profile=profile) for turn in turns),
    )


SessionTurnHook = Callable[
    [SessionWorkTurn, int, int],
    Awaitable[None] | None,
]


def _idle_event() -> asyncio.Event:
    result = asyncio.Event()
    result.set()
    return result


@dataclass
class _TurnCooperation:
    cancelled: bool = False
    started: bool = False
    handoff_idle: asyncio.Event = field(default_factory=_idle_event)


@dataclass(frozen=True, slots=True)
class SessionTurnExecutor:
    """Execute prepared session turns and publish projected runtime facts."""

    session: SessionPromptPort
    profile: SessionWorkProfile
    project_event_facts: SessionEventFactProjector
    turn: SessionWorkTurn | None = None
    turns: tuple[SessionWorkTurn, ...] = ()
    before_turn: SessionTurnHook | None = None
    after_turn: SessionTurnHook | None = None

    transcript_source: WorkTranscriptSource | None = None
    _cooperation: dict[str, _TurnCooperation] = field(
        default_factory=dict, init=False, repr=False, compare=False
    )

    def prepare_submission(
        self,
        *,
        session_id: str,
        operation_id: str,
        planned: bool = False,
        include_initial_scope: bool = True,
        source: WorkTranscriptSource | None = None,
    ) -> tuple[WorkOperation, WorkRunSpec, SessionTurnExecutor]:
        """Join the original turns, Work specification, and optional transcript handoff."""
        first = self.turns[0]
        operation = first.to_operation(
            profile=self.profile, session_id=session_id, operation_id=operation_id,
        )
        spec = (
            build_session_work_plan_spec(
                self.turns, profile=self.profile, include_initial_scope=include_initial_scope,
            )
            if planned else first.to_run_spec(profile=self.profile, run_id=None)
        )
        operation, executor = prepare_session_work_source(
            operation, spec=spec, session=self.session, executor=self, source=source,
        )
        return operation, spec, executor

    def _is_cancelled(self, context: WorkExecutionContext) -> bool:
        state = self._cooperation.get(context.run_id)
        return (state is not None and state.cancelled) or getattr(
            context, "cancellation_requested", False
        ) is True

    async def execute(
        self,
        operation: WorkOperation,
        context: WorkExecutionContext,
    ) -> WorkCancellationOutcome:
        if (
            operation.kind != self.profile.operation_kind
            or operation.domain != self.profile.domain
        ):
            raise ValueError(
                "session Work executor cannot execute "
                f"{operation.domain}:{operation.kind}"
            )
        turn = self._resolve_turn(operation, context)
        cooperation = self._cooperation.setdefault(context.run_id, _TurnCooperation())
        cooperation.started = True

        record_events: dict[str, str] = {}
        collecting = False
        collection_errors: list[str] = []

        async def listener(event: object) -> None:
            if (
                collecting
                and self.transcript_source is not None
                and isinstance(event, RuntimeEvent)
            ):
                projected = project_session_runtime_event(event)
                if projected is not None and projected.get("type") == "message_end":
                    if (
                        event.session_id != self.transcript_source.conversation_id
                        or not event.source_record_id
                    ):
                        collection_errors.append(
                            "message lacks a committed source locator or belongs to another session"
                        )
                    else:
                        record_events[event.source_record_id] = event.event_id
            for fact in self.project_event_facts(event):
                context.publish(fact)

        unsubscribe = self.session.subscribe_runtime_events(listener)
        try:
            messages = (turn.text, *turn.follow_up_messages)
            for message_index, text in enumerate(messages):
                if self._is_cancelled(context):
                    raise asyncio.CancelledError
                record_events.clear()
                collection_errors.clear()
                active_turn = turn.for_prompt_message(text, message_index)
                await _call_turn_hook(
                    self.before_turn,
                    active_turn,
                    message_index,
                    len(messages),
                )
                if self._is_cancelled(context):
                    raise asyncio.CancelledError
                if self.transcript_source is not None:
                    self.transcript_source.check()
                collecting = True
                try:
                    await _prompt_turn(self.session, active_turn)
                finally:
                    collecting = False
                if self._is_cancelled(context):
                    raise asyncio.CancelledError
                if self.transcript_source is not None:
                    if collection_errors:
                        raise WorkTranscriptError(collection_errors[0])
                    cooperation.handoff_idle.clear()
                    try:
                        await self.transcript_source.report(
                            dict(record_events),
                            handoff_id=f"{context.step_index or 0}:{message_index}",
                            publish=context.publish,
                            cancelled=lambda: self._is_cancelled(context),
                        )
                    finally:
                        cooperation.handoff_idle.set()
                if self._is_cancelled(context):
                    raise asyncio.CancelledError
                await _call_turn_hook(
                    self.after_turn,
                    active_turn,
                    message_index,
                    len(messages),
                )
                if self._is_cancelled(context):
                    raise asyncio.CancelledError
        finally:
            unsubscribe()
            self._cooperation.pop(context.run_id, None)
        return WorkCancellationOutcome.settled()

    async def cancel_and_wait(
        self,
        operation: WorkOperation,
        context: WorkExecutionContext,
    ) -> WorkCancellationOutcome:
        del operation
        cooperation = self._cooperation.setdefault(context.run_id, _TurnCooperation())
        cooperation.cancelled = True
        try:
            abort = getattr(self.session, "abort", None)
            if not callable(abort):
                return WorkCancellationOutcome.unsupported()
            result = abort()
            if inspect.isawaitable(result):
                await result
            wait_for_idle = getattr(self.session, "wait_for_idle", None)
            if callable(wait_for_idle):
                await wait_for_idle()
            await cooperation.handoff_idle.wait()
            return WorkCancellationOutcome.settled()
        finally:
            if not cooperation.started:
                # Canonical context retains cancellation admission even if the
                # driver finishes before execute starts; do not retain dead runs.
                self._cooperation.pop(context.run_id, None)

    def _resolve_turn(
        self,
        operation: WorkOperation,
        context: WorkExecutionContext,
    ) -> SessionWorkTurn:
        if self.turns:
            index = context.step_index
            if index is None or index < 0 or index >= len(self.turns):
                raise ValueError(
                    "session plan execution has no turn for the active step"
                )
            return self.turns[index]
        if self.turn is not None:
            return self.turn
        text = operation.payload.get("text")
        if not isinstance(text, str) or not text.strip():
            raise ValueError(
                f"{self.profile.operation_kind} payload requires non-empty text"
            )
        streaming_behavior = operation.payload.get("streaming_behavior")
        if streaming_behavior is not None and (
            not isinstance(streaming_behavior, str) or not streaming_behavior
        ):
            raise ValueError("streaming_behavior must be a non-empty string when set")
        return SessionWorkTurn(
            text=text,
            streaming_behavior=streaming_behavior,
            source=self.profile.fallback_source,
        )


class _SessionExecutionResolver:
    def __init__(
        self,
        *,
        session: SessionPromptPort,
        profile: SessionWorkProfile,
        project_event_facts: SessionEventFactProjector,
        before_accept: Callable[[], None] | None = None,
    ) -> None:
        self._session = session
        self._profile = profile
        self._project_event_facts = project_event_facts
        self._before_accept = before_accept
        self._prepared: dict[str, tuple[WorkExecutionBinding, Callable[[], None] | None]] = {}

    def prepare(self, operation_id: str, executor: SessionTurnExecutor) -> None:
        self.prepare_binding(operation_id, WorkExecutionBinding(executor, executor))

    def prepare_binding(
        self, operation_id: str, binding: WorkExecutionBinding, *,
        commit: Callable[[], None] | None = None,
    ) -> None:
        if operation_id in self._prepared:
            raise ValueError(
                f"session Work operation is already prepared: {operation_id}"
            )
        self._prepared[operation_id] = (binding, commit)

    def discard(self, operation_id: str) -> None:
        self._prepared.pop(operation_id, None)

    def resolve(
        self,
        operation: WorkOperation,
        spec: WorkRunSpec,
    ) -> WorkExecutionBinding:
        del spec
        prepared = self._prepared.get(operation.operation_id)
        if prepared is None:
            executor = SessionTurnExecutor(
                session=self._session,
                profile=self._profile,
                project_event_facts=self._project_event_facts,
            )
            binding = WorkExecutionBinding(executor, executor)
            commit = None
        else:
            binding, commit = prepared
        if commit is not None:
            commit()
        elif self._before_accept is not None:
            self._before_accept()
        self._prepared.pop(operation.operation_id, None)
        return binding


class SessionOperationInProgressError(RuntimeError):
    """Raised when one session attempts to own multiple active Work runs."""


def prepare_session_work_source(
    operation: WorkOperation,
    *,
    spec: WorkRunSpec,
    session: SessionPromptPort,
    executor: SessionTurnExecutor,
    source: WorkTranscriptSource | None,
) -> tuple[WorkOperation, SessionTurnExecutor]:
    """Freeze source handoffs before admission, without executing or reading.

    Product wrappers must be assembled around the returned standard executor;
    this function never inspects arbitrary wrapper chains or owns a runtime.
    """
    if source is None:
        return operation, executor
    if type(executor) is not SessionTurnExecutor or executor.session is not session:
        raise WorkTranscriptError(
            "source requires the standard executor for this Session"
        )
    if (
        operation.session_id != source.conversation_id
        or CONTRACT_KEY in operation.payload
    ):
        raise WorkTranscriptError("source session mismatch or reserved contract key")
    handoffs = _expected_handoffs(executor, operation, spec)
    return (
        replace(
            operation,
            payload={**operation.payload, CONTRACT_KEY: source.contract(handoffs)},
        ),
        replace(executor, transcript_source=source),
    )


class SessionWorkRuntime:
    """Session-scoped adapter over the canonical :class:`WorkRuntime`."""

    def __init__(
        self,
        *,
        session: SessionPromptPort,
        event_log: EventLogBackend,
        profile: SessionWorkProfile,
        project_event_facts: SessionEventFactProjector,
        session_id: SessionIdReader = lambda: "",
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        cancellation_timeout: float | None = 30.0,
        transcript_source: WorkTranscriptSource | None = None,
        recording_policy: WorkRecordingPolicy | None = None,
    ) -> None:
        self.session = session
        self.event_log = event_log
        self.profile = profile
        self._session_id = session_id
        self.transcript_source = transcript_source
        self._settling_runs: set[str] = set()
        self._execution_configuration = (clock, cancellation_timeout, transcript_source, recording_policy)
        self.recording_version = 1 if transcript_source is not None or recording_policy is not None else None
        self._resolver = _SessionExecutionResolver(
            session=session,
            profile=profile,
            project_event_facts=project_event_facts,
            before_accept=getattr(session, "before_work_accept", None),
        )
        self.work_runtime = WorkRuntime(
            resolver=self._resolver,
            event_log=event_log,
            clock=clock,
            cancellation_timeout=cancellation_timeout,
            recording_version=1
            if transcript_source is not None or recording_policy is not None
            else None,
            recording_policy=recording_policy,
        )
        self._project_event_facts = project_event_facts
        register = getattr(session, "bind_work_execution_backend", None)
        if callable(register):
            register(self, busy=lambda: bool(self._settling_runs or self.work_runtime.active_runs()), settle=self.settle)

    async def settle(self) -> None:
        """Settle this Session's original backend without suppressing failures.

        A cancelled Work projection alone does not establish domain quiescence.
        Retain unresolved run identities so the same cleanup can be retried.
        """
        pending = self._settling_runs
        pending.update(run.run_id for run in self.work_runtime.active_runs())
        for run_id in tuple(pending):
            await self.work_runtime.cancel(run_id)
            observation = self.work_runtime.get_cancellation(run_id)
            if observation.basis != "journal" or observation.status not in {"not_requested", "settled"}:
                raise RuntimeError("Session Work cancellation has not established domain settlement")
            pending.discard(run_id)

    def prepare_binding(
        self, operation_id: str, binding: WorkExecutionBinding, *,
        commit: Callable[[], None],
    ) -> None:
        """Use the original prepared slot and accept resolver for an integration."""
        self._resolver.prepare_binding(operation_id, binding, commit=commit)

    def require_compatible_configuration(
        self, *, session: SessionPromptPort, event_log: EventLogBackend,
        profile: SessionWorkProfile, clock: Callable[[], datetime],
        cancellation_timeout: float | None, transcript_source: WorkTranscriptSource | None,
        recording_policy: WorkRecordingPolicy | None,
    ) -> None:
        clock_config, timeout_config, source_config, policy_config = self._execution_configuration
        if (session is not self.session or event_log is not self.event_log or profile != self.profile
                or (clock_config, timeout_config, source_config) != (clock, cancellation_timeout, transcript_source)
                or recording_policy is not None and policy_config != recording_policy):
            raise ValueError("existing Session Work backend configuration differs")

    def discard_binding(self, operation_id: str) -> None:
        self._resolver.discard(operation_id)

    def require_goal_compatibility(self, *, require_unbounded_cancellation: bool = True) -> None:
        """Preserve the pre-refactor Goal cancellation and source contract.

        Keep the existing clock and original event authority. A backend-level
        source adapter rewrites operation/executor binding and cannot be silently
        combined with Goal's own explicit per-operation source handoff.
        """
        _, timeout, source, _ = self._execution_configuration
        if (require_unbounded_cancellation and timeout is not None) or source is not None:
            raise ValueError("existing Session Work backend is incompatible with Goal settlement or source")

    async def accept_operation(
        self,
        operation: WorkOperation,
        *,
        spec: WorkRunSpec | None = None,
        executor: SessionTurnExecutor | None = None,
    ) -> WorkRun:
        if operation.session_id is None:
            operation = WorkOperation(
                operation_id=operation.operation_id,
                kind=operation.kind,
                session_id=self._session_id(),
                domain=operation.domain,
                payload=operation.payload,
                source=operation.source,
            )
        if self.work_runtime.active_runs():
            raise SessionOperationInProgressError(
                "the active session already has a Work operation"
            )
        if self.transcript_source is not None:
            operation, executor = prepare_session_work_source(
                operation,
                spec=spec or WorkRunSpec(),
                session=self.session,
                executor=executor or self._executor(),
                source=self.transcript_source,
            )
        if executor is not None:
            self._resolver.prepare(operation.operation_id, executor)
        try:
            return await self.work_runtime.accept(operation, spec=spec)
        finally:
            self._resolver.discard(operation.operation_id)

    async def submit_turn(
        self,
        turn: SessionWorkTurn,
        *,
        session_id: str,
        operation_id: str | None = None,
        run_id: str | None = None,
    ) -> WorkRun:
        operation = turn.to_operation(
            profile=self.profile,
            session_id=session_id,
            operation_id=operation_id or f"op-{uuid4().hex}",
        )
        executor = self._executor(turn=turn)
        accepted = await self.accept_operation(
            operation,
            spec=turn.to_run_spec(profile=self.profile, run_id=run_id),
            executor=executor,
        )
        return await self.work_runtime.wait(accepted.run_id)

    async def submit_plan(
        self,
        turns: Sequence[SessionWorkTurn],
        *,
        session_id: str,
        operation_id: str | None = None,
        run_id: str | None = None,
        before_turn: SessionTurnHook | None = None,
        after_turn: SessionTurnHook | None = None,
    ) -> WorkRun:
        resolved_turns = tuple(turns)
        if not resolved_turns:
            raise ValueError("a session plan requires at least one turn")
        first = resolved_turns[0]
        if first.plan_id is None:
            raise ValueError("a session plan requires plan_id")
        if any(turn.plan_id != first.plan_id for turn in resolved_turns):
            raise ValueError("all session plan turns must share plan_id")
        operation = first.to_operation(
            profile=self.profile,
            session_id=session_id,
            operation_id=operation_id or f"op-{uuid4().hex}",
        )
        operation = WorkOperation(
            operation_id=operation.operation_id,
            kind=operation.kind,
            session_id=operation.session_id,
            domain=operation.domain,
            payload={**operation.payload, "step_count": len(resolved_turns)},
            source=operation.source,
        )
        executor = self._executor(
            turns=resolved_turns,
            before_turn=before_turn,
            after_turn=after_turn,
        )
        spec = build_session_work_plan_spec(
            resolved_turns, profile=self.profile, run_id=run_id
        )
        accepted = await self.accept_operation(
            operation,
            spec=spec,
            executor=executor,
        )
        return await self.work_runtime.wait(accepted.run_id)

    async def dispose(self) -> None:
        await self.work_runtime.dispose()

    def _executor(
        self,
        *,
        turn: SessionWorkTurn | None = None,
        turns: tuple[SessionWorkTurn, ...] = (),
        before_turn: SessionTurnHook | None = None,
        after_turn: SessionTurnHook | None = None,
    ) -> SessionTurnExecutor:
        return SessionTurnExecutor(
            session=self.session,
            profile=self.profile,
            project_event_facts=self._project_event_facts,
            turn=turn,
            turns=turns,
            before_turn=before_turn,
            after_turn=after_turn,
        )


async def submit_session_turn(
    session: SessionPromptPort,
    turn: SessionWorkTurn,
    *,
    session_id: str = "",
    work_runtime: (SessionWorkRuntime | Callable[[], SessionWorkRuntime] | None) = None,
) -> WorkRun | None:
    """Submit directly to a session or record the turn through Work."""

    if work_runtime is None:
        await _prompt_turn(session, turn)
        return None
    resolved_runtime = work_runtime() if callable(work_runtime) else work_runtime
    return await resolved_runtime.submit_turn(turn, session_id=session_id)


class _OpenPromptWork(Protocol):
    def __call__(
        self,
        *,
        session: SessionPromptPort,
        event_log: EventLogBackend,
        session_id: SessionIdReader,
    ) -> SessionWorkRuntime: ...


class _RecordedPromptSession(SessionPromptPort, Protocol):
    @property
    def session_id(self) -> str: ...


def build_cli_session_work(
    session: object,
    event_log: object,
    *,
    open_work: _OpenPromptWork,
) -> SessionWorkRuntime:
    """Bind the host's admitted Session and event log to their original Work profile."""
    recorded = cast(_RecordedPromptSession, session)
    return open_work(
        session=recorded,
        event_log=cast(EventLogBackend, event_log),
        session_id=lambda: recorded.session_id,
    )


class SessionWorkHostPort:
    """Bind generic host turn arguments to a session Work runtime."""

    def __init__(
        self,
        runtime: SessionWorkRuntime | Callable[[], SessionWorkRuntime],
    ) -> None:
        self._runtime_or_factory = runtime

    def _runtime(self) -> SessionWorkRuntime:
        runtime = self._runtime_or_factory
        return runtime() if callable(runtime) else runtime

    @classmethod
    def bind_prompt_recording(
        cls,
        session: SessionPromptPort,
        first_turn: SessionWorkTurn,
        *,
        session_id: SessionIdReader,
        event_log: EventLogBackend | None,
        work_runtime: SessionWorkRuntime | None,
        open_work: Callable[[EventLogBackend], SessionWorkRuntime],
    ) -> Callable[[str, int, int], Awaitable[None]]:
        """Select direct or recorded prompt submission before binding message turns."""
        runtime = None if event_log is None else work_runtime or partial(open_work, event_log)
        return cls.bind_prompt_messages(
            session, first_turn, session_id=session_id, work_runtime=runtime,
        )

    @classmethod
    def bind_prompt_plan(
        cls,
        *,
        session_id: SessionIdReader,
        work_runtime: SessionWorkRuntime | None,
        open_work: Callable[[], SessionWorkRuntime],
    ) -> Callable[
        [Sequence[object], SessionTurnHook, SessionTurnHook],
        Awaitable[None],
    ]:
        """Submit the complete fixed plan through one lazily selected Work owner."""
        port = cls(lambda: work_runtime or open_work())
        return partial(port.submit_plan, session_id=session_id)

    @classmethod
    async def run_prompt(
        cls,
        host: Callable[..., Awaitable[int]],
        *,
        session: SessionPromptPort,
        first_turn: SessionWorkTurn,
        follow_up_messages: Sequence[str],
        session_id: SessionIdReader | None = None,
        event_log: EventLogBackend | None,
        work_runtime: SessionWorkRuntime | None,
        open_work: _OpenPromptWork,
    ) -> int:
        """Let the existing host render prompts while Work owns their submission."""
        if session_id is None:
            session_id = partial(prompt_session_id, session)
        return await host(
            session=session,
            prompts=(first_turn.text, *follow_up_messages),
            submit=cls.bind_prompt_recording(
                session, first_turn, session_id=session_id,
                event_log=event_log, work_runtime=work_runtime,
                open_work=lambda log: open_work(
                    session=session, event_log=log, session_id=session_id,
                ),
            ),
        )

    @classmethod
    async def run_prompt_plan(
        cls,
        host: Callable[..., Awaitable[int]],
        *,
        session: SessionPromptPort,
        turns: Sequence[SessionWorkTurn],
        session_id: SessionIdReader | None = None,
        event_log: EventLogBackend,
        work_runtime: SessionWorkRuntime | None,
        open_work: _OpenPromptWork,
    ) -> int:
        """Send all prepared turns through one existing Work plan submission."""
        if session_id is None:
            session_id = partial(prompt_session_id, session)
        return await host(
            session=session,
            turns=turns,
            submit_plan=cls.bind_prompt_plan(
                session_id=session_id, work_runtime=work_runtime,
                open_work=lambda: open_work(
                    session=session, event_log=event_log, session_id=session_id,
                ),
            ),
            turn_text=lambda turn: require_session_work_turn(turn).text,
        )

    @staticmethod
    def bind_prompt_messages(
        session: SessionPromptPort,
        first_turn: SessionWorkTurn,
        *,
        session_id: SessionIdReader,
        work_runtime: SessionWorkRuntime | Callable[[], SessionWorkRuntime] | None,
    ) -> Callable[[str, int, int], Awaitable[None]]:
        """Keep first-turn attachments and Work metadata out of follow-up turns."""
        async def submit(text: str, turn_index: int, _turn_count: int) -> None:
            await submit_session_turn(
                session,
                first_turn.for_prompt_message(text, turn_index),
                session_id=session_id() if work_runtime is not None else "",
                work_runtime=work_runtime,
            )

        return submit

    async def submit_turn(
        self,
        text: str,
        *,
        session_id: str,
        images: list[object] | None,
        include_work_metadata: bool,
        method_id: str | None,
        plan_id: str | None,
        step_id: str | None,
        step_index: int | None,
        step_title: str | None,
        planned_constraint: Mapping[str, object] | None,
        audit_policy: Mapping[str, object] | None,
        plan_facts: Mapping[str, object] | None,
        step_facts: Mapping[str, object] | None,
    ) -> None:
        await self._runtime().submit_turn(
            SessionWorkTurn(
                text=text,
                images=images,
                method_id=method_id if include_work_metadata else None,
                plan_id=plan_id if include_work_metadata else None,
                step_id=step_id if include_work_metadata else None,
                step_index=step_index if include_work_metadata else None,
                step_title=step_title if include_work_metadata else None,
                planned_constraint=(
                    planned_constraint if include_work_metadata else None
                ),
                audit_policy=audit_policy if include_work_metadata else None,
                plan_facts=plan_facts if include_work_metadata else None,
                step_facts=step_facts if include_work_metadata else None,
            ),
            session_id=session_id,
        )

    async def submit_plan(
        self,
        turns: Sequence[object],
        before_turn: SessionTurnHook | None = None,
        after_turn: SessionTurnHook | None = None,
        *,
        session_id: str | SessionIdReader,
    ) -> None:
        runtime = self._runtime()
        prepared = tuple(require_session_work_turn(turn) for turn in turns)
        resolved_id = session_id() if callable(session_id) else session_id
        await runtime.submit_plan(
            prepared,
            session_id=resolved_id,
            before_turn=before_turn,
            after_turn=after_turn,
        )


class SessionWorkPromptCommands:
    """Bind plain prompt rendering to the original direct and recorded Work routes."""

    _build_renderer: ClassVar[Callable[[TextIO, TextIO], object]]
    _prepare_session: ClassVar[Callable[[object], Awaitable[object]]]
    _open_work: ClassVar[_OpenPromptWork]
    _plain_prompt: ClassVar[Callable[..., Awaitable[int]]]
    _plain_prompt_plan: ClassVar[Callable[..., Awaitable[int]]]

    @classmethod
    def _bind_host(
        cls, host: Callable[..., Awaitable[int]], *,
        runtime: object, session: object, stdout: TextIO, stderr: TextIO,
        verbose: bool, dispose: bool,
    ) -> Callable[..., Awaitable[int]]:
        return partial(
            host,
            runtime=runtime, renderer=cls._build_renderer(stdout, stderr),
            prepare=partial(cls._prepare_session, session),
            stderr=stderr, verbose=verbose, dispose=dispose,
        )

    @classmethod
    async def run_prompt_command(
        cls,
        *,
        runtime: Any,
        session: Any,
        prompt: str,
        stdout: TextIO,
        stderr: TextIO,
        images: list[object] | None = None,
        follow_up_messages: Sequence[str] = (),
        verbose: bool = False,
        work_event_log: EventLogBackend | None = None,
        work_runtime: SessionWorkRuntime | None = None,
        method_id: str | None = None,
        plan_id: str | None = None,
        step_id: str | None = None,
        step_index: int | None = None,
        step_title: str | None = None,
        planned_constraint: Mapping[str, object] | None = None,
        audit_policy: Mapping[str, object] | None = None,
        plan_facts: Mapping[str, object] | None = None,
        step_facts: Mapping[str, object] | None = None,
        dispose: bool = True,
    ) -> int:
        """Run one prompt with the selected renderer and Work recording policy."""
        host = cls._bind_host(
            cls._plain_prompt, runtime=runtime, session=session,
            stdout=stdout, stderr=stderr, verbose=verbose, dispose=dispose,
        )
        first_turn = SessionWorkTurn(
            text=prompt,
            images=images,
            method_id=method_id,
            plan_id=plan_id,
            step_id=step_id,
            step_index=step_index,
            step_title=step_title,
            planned_constraint=planned_constraint,
            audit_policy=audit_policy,
            plan_facts=plan_facts,
            step_facts=step_facts,
        )
        return await SessionWorkHostPort.run_prompt(
            host, session=session, first_turn=first_turn, follow_up_messages=follow_up_messages,
            event_log=work_event_log, work_runtime=work_runtime, open_work=cls._open_work,
        )

    @classmethod
    async def run_prompt_plan_command(
        cls,
        *,
        runtime: Any,
        session: Any,
        turns: Sequence[SessionWorkTurn],
        stdout: TextIO,
        stderr: TextIO,
        work_event_log: EventLogBackend,
        work_runtime: SessionWorkRuntime | None = None,
        verbose: bool = False,
        dispose: bool = True,
    ) -> int:
        """Render the prepared plan while Work retains the plan submission."""
        host = cls._bind_host(
            cls._plain_prompt_plan, runtime=runtime, session=session,
            stdout=stdout, stderr=stderr, verbose=verbose, dispose=dispose,
        )
        return await SessionWorkHostPort.run_prompt_plan(
            host, session=session, turns=turns,
            event_log=work_event_log, work_runtime=work_runtime, open_work=cls._open_work,
        )


def project_prepared_session_work_turns(
    prepared_turns: Sequence[PreparedSessionWorkTurn],
    *,
    images: Sequence[object] | None,
    follow_up_messages: tuple[str, ...],
) -> tuple[SessionWorkTurn, ...]:
    """Project prepared domain turns into the canonical session Work shape."""

    resolved_turns = tuple(prepared_turns)
    return tuple(
        SessionWorkTurn(
            text=turn.prepared_prompt,
            images=images if index == 0 else None,
            method_id=turn.method_id,
            plan_id=turn.plan_id,
            step_id=turn.step_id,
            step_index=turn.step_index,
            step_title=turn.step_title,
            planned_constraint=_prepared_turn_metadata(
                turn,
                "planned_constraint",
            ),
            audit_policy=_prepared_turn_metadata(turn, "audit_policy"),
            plan_facts=_prepared_turn_metadata(turn, "plan_facts"),
            step_facts=_prepared_turn_metadata(turn, "step_facts"),
            follow_up_messages=(
                follow_up_messages if index == len(resolved_turns) - 1 else ()
            ),
        )
        for index, turn in enumerate(resolved_turns)
    )


def require_session_work_turn(value: object) -> SessionWorkTurn:
    """Require the canonical turn shape at an untyped Product boundary."""

    if not isinstance(value, SessionWorkTurn):
        raise TypeError("planned execution requires SessionWorkTurn values")
    return value


def _prepared_turn_metadata(
    turn: PreparedSessionWorkTurn,
    key: str,
) -> Mapping[str, object] | None:
    value = turn.metadata.get(key)
    if isinstance(value, Mapping) and value:
        return dict(value)
    return None


async def _prompt_turn(
    session: SessionPromptPort,
    turn: SessionWorkTurn,
) -> None:
    if turn.streaming_behavior is not None or turn.source is not None:
        if turn.images is None:
            await session.prompt(
                turn.text,
                streaming_behavior=turn.streaming_behavior,
                source=turn.source,
            )
        else:
            await session.prompt(
                turn.text,
                images=turn.images,
                streaming_behavior=turn.streaming_behavior,
                source=turn.source,
            )
    elif turn.images is not None:
        await session.prompt(turn.text, images=turn.images)
    else:
        await session.prompt(turn.text)


async def _call_turn_hook(
    hook: SessionTurnHook | None,
    turn: SessionWorkTurn,
    turn_index: int,
    turn_count: int,
) -> None:
    if hook is None:
        return
    result = hook(turn, turn_index, turn_count)
    if inspect.isawaitable(result):
        await result


__all__ = [
    "PreparedSessionWorkTurn",
    "RuntimeEventListener",
    "SessionEventFactProjector",
    "SessionIdReader",
    "SessionOperationInProgressError",
    "SessionPromptPort",
    "SessionTurnExecutor",
    "SessionTurnHook",
    "SessionWorkHostPort",
    "SessionWorkProfile",
    "SessionWorkRuntime",
    "SessionWorkTurn",
    "build_session_work_plan_spec",
    "project_prepared_session_work_turns",
    "require_session_work_turn",
    "submit_session_turn",
    "prepare_session_work_source",
]


def _expected_handoffs(
    executor: SessionTurnExecutor, operation: WorkOperation, spec: WorkRunSpec
) -> list[dict[str, object]]:
    if executor.turns:
        if (
            executor.turn is not None
            or len(executor.turns) != len(spec.steps)
            or any(
                t.step_id != step.step_id for t, step in zip(executor.turns, spec.steps)
            )
        ):
            raise WorkTranscriptError("prepared source turns differ from Work steps")
        turns = executor.turns
    else:
        if spec.steps:
            raise WorkTranscriptError(
                "source plan requires explicit turns for every step"
            )
        if executor.turn is None and operation.payload.get("follow_up_count", 0) != 0:
            raise WorkTranscriptError(
                "raw source operation cannot infer follow-up prompts"
            )
        turns = (
            executor.turn
            or SessionWorkTurn(text=str(operation.payload.get("text", ""))),
        )
    return [
        dict(
            handoff_id=f"{index}:{prompt}",
            step_index=index if spec.steps else None,
            step_id=spec.steps[index].step_id if spec.steps else spec.step_id,
            prompt_index=prompt,
        )
        for index, turn in enumerate(turns)
        for prompt in range(1 + len(turn.follow_up_messages))
    ]


class _RetainedSessionPlan:
    """One invocation's original submission Task and recording settlement program."""

    session: SessionControlPort
    runtime: SessionWorkRuntime
    execution_id: str
    cancel_requested: Callable[[], bool]
    cancelled: bool
    not_submitted: bool
    submit_started: bool
    recording_unavailable: bool
    task: asyncio.Task[WorkRun] | None

    def checkpoint(self) -> None:
        if self.cancelled or self.cancel_requested():
            raise asyncio.CancelledError

    def before_turn(self, turn: SessionWorkTurn, index: int, count: int) -> None:
        self.checkpoint()

    async def _submit(self, turns: tuple[SessionWorkTurn, ...]) -> WorkRun:
        self.checkpoint()
        self.submit_started = True
        return await self.runtime.submit_plan(
            turns,
            session_id=self.session.session_id,
            operation_id=self.execution_id,
            before_turn=self.before_turn,
        )

    async def _run_plan(
        self,
        turns: tuple[SessionWorkTurn, ...],
        result: Callable[
            [Literal["completed", "failed", "recording_unavailable"]], _PlanResult
        ],
    ) -> _PlanResult:
        operation = self._submit(turns)
        try:
            self.task = asyncio.create_task(operation)
        except BaseException:
            operation.close()
            self.not_submitted = True
            raise
        try:
            run = await asyncio.shield(self.task)
            record = self.runtime.work_runtime.get_recording(run.run_id)
            if run.status == record.run.status == "completed":
                return result("completed")
            return result("failed")
        except asyncio.CancelledError:
            self.cancelled = True
            if not self.task.done():
                self.task.cancel()
            raise
        except WorkRecordingUnavailable:
            self.recording_unavailable = True
            return result("recording_unavailable")
        except Exception:
            self._check_recording()
            return result("failed")

    def _check_recording(self) -> None:
        if not self.submit_started:
            return
        try:
            run = self.runtime.work_runtime.get_run_for_operation(self.execution_id)
            if run is None:
                self.recording_unavailable = True
            else:
                self.runtime.work_runtime.get_recording(run.run_id)
        except Exception:
            self.recording_unavailable = True

    async def _settle_plan(self) -> None:
        task = self.task
        if task is not None:
            if await _join_for_execution_settlement(task):
                self.cancelled = True
            if not self.submit_started:
                self.not_submitted = True
            run = self.runtime.work_runtime.get_run_for_operation(self.execution_id)
            if run is not None:
                # A failed terminal append may leave a completed-looking run
                # active. The runtime's ownership view, not that text, decides.
                if any(
                    active.run_id == run.run_id
                    for active in self.runtime.work_runtime.active_runs()
                ):
                    try:
                        await self.runtime.work_runtime.cancel(run.run_id)
                    except Exception:
                        self._check_recording()
                        if not self.recording_unavailable:
                            raise
                try:
                    await self.runtime.work_runtime.wait(run.run_id)
                except asyncio.CancelledError:
                    self.cancelled = True
                except Exception:
                    # Work.wait has joined its retained executor before raising
                    # the recorded business/cancellation result.
                    pass
            self._check_recording()
