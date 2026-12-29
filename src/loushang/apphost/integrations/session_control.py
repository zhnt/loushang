"""Private AppHost bridge over the existing Harness Session control owner.

No Session/Agent/queue creation, transport listener, authorization or journal.
Each Product facade remains the same single resource-owning Session object.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import time
from collections.abc import (
    AsyncIterator,
    Awaitable,
    Callable,
    Collection,
    Mapping,
    Sequence,
)
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from functools import partial
from hashlib import sha256
from pathlib import Path
from secrets import token_hex
from typing import (
    TYPE_CHECKING,
    Any,
    ClassVar,
    Generic,
    Literal,
    Protocol,
    Self,
    TypeAlias,
    TypeVar,
    cast,
    get_args,
)
from uuid import uuid4

from loushang.ai.model import (
    Model,
    ModelSelection,
    model_selection_ref,
    normalize_model_selection,
)
from loushang.ai.model.reasoning import available_thinking_levels
from loushang.ai.model.selection import is_usable_model_selection
from loushang.ai.types import AssistantMessage, ImagePart, ToolResultMessage
from loushang.apphost._ownership import _method_descriptor, _settle_owned_closes
from loushang.apphost.contracts import (
    AppHostSessionLeaseV1,
    SessionBindingKeyV1,
    SessionCandidateMode,
    SessionCandidateRefV1,
    SessionCreateRequestV1,
    SessionDiscoveryScope,
    SessionIdentityCatalogPortV1,
    SessionIdentityEnvelopeV1,
    SessionIdentityProjectionV1,
    _session_binding_key,
)
from loushang.apphost.integrations._canonical_transcript_identity import (
    canonical_discovery_scope,
    session_identity_matches_open,
)
from loushang.apphost.integrations._session_permissions import (
    PermissionContext,
    PermissionReceipt,
)
from loushang.apphost.integrations._session_projection import (
    CodingHostedEventProjectionV1,
    CodingHostedHistoryBindingV1,
    CodingHostedSnapshotProjectionV1,
    _HostedDeferredPresentation,
    _HostedHistoryDisplay,
    _HostedLivePresentation,
    _HostedResumeInputReader,
    observe_hosted_goal_batches,
    observe_hosted_work_run,
    uses_automatic_title,
)
from loushang.apphost.integrations._session_projection import (
    _EventProjection as _EventProjection,
)
from loushang.apphost.integrations._session_projection import (
    _HostedApprovalPresentation as _HostedApprovalPresentation,
)
from loushang.apphost.integrations._session_projection import (
    _SnapshotProjection as _SnapshotProjection,
)
from loushang.apphost.integrations.resource_access import (
    SUBMISSION_DIGEST,
    SUBMISSION_ID,
    HostedResourceAccess,
)
from loushang.apphost.integrations.resource_tools import HostReferencePolicy
from loushang.appserver.execution.model import (
    ExecutionGoalStatusV1,
    ExecutionInputV1,
    GoalRecoveryHistoryReasonV1,
    GoalRecoveryUnavailableReasonV1,
    InteractiveGoalCommandV1,
    InteractiveGoalRecoveryV1,
    InteractiveGoalReviewSubmissionV1,
    InteractiveGoalReviewV1,
    InteractiveGoalViewV1,
    ResourceRefV1,
)
from loushang.appserver.execution.resources import (
    SessionResourceQueryV1,
    SessionResourceResultV1,
)
from loushang.appserver.execution.session_commands import (
    SessionCommandCatalogV1,
    SessionCommandChoiceV1,
    SessionCommandInvocationV1,
    SessionCommandResultV1,
)
from loushang.appserver.goal import GoalCapabilityV1, GoalObservationV1
from loushang.appserver.method_work import (
    MethodWorkCapabilityV1,
    MethodWorkObservationV1,
)
from loushang.appserver.protocol import (
    AppErrorCodeV1,
    AppFailureV1,
    AppServiceError,
    InteractionOutcomeV1,
    SessionEventKindV1,
    SessionEventV1,
    SessionIdentityV1,
    SessionModelChoiceV1,
    SessionModelsV1,
    SessionOpenSpecV1,
    SessionSnapshotRequestV1,
    SessionSnapshotV1,
    SessionSubmissionModeV1,
    SessionThinkingV1,
)
from loushang.appserver.resume_model import (
    ResumeInputLookupQueryV1,
    ResumeInputLookupResultV1,
    ResumeInputLookupStatusV1,
)
from loushang.appservice import HostedSessionEventListenerV1, HostedSessionPortV1
from loushang.appservice.client_scope import ScopedAppServicePortV1
from loushang.appservice.discovery_ports import (
    HostedSessionDiscoveryScopeV1,
    require_admitted_scopes,
)
from loushang.appservice.execution_contract import (
    ExecutionContentEventV1,
    ExecutionObservationV1,
    ExecutionOutcomeV1,
    ExecutionRequestV1,
    ExecutionSourceSnapshotV1,
    ExecutionStateV1,
    ExecutionStatusV1,
    InterruptModeV1,
)
from loushang.appservice.execution_guard import (
    ExecutionControlV1,
    ExecutionGuardV1,
    ExecutionWorkV1,
)
from loushang.appservice.execution_ports import HostedExecutionPortV1
from loushang.appservice.execution_registry import ExecutionLimitsV1
from loushang.appservice.execution_service import HostedExecutionServiceBindingV1
from loushang.appservice.goal import HostedGoalPortV1
from loushang.appservice.method_work import HostedMethodWorkPortV1
from loushang.appservice.ports import (
    HostedSessionResolutionErrorV1,
    HostedSessionResolutionFailureV1,
)
from loushang.foundation._owned_tasks import (
    _join_for_execution_settlement,
    _observe_task_result,
    _task_failed_or_cancelled,
)
from loushang.foundation.json import JSONValue
from loushang.foundation.reasoning import ThinkingLevel
from loushang.harness.config.agent import SettingsManager
from loushang.harness.config.agent._settings_patch import UNSET
from loushang.harness.events import RuntimeEvent
from loushang.harness.journal._owned_io import settled_io
from loushang.harness.policy import PolicyEvaluator
from loushang.harness.runtime import await_owned_task
from loushang.harness.runtime._owned_tasks import _get_close_task
from loushang.harness.runtime.execution_deadline import ExecutionDeadline
from loushang.harness.session import (
    SessionControlPort,
    SessionOperationRuntime,
    SessionPromptRequest,
)
from loushang.harness.session._cleanup import SessionConstructionCleanup
from loushang.harness.session.model_preferences import save_session_model_preference
from loushang.harness.session.model_resolution import (
    load_models_from_workspace_preview,
    resolve_recorded_session_model,
)
from loushang.harness.session.model_selection import (
    apply_session_model_selection,
    get_session_model_selection,
    iter_available_model_details,
    model_choice_data_from_details,
)
from loushang.harness.transcript._coding_resume_attempt import CodingActivationAttemptV1
from loushang.harness.transcript._coding_resume_input_lookup import (
    CodingResumeInputLookupQueryV1,
    CodingResumeInputLookupResultV1,
)
from loushang.harness.transcript._resume_continuation import (
    _SourcedResumeHistory,
    observe_detached_resume_input,
)
from loushang.harness.transcript.profile import RESTORE_RECEIPT
from loushang.harnesswork.integrations.session import _RetainedSessionPlan

if TYPE_CHECKING:
    from loushang.agent import AbortSignal
    from loushang.agent.types import AgentEvent, StreamFn
    from loushang.apphost.integrations._canonical_transcript_catalog import (
        CanonicalTranscriptRecord,
        _ProjectHostedWritable,
    )
    from loushang.apphost.integrations._fixed_method import _HostedFixedMethodSelection
    from loushang.apphost.integrations._session_commands import HostedSessionCommands
    from loushang.apphost.runtime import AppHostRuntimeV1
    from loushang.harness.model_catalog import ModelCatalog
    from loushang.harness.package_product._application_runtime import (
        _HostedResumeWorkspace,
    )
    from loushang.harness.session._resume_continuation import (
        NativeResumePolicy,
        _PublishedResumeInput,
        _RecordedActivationPlan,
        _ResumeContinuationSession,
    )
    from loushang.harness.session.agent_product import AgentProductSession
    from loushang.harness.session.agent_product_runtime import (
        _SessionPlanningConfiguration,
        _SessionPlanningSlot,
    )
    from loushang.harness.session.bootstrap_services import BootstrapServices
    from loushang.harness.tools.core import ToolDefinition
    from loushang.harness.transcript._resume_continuation import (
        _ResumeContinuationTranscript,
        _ResumeInputQuery,
        _ResumePlanRead,
    )
    from loushang.harness.transcript.types import (
        AgentTranscriptRecord,
    )
    from loushang.harness.workspace.exec.capture_lease import ExecCaptureFactory
    from loushang.harness.workspace.hosted import HostedWorkspace
    from loushang.harnesswork.goal.controller import GoalController
    from loushang.harnesswork.goal.records import GoalState
    from loushang.harnesswork.goal.tasks import TrustedReviewRecord
    from loushang.harnesswork.integrations.goal_store import DetachedGoalWorkFacts
    from loushang.harnesswork.integrations.planning import (
        PlanningModelAllowance,
        RepositoryGoalProfile,
    )
    from loushang.harnesswork.integrations.repository_task import RepositoryTaskInputs
    from loushang.harnesswork.integrations.session import (
        RuntimeEventListener,
        SessionWorkProfile,
        SessionWorkRuntime,
        SessionWorkTurn,
    )
    from loushang.harnesswork.integrations.session_goal import (
        _RepositoryGoalLifetime,
        _SessionGoalLifetime,
    )
    from loushang.harnesswork.runtime import WorkRuntime
    from loushang.harnesswork.types import WorkRun


SnapshotT = TypeVar("SnapshotT", bound=_SnapshotProjection)
EventT = TypeVar("EventT", bound=_EventProjection)
SnapshotCo = TypeVar("SnapshotCo", bound=_SnapshotProjection, covariant=True)
EventCo = TypeVar("EventCo", bound=_EventProjection, covariant=True)


class _HostedBinding(Protocol[SnapshotCo, EventCo]):
    @property
    def identity(self) -> SessionIdentityV1: ...
    @property
    def control(self) -> SessionControlPort | None: ...
    def project_snapshot(self) -> SnapshotCo: ...
    def project_title(self) -> str: ...
    def project_event(self, event: RuntimeEvent[object]) -> EventCo | None: ...
    async def respond_interaction(self, interaction_id: str, outcome: str) -> bool: ...
    async def close(self) -> None: ...


_HostedBindingT = TypeVar("_HostedBindingT", bound=_HostedBinding[Any, Any])


class _ProductResumeInputObservation(Protocol):
    @property
    def input_id(self) -> str: ...
    @property
    def record_id(self) -> str | None: ...
    @property
    def status(self) -> ResumeInputLookupStatusV1: ...


class _SessionServiceAdapter(Generic[SnapshotT, EventT]):
    """Adapt one admitted Product binding through its original Session control."""

    _product_id: str
    _product_label: str
    _snapshot_type: type[SnapshotT]
    _event_type: type[EventT]
    _remember_global_model: ClassVar[logging.Logger | None] = None

    __slots__ = (
        "_binding",
        "_model_lock",
        "_close_lock",
        "_close_task",
        "_cursor",
        "_listeners",
        "_operations",
        "_settled",
        "_submission_mode",
        "_unsubscribe",
        "_unsubscribed",
        "identity",
    )

    def __init__(
        self,
        binding: _HostedBinding[SnapshotT, EventT],
        *,
        execution_submission: bool = False,
    ) -> None:
        self._require_binding(binding)
        if type(execution_submission) is not bool:
            raise TypeError(f"{self._product_label} hosted submission mode is invalid")
        identity = binding.identity
        if type(identity) is not SessionIdentityV1 or identity.product_id != (
            self._product_id
        ):
            raise TypeError(f"{self._product_label} hosted Session identity is invalid")
        self.identity = identity
        self._binding = binding
        self._submission_mode = (
            SessionSubmissionModeV1.EXECUTION
            if execution_submission
            else SessionSubmissionModeV1.LEGACY
        )
        control = binding.control
        self._operations = None if control is None else SessionOperationRuntime(control)
        self._listeners: set[HostedSessionEventListenerV1] = set()
        self._cursor = 0
        self._settled = False
        self._unsubscribed = False
        self._close_task: asyncio.Task[None] | None = None
        self._close_lock = asyncio.Lock()
        self._model_lock = asyncio.Lock()
        if control is None:
            self._unsubscribe = lambda: None
            return
        try:
            unsubscribe = control.subscribe_runtime_events(self._on_runtime_event)
        except BaseException:
            raise TypeError(
                f"{self._product_label} hosted event subscription is unavailable"
            ) from None
        if not callable(unsubscribe):
            raise TypeError(
                f"{self._product_label} hosted event subscription is unavailable"
            )
        self._unsubscribe = unsubscribe

    def display_title(self) -> str | None:
        explicit_title = getattr(self._binding, "project_explicit_title", None)
        if callable(explicit_title) and (title := explicit_title()):
            return title
        if not uses_automatic_title(self.identity):
            return None
        title = self._binding.project_title()
        return None if title == "New Session" else title

    async def snapshot(self) -> SessionSnapshotV1:
        self._require_open()
        try:
            projection = self._binding.project_snapshot()
        except BaseException:
            raise RuntimeError(
                f"{self._product_id}_hosted_snapshot_unavailable"
            ) from None
        if type(projection) is not self._snapshot_type:
            raise RuntimeError(f"{self._product_id}_hosted_snapshot_unavailable")
        return SessionSnapshotV1(
            identity=self.identity,
            title=projection.title,
            cursor=self._cursor,
            revision=projection.revision,
            running=projection.running,
            records=projection.records,
            submission_mode=self._submission_mode,
            user_choice=projection.user_choice,
        )

    def subscribe(
        self,
        listener: HostedSessionEventListenerV1,
    ) -> Callable[[], None]:
        self._require_open()
        if not callable(listener):
            raise TypeError(f"{self._product_label} hosted listener must be callable")
        self._listeners.add(listener)

        def unsubscribe() -> None:
            self._listeners.discard(listener)

        return unsubscribe

    async def start_turn(self, text: str) -> None:
        self._require_open()
        operations = self._require_operations()
        if (await self.list_models()).current_id is None or self._model_lock.locked():
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        await operations.prompt(request=self._prompt_request(text))


    def steer_turn(self, text: str) -> None:
        self._require_open()
        self._require_operations().steer(text)

    def follow_up_turn(self, text: str) -> None:
        self._require_open()
        self._require_operations().follow_up(text)

    def interrupt_turn(self) -> bool:
        self._require_open()
        return False if self._operations is None else self._operations.abort_turn()

    async def respond_interaction(
        self,
        interaction_id: str,
        outcome: InteractionOutcomeV1,
    ) -> bool:
        self._require_open()
        if self._operations is None:
            return False
        mapped = {
            InteractionOutcomeV1.APPROVE: "allow_once",
            InteractionOutcomeV1.ALLOW_SESSION: "allow_session",
            InteractionOutcomeV1.ALLOW_PROJECT: "allow_project",
            InteractionOutcomeV1.ALLOW_USER: "allow_user",
            InteractionOutcomeV1.DENY: "deny",
            InteractionOutcomeV1.CANCEL: "abort",
        }[outcome]
        try:
            result = await self._binding.respond_interaction(interaction_id, mapped)
        except asyncio.CancelledError:
            raise
        except BaseException:
            raise RuntimeError(
                f"{self._product_id}_hosted_interaction_unavailable"
            ) from None
        return result is True

    async def list_models(self) -> SessionModelsV1:
        self._require_open()
        control = self._binding.control
        active_model = getattr(getattr(control, "agent", None), "model", None)
        selection = normalize_model_selection(active_model)
        if not is_usable_model_selection(selection):
            active_model = selection = await get_session_model_selection(control)
        selection = selection if is_usable_model_selection(selection) else None
        current = model_selection_ref(selection) if selection is not None else None
        details = await iter_available_model_details(control)
        if selection is not None:
            details.append(active_model)
        return project_session_models(
            current, details, _thinking_settings(control) if current is not None else None
        )


    async def select_model(
        self, model_id: str, thinking_level: str | None = None,
    ) -> SessionModelsV1:
        self._require_open()
        async with self._model_lock:
            return await self._select_model(model_id, thinking_level)


    async def _select_model(self, model_id: str, thinking_level: str | None) -> SessionModelsV1:
        self._require_open()
        control = self._binding.control
        if getattr(control, "is_streaming", False):
            raise RuntimeError(f"{self._product_id}_model_change_while_running")
        if thinking_level is not None:
            before = await self.list_models()
            setter = getattr(control, "set_thinking_level", None)
            if (
                getattr(control, "is_streaming", False)
                or before.current_id != model_id or before.thinking is None
                or (thinking_level != "default" and thinking_level not in before.thinking.available_levels)
                or not callable(setter)
            ):
                raise ValueError(f"{self._product_id}_thinking_level_unavailable")
            await setter(None if thinking_level == "default" else thinking_level)
        else:
            choices = model_choice_data_from_details(
                await iter_available_model_details(control)
            )
            selected = next(
                (choice.selection for choice in choices if choice.value == model_id), None
            )
            if not is_usable_model_selection(normalize_model_selection(selected)):
                raise ValueError(f"{self._product_id}_model_unavailable")
            await self._apply_selected_model(control, selected)
        result = await self.list_models()
        logger = self._remember_global_model
        if logger is not None:
            settings = getattr(self._binding.control, "settings_manager", None)
            if isinstance(settings, SettingsManager) and result.current_id == model_id:
                choice = next(model for model in result.models if model.id == model_id)
                selection = ModelSelection(choice.provider, choice.endpoint_id, choice.model_id)
                saved = await save_session_model_preference(
                    control, selection, settings_manager=settings,
                    thinking_level=(
                        UNSET if thinking_level is None
                        else cast(ThinkingLevel | None, result.thinking.current_level if result.thinking else None)
                    ),
                )
                if saved.persistence_error is not None:
                    logger.warning("Could not save the default model preference")
        return result


    async def _apply_selected_model(self, control: SessionControlPort | None, selected: object) -> None:
        await apply_session_model_selection(control, selected)

    def _unsubscribe_runtime_events(self) -> None:
        if not self._unsubscribed:
            self._unsubscribed = True
            with suppress(BaseException):
                self._unsubscribe()
            self._listeners.clear()

    async def close(self) -> None:
        async with self._close_lock:
            if self._settled:
                return
            self._unsubscribe_runtime_events()
            if self._close_task is None:
                self._close_task = asyncio.create_task(self._binding.close())
            task = self._close_task
        try:
            await asyncio.shield(task)
        except asyncio.CancelledError:
            raise
        except BaseException:
            async with self._close_lock:
                if self._close_task is task:
                    self._close_task = None
            raise
        async with self._close_lock:
            if self._close_task is task:
                self._settled = True
                self._close_task = None

    async def _lookup_resume_input(
        self,
        query: ResumeInputLookupQueryV1,
        *,
        make_query: Callable[[str, str], object],
        result_type: type[_ProductResumeInputObservation],
    ) -> ResumeInputLookupResultV1:
        """Observe an optional Product lookup for an already scoped caller."""
        if self._close_task is not None:
            raise AppServiceError(AppErrorCodeV1.SESSION_UNAVAILABLE)
        lookup = getattr(self._binding, "lookup_resume_input", None)
        if not inspect.iscoroutinefunction(lookup):
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        result = await lookup(make_query(query.input_id, query.record_digest))
        if type(result) is not result_type:
            raise AppServiceError(AppErrorCodeV1.SESSION_UNAVAILABLE)
        return ResumeInputLookupResultV1(result.input_id, result.record_id, result.status)

    @property
    def closed(self) -> bool:
        return self._unsubscribed

    async def _on_runtime_event(self, event: RuntimeEvent[object]) -> None:
        if self._unsubscribed:
            return
        try:
            projection = self._binding.project_event(event)
        except BaseException:
            projection = None
        else:
            if projection is None:
                return
        if type(projection) is not self._event_type:
            projection = cast(Callable[..., EventT], self._event_type)(
                SessionEventKindV1.ERROR,
                "event_projection_unavailable",
            )
        self._cursor += 1
        hosted_event = SessionEventV1(
            session_id=self.identity.session_id,
            cursor=self._cursor,
            kind=projection.kind,
            text=projection.text,
            interaction_id=projection.interaction_id,
        )
        self._observe_projection(projection, hosted_event)
        for listener in tuple(self._listeners):
            try:
                result = listener(hosted_event)
                if inspect.isawaitable(result):
                    await result
            except asyncio.CancelledError:
                raise
            except Exception:
                continue

    def _observe_projection(self, projection: EventT, event: SessionEventV1) -> None:
        """Synchronous Product observation before optional delivery listeners."""

    @staticmethod
    def _prompt_request(text: str) -> SessionPromptRequest:
        return SessionPromptRequest(text=text, source="appservice")

    def _require_open(self) -> None:
        if self._unsubscribed:
            raise RuntimeError(f"{self._product_id}_hosted_session_closed")

    def _require_operations(self) -> SessionOperationRuntime:
        if self._operations is None:
            from loushang.appserver.protocol import AppErrorCodeV1, AppServiceError

            raise AppServiceError(AppErrorCodeV1.SESSION_UNAVAILABLE)
        return self._operations

    @classmethod
    def _require_binding(cls, binding: object) -> None:
        _require_hosted_binding(binding, label=cls._product_label)


class CodingHostedSessionBindingV1(
    _HostedBinding[CodingHostedSnapshotProjectionV1, CodingHostedEventProjectionV1],
    Protocol,
):
    """Owned Product binding returned by canonical create/resume composition."""


class CodingHostedSessionV1(
    _SessionServiceAdapter[CodingHostedSnapshotProjectionV1, CodingHostedEventProjectionV1]
):
    """Product identity/projections over the existing Session control bridge."""

    __slots__ = ()
    _product_id = "coding"
    _product_label = "Coding"
    _snapshot_type = CodingHostedSnapshotProjectionV1
    _event_type = CodingHostedEventProjectionV1
    _remember_global_model = logging.getLogger("loushang.coding.hosted.service_adapter")

    def __init__(self, binding: CodingHostedSessionBindingV1, *,
        execution_submission: bool = False,
    ) -> None:
        super().__init__(binding, execution_submission=execution_submission)

    async def lookup_resume_input(
        self, query: ResumeInputLookupQueryV1,
    ) -> ResumeInputLookupResultV1:
        """Adapt the optional Product observation; scoped service owns reads."""

        return await self._lookup_resume_input(
            query, make_query=CodingResumeInputLookupQueryV1,
            result_type=CodingResumeInputLookupResultV1,
        )




class _HostedExecutionBinding(Protocol):
    @property
    def execution_available(self) -> bool: ...

    @property
    def current_model(self) -> Model | None: ...

    async def wait_for_title(self) -> None: ...

    def matches_text(self, query: str) -> bool | None: ...

    def _command_session(self) -> AgentProductSession | None: ...

    def permission_context(self) -> PermissionContext: ...

    def create_resource_access(self) -> HostedResourceAccess: ...

    def create_execution_work(
        self, text: str, cancel_requested: Callable[[], bool],
        images: list[ImagePart] | None = None,
        input_metadata: Mapping[str, JSONValue] | None = None,
    ) -> ExecutionWorkV1: ...


_ExecutionBindingT = TypeVar("_ExecutionBindingT", bound=_HostedExecutionBinding)


class _LiveExecutionClaim(Protocol):
    @property
    def execution_claimed(self) -> bool: ...

    @property
    def goal_command_running(self) -> bool: ...

    def claim_execution(self, idle_for_goal: Callable[[], bool]) -> None: ...

    def release_failed_execution_claim(self) -> None: ...


class _GoalAssessmentView(Protocol):
    @property
    def goal(self) -> GoalState: ...
    @property
    def validity(self) -> str: ...
    @property
    def execution_unresolved(self) -> bool: ...


class _GoalCloseoutView(_GoalAssessmentView, Protocol):
    @property
    def reason(self) -> str: ...


class _HostedGoalReadOwner(Protocol):
    @property
    def controller(self) -> GoalController: ...
    @property
    def _work(self) -> WorkRuntime: ...
    async def query(self, goal_id: str) -> _GoalAssessmentView: ...


async def observe_hosted_goal_details(
    owner: _HostedGoalReadOwner | None,
    invocation: _HostedGoalInvocation | None,
    execution_id: str,
    *,
    progress: bool,
    require_open: Callable[[], None],
    project_work: Callable[[MethodWorkObservationV1], MethodWorkObservationV1] | None = None,
) -> GoalObservationV1:
    """Read acknowledged progress or a full Goal assessment from the same owner."""
    if invocation is None:
        return GoalObservationV1("not_started", "not_started")
    if invocation.execution_id != execution_id:
        raise AppServiceError(AppErrorCodeV1.SESSION_UNAVAILABLE)
    advances, model_calls = invocation.advances, invocation._allowance.total_calls
    if not invocation.initialized:
        phase: Literal["initializing", "unavailable", "not_started"] = (
            "initializing" if invocation.initializing else
            "unavailable" if invocation.initialization_failed else "not_started"
        )
        return GoalObservationV1(phase, invocation.reason, advances=advances, model_calls=model_calls)
    goal_id = invocation._goal_id
    if not progress:
        assert owner is not None
    try:
        assert owner is not None
        view = None if progress else await owner.query(goal_id)
        core = owner.controller
        if progress:
            state = core.query(goal_id)
            if len(core.history.batches) > invocation._limits.max_advances:
                raise ValueError("unexpected Goal batch count")
        batches, unresolved = observe_hosted_goal_batches(
            core, owner._work, progress=progress, project_work=project_work,
        )
        reason = invocation.reason
        if progress:
            validity = "unknown" if core.fenced or any(batch.errors for batch in batches) else "not_checked"
            if reason in {"planning", "advancing"}:
                reason = "advancing"
        else:
            assert view is not None
            state = view.goal
            validity = (
                "unknown" if core.fenced or any(batch.recording is None for batch in batches)
                else view.validity
            )
            unresolved = view.execution_unresolved or core.fenced
        result = GoalObservationV1(
            "present", reason, state.id, state.status, state.revision, state.epoch,
            core.history.sequence, validity, unresolved, advances, model_calls, batches,
        )
    except Exception:
        result = GoalObservationV1(
            "unavailable", "goal_observation_unavailable", advances=advances, model_calls=model_calls,
        )

    if not progress:
        require_open()
    return result


class _LiveHostedGoal(Protocol):
    async def interactive_goal_view(self) -> InteractiveGoalViewV1: ...

    async def create_interactive_goal(
        self, target: str, *, check_current: Callable[[], None],
    ) -> object: ...

    def control_interactive_goal(
        self, command: InteractiveGoalCommandV1 | InteractiveGoalReviewSubmissionV1,
        *, check_current: Callable[[], None],
    ) -> InteractiveGoalViewV1: ...

    async def interactive_goal_review(
        self, goal_id: str, *, check_current: Callable[[], None],
    ) -> InteractiveGoalReviewV1: ...


class _DetachedHostedGoal(Protocol):
    @property
    def supports_interactive_goal_recovery(self) -> bool: ...

    async def interactive_goal_recovery(self) -> InteractiveGoalRecoveryV1: ...


class _HostedInteractiveGoalExecution:
    """Route an optional Goal on the same admitted execution attachment."""

    if TYPE_CHECKING:
        def _require_open(self) -> None: ...
        def _allows_interactive_goal(self) -> bool: ...
        def _live_goal_binding(self) -> _LiveHostedGoal | None: ...
        def _detached_goal_binding(self) -> _DetachedHostedGoal | None: ...

    @property
    def supports_interactive_goal(self) -> bool:
        return self._allows_interactive_goal() and self._live_goal_binding() is not None

    @property
    def supports_interactive_goal_recovery(self) -> bool:
        binding = self._detached_goal_binding()
        return (
            self._allows_interactive_goal()
            and binding is not None and binding.supports_interactive_goal_recovery
        )

    async def interactive_goal_recovery(self) -> InteractiveGoalRecoveryV1:
        self._require_open()
        binding = self._detached_goal_binding()
        if not self.supports_interactive_goal_recovery or binding is None:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        return await binding.interactive_goal_recovery()

    def _interactive_goal_binding(self) -> _LiveHostedGoal:
        self._require_open()
        binding = self._live_goal_binding()
        if not self.supports_interactive_goal or binding is None:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        return binding

    async def interactive_goal_status(self) -> InteractiveGoalViewV1:
        return await self._interactive_goal_binding().interactive_goal_view()

    async def create_interactive_goal(
        self, target: str, *, check_current: Callable[[], None],
    ) -> InteractiveGoalViewV1:
        from loushang.harness.session.execution_admission import (
            SessionExecutionUnavailable,
        )
        from loushang.harnesswork.goal import GoalError
        from loushang.harnesswork.integrations.goal_run import (
            GoalAttachmentCleanupPending,
        )

        binding = self._interactive_goal_binding()
        view = await binding.interactive_goal_view()
        check_current()
        if view.availability != "ready":
            return view
        try:
            await binding.create_interactive_goal(target, check_current=check_current)
        except (GoalError, GoalAttachmentCleanupPending, SessionExecutionUnavailable):
            check_current()
            view = await binding.interactive_goal_view()
            if view.availability == "ready":
                raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE) from None
            return view
        return await binding.interactive_goal_view()

    def control_interactive_goal(
        self, command: InteractiveGoalCommandV1 | InteractiveGoalReviewSubmissionV1, *, check_current: Callable[[], None],
    ) -> InteractiveGoalViewV1:
        from loushang.harness.session.execution_admission import (
            SessionExecutionUnavailable,
        )
        from loushang.harnesswork.goal import GoalError

        try:
            return self._interactive_goal_binding().control_interactive_goal(
                command, check_current=check_current,
            )
        except (GoalError, SessionExecutionUnavailable):
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE) from None

    async def interactive_goal_review(
        self, goal_id: str, *, check_current: Callable[[], None],
    ) -> InteractiveGoalReviewV1:
        from loushang.harness.session.execution_admission import (
            SessionExecutionUnavailable,
        )
        from loushang.harnesswork.goal import GoalError

        try:
            return await self._interactive_goal_binding().interactive_goal_review(
                goal_id, check_current=check_current,
            )
        except (GoalError, SessionExecutionUnavailable):
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE) from None

class _ExecutionSessionServiceAdapter(
    _SessionServiceAdapter[SnapshotT, EventT],
    Generic[SnapshotT, EventT, _ExecutionBindingT],
):
    """Publish and settle the optional execution stream on one Hosted Session."""

    _legacy_turns = True
    _observe_work_run = staticmethod(observe_hosted_work_run)
    _observe_goal_details = staticmethod(observe_hosted_goal_details)
    _detached_goal_type: ClassVar[type[_DetachedHostedGoal] | None] = None
    _restore_type: ClassVar[type[_HostedDeferredSession[Any, Any, Any, Any, Any, Any]] | None] = None
    _session_commands_factory: ClassVar[
        Callable[[AgentProductSession], HostedSessionCommands[AgentProductSession]] | None
    ] = None

    _execution_live_type: ClassVar[type[_LiveExecutionClaim]]

    if TYPE_CHECKING:
        _product_binding: _ExecutionBindingT

    def __init__(
        self,
        binding: _ExecutionBindingT,
        *,
        owner: _HostedBinding[SnapshotT, EventT] | None = None,
    ) -> None:
        self._initialize_execution(binding, owner=owner)

    def _initialize_execution(
        self,
        binding: _ExecutionBindingT,
        *,
        owner: _HostedBinding[SnapshotT, EventT] | None,
        prepare: Callable[[], None] | None = None,
        scoped_admission: tuple[object, type[object], str] | None = None,
    ) -> None:
        live_type = self._execution_live_type
        if scoped_admission is not None:
            configuration, allowed_type, rejection = scoped_admission
            if type(binding) is not live_type or type(configuration) is not allowed_type:
                raise TypeError(rejection)
        if not self.accepts_binding(binding):
            raise TypeError(f"execution requires a {self._product_label} Product binding")
        live = cast(_LiveExecutionClaim, binding) if type(binding) is live_type else None
        source = cast(_HostedBinding[SnapshotT, EventT], binding)
        if owner is not None:
            _require_execution_close_owner(source, owner)
        self._product_binding = binding
        self._live_binding = live
        self._permission_receipt = PermissionReceipt()
        # Command adapters are per call. Only the binding outlives a lost reply.
        self._queue_receipts: dict[str, tuple[str, bool]] = {}
        if live is not None:
            live.claim_execution(self._idle_for_interactive_goal)
        try:
            self._resource_access: HostedResourceAccess | None = None
            self._content: set[Callable[[ExecutionContentEventV1], None]] = set()
            self._draft = ""
            self._truncated = False
            self._closing = False
            self._execution_close_task: asyncio.Task[None] | None = None
            super().__init__(
                source if owner is None else owner, execution_submission=live is None,
            )
            try:
                self._start_execution_observation(source)
                if prepare is not None:
                    prepare()
            except BaseException:
                self._unsubscribe_runtime_events()
                raise
        except BaseException:
            if live is not None:
                live.release_failed_execution_claim()
            raise

    @classmethod
    def accepts_binding(cls, binding: object) -> bool:
        return type(binding) in (cls._execution_live_type, cls._detached_goal_type)

    def _allows_interactive_goal(self) -> bool:
        return False

    def _live_goal_binding(self) -> _LiveHostedGoal | None:
        # Live Goal operations borrow the same binding that claimed execution.
        return cast("_LiveHostedGoal | None", self._live_binding)

    def _detached_goal_binding(self) -> _DetachedHostedGoal | None:
        binding, detached_type = self._product_binding, self._detached_goal_type
        if detached_type is not None and isinstance(binding, detached_type):
            return binding
        return None

    def _idle_for_interactive_goal(self) -> bool:
        if not self._allows_interactive_goal() or self._closing or self._model_lock.locked():
            return False
        state = self._guard.state
        return state is None or state.status.terminal

    async def _select_model(
        self, model_id: str, thinking_level: str | None = None,
    ) -> SessionModelsV1:
        if self._live_binding is not None and self._live_binding.goal_command_running:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        await self._product_binding.wait_for_title()
        state = self._guard.state
        if state is not None and not state.status.terminal:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        return await super()._select_model(model_id, thinking_level)

    def _start_execution_observation(self, source: _HostedBinding[SnapshotT, EventT]) -> None:
        self._activity: tuple[str, _TurnActivity] | None = None
        self._projection = source.project_snapshot()
        self._guard = ExecutionGuardV1(source_cursor=self._complete_source)

    def require_submission_ready(self) -> None:
        self._require_open()
        if not self._product_binding.execution_available:
            raise AppServiceError(AppErrorCodeV1.SESSION_UNAVAILABLE)
        if self._model_lock.locked() or not is_usable_model_selection(
            normalize_model_selection(self._product_binding.current_model)
        ):
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)

    def _resources(self) -> HostedResourceAccess:
        if self._resource_access is None:
            self._resource_access = self._product_binding.create_resource_access()
        return self._resource_access

    def resource_submission_digest(self, submission_id: str) -> str | None:
        try:
            return self._resources().submission_digest(submission_id)
        except (ValueError, OSError):
            raise AppServiceError(AppErrorCodeV1.RESOURCE_UNAVAILABLE) from None

    def require_resource_input(self, refs: tuple[ResourceRefV1, ...]) -> None:
        model = self._product_binding.current_model
        if self._resources().images(refs) and (not model or not model.supports_image_input):
            raise AppServiceError(AppErrorCodeV1.IMAGE_INPUT_UNSUPPORTED)

    def session_resource(self, query: SessionResourceQueryV1) -> SessionResourceResultV1:
        self._require_open()
        return self._resources().exchange(query)

    def matches_text(self, query: str) -> bool | None:
        self._require_open()
        return self._product_binding.matches_text(query)

    def _require_session_commands(self) -> HostedSessionCommands[AgentProductSession]:
        self._require_open()
        make_commands = type(self)._session_commands_factory
        session = self._product_binding._command_session() if make_commands is not None else None
        if make_commands is None or session is None:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        return make_commands(session)

    def _commands_are_detached(self) -> bool:
        """History-only bindings have no live command runtime. Reads must not activate one."""
        self._require_open()
        return type(self)._session_commands_factory is not None and self._product_binding._command_session() is None

    async def session_command_catalog(self, prefix: str) -> SessionCommandCatalogV1:
        if prefix == "/queue" and self._commands_are_detached():
            from ._session_commands import QUEUE_CONTROL

            return SessionCommandCatalogV1((QUEUE_CONTROL,))
        if prefix == "/permissions" and type(self)._session_commands_factory is not None:
            self._require_open()
            return SessionCommandCatalogV1((SessionCommandChoiceV1(
                "permissions", "Manage Session permissions", "command-control-v1",
                (), "", "requires_command_control_v1",
            ),))
        if self._commands_are_detached():
            from ._session_commands import history_catalog

            return history_catalog(prefix, restore=self._restore_type is not None)
        catalog = await self._require_session_commands().catalog(prefix)
        if self._failed_turn() is None or prefix in {"/jobs", "/queue"}:
            return catalog
        entry = SessionCommandChoiceV1("recovery", "Review failed turn", "builtin", (), "", None, True)
        rest = tuple(c for c in catalog.commands if c.name != "recovery")
        return SessionCommandCatalogV1((entry, *rest[:127]), catalog.completions, catalog.truncated or len(rest) > 127)

    def _failed_turn(self) -> tuple[str, _TurnActivity] | None:
        """A previous prompt's observations never apply to a later command or turn."""
        state = self._guard.state
        if (self._activity and state and state.status is ExecutionStatusV1.FAILED
                and self._activity[0] == state.execution_id and self._activity[1].failed_reply):
            return self._activity
        return None

    async def control_permissions(self, action: str) -> SessionCommandResultV1:
        """Use the attached Session's resolver without creating an Execution."""
        from ._session_permissions import permission_control

        self._require_open()
        binding = self._product_binding
        if type(self)._session_commands_factory is None:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        write = bool(action) and not action.startswith("inspect:")
        if write:
            state = self._guard.state
            if (state is not None and not state.status.terminal) or self._model_lock.locked():
                raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
            if self._live_binding is not None and self._live_binding.goal_command_running:
                raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        try:
            if write:
                # Share admission with model changes, submissions and interactive goals.
                async with self._model_lock:
                    return await permission_control(binding.permission_context(), action, self._permission_receipt)
            return await permission_control(binding.permission_context(), action, self._permission_receipt)
        except (OSError, ValueError, RuntimeError, KeyError) as error:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE) from error

    def control_command(self, invocation: SessionCommandInvocationV1) -> SessionCommandResultV1:
        if invocation.name == "queue" and not invocation.args and self._commands_are_detached():
            return SessionCommandResultV1.from_data({"version": "detached", "steering": [], "followUp": []})
        if invocation.name == "jobs" and not invocation.args and self._commands_are_detached():
            return SessionCommandResultV1.from_data({"commands": []})
        result = self._require_session_commands().control(invocation, self._queue_receipts)
        elapsed = self._guard.elapsed_seconds
        state = self._guard.state
        if elapsed is None or state is None or invocation.name not in {"jobs", "queue"}:
            return result
        # Attach only to unpaged reads. Queue versions and withdrawal receipts stay immutable.
        if invocation.name == "queue" and (invocation.args or "part" in result.data):
            return result
        activity = self._activity
        phase = activity[1].current if activity and activity[0] == state.execution_id else "running"
        try:
            return SessionCommandResultV1.from_data({
                **result.data, "execution_elapsed": round(elapsed, 1),
                "activity": phase, "activity_id": state.execution_id,
            })
        except ValueError:
            return result

    def _read_detached_command(self, name: str, args: str) -> dict[str, object]:
        raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)

    async def read_session_command(self, invocation: SessionCommandInvocationV1) -> SessionCommandResultV1:
        if invocation.name == "recovery":
            self._require_open()
            turn = self._failed_turn()
            if turn is None or invocation.args:
                raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
            execution_id, activity = turn
            return SessionCommandResultV1.from_data({
                "command": "recovery", "status": "ok", "executionId": execution_id,
                "canContinue": self._product_binding.execution_available,
                "results": activity.results,
            })
        if self._commands_are_detached():
            try:
                fields = self._read_detached_command(invocation.name, invocation.args)
                return SessionCommandResultV1.from_data({
                    "status": "ok", "command": invocation.name, "detached": True, **fields,
                })
            except (ValueError, OSError, RuntimeError) as exc:
                raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE) from exc
        return await self._require_session_commands().read(invocation)

    def _admit_session_command(
        self, invocation: SessionCommandInvocationV1,
    ) -> HostedSessionCommands[AgentProductSession]:
        commands = self._require_session_commands()
        if not self._product_binding.execution_available or self._model_lock.locked():
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        commands.require_ready(invocation)
        return commands

    def require_command_ready(self, invocation: SessionCommandInvocationV1) -> None:
        if invocation.name == "restore" and self._restore_type is not None:
            self.require_submission_ready()
            if (invocation.args or not self._commands_are_detached()
                    or not isinstance(self._product_binding, self._restore_type)):
                raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
            return
        self._admit_session_command(invocation)

    def start_execution(self, request: ExecutionRequestV1) -> None:
        if request.command is not None:
            if request.command.name == "restore" and self._restore_type is not None:
                self.require_command_ready(request.command)
                binding = self._product_binding
                assert isinstance(binding, self._restore_type)
                self._guard.start(request, _RestoreWork(binding))
                return
            commands = self._admit_session_command(request.command)
            self._guard.start(request, commands.create_work(request.command, self._product_binding.wait_for_title))
            return
        self.require_submission_ready()
        metadata = {
            SUBMISSION_ID: request.submission_id,
            SUBMISSION_DIGEST: ExecutionInputV1(request.text, request.resource_refs).digest(),
            **self._resources().input_metadata(request.resource_refs),
        } if request.resource_refs and request.submission_id is not None else None
        images = self._resources().images(request.resource_refs) if request.resource_refs else None
        text = request.text if request.text or images else "Use the attached Session resources."
        work = self._product_binding.create_execution_work(
            text, lambda: self._guard.interrupt_requested, images, metadata
        )
        self._guard.start(request, work)
        if isinstance(work, _HostedAgentExecutionWork):
            self._activity = (request.execution_id, work.activity)

    def _observe_method_execution(
        self, runtime: WorkRuntime, execution_id: str,
        *, read_latest: Callable[[], _HostedMethodInvocation | None], max_steps: int,
    ) -> MethodWorkObservationV1:
        try:
            run = runtime.get_run_for_operation(execution_id)
        except Exception:
            return MethodWorkObservationV1("unknown", errors=("work_observation_unavailable",))
        if run is not None:
            return self._observe_work_run(runtime, run, max_steps=max_steps)
        latest, state = read_latest(), self.execution_state
        if latest is not None and latest.execution_id == execution_id and latest.not_submitted:
            return MethodWorkObservationV1("not_submitted")
        if (
            state is not None and state.execution_id == execution_id and not state.status.terminal
            and not state.interrupt_requested and latest is not None
            and (latest.task is None or not latest.task.done())
        ):
            return MethodWorkObservationV1("not_yet_observed")
        return MethodWorkObservationV1("unknown")

    @property
    def execution_state(self) -> ExecutionStateV1 | None:
        return self._guard.state

    async def wait_execution(self, execution_id: str) -> ExecutionOutcomeV1:
        return await self._guard.wait(execution_id)

    def subscribe_execution_observation(
        self, listener: Callable[[ExecutionObservationV1], None]
    ) -> Callable[[], None]:
        self._require_open()
        return self._guard.subscribe_observation(listener)

    def interrupt_execution(self, execution_id: str, mode: InterruptModeV1) -> bool:
        if mode is not InterruptModeV1.WHOLE_EXECUTION:
            self._require_legacy_turns()
        self._require_open()
        return self._guard.interrupt(execution_id, mode)

    async def retry_execution_settlement(self, execution_id: str) -> None:
        await self._guard.retry_settlement(execution_id)

    async def start_turn(self, text: str) -> None:
        self._require_legacy_turns()
        execution_id = "legacy-" + uuid4().hex
        self.start_execution(ExecutionRequestV1(execution_id, text))
        outcome = await self.wait_execution(execution_id)
        if isinstance(outcome.legacy_result, AppFailureV1):
            raise AppServiceError(outcome.legacy_result.code)

    def steer_turn(self, text: str) -> None:
        """An execution-backed Session cannot infer a target from arrival time."""
        raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)

    def steer_observed_turn(self, text: str, observed_cursor: int | None) -> None:
        """Check the displayed run and enqueue without yielding to another execution."""
        self._require_legacy_turns()
        state, activity = self._guard.state, self._activity
        if (
            state is None or state.status is not ExecutionStatusV1.RUNNING
            or state.interrupt_requested or activity is None or activity[0] != state.execution_id
            or activity[1].started_at_cursor is None or observed_cursor is None
            or not activity[1].started_at_cursor <= observed_cursor <= self._cursor
        ):
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        super().steer_turn(text)

    def follow_up_turn(self, text: str) -> None:
        self._require_legacy_turns()
        super().follow_up_turn(text)

    def interrupt_turn(self) -> bool:
        self._require_legacy_turns()
        self._require_open()
        state = self._guard.state
        return state is not None and self._guard.interrupt(
            state.execution_id, InterruptModeV1.LEGACY_TURN_ONLY
        )

    def _require_legacy_turns(self) -> None:
        if not self._legacy_turns:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)

    async def snapshot_execution(self) -> ExecutionSourceSnapshotV1:
        self._require_open()
        projection, observation = self._projection, self._guard.observation
        return ExecutionSourceSnapshotV1(
            source=SessionSnapshotV1(
                identity=self.identity,
                title=projection.title,
                cursor=self._cursor,
                revision=projection.revision,
                running=observation.status is ExecutionStatusV1.RUNNING,
                records=projection.records,
                user_choice=projection.user_choice,
            ),
            observation=observation,
            draft=self._draft
            if observation.status is ExecutionStatusV1.RUNNING
            else "",
            truncated=self._truncated or projection.truncated,
        )

    def subscribe_execution_content(
        self, listener: Callable[[ExecutionContentEventV1], None]
    ) -> Callable[[], None]:
        self._require_open()
        if not callable(listener):
            raise TypeError("execution content listener must be callable")
        self._content.add(listener)
        return lambda: self._content.discard(listener)

    def _observe_projection(
        self, projection: EventT, event: SessionEventV1
    ) -> None:
        activity, state = self._activity, self._guard.state
        if activity is not None and state is not None and activity[0] == state.execution_id:
            if event.kind is SessionEventKindV1.TURN_STARTED:
                activity[1].started_at_cursor = event.cursor
            elif event.kind in {SessionEventKindV1.TURN_COMPLETED, SessionEventKindV1.TURN_INTERRUPTED}:
                # Retire before listeners or automatic recovery can start another run.
                activity[1].end_turn()
        self._projection = self._binding.project_snapshot()
        if event.kind is SessionEventKindV1.ASSISTANT_DELTA:
            text = self._draft + (event.text or "")
            self._truncated |= len(text) > 16_384 or projection.truncated
            self._draft = text[:16_384]
        elif event.kind in {
            SessionEventKindV1.ASSISTANT_MESSAGE,
            SessionEventKindV1.TURN_STARTED,
            SessionEventKindV1.TURN_COMPLETED,
            SessionEventKindV1.TURN_INTERRUPTED,
        }:
            self._draft = ""
            self._truncated = False
        observation = self._guard.observation
        envelope = ExecutionContentEventV1(
            event,
            observation.execution_id
            if observation.status is ExecutionStatusV1.RUNNING
            else None,
        )
        for listener in tuple(self._content):
            try:
                listener(envelope)
            except Exception:
                self._content.discard(listener)

    def _complete_source(self) -> int:
        self._projection = self._binding.project_snapshot()
        self._draft = ""
        self._truncated = False
        return self._cursor

    async def close(self) -> None:
        self._closing = True
        task = self._execution_close_task
        if task is None or _task_failed_or_cancelled(task):
            task = asyncio.create_task(self._close_execution())
            task.add_done_callback(_observe_task_result)
            self._execution_close_task = task
        await asyncio.shield(task)

    async def _close_execution(self) -> None:
        state = self._guard.state
        if state is not None and not state.status.terminal:
            self._guard.interrupt(state.execution_id, InterruptModeV1.WHOLE_EXECUTION)
            await self._guard.retry_settlement(state.execution_id)
        await self._dispose_execution_resources()
        await super().close()
        self._content.clear()
        self._release_execution_resources()

    async def _dispose_execution_resources(self) -> None:
        """Close Product work after invocation settlement and before closing the Session."""

    def _release_execution_resources(self) -> None:
        """Drop retained Product work references after the Session closes successfully."""
        if self._resource_access is not None:
            self._resource_access.close()

    def _require_open(self) -> None:
        super()._require_open()
        if self._closing:
            raise RuntimeError(f"{self._product_id}_hosted_session_closed")


def _require_hosted_binding(binding: object, *, label: str) -> None:
    for name in ("project_snapshot", "project_event"):
        if not callable(getattr(binding, name, None)):
            raise TypeError(f"{label} hosted Session binding is invalid")
    for name in ("respond_interaction", "close"):
        if not inspect.iscoroutinefunction(getattr(binding, name, None)):
            raise TypeError(f"{label} hosted Session binding is invalid")
    try:
        control = cast(
            _HostedBinding[_SnapshotProjection, _EventProjection], binding
        ).control
    except BaseException:
        raise TypeError(f"{label} hosted Session binding is invalid") from None
    if control is None:
        return
    for name in (
        "subscribe_runtime_events",
        "prompt",
        "wait_for_idle",
        "steer",
        "follow_up",
        "abort",
    ):
        if not callable(getattr(control, name, None)):
            raise TypeError(f"{label} hosted Session control is invalid")


__all__: list[str] = []


def canonical_resume_reference(
    request: SessionOpenSpecV1,
    projections: tuple[SessionIdentityProjectionV1, ...],
    *,
    scope: SessionDiscoveryScope,
    limit: int,
    missing_is_authoritative: bool,
    label: str,
) -> SessionCandidateRefV1:
    """Require a unique canonical candidate for the requested Session."""
    if (
        not isinstance(projections, tuple)
        or len(projections) > limit
        or any(type(item) is not SessionIdentityProjectionV1 for item in projections)
    ):
        raise ValueError(f"{label} hosted candidate catalog is invalid")
    same_session = tuple(
        item for item in projections
        if item.scope is scope
        and item.mode is SessionCandidateMode.CANONICAL
        and type(item.envelope) is SessionIdentityEnvelopeV1
        and item.envelope.session_id == request.session_id
    )
    if not same_session and missing_is_authoritative:
        raise HostedSessionResolutionErrorV1(HostedSessionResolutionFailureV1.MISSING)
    if len(same_session) == 1:
        [candidate] = same_session
        envelope = candidate.envelope
        assert type(envelope) is SessionIdentityEnvelopeV1
        if (
            envelope.product_id == request.product_id
            and envelope.continuity_id == request.continuity_id
        ):
            return candidate.reference
    raise ValueError(f"{label} hosted Session candidate is unavailable")


def _validate_foreground_binding(
    binding: object,
    key: SessionBindingKeyV1,
    *,
    label: str,
) -> None:
    try:
        identity = cast(
            _HostedBinding[_SnapshotProjection, _EventProjection], binding
        ).identity
        control = cast(
            _HostedBinding[_SnapshotProjection, _EventProjection], binding
        ).control
    except BaseException:
        raise TypeError(f"{label} hosted Session binding is invalid") from None
    if (
        type(identity) is not SessionIdentityV1
        or identity.product_id != key.product_id
        or identity.continuity_id != key.continuity_id
        or identity.session_id != key.session_id
    ):
        raise TypeError(f"{label} hosted Session identity is invalid")
    for name in ("project_snapshot", "project_event"):
        if not callable(getattr(binding, name, None)):
            raise TypeError(f"{label} hosted Session binding is invalid")
    for name in ("respond_interaction", "close"):
        if not inspect.iscoroutinefunction(_method_descriptor(binding, name)):
            raise TypeError(f"{label} hosted Session binding is invalid")
    if control is None:
        return
    for name in (
        "subscribe_runtime_events",
        "prompt",
        "wait_for_idle",
        "steer",
        "follow_up",
        "abort",
    ):
        if not callable(getattr(control, name, None)):
            raise TypeError(f"{label} hosted Session control is invalid")


def _foreground_selection_identity(
    original: SessionIdentityV1, request: SessionOpenSpecV1,
) -> SessionIdentityV1:
    """Keep the canonical Session identity and project only the admitted scope."""
    return replace(original, scope=request.scope, scope_fingerprint=request.scope_fingerprint)


class _LeasedForegroundBinding(Generic[SnapshotT, EventT]):
    """Own the profile lease and the exact Session that it was issued for."""

    __slots__ = (
        "_binding", "_close_lock", "_close_task", "_identity", "_lease",
        "_lease_closed", "_runtime", "_runtime_closed", "_execution_projection",
    )

    _binding: _HostedBinding[SnapshotT, EventT]
    _close_lock: asyncio.Lock
    _close_task: asyncio.Task[None] | None
    _identity: SessionIdentityV1 | None
    _lease: AppHostSessionLeaseV1
    _lease_closed: bool
    _runtime: AppHostRuntimeV1
    _runtime_closed: bool
    _execution_projection: tuple[object, ...] | None

    def __init__(
        self,
        *,
        runtime: AppHostRuntimeV1,
        lease: AppHostSessionLeaseV1,
        binding: _HostedBinding[SnapshotT, EventT],
        identity: SessionIdentityV1 | None = None,
    ) -> None:
        self._runtime = runtime
        self._lease = lease
        self._binding = binding
        self._identity = identity
        self._lease_closed = False
        self._runtime_closed = False
        self._close_lock = asyncio.Lock()
        self._close_task = None
        self._execution_projection = None

    @property
    def identity(self) -> SessionIdentityV1:
        return self._binding.identity if self._identity is None else self._identity

    @property
    def control(self) -> SessionControlPort | None:
        return self._binding.control

    def project_snapshot(self) -> SnapshotT:
        return self._binding.project_snapshot()

    def project_explicit_title(self) -> str | None:
        getter = getattr(self._binding, "project_explicit_title", None)
        return getter() if callable(getter) else None

    def project_title(self) -> str:
        getter = getattr(self._binding, "project_title", None)
        return getter() if callable(getter) else self._binding.project_snapshot().title

    def project_event(self, event: RuntimeEvent[object]) -> EventT | None:
        return self._binding.project_event(event)

    async def respond_interaction(self, interaction_id: str, outcome: str) -> bool:
        return await self._binding.respond_interaction(interaction_id, outcome)

    def _seal_execution_projection(
        self,
        request: SessionOpenSpecV1,
        *,
        original: SessionIdentityV1,
        runtime: AppHostRuntimeV1,
        profile_id: str,
        admits: Callable[[SessionOpenSpecV1], bool],
    ) -> None:
        """Bind the admitted scope to this exact runtime, lease, and control."""
        if (
            self._runtime is not runtime
            or self._lease.profile_id != profile_id
            or self._lease.profile_binding is not self._binding
            or self._lease.binding_key != _session_binding_key(original)
            or not admits(request)
            or self.identity != _foreground_selection_identity(original, request)
            or not session_identity_matches_open(request, self.identity)
            or self._execution_projection is not None
            or self._close_task is not None
        ):
            raise ValueError("invalid managed execution projection")
        self._execution_projection = (
            self._binding, self._lease, self._runtime, original, self.identity,
            self.control, self._lease.profile_id, self,
        )

    async def close(self) -> None:
        async with self._close_lock:
            if self._runtime_closed:
                return
            task = self._close_task = _get_close_task(
                self._close_task, self._close_once
            )
        await await_owned_task(task)

    async def _close_once(self) -> None:
        if not self._lease_closed:
            await self._lease.close()
            self._lease_closed = True
        if not self._runtime_closed:
            await self._runtime.close_session(self._lease.binding_key)
            self._runtime_closed = True


class _ForegroundWorkspaceCatalog(Protocol):
    def admits(self, scope: HostedSessionDiscoveryScopeV1) -> bool: ...

    async def workspace_identities(
        self, fingerprint: str, scope: SessionDiscoveryScope, *, limit: int
    ) -> tuple[SessionIdentityProjectionV1, ...]: ...


def _owns_execution_projection(
    owner: _LeasedForegroundBinding[Any, Any], binding: object,
) -> bool:
    """Check that the same admitted lease still owns the projected control."""
    proof = owner._execution_projection
    return bool(
        proof is not None and proof[7] is owner and binding is owner._binding is proof[0]
        and owner._lease is proof[1] and owner._runtime is proof[2]
        and owner._binding.identity == proof[3] and owner.identity == proof[4]
        and owner.control is proof[5]
        and owner._lease.profile_binding is binding
        and owner._lease.profile_id == proof[6]
        and owner._lease.binding_key == SessionBindingKeyV1(
            owner.identity.product_id, owner.identity.continuity_id, owner.identity.session_id
        )
        and owner._close_task is None
    )


def _require_execution_close_owner(
    binding: _HostedBinding[SnapshotT, EventT],
    owner: _HostedBinding[SnapshotT, EventT],
) -> None:
    lease = (
        cast(_LeasedForegroundBinding[SnapshotT, EventT], owner)
        if type(owner) is _LeasedForegroundBinding else None
    )
    projected = lease is not None and _owns_execution_projection(lease, binding)
    if (
        owner.control is not binding.control
        or (lease is not None and lease._identity is not None and not projected)
        or (owner.identity != binding.identity and not projected)
    ):
        raise ValueError("execution close owner must own the exact Product binding")


_ExecutionPortT = TypeVar("_ExecutionPortT", bound=HostedExecutionPortV1)


def _execution_port_selector(
    port_type: type[_ExecutionPortT],
) -> Callable[[HostedSessionPortV1], _ExecutionPortT | None]:
    def select(port: HostedSessionPortV1) -> _ExecutionPortT | None:
        return port if isinstance(port, port_type) else None

    return select


def _bind_hosted_execution_profile(
    application_id: str,
    port: (
        Callable[[HostedSessionPortV1], HostedExecutionPortV1 | None]
        | type[HostedExecutionPortV1]
    ),
    *,
    service_instance_id: str | None,
    limits: ExecutionLimitsV1,
    scoped_work: Literal["method", "goal"] | None = None,
) -> HostedExecutionServiceBindingV1:
    """Bind an explicit application profile to the same Session for all its ports."""
    select = _execution_port_selector(port) if isinstance(port, type) else port
    method = (
        cast("Callable[[HostedSessionPortV1], HostedMethodWorkPortV1 | None]", select)
        if scoped_work == "method" else None
    )
    goal = (
        cast("Callable[[HostedSessionPortV1], HostedGoalPortV1 | None]", select)
        if scoped_work == "goal" else None
    )
    return HostedExecutionServiceBindingV1._for_profile(
        application_id, select, service_instance_id=service_instance_id, limits=limits,
        select_work_port=method, select_goal_port=goal,
    )


class _ForegroundExecutionSessionPort(HostedSessionPortV1, HostedExecutionPortV1, Protocol):
    @classmethod
    def accepts_binding(cls, binding: object) -> bool: ...


@dataclass(frozen=True, slots=True)
class _ForegroundExecutionPublication(Generic[SnapshotT, EventT]):
    """Publish the port appropriate to the Session held by the profile lease."""

    publish_execution: type[_ForegroundExecutionSessionPort]
    select_execution: Callable[[HostedSessionPortV1], HostedExecutionPortV1 | None] = field(init=False)
    history_type: type[object] = CodingHostedHistoryBindingV1
    publish_history: Callable[[_LeasedForegroundBinding[SnapshotT, EventT]], HostedSessionPortV1] = (
        lambda owner: CodingHostedSessionV1(
            cast(CodingHostedSessionBindingV1, owner), execution_submission=True,
        )
    )

    def __post_init__(self) -> None:
        object.__setattr__(self, "select_execution", _execution_port_selector(self.publish_execution))

    def bind_service(
        self, application_id: str, *, service_instance_id: str | None,
        limits: ExecutionLimitsV1,
    ) -> HostedExecutionServiceBindingV1:
        return _bind_hosted_execution_profile(
            application_id, self.select_execution, service_instance_id=service_instance_id,
            limits=limits,
        )

    def publish(
        self, binding: object, owner: _LeasedForegroundBinding[SnapshotT, EventT], *, product_label: str,
    ) -> HostedSessionPortV1:
        if type(binding) is self.history_type:
            return self.publish_history(owner)
        if not self.publish_execution.accepts_binding(binding):
            raise TypeError(f"execution requires a {product_label} Product Session")
        create = cast("Callable[..., _ForegroundExecutionSessionPort]", self.publish_execution)
        return create(binding, owner=owner)


class _ForegroundSessionResolver(Generic[SnapshotT, EventT]):
    """Admit, attach and publish a foreground binding under one AppHost owner."""

    __slots__ = (
        "_runtime", "_sessions", "_profile_id", "_operation_id", "_scopes",
        "_managed_selection", "_open_consumed", "_scoped_work", "_execution_enabled",
    )

    _product_id: str
    _product_label: str
    _candidate_limit: int
    _cleanup_error: str
    _select_workspace_catalog: staticmethod[[object], _ForegroundWorkspaceCatalog | None]
    _require_managed_selection: staticmethod[
        [bool, object, str, tuple[HostedSessionDiscoveryScopeV1, ...] | None], None
    ]
    _method_type: ClassVar[type[object]]
    _publish_session: staticmethod[[_LeasedForegroundBinding[SnapshotT, EventT]], HostedSessionPortV1]
    _load_live_type: staticmethod[[], type[_LiveExecutionClaim]]
    _load_work: staticmethod[[Literal["Goal", "Method"]], Callable[..., HostedSessionPortV1]]
    _load_execution: staticmethod[[], _ForegroundExecutionPublication[SnapshotT, EventT]]
    _managed_resolver_type: ClassVar[type[_ForegroundSessionResolver[Any, Any]]]

    def __init__(
        self,
        *,
        runtime: AppHostRuntimeV1,
        sessions: SessionIdentityCatalogPortV1,
        profile_id: str,
        operation_id_factory: Callable[[], str],
        admitted_scopes: tuple[HostedSessionDiscoveryScopeV1, ...] | None = None,
        execution: bool = False,
        method: object = None,
        goal: object = None,
        managed_selection: bool = False,
    ) -> None:
        from loushang.apphost.runtime import AppHostRuntimeV1

        if type(runtime) is not AppHostRuntimeV1:
            raise TypeError(f"{self._product_label} hosted resolver AppHost Runtime is invalid")
        if not callable(operation_id_factory):
            raise TypeError(f"{self._product_label} hosted resolver operation factory is invalid")
        require_admitted_scopes(admitted_scopes, self._product_id)
        self._require_managed_selection(managed_selection, sessions, profile_id, admitted_scopes)
        if type(execution) is not bool:
            raise TypeError(f"invalid {self._product_label} execution activation")
        if method is not None and (type(method) is not self._method_type or not execution):
            raise ValueError("invalid hosted Method resolver configuration")
        self._runtime = runtime
        self._sessions = sessions
        self._profile_id = profile_id
        self._operation_id = operation_id_factory
        self._scopes = admitted_scopes
        self._managed_selection = managed_selection
        self._open_consumed = False
        self._scoped_work: tuple[Literal["Goal", "Method"], object] | None = None
        if goal is not None:
            self._scoped_work = ("Goal", goal)
        elif method is not None:
            self._scoped_work = ("Method", method)
        self._execution_enabled = execution

    @classmethod
    def execution_claimed(cls, binding: object) -> bool:
        return type(binding) is cls._load_live_type() and cast(_LiveExecutionClaim, binding).execution_claimed

    def admits(self, request: SessionOpenSpecV1) -> bool:
        scope = HostedSessionDiscoveryScopeV1(
            request.product_id, request.scope, request.scope_fingerprint,
        )
        workspace_catalog = self._select_workspace_catalog(self._sessions)
        if workspace_catalog is not None:
            return workspace_catalog.admits(scope)
        return self._scopes is None or scope in self._scopes

    def _seal_managed_execution(
        self,
        owner: _LeasedForegroundBinding[SnapshotT, EventT],
        request: SessionOpenSpecV1,
    ) -> None:
        if type(owner) is not _LeasedForegroundBinding:
            raise ValueError("invalid managed execution owner")
        original = owner._binding.identity
        if (
            type(self) is not self._managed_resolver_type
            or not self._managed_selection
            or not self._execution_enabled
        ):
            raise ValueError("invalid managed execution projection")
        owner._seal_execution_projection(
            request, original=original, runtime=self._runtime,
            profile_id=self._profile_id, admits=self.admits,
        )

    async def open_session(self, request: SessionOpenSpecV1) -> HostedSessionPortV1:
        async with self._open_binding(request) as owner:
            if self._scoped_work is not None:
                kind, configuration = self._scoped_work
                binding = owner._binding
                live_type = self._load_live_type()
                publish = self._load_work(kind)
                if type(binding) is not live_type:
                    raise TypeError(f"hosted {kind} requires a fresh {self._product_label} Session")
                return publish(binding, configuration, owner=owner)
            if self._execution_enabled:
                publication = self._load_execution()
                if self._managed_selection:
                    self._seal_managed_execution(owner, request)
                return publication.publish(
                    owner._binding, owner, product_label=self._product_label,
                )
            return self._publish_session(owner)

    @asynccontextmanager
    async def _open_binding(
        self, request: SessionOpenSpecV1
    ) -> AsyncIterator[_LeasedForegroundBinding[SnapshotT, EventT]]:
        if type(request) is not SessionOpenSpecV1 or request.product_id != self._product_id:
            raise ValueError(f"{self._product_label} hosted open request is invalid")
        if not self.admits(request):
            raise HostedSessionResolutionErrorV1(HostedSessionResolutionFailureV1.UNAVAILABLE)
        if self._scoped_work is not None:
            if request.session_id is not None or self._open_consumed:
                raise HostedSessionResolutionErrorV1(HostedSessionResolutionFailureV1.UNAVAILABLE)
            self._open_consumed = True
        workspace_catalog = self._select_workspace_catalog(self._sessions)
        try:
            if request.session_id is None:
                operation_id = self._operation_id()
                lease = await self._runtime.attach_create(
                    SessionCreateRequestV1(
                        product_id=request.product_id,
                        creator_scope_id=request.scope_fingerprint,
                        operation_id=operation_id,
                        requested_continuity_id=request.continuity_id,
                        requested_scope=canonical_discovery_scope(request.scope),
                    ),
                    profile_id=self._profile_id,
                )
            else:
                scope = canonical_discovery_scope(request.scope)
                if workspace_catalog is None:
                    projections = await self._sessions.list_identities((scope,), limit=self._candidate_limit)
                else:
                    projections = await workspace_catalog.workspace_identities(
                        request.scope_fingerprint, scope, limit=self._candidate_limit,
                    )
                reference = canonical_resume_reference(
                    request,
                    projections,
                    scope=scope,
                    limit=self._candidate_limit,
                    missing_is_authoritative=self._scopes is not None,
                    label=self._product_label,
                )
                lease = await self._runtime.attach_resume(
                    product_id=request.product_id, reference=reference, profile_id=self._profile_id,
                )
        except BaseException:
            self._open_consumed = False
            raise
        if self.execution_claimed(lease.profile_binding):
            # The original execution owner retains the Session.
            await lease.close()
            raise ValueError(f"{self._product_label} Session already has an execution owner")
        owner: _LeasedForegroundBinding[SnapshotT, EventT] | None = None
        try:
            binding = lease.profile_binding
            _validate_foreground_binding(binding, lease.binding_key, label=self._product_label)
            binding = cast(_HostedBinding[Any, Any], binding)
            original = binding.identity
            identity = None
            if self._managed_selection:
                if (
                    original.product_id != request.product_id
                    or original.continuity_id != request.continuity_id
                    or (
                        request.session_id is not None
                        and original.session_id != request.session_id
                    )
                ):
                    raise ValueError("managed canonical identity mismatch")
                identity = _foreground_selection_identity(original, request)
            owner = _LeasedForegroundBinding[SnapshotT, EventT](
                runtime=self._runtime, lease=lease, binding=binding, identity=identity
            )
            if not session_identity_matches_open(request, owner.identity):
                raise ValueError(f"{self._product_label} hosted binding identity mismatch")
            yield owner
        except BaseException:
            if owner is None:
                await _settle_owned_closes(
                    lambda: lease.close(),
                    lambda: self._runtime.close_session(lease.binding_key),
                    failure=RuntimeError(self._cleanup_error),
                    join_owned=await_owned_task,
                )
            else:
                await owner.close()
            self._open_consumed = False
            raise



def project_session_models(
    current: str | None, details: Sequence[object], thinking: SessionThinkingV1 | None = None,
) -> SessionModelsV1:
    models: list[SessionModelChoiceV1] = []
    for choice in model_choice_data_from_details(details):
        reference = normalize_model_selection(choice.selection)
        if reference is None or not is_usable_model_selection(reference):
            continue
        models.append(SessionModelChoiceV1(
            id=choice.value,
            provider=reference.provider,
            endpoint_id=reference.endpoint_id,
            model_id=reference.model_id,
            label=choice.label,
            supports_thinking=bool(
                getattr(choice.selection, "supports_thinking", False)
                or getattr(choice.selection, "reasoning", False)
            ),
        ))
    visible = models[:256]
    active_choice = next((model for model in models[256:] if model.id == current), None)
    if active_choice is not None:
        visible[-1] = active_choice
    return SessionModelsV1(current, tuple(visible), thinking)


def project_workspace_models(
    default: Model | None,
    choices: Sequence[Model],
    default_level: str | None,
    *,
    model_id: str | None,
) -> SessionModelsV1:
    """Project the workspace catalog, optionally including one model's settings."""
    default_selection = normalize_model_selection(default)
    active = default if model_id is None else next(
        (
            model for model in choices
            if (selection := normalize_model_selection(model)) is not None
            and model_selection_ref(selection) == model_id
        ),
        None,
    )
    selection = normalize_model_selection(active)
    current = (
        model_selection_ref(selection)
        if selection is not None and is_usable_model_selection(selection) else None
    )
    if model_id is not None and current != model_id:
        raise AppServiceError(AppErrorCodeV1.NOT_FOUND)
    levels = available_thinking_levels(active) if model_id is not None and active is not None else ()
    level = default_level if selection == default_selection and default_level in levels else None
    return project_session_models(
        current, choices, SessionThinkingV1(level, levels) if levels else None
    )


def _thinking_settings(control: object) -> SessionThinkingV1 | None:
    getter = getattr(control, 'get_available_thinking_levels', None)
    current = getattr(control, 'thinking_level', None)
    if not callable(getter):
        return None
    levels = tuple(getter())
    if not levels:
        return None
    return SessionThinkingV1(current if current in levels else None, levels)


class _TurnActivity:
    """Per-execution observations. Never expose tool arguments or model reasoning."""

    def __init__(self) -> None:
        self.phase = "running"
        self.tools: dict[str, str] = {}
        self.results = {"completed": 0, "skipped": 0, "errors": 0}
        self.failed_reply = False
        self.started_at_cursor: int | None = None
        self.retire_steering: Callable[[], None] | None = None

    def end_turn(self) -> None:
        """Close admission before a queue notification can trigger more work."""
        self.started_at_cursor = None
        if self.retire_steering is not None:
            self.retire_steering()

    def observe(self, event: AgentEvent) -> None:
        if event["type"] == "turn_start":
            self.phase = "preparing"
        elif event["type"] == "message_end":
            # Count finalized replies, including immediate calls with no executor start.
            message = event["message"]
            if isinstance(message, ToolResultMessage):
                details = message.details
                skipped = isinstance(details, Mapping) and details.get("code") == "tool_call_superseded"
                key = "skipped" if skipped else "errors" if message.is_error else "completed"
                self.results[key] += 1
        elif event["type"] == "message_update":
            self.phase = "generating"
        elif event["type"] == "tool_execution_start":
            name = event["tool_name"]
            self.tools[event["tool_call_id"]] = (
                name if name in {"read", "edit", "write", "bash", "wait_for_work"} else "tool"
            )
        elif event["type"] == "tool_execution_end":
            self.tools.pop(event["tool_call_id"], None)
            self.phase = "running"
        elif event["type"] in {"turn_end", "agent_end"}:
            self.tools.clear()
            self.phase = "running"

    @property
    def current(self) -> str:
        if len(self.tools) > 1:
            return "tools"
        return next(iter(self.tools.values()), self.phase)


class _HostedAgentExecutionWork:
    """Same-instance Agent observation and Session dispatch at the AppHost bridge."""

    session: AgentProductSession
    text: str
    _cancel_requested: Callable[[], bool]
    _interrupted: bool
    _agent_outcome: ExecutionOutcomeV1 | None
    _unsubscribe: Callable[[], None] | None
    _unbind_turn: Callable[[], None] | None

    def __init__(self, cancel_requested: Callable[[], bool]) -> None:
        self._cancel_requested = cancel_requested
        self._interrupted = False
        self.activity = _TurnActivity()
        self._agent_outcome = None
        self._unsubscribe = None
        self._unbind_turn = None

    def _outcome_observer(self) -> Callable[[AgentEvent, AbortSignal], None]:
        def observe(event: AgentEvent, _signal: AbortSignal) -> None:
            self.activity.observe(event)
            if event["type"] == "agent_end":
                for message in reversed(event["messages"]):
                    if isinstance(message, AssistantMessage):
                        self._agent_outcome = _assistant_outcome(message)
                        self.activity.failed_reply = message.stop_reason == "error"
                        break

        return observe

    async def _execute_hosted_prompt(
        self, control: ExecutionControlV1, images: list[ImagePart] | None = None,
    ) -> ExecutionOutcomeV1:
        self._bind_agent_turn(control, self.session)
        result = await self.session.execute_prompt(
            self.text, images=images, source="appservice", check_cancelled=self._checkpoint
        )
        if result.failure_code is not None:
            return ExecutionOutcomeV1(
                ExecutionStatusV1.FAILED, error_code=result.failure_code
            )
        if not result.accepted:
            return ExecutionOutcomeV1(
                ExecutionStatusV1.FAILED, error_code="input_not_accepted"
            )
        if not result.model_started:
            return ExecutionOutcomeV1(ExecutionStatusV1.SUCCEEDED)
        if self._agent_outcome is None:
            return ExecutionOutcomeV1(
                ExecutionStatusV1.FAILED, error_code="missing_agent_outcome"
            )
        return self._agent_outcome

    async def _execute_published_input(
        self,
        control: ExecutionControlV1,
        session: _ResumeContinuationSession[Any],
        attempt_id: str,
        input_record_id: str,
    ) -> ExecutionOutcomeV1:
        self._bind_agent_turn(control, session)
        await session._run_published_resume_input(
            attempt_id=attempt_id,
            input_record_id=input_record_id,
            interrupt_requested=self._cancel_requested,
        )
        return self._agent_outcome or ExecutionOutcomeV1(
            ExecutionStatusV1.FAILED, error_code="missing_agent_outcome"
        )

    def _bind_agent_turn(
        self, control: ExecutionControlV1, session: AgentProductSession
    ) -> None:
        self._unsubscribe = session.agent.subscribe(self._outcome_observer())
        self.activity.retire_steering = session.runtime.queue.retire_steering

        def interrupt() -> bool:
            if not session.is_streaming or not session.abort():
                return False
            # A turn-only interrupt does not mark the whole execution interrupted.
            self.activity.started_at_cursor = None
            return True

        self._unbind_turn = control.bind_turn_interrupt(interrupt)

    async def _settle_session(
        self, session: AgentProductSession | None
    ) -> None:
        if session is not None:
            await session.settle_execution(interrupted=self._interrupted)
        self._retire_subscription()

    def _retire_subscription(self) -> None:
        if self._unsubscribe is not None:
            self._unsubscribe()
            self._unsubscribe = None

    def _abort_hosted_prompt(self) -> None:
        self.session.abort()
        self.session.abort_retry()
        self.session.abort_command()
        self.session.abort_compaction()
        self.session.abort_branch_summary()

    def _clear_turn(self) -> None:
        if self._unbind_turn is not None:
            self._unbind_turn()
            self._unbind_turn = None
        # Cancellation and exceptional exits can bypass the final Agent event.
        self.activity.end_turn()
        self.activity.retire_steering = None

    def _checkpoint(self) -> None:
        if self._cancel_requested():
            raise asyncio.CancelledError

    def _agent_succeeded(self) -> bool:
        return (
            not self._cancel_requested()
            and self._agent_outcome is not None
            and self._agent_outcome.status is ExecutionStatusV1.SUCCEEDED
        )


class _HostedPromptExecutionWork(_HostedAgentExecutionWork):
    def __init__(
        self,
        session: AgentProductSession,
        text: str,
        cancel_requested: Callable[[], bool],
        *,
        images: list[ImagePart] | None = None,
        input_metadata: Mapping[str, JSONValue] | None = None,
        start_title: Callable[[], None] | None = None,
        wait_for_title: Callable[[], Awaitable[None]] | None = None,
    ) -> None:
        super().__init__(cancel_requested)
        self.session = session
        self.text = text
        self._images = images
        self._input_metadata = input_metadata
        self._start_title = start_title
        self._wait_for_title = wait_for_title

    async def _execute_hosted_prompt(
        self, control: ExecutionControlV1, images: list[ImagePart] | None = None,
    ) -> ExecutionOutcomeV1:
        images = self._images if images is None else images
        if self._input_metadata is None:
            return await super()._execute_hosted_prompt(control, images)
        router = self.session._composition.session_runtime.agent_event_router
        with router.bind_user_input_metadata(self._input_metadata):
            return await super()._execute_hosted_prompt(control, images)

    async def run(self, control: ExecutionControlV1) -> ExecutionOutcomeV1:
        try:
            if self._wait_for_title is not None:
                await self._wait_for_title()
            self._checkpoint()
            return await self._execute_hosted_prompt(control)
        except asyncio.CancelledError:
            self._interrupted = True
            self._abort_hosted_prompt()
            raise
        finally:
            self._clear_turn()

    async def settle(self) -> None:
        await self._settle_session(self.session)
        if self._start_title is not None and self._agent_succeeded():
            start_title, self._start_title = self._start_title, None
            start_title()


class _HostedGoalRunLimits(Protocol):
    @property
    def deadline_seconds(self) -> float: ...
    @property
    def max_advances(self) -> int: ...
    @property
    def max_model_calls(self) -> int: ...
    @property
    def max_output_tokens(self) -> int: ...


class _HostedGoalAllowance(Protocol):
    @property
    def total_calls(self) -> int: ...
    @property
    def fenced(self) -> bool: ...
    def bind_hosted_budget(
        self,
        limits: dict[str, JSONValue],
        snapshot: Callable[[], dict[str, int]],
        checkpoint: Callable[[], None],
    ) -> None: ...


@dataclass(frozen=True, slots=True)
class _HostedGoalCloseout:
    task: RepositoryTaskInputs
    reviewer: Callable[[Mapping[str, Any]], Awaitable[object]]
    reviewer_id: str
    record: TrustedReviewRecord


def _hosted_goal_clock() -> float:
    return time.monotonic()


_GoalOwnerT = TypeVar("_GoalOwnerT", bound="_SessionGoalLifetime")


class _HostedGoalInvocation(ExecutionDeadline, Generic[_GoalOwnerT]):
    """Submit, cancel and settle one Goal invocation on the original Hosted Session."""

    def __init__(
        self, owner: _GoalOwnerT, session: AgentProductSession, execution_id: str,
        *, clock: Callable[[], float], cancel_requested: Callable[[], bool],
        goal_id: str, profile_id: str, limits: _HostedGoalRunLimits, allowance: PlanningModelAllowance,
        tool_policy: PolicyEvaluator, provider_attempts: int,
        closeout: _HostedGoalCloseout | None,
    ) -> None:
        super().__init__(
            clock=clock, cancel_requested=cancel_requested, phase_active=closeout is not None,
            total_reason="goal_deadline_exceeded", phase_reason="goal_model_stage_deadline_exceeded",
        )
        self.owner = owner
        self.session = session
        self.execution_id = execution_id
        self._goal_id = goal_id
        self._profile_id = profile_id
        self._limits = limits
        self._allowance = allowance
        self._tool_policy = tool_policy
        self._provider_attempts = provider_attempts
        self._closeout = closeout
        self.task: asyncio.Task[ExecutionOutcomeV1] | None = None
        self.initialized = False
        self.initializing = False
        self.initialization_failed = False
        self.advances = 0
        self.pause_attempted = False

    @property
    def model_deadline(self) -> float | None:
        return self.phase_deadline

    @model_deadline.setter
    def model_deadline(self, value: float | None) -> None:
        self.phase_deadline = value

    @property
    def model_stage(self) -> bool:
        return self.phase_active

    @model_stage.setter
    def model_stage(self, value: bool) -> None:
        self.phase_active = value

    def budget_snapshot(self) -> dict[str, int]:
        now = self._clock()
        return dict(
            advances_including_current_command=self.advances,
            model_seconds_remaining=max(0, int(cast(float, self.model_deadline) - now)),
            business_seconds_remaining=max(0, int(cast(float, self.deadline) - now)),
        )

    def _bind_budget(self) -> None:
        if self._closeout is not None:
            limits = self._limits
            self._allowance.bind_hosted_budget(
                dict(
                    version=1, profile=self._profile_id, deadline_seconds=limits.deadline_seconds,
                    closeout_reserve_seconds=getattr(limits, "closeout_reserve_seconds", 0),
                    max_model_calls=limits.max_model_calls, max_output_tokens=limits.max_output_tokens,
                    max_advances=limits.max_advances, provider_attempts=self._provider_attempts,
                ),
                self.budget_snapshot, self.checkpoint,
            )

    async def _drive(self) -> ExecutionOutcomeV1:
        self.checkpoint()
        self.initializing = True
        self.reason = "initializing"
        closeout = self._closeout
        try:
            if closeout is not None:
                closeout.task.read_files(closeout.task.allowed, closeout.task.config["workspace_start"])
                self.checkpoint()
            await self.owner._initialize_borrowed(self.session, self._allowance, self._tool_policy)
            self.checkpoint()
            self.owner.create(self._goal_id, command_id=f"{self.execution_id}:create")
            self.initialized = True
        finally:
            self.initializing = False
            self.initialization_failed = not self.initialized
        query = cast(Callable[[str], Awaitable[_GoalCloseoutView]], cast(_HostedGoalReadOwner, self.owner).query)
        if closeout is not None:
            owner = cast("_RepositoryGoalLifetime", self.owner)
            return await self._drive_verification_closeout(
                self._limits.max_advances, query=query, allowance=self._allowance,
                current_inventory=closeout.task.snapshot, verify_current=owner.verify_current,
                request_review=partial(
                    self._request_trusted_goal_review, self._limits.max_advances,
                    read_material=cast(
                        Callable[[], tuple[dict[str, Any], Mapping[str, Any]]],
                        partial(owner.capture_review_request, self._goal_id),
                    ),
                    reviewer=closeout.reviewer, reviewer_id=closeout.reviewer_id, record=closeout.record,
                    read_basis=owner.review_basis, submit_review=owner.submit_review,
                ),
            )
        return await self._drive_bounded_advances(self._limits.max_advances, query, self._allowance)

    async def run(self, control: ExecutionControlV1) -> ExecutionOutcomeV1:
        return await self._run_with_deadline(
            self._limits.deadline_seconds,
            getattr(self._limits, "closeout_reserve_seconds", 0),
        )

    def _recording_available(self) -> bool:
        try:
            for batch in self.owner.controller.history.batches:
                if batch.not_submitted:
                    continue
                run = self.owner._work.get_run_for_operation(batch.operation_id)
                if run is None:
                    return False
                record = self.owner._work.get_recording(run.run_id)
                if record.contract is None or record.run.status != run.status:
                    return False
            return True
        except Exception:
            return False

    def _fail_goal(self, reason: str) -> ExecutionOutcomeV1:
        self.reason = reason
        return ExecutionOutcomeV1(ExecutionStatusV1.FAILED, reason)

    def _complete_goal(self) -> ExecutionOutcomeV1:
        self.reason = "goal_completed"
        return ExecutionOutcomeV1(ExecutionStatusV1.SUCCEEDED)

    @staticmethod
    def _has_current_goal_evidence(view: _GoalAssessmentView) -> bool:
        return view.validity == "current" and not view.execution_unresolved

    async def _execute_counted_goal_command(
        self, max_advances: int, command: Callable[..., Awaitable[object]], **fields: object,
    ) -> None:
        """Spend one command slot before entering the original Goal owner."""
        if self.advances >= max_advances:
            raise ValueError("command budget exhausted")
        self.advances += 1
        await command(self._goal_id, **fields)
        self.checkpoint()

    async def _request_trusted_goal_review(
        self, max_advances: int, *,
        read_material: Callable[[], tuple[dict[str, Any], Mapping[str, Any]]],
        reviewer: Callable[[Mapping[str, Any]], Awaitable[object]],
        reviewer_id: str,
        record: TrustedReviewRecord,
        read_basis: Callable[[str], tuple[dict[str, Any], bool]],
        submit_review: Callable[..., Awaitable[object]],
    ) -> ExecutionOutcomeV1 | None:
        """Join the reviewer to the original command while the evidence stays current."""
        try:
            identity, material = read_material()
        except Exception:
            return self._fail_goal("goal_evidence_unavailable")
        self.checkpoint()
        if not self._recording_available():
            return self._fail_goal("work_recording_unavailable")
        self.reason = "awaiting_review"
        try:
            response = await reviewer(material)
        except Exception:
            return self._fail_goal("review_unavailable")
        self.checkpoint()
        try:
            command_id = f"{self.execution_id}:review"
            value = record.value_from_response(
                response, command_id=command_id, review_id=command_id,
                identity=identity, reviewer=reviewer_id,
            )
        except Exception:
            return self._fail_goal("review_unavailable")
        try:
            current, passed = read_basis(self._goal_id)
            if current != identity or not passed:
                return self._fail_goal("task_changed")
        except Exception:
            return self._fail_goal("task_changed")
        self.checkpoint()
        if not self._recording_available():
            return self._fail_goal("work_recording_unavailable")
        self.reason = "recording_review"
        self.checkpoint()
        await self._execute_counted_goal_command(
            max_advances, submit_review, expected_identity=value.pop("identity"),
            **{k: v for k, v in value.items() if k != "version"},
        )
        return None

    async def _drive_verification_closeout(
        self,
        max_advances: int,
        *,
        query: Callable[[str], Awaitable[_GoalCloseoutView]],
        allowance: _HostedGoalAllowance,
        current_inventory: Callable[[], object],
        verify_current: Callable[..., Awaitable[object]],
        request_review: Callable[[], Awaitable[ExecutionOutcomeV1 | None]],
    ) -> ExecutionOutcomeV1:
        """Drive the original Goal through bounded advance, verification and review."""
        owner = self.owner
        goal_id = self._goal_id
        fail = self._fail_goal

        while self.advances < max_advances:
            self.checkpoint()
            if owner.controller.fenced or not self._recording_available():
                return fail("work_recording_unavailable")
            try:
                current_inventory()
            except Exception:
                return fail("task_changed")
            view = await query(goal_id)
            self.checkpoint()
            if view.goal.status == "completed":
                if self._has_current_goal_evidence(view) and self._recording_available():
                    return self._complete_goal()
                return fail("goal_evidence_unavailable")
            if view.goal.status != "active" or allowance.fenced:
                return fail("goal_stopped")
            last = next(reversed(owner.controller.history.batches), None)
            phase = last.source.get("phase") if last is not None else None
            run = (
                owner._work.get_run_for_operation(last.operation_id)
                if last is not None
                else None
            )
            state = view.goal
            if phase == "review":
                return fail(
                    "review_rejected"
                    if view.reason == "review_rejected"
                    else "goal_evidence_unavailable"
                )
            if phase == "verification":
                if view.reason != "review_required":
                    return fail("verification_failed")
                failure = await request_review()
                if failure is not None:
                    return failure
            elif phase == "repair":
                if run is None or run.status != "completed":
                    return fail("repair_failed")
                if self.advances + 2 > max_advances:
                    return fail("advance_budget_exhausted")
                self.reason = "verifying"
                expected_inventory = current_inventory()
                self.checkpoint()
                await self._execute_counted_goal_command(
                    max_advances,
                    verify_current,
                    command_id=f"{self.execution_id}:verify",
                    revision=state.revision,
                    epoch=state.epoch,
                    expected_inventory=expected_inventory,
                )
            else:
                if run is not None and run.status != "completed":
                    return fail("goal_stopped")
                self.reason = "planning"
                self.checkpoint()
                await self._execute_counted_goal_command(
                    max_advances,
                    owner.advance,
                    command_id=f"{self.execution_id}:advance:{self.advances}",
                    revision=state.revision,
                    epoch=state.epoch,
                )
                last = next(reversed(owner.controller.history.batches), None)
                if last is not None and last.source.get("phase") == "repair" and last.run_receipt:
                    run = owner._work.get_run(last.run_receipt)
                    if run.status == "completed":
                        self.begin_closeout()
            # Observe a final command even when it spends the last slot.
            self.checkpoint()
            if owner.controller.fenced or not self._recording_available():
                return fail("work_recording_unavailable")
            view = await query(goal_id)
            self.checkpoint()
            if view.goal.status == "completed" and self._has_current_goal_evidence(view):
                if not self._recording_available():
                    return fail("work_recording_unavailable")
                return self._complete_goal()
            if view.reason == "review_rejected":
                return fail("review_rejected")
        return fail("advance_budget_exhausted")

    async def _drive_bounded_advances(
        self, max_advances: int, query: Callable[[str], Awaitable[_GoalAssessmentView]],
        allowance: _HostedGoalAllowance,
    ) -> ExecutionOutcomeV1:
        """Advance a Goal with no external phase between its bounded commands."""
        goal_id = self._goal_id
        for index in range(max_advances):
            self.checkpoint()
            if not self._recording_available():
                return self._fail_goal("work_recording_unavailable")
            state = self.owner.controller.query(goal_id)
            if state.status != "active":
                break
            self.reason = "advancing"
            await self._execute_counted_goal_command(
                max_advances, self.owner.advance, command_id=f"{self.execution_id}:{index}",
                revision=state.revision, epoch=state.epoch,
            )
            view = await query(goal_id)
            if not self._recording_available():
                return self._fail_goal("work_recording_unavailable")
            if view.goal.status == "completed":
                if self._has_current_goal_evidence(view):
                    return self._complete_goal()
                return self._fail_goal("goal_evidence_unavailable")
            if self.owner.controller.fenced or allowance.fenced:
                break
        return self._fail_goal(
            "goal_stopped" if self.advances < max_advances else "advance_budget_exhausted"
        )

    async def _run_with_deadline(
        self, total_seconds: float, reserve_seconds: float,
    ) -> ExecutionOutcomeV1:
        self.start_deadlines(total_seconds, reserve_seconds)
        try:
            self._bind_budget()
            # The timer bounds business, leaving retained cleanup retryable.
            end = cast(float, self.phase_deadline if self.phase_active else self.deadline)
            async with asyncio.timeout(max(0, end - self._clock())) as timer:
                self._timer = timer
                self.task = asyncio.create_task(self._drive(), name="hosted-goal-drive")
                return await asyncio.shield(self.task)
        except TimeoutError:
            self.cancelled = True
            self._stop_reason = self._stop_reason or self._deadline_reason() or self._total_deadline_reason
            self.reason = self._stop_reason
            cast(asyncio.Task[ExecutionOutcomeV1], self.task).cancel()
            return ExecutionOutcomeV1(ExecutionStatusV1.FAILED, self.reason)
        except asyncio.CancelledError:
            self.cancelled = True
            self.reason = self._stop_reason or "goal_interrupted"
            cast(asyncio.Task[ExecutionOutcomeV1], self.task).cancel()
            raise
        except Exception:
            return self._fail_goal(self._stop_reason or "goal_unavailable")
        finally:
            self._timer = None

    async def settle(self) -> None:
        if self.task is not None:
            await _join_for_execution_settlement(self.task)
        failure = None
        try:
            if self.initialization_failed:
                await self.owner.close()
            elif self.initialized:
                await self.owner.controller.settle_work()
        except Exception as error:
            failure = error
        await self.session.settle_execution(interrupted=self.cancelled)
        if failure is not None:
            raise failure
        if self.initialized and not self.pause_attempted:
            self.pause_attempted = True
            core = self.owner.controller
            if not core.fenced:
                state = core.query(self._goal_id)
                if state.status == "active":
                    try:
                        core.control(
                            self._goal_id, "pause", command_id=f"{self.execution_id}:stop",
                            revision=state.revision, epoch=state.epoch, reason=self.reason,
                        )
                    except Exception:
                        self.reason = "goal_recording_unavailable"

    def release_work(self) -> None:
        self.task = None
        self.owner = None  # type: ignore[assignment]


class _HostedClosableGoal(_HostedGoalReadOwner, Protocol):
    @classmethod
    def _stage_goal(
        cls, workspace: Path, data_root: Path, *, profile: RepositoryGoalProfile | None,
    ) -> Self: ...

    async def close(self) -> None: ...


_HostedGoalSessionOwnerT = TypeVar("_HostedGoalSessionOwnerT", bound=_HostedClosableGoal)

_HostedGoalReview: TypeAlias = tuple[
    Callable[[Mapping[str, Any]], Awaitable[object]], str, "TrustedReviewRecord",
]


class _HostedScopedExecutionBinding(Protocol):
    @property
    def execution_available(self) -> bool: ...

    def _command_session(self) -> AgentProductSession: ...



class _HostedScopedGoalConfig(_HostedGoalRunLimits, Protocol):
    @property
    def workspace(self) -> Path: ...

    @property
    def data_root(self) -> Path: ...


_HostedGoalLimitsT = TypeVar("_HostedGoalLimitsT", bound=_HostedScopedGoalConfig)


class _HostedGoalSetup(Generic[_HostedGoalLimitsT]):
    """Prepare the allowed stream and tool policy on the original Goal session."""

    def __init__(
        self,
        config: _HostedGoalLimitsT,
        *,
        repository: RepositoryGoalProfile | None,
        goal_id: str,
        profile_id: str,
        make_allowance: type[PlanningModelAllowance],
        make_tool_policy: Callable[[Path], PolicyEvaluator],
    ) -> None:
        self.config = config
        self.repository = repository
        self.goal_id = goal_id
        self.profile_id = profile_id
        self.allowance = make_allowance(
            total_limit=config.max_model_calls, max_output_tokens=config.max_output_tokens,
        )
        self.policy = (
            repository.tool_policy(config.workspace)
            if repository is not None else make_tool_policy(config.workspace)
        )


def _project_private_goal_work(
    observed: MethodWorkObservationV1, *, visible_steps: Collection[str],
) -> MethodWorkObservationV1:
    """Expose configured step names without publishing private plan identifiers."""
    work = observed.work
    if work is None:
        return observed
    unknown = (
        work.current_step_id is not None and work.current_step_id not in visible_steps
    ) or any(step.step_id not in visible_steps for step in work.steps)
    return replace(
        observed,
        work=replace(
            work, method_id=None, plan_id=None,
            current_step_id=None if unknown else work.current_step_id,
            steps=() if unknown else work.steps,
        ),
        errors=observed.errors + (("work_plan_unavailable",) if unknown else ()),
    )


class _HostedScopedGoalExecution(Generic[_HostedGoalSessionOwnerT]):
    """Keep one opt-in Goal and its invocation on the original execution owner."""

    _legacy_turns = False

    if TYPE_CHECKING:
        _guard: ExecutionGuardV1
        _observe_goal_details = staticmethod(observe_hosted_goal_details)

        def _require_open(self) -> None: ...

    async def snapshot(self):
        parent = cast("_ExecutionSessionServiceAdapter[Any, Any, Any]", super())
        snapshot = await parent.snapshot()
        title = self._goal_private_title
        return replace(snapshot, title=title, records=()) if title is not None else snapshot

    async def snapshot_execution(self):
        parent = cast("_ExecutionSessionServiceAdapter[Any, Any, Any]", super())
        snapshot = await parent.snapshot_execution()
        title = self._goal_private_title
        if title is None:
            return snapshot
        return replace(
            snapshot, source=replace(snapshot.source, title=title, records=()),
            draft="", truncated=False,
        )

    async def _on_runtime_event(self, event: RuntimeEvent[object]) -> None:
        # Goal execution status continues through the guard's own event authority.
        if self._goal_private_title is None:
            parent = cast("_ExecutionSessionServiceAdapter[Any, Any, Any]", super())
            await parent._on_runtime_event(event)

    def _stage_scoped_goal(
        self,
        *,
        binding: _HostedScopedExecutionBinding,
        goal_type: type[_HostedGoalSessionOwnerT],
        setup: _HostedGoalSetup[_HostedGoalLimitsT],
        repository_execution: Callable[
            [_HostedGoalLimitsT], tuple[type[_HostedGoalSessionOwnerT], _HostedGoalReview],
        ],
        provider_attempts: int,
        repository_title: str,
        repository_visible_steps: Collection[str],
    ) -> None:
        repository = setup.repository
        review = None
        if repository is not None:
            goal_type, review = repository_execution(setup.config)
        session = binding._command_session()
        goal = goal_type._stage_goal(setup.config.workspace, setup.config.data_root, profile=repository)
        closeout = None
        if repository is not None:
            assert review is not None
            closeout = _HostedGoalCloseout(repository.task, *review)
        self._goal: _HostedGoalSessionOwnerT | None = goal
        self._invocation: _HostedGoalInvocation[Any] | None = None
        self._goal_binding = token_hex(16)
        self._goal_limits = setup.config
        self._goal_profile_id = setup.profile_id
        self._goal_private_title = repository_title if repository is not None else None
        self._goal_execution_available = lambda: binding.execution_available
        self._make_goal_invocation = partial(
            _HostedGoalInvocation, session=session, goal_id=setup.goal_id, allowance=setup.allowance,
            tool_policy=setup.policy, provider_attempts=provider_attempts, closeout=closeout,
        )
        self._goal_work_projection = (
            partial(_project_private_goal_work, visible_steps=repository_visible_steps)
            if repository is not None else None
        )

    @property
    def goal_capability(self):
        self._require_open()
        limits, profile_id = self._goal_limits, self._goal_profile_id
        return GoalCapabilityV1(
            self._goal_binding, limits.max_advances, limits.max_model_calls,
            limits.max_output_tokens, limits.deadline_seconds, profile=profile_id,
            accepting=self._invocation is None, supports_progress=True,
        )

    def start_execution(self, request):
        self._require_open()
        if self._invocation is not None or not self._goal_execution_available():
            raise AppServiceError(AppErrorCodeV1.SESSION_UNAVAILABLE)
        assert self._goal is not None
        limits, profile_id = self._goal_limits, self._goal_profile_id
        invocation = self._make_goal_invocation(
            cast("_SessionGoalLifetime", self._goal), execution_id=request.execution_id,
            clock=lambda: _hosted_goal_clock(), cancel_requested=lambda: self._guard.interrupt_requested,
            limits=limits, profile_id=profile_id,
        )
        self._guard.start(request, invocation)
        self._invocation = invocation

    async def query_goal(self, execution_id: str) -> GoalObservationV1:
        return await self._observe_goal(execution_id, progress=False)

    async def progress_goal(self, execution_id: str) -> GoalObservationV1:
        return await self._observe_goal(execution_id, progress=True)

    async def _observe_goal(self, execution_id: str, *, progress: bool) -> GoalObservationV1:
        self._require_open()
        return await self._observe_goal_details(
            self._goal, self._invocation, execution_id,
            progress=progress, require_open=self._require_open,
            project_work=self._goal_work_projection,
        )

    async def _dispose_execution_resources(self) -> None:
        if self._goal is not None:
            await self._goal.close()

    def _release_execution_resources(self) -> None:
        if self._invocation is not None:
            self._invocation.release_work()
        self._goal = None


class _PreparedHostedMethod(Protocol):
    def prepare(self, text: str, cwd: Path) -> tuple[SessionWorkTurn, ...]: ...


class _HostedMethodInvocation(_RetainedSessionPlan):
    """Retain plan submission and its active step in the Hosted execution guard."""

    session: AgentProductSession
    _step_type: ClassVar[type[_HostedPromptExecutionWork]]
    _step_failure: ClassVar[type[RuntimeError]]

    def __init__(
        self, session: AgentProductSession, runtime: SessionWorkRuntime, method: _PreparedHostedMethod,
        execution_id: str, text: str, cancel_requested: Callable[[], bool],
    ) -> None:
        self.session = session
        self.runtime = runtime
        self.method = method
        self.execution_id = execution_id
        self.text = text
        self.cancel_requested = cancel_requested
        self.cancelled = False
        self.not_submitted = False
        self.submit_started = False
        self.recording_unavailable = False
        self.task: asyncio.Task[WorkRun] | None = None
        self.step: _HostedPromptExecutionWork | None = None
        self.control: ExecutionControlV1 | None = None

    async def run(self, control: ExecutionControlV1) -> ExecutionOutcomeV1:
        self.control = control
        try:
            self.checkpoint()
            turns = self.method.prepare(self.text, Path(self.session.session_manager.get_cwd()))
        except asyncio.CancelledError:
            self.not_submitted = True
            self.cancelled = True
            raise
        except (ValueError, TypeError):
            self.not_submitted = True
            return ExecutionOutcomeV1(ExecutionStatusV1.FAILED, "method_preparation_failed")
        return await self._run_plan(turns, self._plan_outcome)

    def _plan_outcome(self, status: str) -> ExecutionOutcomeV1:
        if status == "completed":
            return ExecutionOutcomeV1(ExecutionStatusV1.SUCCEEDED)
        if status == "recording_unavailable":
            return ExecutionOutcomeV1(ExecutionStatusV1.FAILED, "work_recording_unavailable")
        return ExecutionOutcomeV1(ExecutionStatusV1.FAILED, "method_work_failed")

    async def run_step(self, text: str, session: AgentProductSession) -> None:
        self.checkpoint()
        assert self.control is not None
        step = self._step_type(session, text, lambda: self.cancelled or self.cancel_requested())
        self.step = step
        outcome = await step.run(self.control)
        # Keep the same step through failed settlement so retry can join it.
        await step.settle()
        self.step = None
        if outcome.status is ExecutionStatusV1.INTERRUPTED:
            self.cancelled = True
            raise asyncio.CancelledError
        if outcome.status is not ExecutionStatusV1.SUCCEEDED:
            raise self._step_failure("method_step_failed")

    async def settle(self) -> None:
        await self._settle_plan()
        if self.step is not None:
            await self.step.settle()
            self.step = None
        await self.session.settle_execution(interrupted=self.cancelled)
        self.control = None

    def release_work(self) -> None:
        # The guard can keep the retired invocation alive for observation.
        self.task = None
        self.step = None
        self.runtime = None  # type: ignore[assignment]


class _HostedMethodPrompt:
    """Send prepared Work turns through the invocation on the same Session."""

    def __init__(
        self, session: AgentProductSession, current: Callable[[], _HostedMethodInvocation]
    ) -> None:
        self.session = session
        self.current = current

    def subscribe_runtime_events(self, listener: RuntimeEventListener) -> Callable[[], None]:
        return self.session.subscribe_runtime_events(listener)

    @property
    def work_execution_backend(self) -> object | None:
        return self.session.work_execution_backend

    def bind_work_execution_backend(
        self, backend: object, *, busy: Callable[[], bool],
        settle: Callable[[], Awaitable[None]] | None = None,
    ) -> None:
        self.session.bind_work_execution_backend(backend, busy=busy, settle=settle)

    def before_work_accept(self) -> None:
        self.session.before_work_accept()

    def abort(self) -> None:
        self.session.abort()

    async def wait_for_idle(self) -> None:
        await self.session.wait_for_idle()

    async def prompt(
        self, text: str, *, images: Sequence[object] | None = None,
        streaming_behavior: str | None = None, source: str | None = None,
    ) -> None:
        if images or streaming_behavior:
            raise ValueError("hosted Method only accepts prepared text steps")
        await self.current().run_step(text, self.session)


class _HostedFixedMethodExecution:
    """Own an admitted fixed Method's Work runtime and retained invocation."""

    _legacy_turns = False
    _method_prompt_type: ClassVar[type[_HostedMethodPrompt]]
    _method_invocation_type: ClassVar[type[_HostedMethodInvocation]]

    if TYPE_CHECKING:
        _guard: ExecutionGuardV1
        identity: SessionIdentityV1

        def _require_open(self) -> None: ...

        def _observe_method_execution(
            self, runtime: WorkRuntime, execution_id: str,
            *, read_latest: Callable[[], _HostedMethodInvocation | None], max_steps: int,
        ) -> MethodWorkObservationV1: ...

    def _bind_fixed_method(
        self,
        method: _HostedFixedMethodSelection,
        *,
        binding: _HostedScopedExecutionBinding,
        profile: SessionWorkProfile,
    ) -> None:
        from loushang.harnesswork import InMemoryEventLogBackend
        from loushang.harnesswork.integrations.agent_session import (
            create_agent_session_work_runtime,
        )
        from loushang.harnesswork.types import WorkRecordingPolicy

        self._method = method
        self._method_session = binding._command_session
        self._method_execution_available = lambda: binding.execution_available
        self._capability = MethodWorkCapabilityV1(
            token_hex(16), method.descriptor.id, method.digest, method.max_steps,
        )
        self._latest: _HostedMethodInvocation | None = None
        self._work: SessionWorkRuntime | None = create_agent_session_work_runtime(
            session=self._method_prompt_type(self._method_session(), self._current),
            event_log=InMemoryEventLogBackend(),
            profile=profile,
            session_id=lambda: self.identity.session_id,
            recording_policy=WorkRecordingPolicy(),
        )

    def _current(self) -> _HostedMethodInvocation:
        assert self._latest is not None
        return self._latest

    @property
    def method_work_capability(self) -> MethodWorkCapabilityV1:
        self._require_open()
        return replace(
            self._capability, accepting=self._latest is None or not self._latest.recording_unavailable,
        )

    def start_execution(self, request: ExecutionRequestV1) -> None:
        self._require_open()
        if self._latest is not None and self._latest.recording_unavailable:
            raise AppServiceError(AppErrorCodeV1.SESSION_UNAVAILABLE)
        if not self._method_execution_available():
            raise AppServiceError(AppErrorCodeV1.SESSION_UNAVAILABLE)
        assert self._work is not None
        invocation = self._method_invocation_type(
            self._method_session(), self._work, self._method,
            request.execution_id, request.text, lambda: self._guard.interrupt_requested,
        )
        self._guard.start(request, invocation)
        self._latest = invocation

    def query_method_work(self, execution_id: str) -> MethodWorkObservationV1:
        self._require_open()
        assert self._work is not None
        return self._observe_method_execution(
            self._work.work_runtime, execution_id,
            read_latest=lambda: self._latest, max_steps=self._method.max_steps,
        )

    async def _dispose_execution_resources(self) -> None:
        if self._work is not None:
            await self._work.dispose()

    def _release_execution_resources(self) -> None:
        if self._latest is not None:
            self._latest.release_work()
        self._latest = None
        self._work = None


class _RestoreWork:
    """Activate one explicitly selected history without a model call or title request."""

    def __init__(self, binding: _HostedDeferredSession[Any, Any, Any, Any, Any, Any]) -> None:
        self.binding = binding
        self.subject = ScopedAppServicePortV1.current_resume_subject()
        self.submission = ScopedAppServicePortV1.current_resume_submission_id()
        self.claimed = False

    async def run(self, control: ExecutionControlV1) -> ExecutionOutcomeV1:
        if not self.submission:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        scope, target, digest = self.subject
        committed = await self.binding.activate(
            "/restore", scope=scope, subject_control=target, subject_digest=digest,
            submission_id=self.submission, input_metadata={RESTORE_RECEIPT: True},
        )
        committed.session._consume_restore_command(committed.attempt_id, committed.input_record_id)
        self.claimed = True
        return ExecutionOutcomeV1(ExecutionStatusV1.SUCCEEDED, command_result=SessionCommandResultV1.from_data({
            "command": "restore", "status": "ok", "message": "Session restored.",
        }))

    async def settle(self) -> None:
        session = self.binding._command_session()
        if session is not None:
            await session.settle_execution(interrupted=not self.claimed)
            if self.claimed:
                self.binding._control.finish_resume_input()


class _HostedResumeInputExecutionWork(_HostedAgentExecutionWork):
    @staticmethod
    def durable_input_ids(identity: SessionIdentityV1, submission_id: str) -> tuple[str, str]:
        """Bind the Hosted request and record to the same retryable submission."""
        stable = sha256(
            "\0".join((identity.continuity_id, identity.session_id, submission_id)).encode()
        ).hexdigest()
        return f"resume-input:{stable}", f"resume-record:{stable}"

    def __init__(
        self,
        cancel_requested: Callable[[], bool],
        *,
        activate: Callable[[], Awaitable[_PublishedResumeInput[_ResumeContinuationSession[Any]]]],
        on_success: Callable[[], None],
        on_interrupted: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(cancel_requested)
        self._on_interrupted = on_interrupted
        self._activate = activate
        self._on_success = on_success
        self._session: _ResumeContinuationSession[Any] | None = None

    @classmethod
    def from_current_subject(
        cls,
        text: str,
        cancel_requested: Callable[[], bool],
        *,
        activate: Callable[..., Awaitable[_PublishedResumeInput[_ResumeContinuationSession[Any]]]],
        on_success: Callable[[], None],
        on_interrupted: Callable[[], None] | None = None,
        images: list[ImagePart] | None,
        input_metadata: Mapping[str, JSONValue] | None,
    ) -> Self:
        """Capture the admitted subject and input identity before scheduling work."""
        scope, control, digest = ScopedAppServicePortV1.current_resume_subject()
        submission_id = ScopedAppServicePortV1.current_resume_submission_id()
        if submission_id is None:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        return cls(
            cancel_requested,
            activate=partial(
                activate,
                text,
                scope=scope,
                subject_control=control,
                subject_digest=digest,
                submission_id=submission_id,
                images=images,
                input_metadata=input_metadata,
            ),
            on_success=on_success,
            on_interrupted=on_interrupted,
        )

    async def run(self, control: ExecutionControlV1) -> ExecutionOutcomeV1:
        if self._cancel_requested():
            return ExecutionOutcomeV1(ExecutionStatusV1.INTERRUPTED)
        try:
            activated = await self._activate()
            self._session = activated.session
            return await self._execute_published_input(
                control, self._session, activated.attempt_id, activated.input_record_id
            )
        except asyncio.CancelledError:
            self._interrupted = True
            if self._session is not None:
                self._session.abort()
            raise
        finally:
            self._clear_turn()

    async def settle(self) -> None:
        await self._settle_session(self._session)
        if self._agent_succeeded():
            self._on_success()
        elif (self._on_interrupted is not None and self._cancel_requested()
              and self._session is not None and self._session.execution_available):
            self._on_interrupted()


def _model_failure_code(message: AssistantMessage) -> str:
    """Expose only known categories, never provider messages, request IDs or arguments."""
    info = message.error_info or {}
    code = info.get("code")
    if isinstance(code, str) and code in {
        "authentication", "rate_limit", "timeout", "context_overflow",
        "request_too_large", "service_unavailable", "configuration", "model_not_found",
    }:
        return code if code == "model_not_found" else "model_" + code
    if info.get("statusCode") in (401, 403):
        return "model_authentication"
    details = info.get("details")
    if isinstance(details, Mapping):
        kind = details.get("exceptionType")
        if kind == "APIConnectionError":
            return "model_connection"
        if kind == "APITimeoutError":
            return "model_timeout"
    return "assistant_response_error"


def _assistant_outcome(message: AssistantMessage) -> ExecutionOutcomeV1:
    if message.stop_reason == "aborted":
        return ExecutionOutcomeV1(ExecutionStatusV1.INTERRUPTED)
    if message.stop_reason == "error":
        return ExecutionOutcomeV1(
            ExecutionStatusV1.FAILED, error_code=_model_failure_code(message)
        )
    return ExecutionOutcomeV1(ExecutionStatusV1.SUCCEEDED)


def unavailable_goal_recovery(reason: GoalRecoveryUnavailableReasonV1) -> InteractiveGoalRecoveryV1:
    return InteractiveGoalRecoveryV1("unavailable", reason, execution_unresolved=True)


def _project_goal_recovery(facts: DetachedGoalWorkFacts) -> InteractiveGoalRecoveryV1:
    goal = facts.goal
    reason = (
        cast(GoalRecoveryHistoryReasonV1, goal.reason)
        if goal.reason in get_args(GoalRecoveryHistoryReasonV1)
        else "other"
    )
    counts = facts.run_counts
    return InteractiveGoalRecoveryV1(
        "present", reason, goal.id, cast(ExecutionGoalStatusV1, goal.status), goal.revision,
        goal.epoch, facts.batch_count, counts["completed"], counts["failed"], counts["cancelled"],
        counts["orphaned"], facts.execution_unresolved,
    )


def read_hosted_interactive_goal_recovery(
    directory: Path, session_id: str, *, owner_id: str, max_bytes: int,
) -> InteractiveGoalRecoveryV1:
    """Project detached Work journal observations under the caller's Source proof."""
    from loushang.harnesswork.integrations.goal_store import observe_detached_goal_work

    result = observe_detached_goal_work(
        directory, session_id, owner_id=owner_id, max_bytes=max_bytes, project=_project_goal_recovery,
    )
    if isinstance(result, str):
        if result == "no_goal":
            return InteractiveGoalRecoveryV1("absent", result)
        return unavailable_goal_recovery(result)
    return result



class CodingExecutionWorkV1(_HostedPromptExecutionWork):
    """Retain the Coding work type for ordinary prompts and Method steps."""


class _StepFailed(RuntimeError):
    pass


class MethodInvocation(_HostedMethodInvocation):
    _step_type = CodingExecutionWorkV1
    _step_failure = _StepFailed


class MethodPrompt(_HostedMethodPrompt):
    """Keep the original Method prompt adapter type."""


HostedResumeSubjectScope = ScopedAppServicePortV1
HostedResumeSubjectControl = SessionSnapshotRequestV1


def current_coding_hosted_resume_subject() -> tuple[
    HostedResumeSubjectScope, HostedResumeSubjectControl, str,
]:
    """Borrow the original scope captured by native execution admission.

    This observation neither reserves execution nor confirms permissions. The
    caller still binds exact Approval and rechecks the original owner before
    Resume mutation, publication and transport.
    """

    return ScopedAppServicePortV1.current_resume_subject()


def current_coding_hosted_resume_submission_id() -> str | None:
    """Read the initiating stable ID; legacy Ack submissions have no such ID."""

    return ScopedAppServicePortV1.current_resume_submission_id()


def _require_current_coding_hosted_resume_subject(
    attempt: CodingActivationAttemptV1,
    scope: HostedResumeSubjectScope | None,
    control: HostedResumeSubjectControl | None,
) -> None:
    if type(scope) is not ScopedAppServicePortV1 or type(control) is not SessionSnapshotRequestV1:
        raise TypeError("Coding Resume requires the original Hosted subject owner and control")
    scope.require_current_resume_subject(
        control, attempt.subject_digest, expected_session_id=attempt.session_id,
    )


require_current_coding_hosted_resume_subject = _require_current_coding_hosted_resume_subject


def read_interactive_goal_recovery(directory: Path, session_id: str) -> InteractiveGoalRecoveryV1:
    from loushang.harnesswork.integrations.goal_store import _GOAL_STORE_OWNER_ID

    return read_hosted_interactive_goal_recovery(
        directory, session_id, owner_id=_GOAL_STORE_OWNER_ID, max_bytes=64 * 1024 * 1024,
    )




_HostedWriterT = TypeVar(
    "_HostedWriterT", bound="_ResumeContinuationTranscript[Any, Any, Any, Any, Any]",
)


_HostedResumePlanT = TypeVar("_HostedResumePlanT", bound="_RecordedActivationPlan")
_HostedResumePolicyT = TypeVar("_HostedResumePolicyT")
_HostedCommittedResumeT = TypeVar(
    "_HostedCommittedResumeT", bound="_PublishedResumeInput[_ResumeContinuationSession[Any]]",
)
_HostedResumeSessionT = TypeVar("_HostedResumeSessionT", bound="_ResumeContinuationSession[Any]")


class _HostedDetachedSource(Protocol[_HostedWriterT, SnapshotT]):
    @property
    def record(self) -> CanonicalTranscriptRecord: ...

    @property
    def history(self) -> _SourcedResumeHistory: ...

    @property
    def history_binding(self) -> _HostedHistoryDisplay[Any, SnapshotT]: ...

    @property
    def manager_type(self) -> type[_HostedWriterT]: ...

    @property
    def writer_factory(self) -> object: ...

    def require_current_source(self) -> None: ...
    async def refresh_after_model_change(self, manager: _HostedWriterT) -> None: ...
    async def close(self) -> None: ...


_HostedLiveBindingT = TypeVar("_HostedLiveBindingT", bound=_HostedLivePresentation[Any, Any, Any])


class _DeferredSessionControl(Generic[_HostedLiveBindingT, _HostedWriterT]):
    """Keep one control identity across deferred subscription and activation."""

    def __init__(
        self,
        *,
        source: _HostedDetachedSource[_HostedWriterT, Any],
        hosted_workspace: HostedWorkspace | None,
        settings_manager: SettingsManager,
        model_catalog: ModelCatalog,
        initial_model: Model | ModelSelection | None,
        read_plan: Callable[[], Awaitable[_RecordedActivationPlan]],
        closed_message: str,
        invalid_activation: type[RuntimeError],
    ) -> None:
        self._source = source
        self._hosted_workspace = hosted_workspace
        self._identity = source.record.identity
        self._settings_manager = settings_manager
        self._model_catalog = model_catalog
        self._initial_model = initial_model
        self._read_plan = read_plan
        self._delegate: SessionControlPort | None = None
        self._listeners: set[Callable[[RuntimeEvent[object]], object]] = set()
        self._unsubscribe: Callable[[], None] | None = None
        self._closed = False
        self._closed_message = closed_message
        self._invalid_activation = invalid_activation
        self._resume_handoff_failed = False
        self._resume_handoff_cleanup: SessionConstructionCleanup | None = None
        self.transition_lock = asyncio.Lock()
        self._session_close_task: asyncio.Task[None] | None = None
        self.resume_binding: _HostedLiveBindingT | None = None
        self._first_input_subject: Callable[[], None] | None = None
        self._retained_resume_input: _ResumeInputQuery | None = None

    def current_model(self) -> Model | None:
        binding = self.resume_binding
        if binding is not None:
            return binding.current_model
        self._source.require_current_source()
        return resolve_recorded_session_model(
            self._source.history_binding.context.model, self._initial_model,
            build_model=lambda selection: self._model_catalog.build_model(selection),
        )

    def plan_subject_digest(self, namespace: str) -> str:
        return sha256("\0".join((
            namespace, self._identity.continuity_id, self.session_id,
            self._source.history.source_fingerprint,
        )).encode()).hexdigest()

    def retain_resume_input(self, query: _ResumeInputQuery) -> None:
        self._retained_resume_input = query

    async def lookup_resume_input(
        self, query: CodingResumeInputLookupQueryV1,
    ) -> CodingResumeInputLookupResultV1:
        from loushang.harness.transcript._coding_resume_input_lookup import (
            coding_resume_input_record_digest,
        )
        from loushang.harness.transcript._coding_resume_projection import (
            project_coding_activation_attempt_path_v2,
        )

        binding = self.resume_binding
        if binding is not None:
            return await cast(_HostedResumeInputReader, binding).lookup_resume_input(query)
        observation = observe_detached_resume_input(
            lambda: self._source.history.selected_records, query,
            current_session_id=self.session_id,
            digest=coding_resume_input_record_digest,
            project=project_coding_activation_attempt_path_v2,
            retained=self._retained_resume_input,
        )
        return CodingResumeInputLookupResultV1(query.input_id, *observation)

    async def _open_detached_writer(self, require_current: Callable[[], None]) -> _HostedWriterT:
        from loushang.harness.session._resume_continuation import (
            open_detached_resume_writer,
        )

        plan = await self._read_plan()
        require_current()
        return await open_detached_resume_writer(
            self._source, plan, hosted_workspace=self._hosted_workspace,
        )

    @property
    def closing(self) -> bool:
        return self._session_close_task is not None

    @property
    def execution_available(self) -> bool:
        return not self.closing and not self._resume_handoff_failed

    def _detached_read_available(self) -> bool:
        return (
            self.resume_binding is None and self.execution_available
            and not self.transition_lock.locked()
        )

    async def observe_goal_recovery(
        self,
        *,
        read_journals: Callable[[Path, str], InteractiveGoalRecoveryV1],
    ) -> InteractiveGoalRecoveryV1:
        """Observe an unchanged detached history without reserving a transition."""
        source = self._source
        identity, record = self._identity, source.record
        try:
            history = source.history
            source.require_current_source()
            if (
                not self._detached_read_available()
                or identity != record.identity
                or history.header_preview.header != record.header
                or record.header.conversation_id != identity.session_id
                or record.scope.fingerprint != identity.scope_fingerprint
                or record.path.parent != record.scope.session_dir
            ):
                return unavailable_goal_recovery("source_changed")
            result = await settled_io(read_journals, record.scope.session_dir, identity.session_id)
            if not self._detached_read_available() or source.history is not history:
                return unavailable_goal_recovery("source_changed")
            source.require_current_source()
            return result
        except (self._invalid_activation, OSError, ValueError):
            return unavailable_goal_recovery("source_changed")

    def require_resume_not_closing(self) -> None:
        if self.closing:
            raise self._invalid_activation()

    def finish_resume_input(self) -> None:
        """Release the activating controller after the first reusable turn settles.

        Later submissions are admitted by AppService on the live binding. The
        publication guard must still fence Session close after a client reconnects.
        """
        self._first_input_subject = None

    @asynccontextmanager
    async def hold_resume_activation(self) -> AsyncIterator[None]:
        """Serialize the first input with detached settings and Session closing."""
        async with self.transition_lock:
            if not self.execution_available or self.resume_binding is not None:
                raise self._invalid_activation()
            yield

    async def activate_resume_input(
        self,
        text: str,
        *,
        scope: ScopedAppServicePortV1,
        subject_control: SessionSnapshotRequestV1,
        subject_digest: str,
        submission_id: str,
        read_policy: Callable[[], _HostedResumePolicyT],
        read_plan: Callable[[], Awaitable[_HostedResumePlanT]],
        prepare_first_input: Callable[..., Awaitable[_HostedCommittedResumeT]],
        prepare_epoch: Callable[[Path, Callable[[], None]], str],
        read_no_tools: Callable[[], object],
        read_settings: Callable[[], object],
        bind_continuation: Callable[
            [Model, _HostedResumePolicyT],
            Callable[..., Awaitable[_HostedCommittedResumeT]],
        ],
        bind: Callable[[_HostedCommittedResumeT], _HostedLiveBindingT],
        management: bool = False,
    ) -> _HostedCommittedResumeT:
        """Fence preparation and delivery of the original first-input Session."""
        from loushang.harness.session._resume_continuation import (
            ResumePluginEffectInputs,
        )

        async with self.hold_resume_activation():
            self._source.require_current_source()
            policy = read_policy()
            model = self.current_model()
            if model is None:
                raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
            plan = await read_plan()
            self._source.require_current_source()
            assert plan.ancestry_digest is not None
            workspace = Path(plan.workspace_root)
            require_subject = partial(
                scope.require_current_resume_subject, subject_control, subject_digest,
                expected_session_id=plan.session_id,
            )
            require_subject()
            self._first_input_subject = require_subject

            def require_current_admission() -> None:
                if self._first_input_subject is not None:
                    self._first_input_subject()
                self.require_resume_not_closing()

            def identify_attempt() -> tuple[str, str, str]:
                request_id, record_id = _HostedResumeInputExecutionWork.durable_input_ids(
                    self._identity, submission_id,
                )
                return f"resume-attempt:{token_hex(16)}", request_id, record_id

            async def continue_input(**prepared: object) -> _HostedCommittedResumeT:
                manager_type = self._source.manager_type
                session_file = self._source.record.path
                owner_inputs = plan.owner_inputs
                prepare_continuation = bind_continuation(model, policy)
                return await prepare_continuation(
                    manager_type=manager_type, session_file=session_file, plan=plan,
                    current_owner_inputs=owner_inputs, text=text,
                    resume_writer_factory=self._source.writer_factory,
                    **prepared,
                )

            continuation = await prepare_first_input(
                plan,
                prepare_epoch=partial(prepare_epoch, workspace, require_subject),
                read_plugin_inputs=lambda: ResumePluginEffectInputs(
                    no_tools=read_no_tools(), history=self._source.history,
                    session_dir=self._source.record.scope.session_dir,
                    settings_manager=read_settings(),
                ),
                identify=identify_attempt,
                subject_digest=subject_digest,
                clock=lambda: time.time_ns() // 1_000_000,
                require_current=lambda _: require_current_admission(),
                created_at=lambda: datetime.now(UTC),
                identify_record=lambda reference: reference,
                continue_input=continue_input,
            )
            await self.complete_resume_handoff(
                continuation.session,
                close_history=lambda: self._source.close(),
                bind=lambda: bind(continuation),
                text=None if management else text,
            )
            return continuation

    async def _change_resume_setting(self, value: ModelSelection | str | None) -> None:
        """Serialize display-side changes with activation and Session closing."""
        async with self.transition_lock:
            if not self.execution_available:
                raise self._invalid_activation()
            binding = self.resume_binding
            if binding is None:
                scope, control, digest = ScopedAppServicePortV1.current_resume_subject()

                def require_current() -> None:
                    self.require_resume_not_closing()
                    scope.require_current_resume_subject(
                        control, digest, expected_session_id=self.session_id,
                    )
                    self._source.require_current_source()

                require_current()
                from loushang.harness.transcript._resume_continuation import (
                    update_detached_resume_selection,
                )

                await update_detached_resume_selection(
                    value,
                    context=self._source.history_binding.context,
                    current_model=self.current_model,
                    build_model=self._model_catalog.build_model,
                    open_writer=partial(self._open_detached_writer, require_current),
                    require_current=require_current,
                    refresh_history=self._source.refresh_after_model_change,
                )
            elif not isinstance(value, ModelSelection):
                setter = getattr(binding.control, "set_thinking_level", None)
                if not callable(setter):
                    raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
                await setter(value)
            else:
                await apply_session_model_selection(binding.control, value)

    async def close_session(
        self,
        close_detached: Callable[[], Awaitable[None]],
        after_close: Callable[[], Awaitable[None]],
    ) -> None:
        async def close_owned() -> None:
            async with self.transition_lock:
                self.close()
                await self.settle_resume_handoff()
                if self.resume_binding is None:
                    await close_detached()
                else:
                    await self.resume_binding.close()
                await after_close()

        self._session_close_task = _get_close_task(
            self._session_close_task, close_owned, retry_cancelled=False
        )
        await asyncio.shield(self._session_close_task)

    async def complete_resume_handoff(
        self,
        session: AgentProductSession,
        *,
        close_history: Callable[[], Awaitable[None]],
        bind: Callable[[], _HostedLiveBindingT],
        text: str | None,
    ) -> None:
        """Deliver one prepared Session through the original deferred control."""
        try:
            await close_history()
            binding = bind()
            self.activate(cast(SessionControlPort, binding.control))
        except BaseException as error:
            self._resume_handoff_failed = True
            self._resume_handoff_cleanup = SessionConstructionCleanup(session)
            try:
                await self.settle_resume_handoff()
            except BaseException as cleanup_error:
                with suppress(BaseException):
                    BaseException.add_note(
                        error, f"Hosted Resume Session cleanup also failed: {cleanup_error!r}"
                    )
            raise
        self.resume_binding = binding
        # Management receipts remain durable but never stream as user chat.
        if text is None:
            return
        # The live binding owns the Session before readers observe the input.
        await self.emit(cast(RuntimeEvent[object], {
            "type": "hosted_resume_committed_input",
            "hosted_resume_committed_input": True,
            "text": text,
        }))

    async def settle_resume_handoff(self) -> None:
        cleanup = self._resume_handoff_cleanup
        if cleanup is not None:
            await cleanup.retry_cleanup()
            self._resume_handoff_cleanup = None

    @property
    def session_id(self) -> str:
        return self._identity.session_id

    @property
    def settings_manager(self) -> SettingsManager:
        return self._settings_manager

    async def get_model_selection(self) -> ModelSelection | None:
        return normalize_model_selection(self.current_model())

    async def get_available_model_details(self) -> list[object]:
        if self._delegate is not None:
            return await iter_available_model_details(self._delegate)
        return list(self._model_catalog.ai_registry.list_models())

    async def set_model(self, selection: ModelSelection) -> None:
        await self._change_resume_setting(selection)

    @property
    def session_name(self) -> str | None:
        return None if self._delegate is None else self._delegate.session_name

    async def set_session_name(self, name: str | None) -> None:
        await self._require_active().set_session_name(name)

    def subscribe_runtime_events(
        self,
        listener: Callable[[RuntimeEvent[object]], object],
    ) -> Callable[[], None]:
        if self._closed or not callable(listener):
            raise RuntimeError(self._closed_message)
        self._listeners.add(listener)
        return lambda: self._listeners.discard(listener)

    async def emit(self, event: RuntimeEvent[object]) -> None:
        for listener in tuple(self._listeners):
            try:
                result = listener(event)
                if inspect.isawaitable(result):
                    await result
            except Exception:
                self._listeners.discard(listener)

    def activate(self, control: SessionControlPort) -> None:
        if self._closed or self._delegate is not None:
            raise self._invalid_activation()
        if control.session_id != self.session_id:
            raise self._invalid_activation()

        async def relay(event: RuntimeEvent[object]) -> None:
            await self.emit(event)

        unsubscribe = control.subscribe_runtime_events(relay)
        if not callable(unsubscribe):
            raise self._invalid_activation()
        self._delegate = control
        self._unsubscribe = unsubscribe

    async def prompt(self, user_input: str, images=None, **kwargs) -> None:
        await self._require_active().prompt(user_input, images=images, **kwargs)

    def steer(self, user_input: str, images=None) -> None:
        self._require_active().steer(user_input, images=images)

    def follow_up(self, user_input: str, images=None) -> None:
        self._require_active().follow_up(user_input, images=images)

    async def wait_for_idle(self) -> None:
        await self._require_active().wait_for_idle()

    def abort(self) -> bool:
        return False if self._delegate is None else self._delegate.abort()

    @property
    def is_streaming(self) -> bool:
        return bool(getattr(self._delegate, "is_streaming", False))

    @property
    def thinking_level(self) -> object:
        if self._delegate is None:
            return self._source.history_binding.context.thinking_level
        return getattr(self._delegate, "thinking_level", None)

    def get_available_thinking_levels(self) -> tuple[str, ...]:
        if self._delegate is None:
            model = self.current_model()
            return available_thinking_levels(model) if model is not None else ()
        getter = getattr(self._delegate, "get_available_thinking_levels", None)
        return tuple(getter()) if callable(getter) else ()

    async def set_thinking_level(self, level: str | None) -> None:
        await self._change_resume_setting(level)

    def close(self) -> None:
        self._closed = True
        if self._unsubscribe is not None:
            self._unsubscribe()
            self._unsubscribe = None
        self._listeners.clear()

    def _require_active(self) -> SessionControlPort:
        if self._closed:
            raise RuntimeError(self._closed_message)
        if self._delegate is None:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        return self._delegate


_HostedPlanCo = TypeVar("_HostedPlanCo", bound="_ResumePlanRead", covariant=True)


class _HostedDetachedPlanning(Protocol[_HostedPlanCo]):
    async def current(self) -> _HostedPlanCo: ...
    async def start(
        self, *, project_cwd: Callable[[], Path | None],
        load_workspace_models: Callable[[Path], None],
    ) -> None: ...
    async def close(self) -> None: ...


class _HostedResumeProductSelection(Protocol):
    def prepare_hosted_resume_epoch(
        self, workspace: Path, require_subject: Callable[[], None], *,
        hosted_workspace: _HostedResumeWorkspace | None,
        read_settings: Callable[[], SettingsManager],
    ) -> str: ...


@dataclass(frozen=True, slots=True)
class _HostedResumeActivation(Generic[_HostedResumeSessionT, _HostedBindingT]):
    """Product hooks used by the original AppHost first-input transaction."""

    prepare_first_input: Callable[..., Awaitable[_PublishedResumeInput[_HostedResumeSessionT]]]
    prepare_continuation: Callable[..., Awaitable[_PublishedResumeInput[_HostedResumeSessionT]]]
    project: _ProjectHostedWritable[_HostedResumeSessionT, _HostedBindingT]


class _HostedDeferredSession(
    _HostedDeferredPresentation[SnapshotT, EventT],
    Generic[
        SnapshotT, EventT, _HostedLiveBindingT, _HostedWriterT, _HostedResumePlanT,
        _HostedResumeSessionT,
    ],
):
    """Keep detached presentation, planning and the live control in one binding."""

    _source: _HostedDetachedSource[_HostedWriterT, SnapshotT]
    _control: _DeferredSessionControl[_HostedLiveBindingT, _HostedWriterT]
    _planning: _HostedDetachedPlanning[_HostedResumePlanT]
    _closed_message: ClassVar[str]
    _invalid_activation: ClassVar[type[RuntimeError]]
    _planning_slot: staticmethod[[], _SessionPlanningSlot[_HostedResumePlanT, Any, Any, Any]]
    _planning_configuration: Callable[..., _SessionPlanningConfiguration[Any, Any, _HostedResumePlanT]]
    _read_composition: staticmethod[[], object]
    _planning_subject_namespace: ClassVar[str]
    _recovery_error: Callable[[str], RuntimeError]

    def __init__(
        self, source: _HostedDetachedSource[_HostedWriterT, SnapshotT], *,
        services: BootstrapServices, model: Model | ModelSelection | None,
        stream_fn: StreamFn | None, output_capture_factory: ExecCaptureFactory | None,
        tools: list[ToolDefinition] | None,
        product_owner_selection: _HostedResumeProductSelection,
        hosted_workspace: HostedWorkspace | None = None,
        workspace_policy: PolicyEvaluator | None = None,
        user_choice_enabled: bool = False,
        resource_tools: bool = False,
    ) -> None:
        """Bind presentation, planning and control to the same detached source."""
        from loushang.harness.session.agent_product_runtime import (
            DetachedResumePlanning,
        )

        self._source = source
        self.identity = source.record.identity
        self._services = services
        self._hosted_workspace = hosted_workspace
        self._workspace_policy = workspace_policy
        self._user_choice_enabled = user_choice_enabled
        self._stream_fn = stream_fn
        self._output_capture_factory = output_capture_factory
        self._product_owner_selection = product_owner_selection
        self._workspace = (
            hosted_workspace.cwd if hosted_workspace is not None else source.record.scope.cwd
        )
        self._start_detached_presentation(
            self.identity, source.record.scope.session_dir, workspace=hosted_workspace,
            read_history=self._resource_history_records, tools=tools, resource_tools=resource_tools,
        )
        from loushang.harness.approval import configure_persistent_approval_policy

        configure_persistent_approval_policy(self._approval, services.settings_manager)
        self._control = _DeferredSessionControl(
            source=source, hosted_workspace=hosted_workspace,
            settings_manager=services.settings_manager, model_catalog=services.model_registry,
            initial_model=model,
            read_plan=lambda: self._current_plan(),
            closed_message=self._closed_message, invalid_activation=self._invalid_activation,
        )

        self._planning = DetachedResumePlanning(
            slot_factory=self._planning_slot,
            require_source=lambda: self._source.require_current_source(),
            read_history=lambda: self._source.history,
            read_policy=self._resume_policy,
            configuration=lambda policy: self._planning_configuration(
                current_composition=self._read_composition(),
                workspace_root=self._workspace,
                resource_loader=self._services.resource_loader,
                subject_digest=partial(self._control.plan_subject_digest, self._planning_subject_namespace),
                policy_digest=lambda: policy.configuration_fingerprint(),
            ),
            recovery_error=self._recovery_error,
        )

    async def start_background_planning(self) -> None:
        await self._planning.start(
            project_cwd=lambda: (
                self._workspace if self._hosted_workspace is None else self._hosted_workspace.project_cwd
            ),
            load_workspace_models=lambda workspace: load_models_from_workspace_preview(
                self._services.model_registry, self._services.resource_loader, workspace,
            ),
        )

    @staticmethod
    def _load_resume_activation() -> _HostedResumeActivation[
        _HostedResumeSessionT, _HostedLiveBindingT,
    ]:
        raise NotImplementedError

    def _resume_policy(self) -> NativeResumePolicy:
        from loushang.harness.tools.workspace import workspace_tool_runtime_settings

        policy = workspace_tool_runtime_settings(self._services.settings_manager).policy_engine
        if policy is None:
            raise self._control._invalid_activation()
        return cast("NativeResumePolicy", policy)

    @property
    def _active(self) -> _HostedLiveBindingT | None:
        return self._control.resume_binding

    def permission_context(self) -> PermissionContext:
        """Keep restored Sessions manageable before the first new prompt."""
        if self._active is not None:
            return self._active.permission_context()
        from loushang.harness.session.approval_interaction import (
            _RootResumeApprovalPresentation,
        )

        owner = _RootResumeApprovalPresentation(self._approval, self._services.settings_manager)
        return PermissionContext(
            self._approval, self._interactions, owner.permission_profile_snapshot,
            owner.apply_permission_action,
        )

    def _history_presentation(self) -> _HostedHistoryDisplay[Any, SnapshotT]:
        return self._source.history_binding

    async def activate(
        self,
        text: str,
        *,
        scope: ScopedAppServicePortV1,
        subject_control: SessionSnapshotRequestV1,
        subject_digest: str,
        submission_id: str,
        images: list[ImagePart] | None = None,
        input_metadata: Mapping[str, JSONValue] | None = None,
    ) -> _PublishedResumeInput[_HostedResumeSessionT]:
        """Carry the original Hosted tool and approval bindings into first-input publication."""
        activation = self._load_resume_activation()
        prepare = partial(
            activation.prepare_continuation, services=self._services, stream_fn=self._stream_fn,
            output_capture_factory=self._output_capture_factory,
            _hosted_workspace=self._hosted_workspace,
            product_owner_selection=self._product_owner_selection,
        )

        def bind_continuation(
            model: Model, policy: PolicyEvaluator,
        ) -> Callable[..., Awaitable[_PublishedResumeInput[_HostedResumeSessionT]]]:
            return partial(
                prepare, images=images, input_metadata=input_metadata, model=model,
                tools=self._tools, approval_resolver=self._approval, no_tools=self._no_tools,
                allowed_tool_names=self._allowed_tool_names,
                tool_policy_evaluator=HostReferencePolicy.bind_workspace(policy, self._workspace_policy),
                observe_input_identity=self._control.retain_resume_input,
            )

        def read_settings() -> SettingsManager:
            return self._services.settings_manager

        def prepare_epoch(workspace: Path, require_subject: Callable[[], None]) -> str:
            return self._product_owner_selection.prepare_hosted_resume_epoch(
                workspace, require_subject, hosted_workspace=self._hosted_workspace,
                read_settings=read_settings,
            )

        return await self._control.activate_resume_input(
            text, scope=scope, subject_control=subject_control,
            subject_digest=subject_digest, submission_id=submission_id,
            read_policy=self._resume_policy, read_plan=self._current_plan,
            prepare_first_input=activation.prepare_first_input,
            prepare_epoch=prepare_epoch,
            read_no_tools=lambda: self._no_tools, read_settings=read_settings,
            bind_continuation=bind_continuation,
            management=bool(input_metadata and input_metadata.get(RESTORE_RECEIPT) is True),
            bind=lambda committed: activation.project(
                committed.session, self.identity, self._approval,
                workspace=self._workspace, resource_access=self._resource_access,
                user_choice_enabled=self._user_choice_enabled,
            ),
        )

    def _approval_dispatcher(self) -> Callable[[RuntimeEvent[object]], Awaitable[None]]:
        return self._control.emit

    @property
    def control(self) -> SessionControlPort:
        return cast(SessionControlPort, self._control)

    @property
    def execution_available(self) -> bool:
        return self._control.execution_available

    @property
    def supports_interactive_goal_recovery(self) -> bool:
        return self._active is None and self.execution_available

    async def interactive_goal_recovery(self) -> InteractiveGoalRecoveryV1:
        return await self._control.observe_goal_recovery(read_journals=read_interactive_goal_recovery)

    @property
    def current_model(self) -> Model | None:
        return self._control.current_model()

    async def set_model(self, selection: ModelSelection) -> None:
        await self._control.set_model(selection)

    async def set_thinking_level(self, level: str | None) -> None:
        await self._control.set_thinking_level(level)

    async def _current_plan(self) -> _HostedResumePlanT:
        return await self._planning.current()

    async def lookup_resume_input(
        self, query: CodingResumeInputLookupQueryV1,
    ) -> CodingResumeInputLookupResultV1:
        return await self._control.lookup_resume_input(query)

    def _resource_history_records(self) -> tuple[AgentTranscriptRecord, ...]:
        self._source.require_current_source()
        return self._source.history.records

    def create_execution_work(
        self, text: str, cancel_requested: Callable[[], bool],
        images: list[ImagePart] | None = None,
        input_metadata: Mapping[str, JSONValue] | None = None,
    ) -> ExecutionWorkV1:
        active = self._active
        if active is not None:
            return active.create_execution_work(
                text, cancel_requested, images, input_metadata,
            )

        def finish_activation() -> None:
            self._control.finish_resume_input()
            self.start_title_if_unnamed()

        return _HostedResumeInputExecutionWork.from_current_subject(
            text,
            cancel_requested,
            activate=self.activate,
            on_success=finish_activation,
            on_interrupted=self._control.finish_resume_input,
            images=images,
            input_metadata=input_metadata,
        )

    def _require_snapshot_open(self) -> None:
        if self._control.closing:
            raise self._control._invalid_activation()

    async def close(self) -> None:
        await self._control.close_session(self._close_detached, self._planning.close)

    async def _close_detached(self) -> None:
        await self._close_detached_presentation(self._source.close)
