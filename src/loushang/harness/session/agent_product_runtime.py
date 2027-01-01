"""Standard Agent lifecycle bindings for the Product session runtime."""

from __future__ import annotations

import asyncio
import inspect
from collections.abc import Awaitable, Callable, Coroutine, Iterator, Mapping, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field, replace
from datetime import datetime
from functools import partial
from hashlib import sha256
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    Any,
    ClassVar,
    Generic,
    Protocol,
    TypedDict,
    TypeVar,
    cast,
)
from weakref import ref

from loushang.foundation.json import JSONValue
from loushang.harness.approval import InteractiveApprovalResolver
from loushang.harness.diagnostics.service import DiagnosticsService
from loushang.harness.diagnostics.types import DiagnosticPhase
from loushang.harness.extensions.context import (
    SessionActionDecision,
    SessionBeforeForkEvent,
    SessionBeforeSwitchEvent,
    SessionShutdownEvent,
    SessionStartEvent,
)
from loushang.harness.journal._owned_io import settled_io
from loushang.harness.resume_effects import _ResumeEffectOwnerFields
from loushang.harness.runtime import FileCopy, VerifiedFileCopy, copy_file_exclusive
from loushang.harness.runtime.session_operations import SessionOperationResult
from loushang.harness.session._coding_resume_history import (
    MAX_CODING_RESUME_HISTORY_BYTES,
    CodingResumeHistoryPreview,
    CodingResumeRecentPage,
    read_coding_resume_recent_page,
    read_coding_resume_snapshot,
)
from loushang.harness.session.composition import SessionExtensionCompositionPort
from loushang.harness.session.diagnostics import (
    SessionDiagnosticScope,
    SessionDiagnosticsRuntime,
)
from loushang.harness.session.lifecycle import (
    ForkProfile,
    ForkSelection,
    MissingSessionCwdError,
    PreparedSessionLifecycleOperation,
    SessionLifecycleDecision,
    SessionLifecycleHooks,
    SessionLifecycleTransition,
)
from loushang.harness.session.model_selection import get_session_model_selection
from loushang.harness.session.product_runtime import (
    ProductSessionRuntime,
    ProductSessionRuntimePorts,
    dispose_session_only,
    emit_session_shutdown,
    invoke_session_factory,
    resolve_agent_transcript_fork_target,
    resolve_existing_cwd,
    session_file_from_session,
    session_id_from_session,
)
from loushang.harness.session.transcript_lifecycle import (
    ProductTranscriptSessionBinding,
    ResolvedDiscoveredSessionFile,
)
from loushang.harness.transcript import ProductTranscriptSession
from loushang.harness.transcript.session_catalog import (
    read_transcript_history_or_recent,
    session_file_authority_fingerprint,
)

if TYPE_CHECKING:
    from loushang.agent.types import ThinkingLevel
    from loushang.ai.model import Model, ModelSelection
    from loushang.ai.types import ImagePart
    from loushang.harness.config.agent import SettingsManager
    from loushang.harness.policy import PolicyEvaluator
    from loushang.harness.resources.loader import ResourceLoader
    from loushang.harness.runtime import ResolvedRuntimeProfile, RuntimeProfileBinding
    from loushang.harness.session._resume.admission import (
        _ActivationSourcePlan,
        _DisplayedResumeHistory,
    )
    from loushang.harness.session._resume_continuation import (
        ResumeContinuationCleanupFailure,
        _ActivationOwnerRef,
        _PublishedResumeInput,
        _RecordedActivationPlan,
        _ResumeCleanupSession,
        _ResumeContinuationSession,
    )
    from loushang.harness.session.bootstrap_services import BootstrapServices
    from loushang.harness.session.bootstrap_utils import NoToolsMode
    from loushang.harness.transcript._coding_resume_attempt import (
        CodingActivationAttemptV1,
    )
    from loushang.harness.transcript._coding_resume_input_lookup import (
        CodingResumeInputLookupQueryV1,
    )
    from loushang.harness.transcript._resume_continuation import (
        _ResumeIntentRead,
        _ResumePlanRead,
    )
    from loushang.harness.transcript.session_factory import (
        AgentTranscriptSessionFactory,
    )


SessionT = TypeVar("SessionT")
TranscriptT = TypeVar("TranscriptT", bound=ProductTranscriptSession)


class _SessionHistoryPreview(Protocol):
    @property
    def source_fingerprint(self) -> str: ...


HistoryPreviewT = TypeVar("HistoryPreviewT", bound=_SessionHistoryPreview)
_HistoryPreviewCo = TypeVar("_HistoryPreviewCo", bound=_SessionHistoryPreview, covariant=True)


class _ResumeSnapshotReader(Protocol[_HistoryPreviewCo]):
    def __call__(
        self, path: Path, *, max_bytes: int, selected_leaf_id: str | None,
        expected_source_fingerprint: str,
    ) -> _HistoryPreviewCo: ...


class _ResumeRecentPageReader(Protocol[_HistoryPreviewCo]):
    def __call__(self, path: Path, *, segment_bytes: int) -> _HistoryPreviewCo: ...


PlanningT = TypeVar("PlanningT")
_PlanningHistoryT = TypeVar("_PlanningHistoryT")
_PlanningCompositionT = TypeVar("_PlanningCompositionT")
_PlanningInputT = TypeVar("_PlanningInputT")
_PlanningInputCo = TypeVar("_PlanningInputCo", covariant=True)
_PlanningResultT = TypeVar("_PlanningResultT")
_PlanningPolicyT = TypeVar("_PlanningPolicyT")
_EmbeddedAttemptT = TypeVar("_EmbeddedAttemptT", bound="_ResumeIntentRead")
_EmbeddedPlanT = TypeVar("_EmbeddedPlanT", bound="_RecordedActivationPlan")
_DetachedPlanT = TypeVar("_DetachedPlanT", bound="_ResumePlanRead")
class _EmbeddedResumeContinuationOptions(TypedDict):
    session_file: str | Path
    text: str
    services: BootstrapServices
    model: Model | ModelSelection | None
    thinking_level: ThinkingLevel | None
    no_tools: NoToolsMode | bool | None
    tool_policy_evaluator: PolicyEvaluator
    observe_input_identity: Callable[[CodingResumeInputLookupQueryV1], None]



@dataclass(frozen=True, slots=True)
class _PreparedAgentProductResume(Generic[SessionT]):
    """The original runtime's retained delivery and already published input."""

    _root: AgentProductSessionRuntime[SessionT, Any]
    _operation: PreparedSessionLifecycleOperation[SessionT, str]
    continuation: _PublishedResumeInput[_ResumeContinuationSession[Any]]

    @property
    def session(self) -> SessionT:
        return cast(SessionT, self.continuation.session)

    @property
    def consumed(self) -> bool:
        return self._operation.consumed

    async def consume(self) -> SessionOperationResult[SessionT, str | None]:
        return await self._root._consume_resume_preparation(self)

    async def abort(self) -> None:
        await self._root._abort_resume_preparation(self)

    async def run_first_input(self) -> None:
        """Run the committed input after original lifecycle delivery, once."""
        await self._root._run_resume_first_input(self)


@dataclass(frozen=True, slots=True)
class _SessionPlanningConfiguration(Generic[_PlanningHistoryT, _PlanningCompositionT, PlanningT]):
    """Apply one source and budget to either planning priority."""

    current_composition: _PlanningCompositionT
    workspace_root: Path
    resource_loader: ResourceLoader
    subject_digest: Callable[[], str]
    policy_digest: Callable[[], str]
    max_work_units: int = 200
    time_budget_seconds: float = 5.0
    resource_plan: Callable[..., Coroutine[Any, Any, PlanningT]] = field(kw_only=True, repr=False)

    def plan(
        self, operation: Callable[..., _PlanningResultT], history: _PlanningHistoryT,
    ) -> _PlanningResultT:
        return operation(
            history, self.current_composition,
            workspace_root=self.workspace_root,
            resource_loader=self.resource_loader,
            subject_digest=self.subject_digest(),
            policy_digest=self.policy_digest(),
            max_work_units=self.max_work_units,
            time_budget_seconds=self.time_budget_seconds,
        )

    async def foreground(self, history: _PlanningHistoryT) -> PlanningT:
        return await self.plan(partial(self.resource_plan, priority="foreground"), history)


def _resume_planning_budget_error(work_units: int, time_seconds: float) -> str | None:
    if type(work_units) is not int or work_units < 1:
        return "invalid Resume planning work budget"
    if type(time_seconds) not in {int, float} or not 0 < time_seconds <= 60:
        return "invalid Resume planning time budget"
    return None


_PlanningSlotHistory = TypeVar("_PlanningSlotHistory", contravariant=True)
_PlanningSlotResult = TypeVar("_PlanningSlotResult")
_PlanningSlotInput = TypeVar("_PlanningSlotInput")


class _PlanningSlotOwner(Protocol[_PlanningSlotHistory, _PlanningSlotResult, _PlanningSlotInput]):
    @property
    def build(self) -> Callable[..., _ResumePlanRead]: ...

    @property
    def plan_async(self) -> Callable[..., Coroutine[Any, Any, _PlanningSlotResult]]: ...

    def domain_inputs(self, *, policy_digest: str, subject_digest: str) -> tuple[_PlanningSlotInput, ...]: ...

    def require_current_plan(
        self, plan: _PlanningSlotResult, history: _PlanningSlotHistory,
        current: Sequence[_PlanningSlotInput], /,
    ) -> None: ...


class _SessionPlanningSlot(
    Generic[PlanningT, _PlanningHistoryT, _PlanningCompositionT, _PlanningInputT]
):
    """Own one Session waiter reference and a completed data-only result."""

    _error_prefix: ClassVar[str]
    _stale_plan: ClassVar[type[Exception]]

    _planner: _PlanningSlotOwner[_PlanningHistoryT, PlanningT, _PlanningInputT]

    def __init__(self) -> None:
        self._loop: asyncio.AbstractEventLoop | None = None
        self._task: asyncio.Task[PlanningT] | None = None
        self._key: tuple[object, ...] | None = None
        self._plan: PlanningT | None = None
        self._closed = False
        self._transition = asyncio.Lock()

    def _on_loop(self) -> None:
        loop = asyncio.get_running_loop()
        if self._loop is None:
            self._loop = loop
        elif self._loop is not loop:
            raise RuntimeError(f"{self._error_prefix}_loop_changed")

    async def start(
        self,
        history: _PlanningHistoryT,
        current_composition: _PlanningCompositionT,
        *,
        workspace_root: Path,
        resource_loader: ResourceLoader,
        subject_digest: str,
        policy_digest: str,
        max_work_units: int,
        time_budget_seconds: float,
    ) -> None:
        """Start bounded background work through the original Resource owner."""
        self._on_loop()
        if self._closed:
            raise RuntimeError(f"{self._error_prefix}_closed")
        baseline = self._planner.build(
            history,
            current_composition,
            workspace_root=workspace_root,
            owner_inputs=self._planner.domain_inputs(
                policy_digest=policy_digest, subject_digest=subject_digest
            ),
        )
        budget_error = _resume_planning_budget_error(max_work_units, time_budget_seconds)
        if budget_error is not None:
            raise ValueError(budget_error)
        from loushang.harness.resources.loader import ResourceLoader

        if not isinstance(resource_loader, ResourceLoader):
            raise TypeError("Resume planning requires the original ResourceLoader")
        await self._start_work(
            (baseline.plan_id, ref(resource_loader), max_work_units, time_budget_seconds),
            lambda: self._planner.plan_async(
                history,
                current_composition,
                workspace_root=workspace_root,
                resource_loader=resource_loader,
                subject_digest=subject_digest,
                policy_digest=policy_digest,
                max_work_units=max_work_units,
                time_budget_seconds=time_budget_seconds,
                priority="background",
            ),
        )

    def current(
        self, history: _PlanningHistoryT, *,
        current_owner_inputs: Sequence[_PlanningInputT],
    ) -> PlanningT | None:
        """Discard stale cache entries after their original owner rechecks."""
        self._on_loop()
        if self._closed:
            return None
        plan = self._plan
        if plan is None:
            return None
        try:
            self._planner.require_current_plan(plan, history, current_owner_inputs)
        except self._stale_plan:
            self._plan = None
            self._key = None
            return None
        return plan

    def promote(self, history: _PlanningHistoryT, fresh: PlanningT) -> PlanningT:
        """Reuse a background result only against the foreground owner's inputs."""
        inputs = cast("_PlanWithOwnerInputs[_PlanningInputT]", fresh).owner_inputs
        cached = self.current(history, current_owner_inputs=inputs)
        return fresh if cached is None else cached

    async def _start_work(
        self,
        key: tuple[object, ...],
        work_factory: Callable[[], Coroutine[Any, Any, PlanningT]],
    ) -> None:
        async with self._transition:
            if self._closed:
                raise RuntimeError(f"{self._error_prefix}_closed")
            if key == self._key and (self._task is not None or self._plan is not None):
                return
            await self._discard_reference()
            self._key = key
            work = work_factory()
            try:
                task = asyncio.create_task(work)
            except BaseException:
                work.close()
                raise
            self._task = task

            def complete(done: asyncio.Task[PlanningT]) -> None:
                if done.cancelled():
                    result = None
                else:
                    # Observe errors without a foreground waiter.
                    error = done.exception()
                    result = done.result() if error is None else None
                if self._task is done:
                    self._task = None
                    if not self._closed and self._key == key:
                        self._plan = result

            task.add_done_callback(complete)

    async def discard(self) -> None:
        """Drop cached data and settle this slot's Resource waiter reference."""

        self._on_loop()
        async with self._transition:
            await self._discard_reference()

    async def _discard_reference(self) -> None:
        self._plan = None
        self._key = None
        task = self._task
        if task is None:
            return
        task.cancel()
        cancellation = None
        while not task.done():
            try:
                await asyncio.shield(task)
            except asyncio.CancelledError as error:
                caller = asyncio.current_task()
                if caller is not None and caller.cancelling():
                    cancellation = error
            except Exception:
                break
        if self._task is task:
            self._task = None
        if cancellation is not None:
            raise cancellation

    async def close(self) -> None:
        if self._closed and self._task is None:
            return
        if self._loop is None:
            self._closed = True
            return
        self._on_loop()
        async with self._transition:
            self._closed = True
            await self._discard_reference()


class _PlanWithOwnerInputs(Protocol[_PlanningInputCo]):
    @property
    def owner_inputs(self) -> Sequence[_PlanningInputCo]: ...


@dataclass(slots=True)
class DetachedResumePlanning(
    Generic[_DetachedPlanT, _PlanningHistoryT, _PlanningCompositionT, _PlanningInputT, _PlanningPolicyT],
):
    """Own the disposable planning reference for a detached Session."""

    slot_factory: Callable[
        [], _SessionPlanningSlot[_DetachedPlanT, _PlanningHistoryT, _PlanningCompositionT, _PlanningInputT]
    ]
    require_source: Callable[[], None]
    read_history: Callable[[], _PlanningHistoryT]
    read_policy: Callable[[], _PlanningPolicyT]
    configuration: Callable[
        [_PlanningPolicyT, _PlanningHistoryT], _SessionPlanningConfiguration[_PlanningHistoryT, _PlanningCompositionT, _DetachedPlanT]
    ]
    recovery_error: Callable[[str], RuntimeError]
    _slot: _SessionPlanningSlot[
        _DetachedPlanT, _PlanningHistoryT, _PlanningCompositionT, _PlanningInputT
    ] | None = field(default=None, init=False, repr=False)

    async def start(
        self,
        *,
        project_cwd: Callable[[], Path | None],
        load_workspace_models: Callable[[Path], None],
    ) -> None:
        self.require_source()
        workspace = project_cwd()
        if workspace is not None:
            await settled_io(load_workspace_models, workspace)
        self.require_source()
        policy = self.read_policy()
        if self._slot is None:
            self._slot = self.slot_factory()
        history = self.read_history()
        await self.configuration(policy, history).plan(self._slot.start, history)

    async def current(self) -> _DetachedPlanT:
        from loushang.harness.session._resume.admission import (
            require_first_resume_input_plan,
        )

        self.require_source()
        policy = self.read_policy()
        history = self.read_history()
        plan = await self.configuration(policy, history).foreground(history)
        slot = self._slot
        if slot is not None:
            plan = slot.promote(self.read_history(), plan)
            await slot.close()
            self._slot = None
        require_first_resume_input_plan(plan, recovery_error=self.recovery_error)
        return plan

    async def close(self) -> None:
        if self._slot is not None:
            await self._slot.close()


class _ConfiguredSessionResumePlanning(
    Generic[PlanningT, _PlanningHistoryT, _PlanningCompositionT, _PlanningInputT]
):
    """Bind the Root's planning inputs and promote its Resource-owned work."""

    _resume_view_label: ClassVar[str]
    _resume_planning: _SessionPlanningSlot[
        PlanningT, _PlanningHistoryT, _PlanningCompositionT, _PlanningInputT
    ]
    _resume_planning_configuration: Callable[
        ..., _SessionPlanningConfiguration[_PlanningHistoryT, _PlanningCompositionT, PlanningT]
    ]
    _configured_resume_planning: _SessionPlanningConfiguration[
        _PlanningHistoryT, _PlanningCompositionT, PlanningT
    ] | None

    if TYPE_CHECKING:
        def _bind_embedded_resume_approval_owner(self, owner: InteractiveApprovalResolver) -> None: ...
        def _current_embedded_resume_subject_digest(self) -> str: ...

    def _configure_cli_embedded_resume(
        self,
        *,
        approval_owner: InteractiveApprovalResolver,
        policy_evaluator: object,
        workspace: Path,
        current_composition: _PlanningCompositionT,
        read_resource_loader: Callable[[], ResourceLoader],
    ) -> None:
        """Hold the original Root approval and bind planning when Policy provides a digest."""
        self._bind_embedded_resume_approval_owner(approval_owner)
        policy_digest = getattr(policy_evaluator, "configuration_fingerprint", None)
        if callable(policy_digest):
            self.configure_resume_planning(
                current_composition=current_composition,
                workspace_root=workspace.resolve(strict=True),
                resource_loader=read_resource_loader(),
                subject_digest=self._current_embedded_resume_subject_digest,
                policy_digest=policy_digest,
            )

    _resume_planning_slot_type: type[_SessionPlanningSlot[
        PlanningT, _PlanningHistoryT, _PlanningCompositionT, _PlanningInputT
    ]]

    def _start_application_resume_planning(self) -> None:
        self._resume_planning = self._resume_planning_slot_type()
        self._configured_resume_planning = None

    @property
    def _resume_planning_composition_type(self) -> type[_PlanningCompositionT]:
        raise NotImplementedError

    def _resume_planning_available(self) -> bool:
        raise NotImplementedError

    async def start_resume_planning(
        self, history: _PlanningHistoryT, current_composition: _PlanningCompositionT,
        *, workspace_root: Path, resource_loader: ResourceLoader, subject_digest: str,
        policy_digest: str, max_work_units: int, time_budget_seconds: float,
    ) -> None:
        """Plan during history display without selecting a writable Session."""

        if not self._resume_planning_available():
            raise RuntimeError(f"{self._resume_planning._error_prefix}_unavailable")
        await self._resume_planning.start(
            history, current_composition, workspace_root=workspace_root,
            resource_loader=resource_loader, subject_digest=subject_digest,
            policy_digest=policy_digest, max_work_units=max_work_units,
            time_budget_seconds=time_budget_seconds,
        )

    def configure_resume_planning(
        self, *, current_composition: _PlanningCompositionT,
        workspace_root: Path, resource_loader: ResourceLoader,
        subject_digest: Callable[[], str], policy_digest: Callable[[], str],
        max_work_units: int = 200, time_budget_seconds: float = 5.0,
    ) -> None:
        """Bind data-only planning inputs retained by the existing Root owners."""

        from loushang.harness.resources.loader import ResourceLoader

        if (
            not self._resume_planning_available()
            or not isinstance(current_composition, self._resume_planning_composition_type)
            or not isinstance(resource_loader, ResourceLoader)
            or not isinstance(workspace_root, Path) or not workspace_root.is_absolute()
            or not callable(subject_digest) or not callable(policy_digest)
            or _resume_planning_budget_error(max_work_units, time_budget_seconds) is not None
        ):
            raise ValueError(f"{self._resume_view_label} planning configuration is invalid")
        if self._configured_resume_planning is not None:
            raise RuntimeError(f"{self._resume_planning._error_prefix}_already_configured")
        self._configured_resume_planning = self._resume_planning_configuration(
            current_composition=current_composition,
            workspace_root=workspace_root,
            resource_loader=resource_loader,
            subject_digest=subject_digest,
            policy_digest=policy_digest,
            max_work_units=max_work_units,
            time_budget_seconds=time_budget_seconds,
        )

    async def start_configured_resume_planning(
        self, history: _PlanningHistoryT,
    ) -> bool:
        """Start the configured pure Plan while a history preview is visible."""

        configured = self._configured_resume_planning
        if configured is None:
            return False
        await configured.plan(self.start_resume_planning, history)
        return True

    async def prepare_configured_resume_plan(
        self, history: _PlanningHistoryT,
    ) -> PlanningT:
        """Promote current planning work and return one freshly checked Plan.

        A completed background Plan is reused only after the original Resource,
        subject and Policy inputs have been observed again. If those inputs or
        the selected history changed, the fresh foreground Plan is returned.
        Matching in-flight Resource work is promoted by its original owner.
        """

        configured = self._configured_resume_planning
        if configured is None or not self._resume_planning_available():
            raise RuntimeError(f"{self._resume_planning._error_prefix}_unavailable")
        fresh = await configured.foreground(history)
        if self._resume_planning_available():
            return self._resume_planning.promote(history, fresh)
        return fresh

    def current_resume_plan(
        self, history: _PlanningHistoryT, *,
        current_owner_inputs: Sequence[_PlanningInputT],
    ) -> PlanningT | None:
        """Observe a completed pure Plan with fresh original-owner inputs."""

        if not self._resume_planning_available():
            return None
        return self._resume_planning.current(history, current_owner_inputs=current_owner_inputs)

async def _inherit_new_session_reasoning(session: object, previous: object) -> None:
    level = getattr(previous, "thinking_level", object())
    if level == getattr(session, "thinking_level", object()):
        return
    available = getattr(session, "get_available_thinking_levels", None)
    setter = getattr(session, "set_thinking_level", None)
    if not callable(available) or not callable(setter):
        return
    if level is None:
        # A model/provider default belongs to its model route. In particular, a
        # reset on a different model should preserve the new session's startup level.
        previous_model = await get_session_model_selection(previous)
        if previous_model is None or previous_model != await get_session_model_selection(session):
            return
    elif not isinstance(level, str) or level not in available():
        return
    await setter(level)


def build_agent_session_lifecycle_hooks(
    *,
    runtime_host: object,
    record_shutdown_failure: Callable[[object, SessionShutdownEvent, Exception], None],
) -> SessionLifecycleHooks[object, str]:
    """Bind standard Agent-session effects to the shared lifecycle runtime."""

    async def before_transition(
        current: object | None,
        transition: SessionLifecycleTransition,
    ) -> SessionLifecycleDecision | None:
        if (
            current is None
            or transition.metadata.get("emit_before_transition", True) is False
        ):
            return None
        runner = _session_extension_runner(current)
        if runner is None:
            return None
        manager = getattr(current, "session_manager")
        decision: SessionActionDecision | None
        if transition.reason == "fork":
            entry_id = transition.fork_entry_id
            position = transition.fork_position
            if entry_id is None or position is None:
                raise ValueError("Fork transitions require entry_id and position")
            decision = await runner.before_session_fork(
                SessionBeforeForkEvent(
                    entry_id=entry_id,
                    cwd=manager.get_cwd(),
                    position=position,
                )
            )
        else:
            decision = await runner.before_session_switch(
                SessionBeforeSwitchEvent(
                    reason=transition.reason,
                    cwd=transition.cwd or manager.get_cwd(),
                    target_session_file=transition.target_session_ref,
                )
            )
        _sync_session_extension_diagnostics(current)
        return SessionLifecycleDecision(
            cancelled=decision is not None and decision.cancel
        )

    async def prepare_session(
        session: object,
        previous: object | None,
        transition: SessionLifecycleTransition,
    ) -> None:
        stage_approvals = getattr(session, "_stage_session_approvals", None)
        if callable(stage_approvals):
            stage_approvals()
        _bind_session_runtime_host(session, runtime_host)
        prepare_model_calls = getattr(session, "prepare_model_call_runtime", None)
        if callable(prepare_model_calls):
            await prepare_model_calls()
        if previous is not None and transition.reason == "new":
            await _inherit_new_session_reasoning(session, previous)

    async def activate_session(
        session: object,
        previous: object | None,
        transition: SessionLifecycleTransition,
    ) -> None:
        _open_session_approvals(session)
        if transition.metadata.get("activate_extensions", True) is False:
            return
        starter = getattr(session, "start_extension_runtime", None)
        if callable(starter):
            reason = (
                "startup"
                if previous is None and transition.reason == "new"
                else transition.reason
            )
            await starter(reason=reason)

    async def before_release(
        session: object,
        target_session: object | None,
        transition: SessionLifecycleTransition,
    ) -> None:
        release_execution = getattr(session, "prepare_execution_release", None)
        if callable(release_execution):
            await release_execution()
        event = SessionShutdownEvent(
            reason=transition.reason,
            target_session_file=session_file_from_session(target_session),
        )
        try:
            await emit_session_shutdown(session, event)
        except Exception as exc:
            record_shutdown_failure(session, event, exc)
        finally:
            _sync_session_extension_diagnostics(session)

    return SessionLifecycleHooks(
        before_transition=before_transition,
        prepare_session=prepare_session,
        activate_session=activate_session,
        before_release=before_release,
        dispose_session=dispose_session_only,
    )


def build_agent_product_session_runtime_ports(
    *,
    runtime_host: object,
    transcript_session_type: type[TranscriptT],
    session_dir: Path,
    session_factory: Callable[..., SessionT],
    persist: bool,
    materialize_new_transcript: bool = False,
    new_session_header_metadata: Mapping[str, JSONValue] | None = None,
    diagnostics_runtime: Callable[[SessionT | None], SessionDiagnosticsRuntime] | None,
    record_shutdown_failure: Callable[[object, SessionShutdownEvent, Exception], None],
    copy_file: FileCopy,
    verified_copy_file: VerifiedFileCopy | None = None,
    before_release: Callable[
        [SessionT, SessionT | None, SessionLifecycleTransition],
        Awaitable[None] | None,
    ]
    | None = None,
    translate_missing_cwd_error: Callable[[MissingSessionCwdError], Exception]
    | None = None,
) -> ProductSessionRuntimePorts[SessionT, TranscriptT, str]:
    """Bind standard Agent session conventions to ``ProductSessionRuntime``."""

    transcript = ProductTranscriptSessionBinding(
        session_type=transcript_session_type,
        session_dir=session_dir,
        persist=persist,
        resolve_cwd_override=resolve_existing_cwd,
        materialize_new_transcript=materialize_new_transcript,
        new_session_header_metadata=new_session_header_metadata,
    )

    def build_session(
        manager: TranscriptT,
        current: SessionT | None,
        transition: SessionLifecycleTransition,
    ) -> SessionT:
        reason = (
            "startup"
            if current is None and transition.reason == "new"
            else transition.reason
        )
        return invoke_session_factory(
            session_factory,
            manager,
            session_start_event=SessionStartEvent(
                reason=reason,
                previous_session_file=session_file_from_session(current),
            ),
        )

    def fork_target(
        session: SessionT,
        entry_id: str,
        position: str,
    ) -> ForkSelection[str]:
        return resolve_agent_transcript_fork_target(
            getattr(session, "session_manager"),
            entry_id,
            position,
        )

    hooks = cast(
        SessionLifecycleHooks[SessionT, str],
        build_agent_session_lifecycle_hooks(
            runtime_host=runtime_host,
            record_shutdown_failure=record_shutdown_failure,
        ),
    )
    if before_release is not None:
        existing_before_release = hooks.before_release

        async def composed_before_release(
            session: SessionT,
            target_session: SessionT | None,
            transition: SessionLifecycleTransition,
        ) -> None:
            result = before_release(session, target_session, transition)
            if result is not None:
                await result
            if existing_before_release is not None:
                result = existing_before_release(
                    session,
                    target_session,
                    transition,
                )
                if result is not None:
                    await result

        hooks = replace(hooks, before_release=composed_before_release)

    return ProductSessionRuntimePorts(
        session_factory=session_factory,
        persist=persist,
        create_transcript=transcript.create,
        restore_transcript=transcript.restore,
        prepare_import_transcript=transcript.prepare_import,
        mark_import_delivered=transcript.mark_import_delivered,
        fork_transcript=transcript.fork,
        dispose_transcript=transcript.dispose,
        transcript_for_session=lambda session: cast(
            TranscriptT, getattr(session, "session_manager")
        ),
        transcript_cwd=lambda manager: getattr(manager, "get_cwd")(),
        transcript_session_ref=lambda manager: (
            str(value)
            if (value := getattr(manager, "get_session_file")()) is not None
            else None
        ),
        transcript_leaf_entry_id=lambda manager: getattr(manager, "get_leaf_id")(),
        build_session=build_session,
        validate_restored_transcript=transcript.validate_available_cwd,
        fork_profile=ForkProfile(
            default_position="before",
            supported_positions=frozenset({"at", "before"}),
        ),
        fork_target_resolver=fork_target,
        copy_file=copy_file,
        verified_copy_file=verified_copy_file,
        hooks=hooks,
        diagnostics_runtime=diagnostics_runtime,
        rename_transcript=transcript.rename,
        delete_transcript=transcript.delete,
        current_session_file=session_file_from_session,
        resolve_import_cwd=resolve_existing_cwd,
        translate_missing_cwd_error=translate_missing_cwd_error,
    )


class _SessionRuntimeSelectionOwner(Protocol):
    def resume_worker_effect_owner(self, workspace: Path) -> _ResumeEffectOwnerFields: ...

    def prepare_resume_epoch(
        self, workspace: Path, *, require_current_admission: Callable[[], None],
        settings_manager: SettingsManager | None = None,
        recheck_caller_after_selection: bool = False,
    ) -> str: ...

    def resume_epoch_fingerprint(self, workspace: Path) -> str: ...
    def fence(self) -> None: ...
    def close(self) -> None: ...


class _SessionRuntimePlanningOwner(Protocol):
    async def close(self) -> None: ...


@dataclass(frozen=True, slots=True)
class _ResumeHistoryViewScope:
    runtime: object
    target: Path
    history: _DisplayedResumeHistory
    require_current_view: Callable[[], None] | None

    def recheck(self, label: str) -> None:
        if self.require_current_view is not None:
            from loushang.harness.package_product._application_runtime import (
                invoke_current_admission,
            )

            invoke_current_admission(
                self.require_current_view, invalid_return=f"{label} view check must return None"
            )


_RESUME_HISTORY_VIEW_SCOPE: ContextVar[_ResumeHistoryViewScope | None] = ContextVar(
    "session_resume_history_view_scope", default=None
)


_HistorySnapshotT = TypeVar("_HistorySnapshotT", bound=_SessionHistoryPreview)
_RecentHistoryPageT = TypeVar("_RecentHistoryPageT", bound=_SessionHistoryPreview)
DEFAULT_SESSION_RESUME_HISTORY_BYTES = 64 * 1024 * 1024


class _ConfiguredResumeHistory(Generic[_HistorySnapshotT, _RecentHistoryPageT]):
    """Read bounded transcript history through the existing runtime's read owner."""

    _resume_view_label: ClassVar[str]
    _resume_history_maximum_bytes: ClassVar[int] = DEFAULT_SESSION_RESUME_HISTORY_BYTES
    _read_resume_snapshot: _ResumeSnapshotReader[_HistorySnapshotT]
    _read_resume_recent_page: _ResumeRecentPageReader[_RecentHistoryPageT]

    if TYPE_CHECKING:
        async def _preview_session_history_data(
            self,
            session_id: str | Path,
            reader: Callable[[ResolvedDiscoveredSessionFile], HistoryPreviewT],
            *,
            byte_budget: int,
            maximum_budget: int,
            invalid_budget: str,
        ) -> HistoryPreviewT: ...

    async def preview_resume_history(
        self,
        session_id: str | Path,
        *,
        max_bytes: int = DEFAULT_SESSION_RESUME_HISTORY_BYTES,
        selected_leaf_id: str | None = None,
    ) -> _HistorySnapshotT:
        """Read a verified selected path while the runtime retains unsettled reads."""
        reader = self._read_resume_snapshot
        return await self._preview_session_history_data(
            session_id,
            lambda source: reader(
                source.path, max_bytes=max_bytes, selected_leaf_id=selected_leaf_id,
                expected_source_fingerprint=source.authority_fingerprint,
            ),
            byte_budget=max_bytes,
            maximum_budget=self._resume_history_maximum_bytes,
            invalid_budget=f"invalid {self._resume_view_label} history byte budget",
        )

    async def preview_resume_startup(
        self, session_id: str | Path,
    ) -> _HistorySnapshotT | _RecentHistoryPageT:
        """Fall back to a display-only tail only when the selected path is oversized."""
        return await read_transcript_history_or_recent(
            lambda: self.preview_resume_history(session_id),
            lambda: self.preview_resume_recent_page(session_id),
        )

    async def preview_resume_recent_page(
        self, session_id: str | Path, *, segment_bytes: int = 64 * 1024,
    ) -> _RecentHistoryPageT:
        """Read bounded head and tail data without admitting a writable transcript."""
        reader = self._read_resume_recent_page
        return await self._preview_session_history_data(
            session_id,
            lambda source: reader(source.path, segment_bytes=segment_bytes),
            byte_budget=segment_bytes, maximum_budget=1024 * 1024,
            invalid_budget=f"invalid {self._resume_view_label} history segment budget",
        )


class _CodingRuntimeResumeHistory(
    _ConfiguredResumeHistory[CodingResumeHistoryPreview, CodingResumeRecentPage],
):
    """Admit the original bounded Coding transcript readers for this runtime."""

    _resume_history_maximum_bytes = MAX_CODING_RESUME_HISTORY_BYTES
    _read_resume_snapshot = staticmethod(read_coding_resume_snapshot)
    _read_resume_recent_page = staticmethod(read_coding_resume_recent_page)


class AgentProductSessionRuntime(
    ProductSessionRuntime[SessionT, TranscriptT, str],
    Generic[SessionT, TranscriptT],
):
    """Standard Agent conventions bound to the shared Product session runtime."""

    _resume_shutdown_error_prefix: ClassVar[str] = "session_resume"
    _resume_view_label: ClassVar[str] = "Session Resume"
    _embedded_resume_label: ClassVar[str] = "Embedded Resume"
    _embedded_resume_subject_domain: ClassVar[bytes] = b"loushang.session.embedded-resume-subject/v1\0"
    _resume_continuation_cleanup_error: ClassVar[type[ResumeContinuationCleanupFailure]]
    _resume_history_type: ClassVar[type[_DisplayedResumeHistory] | None] = None
    _resume_recovery_error: ClassVar[type[RuntimeError]] = RuntimeError
    _retained_resume_type: type[_PreparedAgentProductResume[SessionT]] = _PreparedAgentProductResume
    _owned_transcript_factory: (
        AgentTranscriptSessionFactory[ResolvedRuntimeProfile, RuntimeProfileBinding]
        | None
    )
    _product_owner_selection: _SessionRuntimeSelectionOwner | None
    _embedded_resume_approval_owner: InteractiveApprovalResolver | None
    _resume_planning: _SessionRuntimePlanningOwner

    def __init__(
        self,
        *,
        transcript_session_type: type[TranscriptT],
        session_dir: Path,
        session_factory: Callable[..., SessionT],
        persist: bool = True,
        materialize_new_transcript: bool = False,
        new_session_header_metadata: Mapping[str, JSONValue] | None = None,
        current_session: SessionT | None = None,
        diagnostics_service: DiagnosticsService | None = None,
        copy_file: FileCopy = copy_file_exclusive,
        verified_copy_file: VerifiedFileCopy | None = None,
        before_release: Callable[
            [SessionT, SessionT | None, SessionLifecycleTransition],
            Awaitable[None] | None,
        ]
        | None = None,
        auto_refresh_session_index: bool = False,
        session_index_refresh_interval: float = 0.5,
        session_index_flush_delay: float = 0.25,
    ) -> None:
        self._transcript_session_type = transcript_session_type
        self._agent_diagnostics_service = diagnostics_service
        super().__init__(
            session_dir=session_dir,
            ports=build_agent_product_session_runtime_ports(
                runtime_host=self,
                transcript_session_type=transcript_session_type,
                session_dir=session_dir,
                session_factory=session_factory,
                persist=persist,
                materialize_new_transcript=materialize_new_transcript,
                new_session_header_metadata=new_session_header_metadata,
                copy_file=copy_file,
                verified_copy_file=verified_copy_file,
                diagnostics_runtime=self._agent_session_diagnostics_runtime,
                record_shutdown_failure=self._record_agent_shutdown_failure,
                before_release=before_release,
            ),
            current_session=current_session,
            auto_refresh_session_index=auto_refresh_session_index,
            session_index_refresh_interval=session_index_refresh_interval,
            session_index_flush_delay=session_index_flush_delay,
        )
        if current_session is not None:
            prepare_current_agent_session(current_session, self)

    async def _dispose_session_runtime_dependencies(
        self,
        shutdown_continuity: Callable[[object], Awaitable[None]],
        *,
        metadata: dict[str, object] | None = None,
    ) -> None:
        if (
            self._resume_history_reads
            and self._resume_history_loop is not asyncio.get_running_loop()
        ):
            raise RuntimeError(
                f"{self._resume_shutdown_error_prefix}_history_loop_changed"
            )
        failure: BaseException | None = None
        self._resume_history_closed = True
        factory = self._owned_transcript_factory
        product_selection = self._product_owner_selection
        if product_selection is not None:
            product_selection.fence()
        if factory is not None:
            factory._on_loop()
            try:
                factory.fence()
            except BaseException as error:
                failure = error
        # Preparation holds the native transition lock. Settle it and original
        # undelivered candidates before closing their dependent owner factories.
        await self._drain_resume_activations()
        try:
            await super().dispose_session_runtime(metadata=metadata)
        except BaseException as error:
            if failure is None:
                failure = error
            else:
                failure.add_note(f"Session cleanup retained: {type(error).__name__}")
            # The original lifecycle/construction owner retains failed Session
            # retirement. Its dependent factories must wait for that retry.
            raise failure
        try:
            await self._resume_planning.close()
        except BaseException as error:
            if failure is None:
                failure = error
            else:
                failure.add_note(
                    f"Resume planning cleanup retained: {type(error).__name__}"
                )
        try:
            await self._drain_resume_history_reads()
        except BaseException as error:
            if failure is None:
                failure = error
            else:
                failure.add_note(
                    f"history read settlement retained: {type(error).__name__}"
                )
        if factory is not None:
            try:
                await factory.close()
            except BaseException as error:
                if failure is None:
                    failure = error
                else:
                    failure.add_note(
                        f"transcript factory cleanup retained: {type(error).__name__}"
                    )
        try:
            await shutdown_continuity(self)
        except BaseException as error:
            if failure is None:
                failure = error
            else:
                failure.add_note(f"continuity cleanup retained: {type(error).__name__}")
        if product_selection is not None:
            try:
                product_selection.close()
            except BaseException as error:
                if failure is None:
                    failure = error
                else:
                    failure.add_note(
                        f"Product owner cleanup retained: {type(error).__name__}"
                    )
        if failure is not None:
            raise failure

    def _resume_planning_available(self) -> bool:
        return not self._resume_history_closed and self.current_session is None

    @contextmanager
    def resume_history_view_scope(
        self, session_ref: str | Path, history: _DisplayedResumeHistory,
        *, require_current_view: Callable[[], None] | None = None,
    ) -> Iterator[None]:
        """Restrict a UI preparer's native entry to its displayed intent.

        This transient data guard grants no authority. Current owner checks and
        the original Writer still verify fresh inputs/source after this guard.
        """

        if type(history) is not self._resume_history_type:
            raise TypeError(f"{self._resume_view_label} view requires an original history preview")
        if require_current_view is not None and (
            not callable(require_current_view) or inspect.iscoroutinefunction(require_current_view)
        ):
            raise TypeError(f"{self._resume_view_label} view check must be synchronous")
        target = self.resolve_discovered_session_source(session_ref).path
        token = _RESUME_HISTORY_VIEW_SCOPE.set(
            _ResumeHistoryViewScope(self, target, history, require_current_view)
        )
        try:
            yield
        finally:
            _RESUME_HISTORY_VIEW_SCOPE.reset(token)

    def _require_resume_history_input_scope(self, missing_message: str) -> None:
        view = _RESUME_HISTORY_VIEW_SCOPE.get()
        if view is None or view.runtime is not self:
            raise PermissionError(missing_message)
        view.recheck(self._resume_view_label)

    def _bind_embedded_resume_approval_owner(self, owner: InteractiveApprovalResolver) -> None:
        """Bind the native CLI's original Root approval owner once at startup."""

        if type(owner) is not InteractiveApprovalResolver:
            raise TypeError(f"{self._embedded_resume_label} requires its native Root Approval owner")
        if self._resume_history_closed or self.current_session is not None or self.lifecycle._retained_preparation_tasks:
            raise PermissionError(f"{self._embedded_resume_label} Root binding is no longer available")
        if self._embedded_resume_approval_owner is not None and self._embedded_resume_approval_owner is not owner:
            raise PermissionError(f"{self._embedded_resume_label} Approval owner cannot be replaced")
        owner.require_current_root_subject()
        self._embedded_resume_approval_owner = owner

    def _current_embedded_resume_subject_digest(self) -> str:
        owner = self._embedded_resume_approval_owner
        if self._resume_history_closed or owner is None:
            raise PermissionError(f"{self._embedded_resume_label} subject is unavailable")
        owner.require_current_root_subject()
        # Original object custody, not a serialized actor/configuration claim.
        # A confirmation retains the actual Root and owner, preventing identity
        # reuse for its lifetime. This digest grants no execution permission.
        identity = f"root={id(self):x};approval={id(owner):x};actor=root".encode("ascii")
        return sha256(self._embedded_resume_subject_domain + identity).hexdigest()

    def embedded_resume_subject_digest(self) -> str:
        """Observe the native CLI Root subject from its current history input."""

        self._require_resume_history_input_scope(
            f"{self._embedded_resume_label} requires its original history input scope"
        )
        return self._current_embedded_resume_subject_digest()

    def embedded_resume_worker_effect_owner(
        self, workspace: Path
    ) -> _ResumeEffectOwnerFields:
        """Freeze the selected Worker obligation under the current Root subject."""
        self.embedded_resume_subject_digest()
        selection = self._product_owner_selection
        if selection is None:
            raise RuntimeError(f"{self._resume_view_label} Product owner is unavailable")
        owner = selection.resume_worker_effect_owner(workspace)
        self.embedded_resume_subject_digest()
        return owner

    def embedded_resume_approval_owner(self) -> InteractiveApprovalResolver:
        """Borrow the original native Approval owner from the current history input."""

        # Reuse the view and Root lifetime checks instead of exposing the
        # retained owner as general application state.
        self.embedded_resume_subject_digest()
        owner = self._embedded_resume_approval_owner
        assert owner is not None
        return owner

    def prepare_embedded_resume_epoch(
        self,
        workspace: Path,
        *,
        settings_manager: SettingsManager | None = None,
    ) -> str:
        """Select the native Product epoch from the current history input.

        Epoch initialization can write Product state, so it is deliberately
        separate from history display and background planning. The original
        Root is checked before, during and after the Product selection entry.
        """

        self.embedded_resume_subject_digest()
        selection = self._product_owner_selection
        if selection is None:
            raise RuntimeError(f"{self._resume_view_label} Product owner is unavailable")

        def current() -> None:
            self.embedded_resume_subject_digest()

        return selection.prepare_resume_epoch(
            workspace,
            require_current_admission=current,
            settings_manager=settings_manager,
            recheck_caller_after_selection=True,
        )

    def require_current_embedded_resume_subject(
        self, attempt: _ResumeIntentRead, *, approval_owner: InteractiveApprovalResolver | None = None,
    ) -> None:
        """Recheck retained native Root custody after the history input scope."""

        if approval_owner is not None and approval_owner is not self._embedded_resume_approval_owner:
            raise PermissionError(f"{self._embedded_resume_label} Approval owner changed")
        if attempt.subject_digest != self._current_embedded_resume_subject_digest():
            raise PermissionError(f"{self._embedded_resume_label} subject changed")

    async def _prepare_embedded_first_input(
        self,
        *,
        read_plan: Callable[[], Awaitable[_EmbeddedPlanT]],
        settings_manager: Callable[[], SettingsManager],
        history: object,
        worker_candidate_plugin_id: str | None,
        id_factory: Callable[[], str],
        clock: Callable[[], int],
        now: Callable[[], datetime],
        prepare_first_input: Callable[..., Awaitable[_PreparedAgentProductResume[SessionT]]],
        read_images: Callable[[], Sequence[ImagePart] | None],
        continuation_options: _EmbeddedResumeContinuationOptions,
    ) -> _PreparedAgentProductResume[SessionT]:
        """Prepare the displayed plan using the original Root and Approval owner."""
        from loushang.harness.session._resume.admission import (
            ResumePluginEffectInputs,
            require_first_resume_input_plan,
        )

        plan = await read_plan()
        require_first_resume_input_plan(plan, recovery_error=self._resume_delivery_error)
        workspace = Path(plan.workspace_root)
        subject_digest = self.embedded_resume_subject_digest()
        approval_owner = self.embedded_resume_approval_owner()
        worker_selected = worker_candidate_plugin_id is not None

        def capture_time() -> datetime:
            created_at = now()
            if not isinstance(created_at, datetime) or created_at.tzinfo is None:
                raise TypeError("Embedded Resume clock must be timezone-aware")
            return created_at

        async def continue_input(**prepared: Any) -> _PreparedAgentProductResume[SessionT]:
            return await self.prepare_resume_continuation(
                plan=plan,
                current_owner_inputs=plan.owner_inputs,
                images=list(read_images() or ()) or None,
                approval_resolver=approval_owner,
                worker_candidates=worker_selected,
                worker_candidate_plugin_id=worker_candidate_plugin_id,
                **continuation_options, **prepared,
            )

        return await prepare_first_input(
            plan,
            prepare_epoch=lambda: self.prepare_embedded_resume_epoch(
                workspace, settings_manager=settings_manager(),
            ),
            read_plugin_inputs=lambda: ResumePluginEffectInputs(
                history=history, session_dir=Path(self.session_dir),
                settings_manager=settings_manager(), no_tools=continuation_options["no_tools"],
            ),
            select_worker=(
                partial(self.embedded_resume_worker_effect_owner, workspace)
                if worker_selected else None
            ),
            identify=lambda: (f"resume-attempt:{id_factory()}", f"resume-input:{id_factory()}", None),
            subject_digest=subject_digest,
            clock=clock,
            require_current=lambda attempt: self.require_current_embedded_resume_subject(
                attempt, approval_owner=approval_owner,
            ),
            created_at=capture_time,
            identify_record=lambda _: f"resume-record:{id_factory()}",
            continue_input=continue_input,
        )

    def _bind_embedded_resume_admission(
        self,
        selection: _SessionRuntimeSelectionOwner,
        *,
        plan: _ResumePlanRead,
        require_current_admission: Callable[[_EmbeddedAttemptT], None],
        recovery_required: Callable[[str], RuntimeError],
    ) -> Callable[[_EmbeddedAttemptT], None]:
        from loushang.harness.package_product._application_runtime import (
            invoke_current_admission,
        )

        label = self._resume_view_label
        if not callable(require_current_admission) or inspect.iscoroutinefunction(
            require_current_admission
        ):
            raise TypeError(f"{label} requires synchronous current owner checks")

        def admit_current(observed: _EmbeddedAttemptT) -> None:
            if self._embedded_resume_approval_owner is not None:
                self.require_current_embedded_resume_subject(observed)
            invoke_current_admission(
                lambda: require_current_admission(observed),
                invalid_return=f"{label} owner check must return None",
            )
            # Borrow the selected epoch, including before acquiring the Writer.
            if selection.resume_epoch_fingerprint(Path(plan.workspace_root)) != observed.epoch_fingerprint:
                raise recovery_required("input.epoch_changed")

        return admit_current

    def _prepare_resume_history_view(
        self, session_ref: str | Path, plan: _ActivationSourcePlan,
    ) -> Callable[[], None]:
        from loushang.harness.session._resume.admission import (
            resume_plan_matches_history,
        )

        if self._resume_history_closed:
            raise RuntimeError(f"{self._resume_shutdown_error_prefix}_root_closed")
        view = _RESUME_HISTORY_VIEW_SCOPE.get()
        if view is not None and (
            view.runtime is not self
            or self.resolve_discovered_session_source(session_ref).path != view.target
            or not resume_plan_matches_history(
                plan, view.history, session_id=view.history.header_preview.header.conversation_id
            )
        ):
            raise self._resume_delivery_error("input.history_view_changed")

        def current_view() -> None:
            if view is not None:
                view.recheck(self._resume_view_label)

        current_view()
        return current_view

    @staticmethod
    def _load_resume_continuation() -> Callable[..., Awaitable[_PublishedResumeInput[_ResumeContinuationSession[Any]]]]:
        raise NotImplementedError

    def _new_retained_resume(
        self,
        operation: PreparedSessionLifecycleOperation[SessionT, str],
        continuation: _PublishedResumeInput[_ResumeContinuationSession[Any]],
    ) -> _PreparedAgentProductResume[SessionT]:
        return self._retained_resume_type(self, operation, continuation)

    async def prepare_resume_continuation(
        self,
        *,
        session_file: str | Path,
        plan: _RecordedActivationPlan,
        current_owner_inputs: Sequence[_ActivationOwnerRef],
        attempt: CodingActivationAttemptV1,
        input_record_id: str,
        text: str,
        created_at: datetime,
        require_current_admission: Callable[[CodingActivationAttemptV1], None],
        require_current_epoch_settlement: Callable[
            [CodingActivationAttemptV1, Mapping[str, object]], None
        ],
        images: list[ImagePart] | None = None,
        services: BootstrapServices | None = None,
        model: Model | ModelSelection | None = None,
        thinking_level: ThinkingLevel | None = None,
        no_tools: NoToolsMode | bool | None = None,
        approval_resolver: InteractiveApprovalResolver | None = None,
        tool_policy_evaluator: PolicyEvaluator | None = None,
        observe_input_identity: Callable[[CodingResumeInputLookupQueryV1], None]
        | None = None,
        worker_candidates: bool = False,
        worker_candidate_plugin_id: str | None = None,
    ) -> _PreparedAgentProductResume[SessionT]:
        """Retain the admitted candidate and its committed first input for delivery."""
        options = dict(locals())
        del options["self"]
        prepare = self._load_resume_continuation()
        cleanup_error = self._resume_continuation_cleanup_error
        current_view = self._prepare_resume_history_view(session_file, plan)
        selection = self._product_owner_selection
        if self._owned_transcript_factory is None or selection is None:
            raise RuntimeError(
                f"{self._resume_view_label} requires original application Transcript and Product owners"
            )
        prefix = self._resume_shutdown_error_prefix
        self.lifecycle.require_retained_preparation_idle(error_prefix=prefix)
        admit_current = self._bind_embedded_resume_admission(
            selection, plan=plan, require_current_admission=require_current_admission,
            recovery_required=self._resume_delivery_error,
        )
        previous = self.current_session
        operation: PreparedSessionLifecycleOperation[SessionT, str] | None = None
        prepared_value: tuple[SessionT, _PublishedResumeInput[_ResumeContinuationSession[Any]]] | None = None

        def admit(attempt: CodingActivationAttemptV1) -> None:
            if self._resume_history_closed:
                raise RuntimeError(f"{prefix}_root_closed")
            if operation is None or not operation.consumed:
                current_view()
            expected = (
                prepared_value[0]
                if operation is not None and operation.consumed and prepared_value is not None
                else previous
            )
            if self.current_session is not expected:
                raise RuntimeError(f"{prefix}_active_session_changed")
            admit_current(attempt)

        async def build(current: SessionT | None) -> SessionT:
            nonlocal prepared_value
            if current is not previous:
                raise RuntimeError(f"{prefix}_active_session_changed")
            continuation = await prepare(**{
                **options,
                "manager_type": self._transcript_session_type,
                "product_owner_selection": selection,
                "require_current_admission": admit,
            })
            prepared_value = cast(SessionT, continuation.session), continuation
            session = cast("_ResumeCleanupSession", prepared_value[0])
            async with cleanup_error.guard_candidate_handoff(session):
                session.set_extension_runtime_host(self)
            return prepared_value[0]

        def bind_operation(
            prepared: PreparedSessionLifecycleOperation[SessionT, str],
        ) -> None:
            nonlocal operation
            operation = prepared
            assert prepared_value is not None

        def deliver(prepared: PreparedSessionLifecycleOperation[SessionT, str]) -> _PreparedAgentProductResume[SessionT]:
            assert prepared_value is not None
            return self._new_retained_resume(prepared, prepared_value[1])

        return await self.lifecycle.prepare_retained_candidate(
            lambda: SessionLifecycleTransition(
                reason="resume",
                target_session_ref=str(session_file),
                metadata={
                    "activate_extensions": False,
                    "emit_before_transition": False,
                    "schedule_index": False,
                },
            ),
            build,
            cleanup_error_type=cleanup_error,
            bind_operation=bind_operation,
            result_factory=deliver,
        )

    def _resume_delivery_error(self, reason_code: str) -> RuntimeError:
        return self._resume_recovery_error(reason_code)

    async def _consume_resume_preparation(
        self, prepared: _PreparedAgentProductResume[SessionT],
    ) -> SessionOperationResult[SessionT, str | None]:
        prefix = self._resume_shutdown_error_prefix
        if self._resume_history_closed:
            raise RuntimeError(f"{prefix}_root_closed")
        operation = prepared._operation
        if prepared._root is not self:
            raise RuntimeError(f"{prefix}_preparation_not_owned")
        return await self.lifecycle.consume_retained_preparation(operation, error_prefix=prefix)

    async def _abort_resume_preparation(
        self, prepared: _PreparedAgentProductResume[SessionT],
    ) -> None:
        if prepared._root is not self:
            raise RuntimeError(f"{self._resume_shutdown_error_prefix}_preparation_not_owned")
        await self.lifecycle.abort_retained_preparation(prepared._operation)

    async def _run_resume_first_input(
        self, prepared: _PreparedAgentProductResume[SessionT],
    ) -> None:
        """Run the already published input after delivery by its original slot."""
        if self._resume_history_closed:
            raise self._resume_delivery_error("model.root_closed")
        if (
            prepared._root is not self
            or not prepared.consumed
            or self.current_session is not prepared.continuation.session
        ):
            raise self._resume_delivery_error("model.root_not_delivered")
        if self.lifecycle._retained_preparation_loop is not asyncio.get_running_loop():
            raise RuntimeError(f"{self._resume_shutdown_error_prefix}_activation_loop_changed")
        continuation = prepared.continuation
        await continuation.session._run_published_resume_input(
            attempt_id=continuation.attempt_id, input_record_id=continuation.input_record_id,
        )

    async def _drain_resume_activations(self) -> None:
        await self.lifecycle.drain_retained_preparations(
            error_prefix=self._resume_shutdown_error_prefix
        )

    async def _drain_resume_history_reads(self) -> None:
        await self._drain_session_history_reads()

    def _initialize_session_history_reads(self) -> None:
        self._embedded_resume_approval_owner = None
        self._resume_history_reads: set[asyncio.Task[_SessionHistoryPreview]] = set()
        self._resume_history_loop: asyncio.AbstractEventLoop | None = None
        self._resume_history_closed = False

    async def _preview_session_history_data(
        self,
        session_id: str | Path,
        reader: Callable[[ResolvedDiscoveredSessionFile], HistoryPreviewT],
        *,
        byte_budget: int,
        maximum_budget: int,
        invalid_budget: str,
    ) -> HistoryPreviewT:
        if type(byte_budget) is not int or not 1 <= byte_budget <= maximum_budget:
            raise ValueError(invalid_budget)
        error_prefix = f"{self._resume_shutdown_error_prefix}_history"
        if self._resume_history_closed:
            raise RuntimeError(f"{error_prefix}_closed")
        loop = asyncio.get_running_loop()
        if self._resume_history_loop is None:
            self._resume_history_loop = loop
        elif self._resume_history_loop is not loop:
            raise RuntimeError(f"{error_prefix}_loop_changed")
        if len(self._resume_history_reads) >= 2:
            raise RuntimeError(f"{error_prefix}_capacity_exceeded")
        source = self.resolve_discovered_session_source(session_id)

        async def read() -> HistoryPreviewT:
            if (
                session_file_authority_fingerprint(source.path)
                != source.authority_fingerprint
            ):
                raise ValueError(f"{error_prefix}_stale")
            return await settled_io(reader, source)

        work = read()
        try:
            task = asyncio.create_task(work)
        except BaseException:
            work.close()
            raise
        native_read = cast("asyncio.Task[_SessionHistoryPreview]", task)
        self._resume_history_reads.add(native_read)

        def settled(completed: asyncio.Task[_SessionHistoryPreview]) -> None:
            self._resume_history_reads.discard(completed)
            if not completed.cancelled():
                completed.exception()  # Observe errors after a waiter leaves.

        native_read.add_done_callback(settled)
        history = await asyncio.shield(task)
        if self._resume_history_closed:
            raise RuntimeError(f"{error_prefix}_closed")
        if (
            history.source_fingerprint != source.authority_fingerprint
            or session_file_authority_fingerprint(source.path) != history.source_fingerprint
        ):
            raise ValueError(f"{error_prefix}_stale")
        return history

    async def _drain_session_history_reads(self) -> None:
        cancellation: asyncio.CancelledError | None = None
        for task in tuple(self._resume_history_reads):
            while not task.done():
                try:
                    await asyncio.shield(task)
                except asyncio.CancelledError as error:
                    cancellation = error
                except Exception:
                    break  # The read caller or completion callback observes it.
        if cancellation is not None:
            raise cancellation

    def _agent_session_diagnostics_runtime(
        self,
        session: SessionT | None = None,
    ) -> SessionDiagnosticsRuntime:
        active_session = session or self.current_session
        diagnostics_service = self._agent_diagnostics_service or getattr(
            active_session,
            "diagnostics_service",
            None,
        )
        session_id = session_id_from_session(active_session) or ""
        return SessionDiagnosticsRuntime(
            diagnostics_service=diagnostics_service,
            get_scope=lambda: SessionDiagnosticScope(session_id=session_id),
            get_extension_diagnostics=lambda: None,
        )

    def _record_agent_shutdown_failure(
        self,
        session: object,
        event: SessionShutdownEvent,
        exc: Exception,
    ) -> None:
        typed_session = cast(SessionT, session)
        self._record_failure_for_session(
            typed_session,
            code="session_shutdown_failed",
            exc=exc,
            details={
                "reason": event.reason,
                "session_file": session_file_from_session(typed_session),
                "target_session_file": event.target_session_file,
            },
        )


class _ApplicationAgentRuntime(AgentProductSessionRuntime[SessionT, TranscriptT]):
    """Own application startup and its dependent runtime shutdown."""

    _application_product_id: ClassVar[str]
    _application_product_label: ClassVar[str]
    _application_transcript_type: type[TranscriptT]
    _application_selection_type: ClassVar[type[_SessionRuntimeSelectionOwner]]
    _shutdown_application_continuity: Callable[[object], Awaitable[None]]

    if TYPE_CHECKING:
        def _start_application_resume_planning(self) -> None: ...

    @property
    def session_reload_in_progress(self) -> bool:
        return self.lifecycle.retiring_for_reload

    async def reload_current_session(self, expected: object) -> SessionT | None:
        """Reopen only this active application-owned transcript under current policy."""
        from loushang.harness.session._reload import ReloadTarget

        current = self.current_session
        if (
            current is None or current is not expected or not self.persist
            or self._owned_transcript_factory is None or self._resume_history_closed
        ):
            return None
        try:
            manager = getattr(current, "session_manager")
            admission = getattr(current, "runtime").execution_admission
            target = ReloadTarget.capture(manager)
            if not self.is_authority_session_file(target.path):
                return None
        except (AttributeError, OSError, ValueError, RuntimeError):
            return None

        def require_idle(retiring: bool) -> None:
            admission.require_reload_idle(retiring=retiring)
            if (
                self._resume_history_closed or getattr(current, "session_manager") is not manager
                or any(getattr(current, attr) for attr in (
                    "is_streaming", "is_retrying", "is_compacting", "is_command_running",
                    "has_pending_command_messages", "pending_message_count",
                ))
            ):
                raise RuntimeError("Session cannot reload while busy")
            target.validate(manager)

        async def reopen(transition: SessionLifecycleTransition) -> SessionT:
            target.require_paths()
            return await self._transcript_construction_store.restore(
                None, transition, target.path, validate_opened=target.validate,
            )

        return await self.lifecycle.reload_current(
            current, reference=str(target.path), require_idle=require_idle,
            close_input=admission.close_admission, reopen=reopen,
            validate=lambda session: target.validate(getattr(session, "session_manager")),
        )

    async def dispose_session_runtime(
        self, *, metadata: dict[str, object] | None = None,
    ) -> None:
        await self._dispose_session_runtime_dependencies(
            self._shutdown_application_continuity, metadata=metadata,
        )

    def __init__(
        self,
        *,
        session_dir: Path,
        session_factory: Callable[..., SessionT],
        persist: bool = True,
        materialize_new_transcript: bool = False,
        new_session_header_metadata: dict[str, JSONValue] | None = None,
        current_session: SessionT | None = None,
        diagnostics_service: DiagnosticsService | None = None,
        auto_refresh_session_index: bool = False,
        session_index_refresh_interval: float = 0.5,
        session_index_flush_delay: float = 0.25,
        owned_transcripts: bool = False,
        store_state_root: Path | None = None,
        enroll_legacy_shared_store: bool = False,
        product_owner_selection: _SessionRuntimeSelectionOwner | None = None,
    ) -> None:
        """Initialize the admitted transcript, planning and child-session lifecycle."""
        from loushang.harness.session.multiagent import (
            compose_multiagent_before_release,
        )
        from loushang.harness.transcript.session_factory import (
            AgentTranscriptSessionFactory,
        )

        product_selection = product_owner_selection
        product_label = self._application_product_label
        legacy_manager = self._application_transcript_type
        AgentTranscriptSessionFactory.require_ownership_flags(
            owned_transcripts, enroll_legacy_shared_store,
        )
        if type(materialize_new_transcript) is not bool:
            raise TypeError(f"{product_label} transcript materialization must be explicit")
        if materialize_new_transcript and not persist:
            raise ValueError(f"{product_label} Worker transcript materialization requires persistence")
        AgentTranscriptSessionFactory.require_application_store(
            owned_transcripts, store_state_root, current_session=current_session,
            enroll_legacy_shared_store=enroll_legacy_shared_store,
        )
        if product_selection is not None and not isinstance(product_selection, self._application_selection_type):
            raise TypeError(f"{product_label} Product owner selection is invalid")
        transcript_template = legacy_manager._session_factory() if owned_transcripts else None
        factory = (
            transcript_template._for_layout(
                owned_product_id=self._application_product_id,
                store_state_root=store_state_root,
                enroll_legacy_shared_store=enroll_legacy_shared_store,
            )
            if transcript_template is not None else None
        )
        self._owned_transcript_factory = factory
        self._product_owner_selection = product_selection
        self._initialize_session_history_reads()
        self._start_application_resume_planning()
        transcript_type = legacy_manager
        if self._owned_transcript_factory is not None:
            assert transcript_template is not None
            transcript_type = legacy_manager._bind_application_session_type(
                self._owned_transcript_factory, template=transcript_template,
            )
        AgentProductSessionRuntime.__init__(
            self,
            transcript_session_type=transcript_type,
            session_dir=session_dir,
            session_factory=session_factory,
            persist=persist,
            materialize_new_transcript=materialize_new_transcript,
            new_session_header_metadata=new_session_header_metadata,
            current_session=current_session,
            diagnostics_service=diagnostics_service,
            before_release=compose_multiagent_before_release(
                resolve_runtime=lambda session: getattr(session, "multiagent_runtime", None),
            ),
            auto_refresh_session_index=auto_refresh_session_index,
            session_index_refresh_interval=session_index_refresh_interval,
            session_index_flush_delay=session_index_flush_delay,
        )


def prepare_current_agent_session(session: object, runtime_host: object) -> None:
    """Activate approval and runtime-host bindings for an injected session."""

    _open_session_approvals(session)
    _bind_session_runtime_host(session, runtime_host)


def _bind_session_runtime_host(session: object, runtime_host: object) -> None:
    setter = getattr(session, "set_extension_runtime_host", None)
    if callable(setter):
        setter(runtime_host)
    bind_execution = getattr(runtime_host, "bind_session_execution_lifecycle", None)
    if callable(bind_execution):
        bind_execution(session)


def _open_session_approvals(session: object) -> None:
    callback = getattr(session, "_open_session_approvals", None)
    if callable(callback):
        callback()


def _session_extension_runner(
    session: object,
) -> SessionExtensionCompositionPort | None:
    return cast(
        SessionExtensionCompositionPort | None,
        getattr(
            session,
            "extension_runner",
            getattr(session, "_extension_runner", None),
        ),
    )


def _sync_session_extension_diagnostics(
    session: object,
    *,
    phase: DiagnosticPhase = "runtime",
) -> None:
    sync = getattr(session, "_sync_extension_diagnostics", None)
    if callable(sync):
        sync(phase=phase)
        return
    diagnostics_service = getattr(session, "diagnostics_service", None)
    runner = _session_extension_runner(session)
    get_diagnostics = (
        getattr(runner, "get_diagnostics", None) if runner is not None else None
    )
    if diagnostics_service is None or not callable(get_diagnostics):
        return
    diagnostics = get_diagnostics()
    recorded_attr = "_runtime_synced_extension_diagnostics_count"
    recorded = getattr(session, recorded_attr, 0)
    if not isinstance(recorded, int) or recorded < 0:
        recorded = 0
    if recorded >= len(diagnostics):
        return
    diagnostics_service.record_many(
        diagnostics_service.normalize_diagnostic(
            diagnostic,
            phase=phase,
            source="extensions",
            session_id=session_id_from_session(session),
        )
        for diagnostic in diagnostics[recorded:]
    )
    try:
        setattr(session, recorded_attr, len(diagnostics))
    except Exception:
        return


__all__ = [
    "AgentProductSessionRuntime",
    "build_agent_product_session_runtime_ports",
    "build_agent_session_lifecycle_hooks",
    "prepare_current_agent_session",
]
