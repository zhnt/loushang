"""Standard Agent bindings for prepared screen and plain applications."""

from __future__ import annotations

import asyncio
import inspect
import time
from collections.abc import Awaitable, Callable
from contextlib import AbstractContextManager, nullcontext
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    Any,
    Generic,
    Literal,
    Protocol,
    Self,
    TextIO,
    TypeVar,
    cast,
)

from loushang.harness.approval import ApprovalOutcome
from loushang.harness.continuity import StableContinuityReference
from loushang.harness.diagnostics.observability_runtime import (
    session_interaction_log_context,
)
from loushang.harness.host.types import HostActionResult
from loushang.harness.presentation import RenderableToolDefinition
from loushang.harness.session import (
    SessionApprovalInteractionPort,
    SessionInputCapabilities,
    SessionInputCapability,
    SessionOperationAvailability,
    SessionOperationCapability,
    SessionOperationResolver,
)
from loushang.harness.session._resume_continuation import (
    _DisplayedResumeHistory,
    _PublishedResumeInput,
    _ResumeContinuationSession,
)
from loushang.harness.session.model_resolution import get_resume_model_recovery
from loushang.harness.session.model_selection import (
    current_session_builtin_sdk,
    get_session_model_identity,
    get_session_model_selection,
    is_sdk_loaded,
    load_sdk_symbols,
    model_identity_data,
)
from loushang.harness.transcript._resume_continuation import (
    _ResumeViewHistory,
    require_resume_history_extension,
)
from loushang.harnesstui.approval import build_permissions_surface_view
from loushang.harnesstui.commands.catalog import (
    ConversationCommandCatalog,
    snapshot_conversation_command_catalog,
)
from loushang.harnesstui.commands.presentation import format_commands
from loushang.harnesstui.conversation.action_presentation import (
    ConversationActionResultPresenter,
    ConversationTracebackPolicy,
)
from loushang.harnesstui.conversation.agent_binding import (
    agent_session_history_records,
    build_agent_plain_conversation_projection,
    build_agent_screen_action_host,
    build_agent_screen_conversation_projection,
    cooperative_agent_screen_event_listener,
)
from loushang.harnesstui.conversation.application_host import (
    ActionHostScreenRunner,
    InstalledConversationHistory,
    PreparedPlainConversationRun,
    PreparedScreenConversationRun,
    PreparedScreenSurfacePort,
    _ScreenSdkPreparation,
    run_prepared_plain_conversation,
    run_prepared_screen_conversation,
)
from loushang.harnesstui.conversation.control import (
    ConversationActionHost,
    ConversationTextAction,
)
from loushang.harnesstui.conversation.controller import (
    ConversationUiController,
    SessionConversationControllerFactory,
)
from loushang.harnesstui.conversation.debug_action import ScreenDebugActions
from loushang.harnesstui.conversation.host import (
    ConversationScreenRunProfile,
    run_action_host_conversation_screen,
)
from loushang.harnesstui.conversation.input_policy import (
    ConversationCapabilities,
    ConversationCapability,
    ConversationInputCapabilities,
    ConversationOperation,
)
from loushang.harnesstui.conversation.intents import (
    PromptIntent,
    QuitIntent,
    matches_workspace_command,
    parse_conversation_intent,
)
from loushang.harnesstui.conversation.plain_app import (
    PlainConversationApp,
    PlainConversationRenderer,
)
from loushang.harnesstui.conversation.plain_target import (
    PlainConversationProjectionPort,
)
from loushang.harnesstui.conversation.resume import (
    resume_hint_for_session,
    write_clean_exit_resume_hint,
)
from loushang.harnesstui.conversation.run_context import (
    InteractionContext,
    RebindableEventSource,
    StableEmit,
    TraceFn,
)
from loushang.harnesstui.conversation.runtime_view import (
    stable_string_queue_reader,
)
from loushang.harnesstui.conversation.screen_app import ScreenConversationApp
from loushang.harnesstui.conversation.session_reload import (
    RECOVERY,
    matches_session_reload,
)
from loushang.harnesstui.conversation.session_view import (
    git_branch,
    is_running,
    session_cwd,
    session_label,
    session_observability_id,
    thinking_level,
)
from loushang.harnesstui.conversation.source import MaterializedTranscriptSource
from loushang.harnesstui.conversation.startup import (
    ConversationStartupView,
    build_conversation_startup_view,
)
from loushang.harnesstui.selection.binding import (
    SessionModelSelectorSurfaceProfile,
    build_session_model_selector_surface,
    format_available_session_models,
)
from loushang.harnesstui.status.persistence import (
    statusline_settings_from_store,
    statusline_settings_persistence_callback,
)
from loushang.harnesstui.status.provider import StatusProvider
from loushang.harnesstui.surface.controller import ApprovalSurfaceDecision
from loushang.harnesstui.surface.factory import command_catalog_surface_view
from loushang.harnesstui.surface.view import ScreenSurfaceView
from loushang.harnesstui.surface.workflow import (
    ScreenSurfaceCommandCatalog,
    ScreenSurfaceForkResult,
    ScreenSurfaceWorkflowPorts,
    normalize_standard_conversation_interactive_command,
    normalize_standard_conversation_surface_command,
    strip_available_models_heading,
)
from loushang.tui import ApprovalChoice, CompletionProvider
from loushang.tui.launch import TuiLaunchProfile, run_tui_launch_shell
from loushang.tui.prompt import run_non_interactive_prompt_loop
from loushang.tui.transcript import DisplayRecord

if TYPE_CHECKING:
    from loushang.harness.session import AgentProductSession
    from loushang.harness.session.transcript_lifecycle import (
        ResolvedDiscoveredSessionFile,
    )
    from loushang.harness.transcript.types import AgentTranscriptRecord

Cleanup = Callable[[], None]
SurfaceT = TypeVar("SurfaceT", bound=PreparedScreenSurfacePort)
_ScreenAppT = TypeVar("_ScreenAppT", bound=ScreenConversationApp)
AgentScreenApprovalHandler = Callable[[dict[str, object]], Awaitable[bool | None]]
PrepareAgentSession = Callable[[object], object | Awaitable[object]]
_AgentScreenCompletionProviderLoader = Callable[
    [object, str], object | Awaitable[object]
]
_AgentScreenRebindProblemReporter = Callable[[str, Exception], None]


def _no_cleanup() -> None:
    return None


def _ignore_surface(_surface: SurfaceT) -> Cleanup:
    return _no_cleanup


async def load_agent_conversation_startup_view(
    *,
    runtime: object,
    session: object,
    prepare_session: PrepareAgentSession | None = None,
) -> ConversationStartupView:
    """Load standard startup facts from a structurally compatible Agent session."""

    if prepare_session is not None:
        prepared = prepare_session(session)
        if inspect.isawaitable(prepared):
            await prepared
    cwd = session_cwd(session=session, runtime=runtime)
    return build_conversation_startup_view(
        model_label=model_identity_data(
            await get_session_model_selection(session)
        ).label,
        cwd=cwd,
        branch=git_branch(cwd),
        session_label=session_label(session),
        session_observability_id=session_observability_id(session),
    )


def _project_session_input_capabilities(
    declared: SessionInputCapabilities,
) -> ConversationInputCapabilities:
    return ConversationInputCapabilities(
        steer=declared.supports(SessionInputCapability.STEER),
        follow_up=declared.supports(SessionInputCapability.FOLLOW_UP),
    )


def project_agent_screen_capabilities(
    binding_key: tuple[str, ...],
    resolver: SessionOperationResolver,
    *,
    clipboard_declared: bool,
    product_commands_declared: bool,
) -> ConversationCapabilities:
    """Project declarations without resolving operations or pending approvals."""
    availability = resolver.availability
    if availability is None:
        availability = SessionOperationAvailability.standard()
    inputs = resolver.input_capabilities
    has_input = availability.supports(SessionOperationCapability.INPUT)

    def declared(operation: ConversationOperation, supported: bool) -> ConversationCapability:
        return ConversationCapability(
            operation, "available" if supported else "unavailable",
            "supported" if supported else "not_supported",
        )

    return ConversationCapabilities(binding_key, (
        ConversationCapability("transcript", "read_only", "read_only"),
        declared("submit", has_input),
        declared("steer", has_input and inputs.supports(SessionInputCapability.STEER)),
        declared("follow_up", has_input and inputs.supports(SessionInputCapability.FOLLOW_UP)),
        declared(
            "interrupt", availability.supports(SessionOperationCapability.LIFECYCLE)
            and availability.supports(SessionOperationCapability.QUEUE),
        ),
        ConversationCapability("approval_details", "unavailable", "not_projected"),
        ConversationCapability("approve", "unavailable", "not_projected"),
        ConversationCapability("deny", "unavailable", "not_projected"),
        declared("image_paste", True) if clipboard_declared else
        ConversationCapability("image_paste", "unavailable", "not_projected"),
        declared("product_commands", product_commands_declared),
    ))


def _apply_screen_startup_labels(app: ScreenConversationApp, startup: ConversationStartupView) -> None:
    app.state.model_label = startup.model_label
    app.state.cwd = startup.cwd
    app.state.branch = startup.branch
    app.state.session_label = startup.session_label


@dataclass(frozen=True, slots=True)
class AgentScreenControls(Generic[SurfaceT]):
    action_host: ConversationActionHost
    build_surface: Callable[[StatusProvider], SurfaceT]
    get_operations: SessionOperationResolver
    sdk_preparation: _ScreenSdkPreparation


class AgentScreenSdkPreparation(_ScreenSdkPreparation):
    """Join the current Agent session to the screen's after-ready SDK waiter."""

    _selection_failure_event = "sdk_warmup.selection_failed"
    _load_failure_event = "sdk_warmup.failed"

    def __init__(
        self, *, app: ScreenConversationApp, session_provider: Callable[[], object],
        task_name: str, record_failure: Callable[[str, Exception], None],
    ) -> None:
        super().__init__(app=app)
        self.session_provider = session_provider
        self._sdk_preparation_task_name = task_name
        self._record_failure = record_failure

    @classmethod
    def attach(
        cls, *, app: ScreenConversationApp, session_provider: Callable[[], object],
        task_name: str, record_failure: Callable[[str, Exception], None],
    ) -> Self:
        warmup = cls(
            app=app, session_provider=session_provider, task_name=task_name,
            record_failure=record_failure,
        )
        app.on_session_ready = warmup.after_ready
        return warmup

    def _select_sdk_preparation(self) -> tuple[str, str] | None:
        return current_session_builtin_sdk(self.session_provider())

    def _sdk_preparation_loaded(self, package: str) -> bool:
        return is_sdk_loaded(package)

    def _load_sdk_preparation(self, api: str) -> Awaitable[object]:
        return load_sdk_symbols(api)

    def _record_sdk_preparation_failure(self, event: str, error: Exception) -> None:
        self._record_failure(event, error)


class _ContinuityReferenceSource(Protocol):
    def reference(self) -> StableContinuityReference: ...


class _ScreenContinuityComposition(Protocol):
    @property
    def hub(self) -> _ContinuityReferenceSource: ...


def bind_agent_screen_controller(
    app: ScreenConversationApp, /, *,
    build_controller: SessionConversationControllerFactory,
    session: object,
    runtime: object,
    cwd: str,
    verbose: bool,
) -> ConversationUiController:
    """Bind live actions and command records to the same screen."""
    return build_controller(
        session=session, runtime=runtime, verbose=verbose,
        plugin_workspace=cwd, on_bash_record=app.append_command_execution_record,
    )


class AgentScreenSessionBinding:
    """Keep startup and live screen observations on one Agent runtime binding."""

    def __init__(self, *, runtime: object, session: object) -> None:
        self._runtime = runtime
        self._session = session
        self.event_source = RebindableEventSource(session)

    def current_session(self) -> object:
        return current_agent_runtime_session(self._runtime, self._session)

    def current_approval(self) -> SessionApprovalInteractionPort | None:
        return getattr(self.current_session(), "approval_interaction", None)

    def bind_controls(
        self,
        *,
        app: ScreenConversationApp,
        build_controller: SessionConversationControllerFactory,
        cwd: str,
        stderr: TextIO,
        verbose: bool,
        build_debug: Callable[[], ScreenDebugActions[Path]],
        sdk_task_name: str,
        record_sdk_failure: Callable[[str, Exception], None],
        build_surface: Callable[
            [StatusProvider, Callable[[str], Awaitable[HostActionResult]],
             Callable[[dict[str, Any]], Awaitable[bool | None]],
             Callable[[], SessionApprovalInteractionPort | None],
             Callable[[], None]],
            SurfaceT,
        ],
    ) -> AgentScreenControls[SurfaceT]:
        """Bind input, approval, and model-change callbacks to this live Session."""
        controller = bind_agent_screen_controller(
            app, build_controller=build_controller, session=self._session,
            runtime=self._runtime, cwd=cwd, verbose=verbose,
        )
        sdk_preparation = AgentScreenSdkPreparation.attach(
            app=app, session_provider=self.current_session,
            task_name=sdk_task_name, record_failure=record_sdk_failure,
        )
        action_host = build_agent_screen_action_host(
            presenter=app, controller=controller, stderr=stderr,
            verbose=verbose, debug=build_debug(),
        )

        def surface(status: StatusProvider) -> SurfaceT:
            return build_surface(
                status, lambda text: controller.dispatch(PromptIntent(text)),
                lambda event: handle_agent_screen_approval(self.current_approval(), event),
                self.current_approval, sdk_preparation.observe_current,
            )

        return AgentScreenControls(
            action_host=action_host, build_surface=surface,
            get_operations=controller.get_operations, sdk_preparation=sdk_preparation,
        )

    @classmethod
    async def run_startup(
        cls,
        *,
        runtime: object,
        session: object,
        load_startup: Callable[[], Awaitable[ConversationStartupView]],
        get_continuity: Callable[[object], _ScreenContinuityComposition | None],
        bind_continuity: Callable[..., Awaitable[_ScreenContinuityComposition]],
        default_session_directory: Callable[[], Path],
        startup_app: _ScreenAppT | None,
        app_type: type[_ScreenAppT],
        build_controls: Callable[
            [AgentScreenSessionBinding, str, _ScreenAppT, StableContinuityReference],
            AgentScreenControls[SurfaceT],
        ],
        present: Callable[[_ScreenAppT, object], None],
        completion_provider: Callable[..., Awaitable[object]],
        profile: ConversationScreenRunProfile,
        trace: TraceFn,
        stdin: TextIO,
        stdout: TextIO,
        screen_runner: ActionHostScreenRunner,
        product_id: str,
        clipboard_declared: bool,
        resume_command_prefix: tuple[str, ...],
        report_rebind_problem: _AgentScreenRebindProblemReporter,
    ) -> int:
        """Run one screen with its original Continuity reference and live session."""
        current = current_agent_runtime_session(runtime, session)
        startup = await load_startup()
        composition = get_continuity(runtime)
        if composition is None:
            composition = await bind_continuity(
                runtime,
                settings_manager=getattr(current, "settings_manager", None),
                session_dir=getattr(runtime, "session_dir", default_session_directory()),
                cwd=startup.cwd,
                diagnostics_service=getattr(current, "diagnostics_service", None),
            )
        binding = cls(runtime=runtime, session=session)

        async def load_completion(current: object, cwd: str) -> object:
            try:
                return await completion_provider(current, base_path=Path(cwd))
            except Exception as error:
                if getattr(runtime, "session_reload_in_progress", False) is True:
                    raise RuntimeError(RECOVERY) from None
                report_rebind_problem("completion_provider_failed", error)
                return CompletionProvider(())

        continuity = composition.hub.reference()
        try:
            app = startup_app or app_type(
                model_label=startup.model_label,
                cwd=startup.cwd,
                branch=startup.branch,
                session_label=startup.session_label,
                now=time.monotonic,
            )
            current = binding.current_session()
            present(app, current)
            app.state.session_id = session_observability_id(current)
            completion = await load_completion(session, startup.cwd)
            if startup_app is not None:
                _apply_screen_startup_labels(app, startup)
            controls = build_controls(binding, startup.cwd, app, continuity)
            prepared = AgentScreenConversationApplicationBinding(
                session=session,
                app=app,
                action_host=controls.action_host,
                build_surface=controls.build_surface,
                startup=startup,
                interaction_context=session_interaction_log_context(
                    session_id=startup.session_observability_id, cwd=startup.cwd, mode="tui",
                ),
                profile=profile,
                trace=trace,
                stdout=stdout,
                now=time.monotonic,
                completion_provider=completion,
                cooperative_large_deltas=True,
                capability_provider=binding.bind_capability_provider(
                    lambda: controls.get_operations,
                    binding_prefix=(product_id, str(id(app))),
                    clipboard_declared=clipboard_declared,
                    product_commands_declared=True,
                ),
                resume_command_prefix=resume_command_prefix,
                session_provider=binding.current_session,
                get_operations=controls.get_operations,
                approval_interaction_provider=binding.current_approval,
                event_source=binding.event_source,
                runtime=runtime,
                completion_provider_loader=load_completion,
                report_rebind_problem=report_rebind_problem,
                on_session_rebound=controls.sdk_preparation.observe_current,
            ).prepare()
            return await controls.sdk_preparation.run_prepared(
                prepared,
                stdin=stdin,
                stdout=stdout,
                run=run_prepared_screen_conversation,
                screen_runner=screen_runner,
            )
        finally:
            continuity.release()

    def bind_capability_provider(
        self,
        read_resolver: Callable[[], SessionOperationResolver],
        *,
        binding_prefix: tuple[str, ...],
        clipboard_declared: bool,
        product_commands_declared: bool,
    ) -> Callable[[], ConversationCapabilities]:
        observed_session: object | None = None
        generation = 0

        def project() -> ConversationCapabilities:
            nonlocal observed_session, generation
            active = self.current_session()
            if active is not observed_session:
                observed_session = active
                generation += 1
            return project_agent_screen_capabilities(
                (*binding_prefix, str(generation)), read_resolver(),
                clipboard_declared=clipboard_declared,
                product_commands_declared=product_commands_declared,
            )

        return project


@dataclass(frozen=True, slots=True)
class AgentScreenConversationApplicationBinding(Generic[SurfaceT]):
    """Prepare shared Agent screen state around Product UI components."""

    session: object
    app: ScreenConversationApp
    action_host: ConversationActionHost
    build_surface: Callable[[StatusProvider], SurfaceT]
    startup: ConversationStartupView
    interaction_context: InteractionContext
    profile: ConversationScreenRunProfile
    trace: TraceFn
    stdout: TextIO
    now: Callable[[], float]
    completion_provider: object | None = None
    cooperative_large_deltas: bool = field(default=False, kw_only=True)
    capability_provider: Callable[[], ConversationCapabilities] | None = field(default=None, kw_only=True)
    bind_presenter: Callable[[SurfaceT], Cleanup] = _ignore_surface
    bind_transition: Callable[[SurfaceT], Cleanup] = _ignore_surface
    resume_command_prefix: tuple[str, ...] = ()
    session_provider: Callable[[], object] | None = None
    get_operations: SessionOperationResolver | None = None
    approval_interaction_provider: (
        Callable[[], SessionApprovalInteractionPort | None] | None
    ) = None
    event_source: object | None = None
    runtime: object | None = None
    completion_provider_loader: _AgentScreenCompletionProviderLoader | None = None
    report_rebind_problem: _AgentScreenRebindProblemReporter | None = None
    on_session_rebound: Callable[[], None] | None = None

    def prepare(self) -> PreparedScreenConversationRun:
        session = self.session
        active_session = self.session_provider or (lambda: session)
        settings_manager = getattr(session, "settings_manager", None)

        def materialize_history() -> tuple[DisplayRecord, ...]:
            current = active_session()
            manager = getattr(current, "session_manager")
            tool_resolver = getattr(current, "get_tool_definition", None)
            return agent_session_history_records(
                manager.get_branch(),
                tool_definition_resolver=(
                    tool_resolver if callable(tool_resolver) else None
                ),
            )

        def resolve_tool(name: str) -> RenderableToolDefinition | None:
            resolver = getattr(active_session(), "get_tool_definition", None)
            return resolver(name) if callable(resolver) else None

        def read_pending(queue: str) -> object:
            if self.get_operations is None:
                return ()
            operations = self.get_operations()
            return (
                operations.get_steering_messages()
                if queue == "steering"
                else operations.get_follow_up_messages()
            )

        input_capabilities = (
            _project_session_input_capabilities(self.get_operations.input_capabilities)
            if self.get_operations is not None
            else ConversationInputCapabilities()
        )

        def refresh_session_label() -> None:
            self.app.state.session_label = session_label(active_session())
            self.app.state.session_id = session_observability_id(active_session())
            self.app.request_render("product")

        approval_interaction = self.approval_interaction_provider or (lambda: None)
        self.app.state.permission_profile = permission_profile_id(
            approval_interaction()
        )
        status_provider = StatusProvider(
            model_label=self.startup.model_label,
            cwd=self.startup.cwd,
            branch=self.startup.branch,
            session_label=lambda: session_label(active_session()),
            session_id=lambda: session_observability_id(active_session()),
            thinking_level=lambda: thinking_level(active_session()),
            running=lambda: self.app.state.running or is_running(active_session()),
            permission_profile=lambda: permission_profile_id(
                approval_interaction()
            ),
            statusline_settings=statusline_settings_from_store(settings_manager),
            on_statusline_settings_changed=(
                statusline_settings_persistence_callback(settings_manager)
            ),
        )
        self.app.set_statusline_settings(status_provider.statusline_settings())
        self.app.state.session_id = session_observability_id(active_session())
        surface = self.build_surface(status_provider)
        history_records = materialize_history()
        event_source = self.event_source or session
        bind_presenters, bind_transitions = self._prepare_live_session_bindings(
            surface=surface,
            status_provider=status_provider,
            approval_interaction=approval_interaction,
            event_source=event_source,
        )

        def make_event_listener() -> object:
            projection = build_agent_screen_conversation_projection(
                self.app,
                tool_definition_resolver=resolve_tool,
                read_pending_steers=stable_string_queue_reader(
                    lambda: read_pending("steering")
                ),
                read_pending_followups=stable_string_queue_reader(
                    lambda: read_pending("follow_up")
                ),
                on_session_info_changed=refresh_session_label,
                now=self.now,
            )
            return (
                cooperative_agent_screen_event_listener(projection)
                if self.cooperative_large_deltas
                else projection.handle
            )

        def on_start() -> None:
            session = active_session()
            if notice := getattr(session, "_plugin_startup_notice", None):
                self.app.add_status(notice)
            recovery = get_resume_model_recovery(session)
            if recovery is not None:
                self.app.add_status(recovery.message)
            _trace_start(self.trace, self.startup, interactive=True)

        return PreparedScreenConversationRun(
            app=self.app,
            action_host=self.action_host,
            surface=surface,
            event_source=event_source,
            event_listener_factory=make_event_listener,
            interaction_context=self.interaction_context,
            profile=self.profile,
            should_exit=_screen_should_exit,
            trace=self.trace,
            keybindings=(
                settings_manager.get_keybindings()
                if settings_manager is not None
                else None
            ),
            input_capabilities=input_capabilities,
            history_records=history_records,
            transcript_source_factory=lambda: MaterializedTranscriptSource(
                materialize_records=materialize_history,
                active_window_state=self.app.state,
            ),
            completion_provider=self.completion_provider,
            capability_provider=self.capability_provider,
            bind_presenter=bind_presenters,
            bind_transition=bind_transitions,
            on_history_installed=lambda history: _trace_installed_history(
                self.trace, history
            ),
            on_start=on_start,
            on_clean_exit=lambda exit_code: write_clean_exit_resume_hint(
                stdout=self.stdout,
                exit_code=exit_code,
                hint=resume_hint_for_session(
                    active_session(),
                    command_prefix=self.resume_command_prefix,
                ),
            ),
        )

    def _prepare_live_session_bindings(
        self,
        *,
        surface: SurfaceT,
        status_provider: StatusProvider,
        approval_interaction: Callable[
            [], SessionApprovalInteractionPort | None
        ],
        event_source: object,
    ) -> tuple[Callable[[], Cleanup], Callable[[], Cleanup]]:
        runtime = self.runtime
        if runtime is None:
            return (
                lambda: self.bind_presenter(surface),
                lambda: self.bind_transition(surface),
            )
        if not isinstance(event_source, RebindableEventSource):
            raise TypeError(
                "live Agent session rebinding requires RebindableEventSource"
            )
        approval_surface = cast(AgentScreenApprovalSurface, surface)
        active_presenter_cleanup = _no_cleanup

        def report_problem(
            code: str,
            summary: str,
            error: Exception,
        ) -> None:
            if getattr(runtime, "session_reload_in_progress", False) is True:
                raise RuntimeError(RECOVERY) from None
            self.app.add_error(summary, str(error) or error.__class__.__name__)
            if self.report_rebind_problem is not None:
                self.report_rebind_problem(code, error)

        async def rebind_session(next_session: object) -> None:
            nonlocal active_presenter_cleanup
            next_approval = getattr(next_session, "approval_interaction", None)
            try:
                await refresh_agent_screen_session(
                    runtime=runtime,
                    app=self.app,
                    session=next_session,
                    approval_interaction=next_approval,
                    event_source=event_source,
                )
            except Exception as error:
                event_source.rebind(next_session)
                self.app.replace_transcript_window(
                    (), reason="resume_refresh_failed"
                )
                self.app.state.session_label = session_label(next_session)
                self.app.state.session_id = session_observability_id(next_session)
                report_problem(
                    "session_rebind_failed",
                    "Session changed, but the TUI could not refresh its history.",
                    error,
                )
                return
            if self.on_session_rebound is not None:
                self.on_session_rebound()
            if event_source.last_rebind_error is not None:
                report_problem(
                    "event_rebind_failed",
                    (
                        "Session changed, but event subscription could not be "
                        "rebound."
                    ),
                    event_source.last_rebind_error,
                )
            try:
                status_provider.update_context(
                    model_label=self.app.state.model_label,
                    cwd=self.app.state.cwd,
                    branch=self.app.state.branch,
                )
                if self.completion_provider_loader is not None:
                    provider = self.completion_provider_loader(
                        next_session,
                        self.app.state.cwd,
                    )
                    if inspect.isawaitable(provider):
                        provider = await provider
                    self.app.composer.set_completion_provider(provider)
                active_presenter_cleanup()
                active_presenter_cleanup = bind_agent_screen_approval_presenter(
                    next_approval,
                    approval_surface,
                )
            except Exception as error:
                report_problem(
                    "session_binding_refresh_failed",
                    (
                        "Session resumed, but some TUI bindings could not be "
                        "refreshed."
                    ),
                    error,
                )

        def bind_presenters() -> Cleanup:
            nonlocal active_presenter_cleanup
            custom_cleanup = self.bind_presenter(surface)
            active_presenter_cleanup = bind_agent_screen_approval_presenter(
                approval_interaction(),
                approval_surface,
            )

            def cleanup() -> None:
                try:
                    active_presenter_cleanup()
                finally:
                    custom_cleanup()

            return cleanup

        def bind_transitions() -> Cleanup:
            custom_cleanup = self.bind_transition(surface)
            transition_cleanup = bind_agent_screen_session_transition(
                runtime,
                approval_surface,
                on_rebind=rebind_session,
            )

            def cleanup() -> None:
                try:
                    transition_cleanup()
                finally:
                    custom_cleanup()

            return cleanup

        return bind_presenters, bind_transitions


def build_agent_screen_surface_workflow_ports(
    session: object,
    *,
    session_provider: Callable[[], object] | None = None,
    approval_interaction_provider: (
        Callable[[], SessionApprovalInteractionPort | None] | None
    ) = None,
    select_model: Callable[[str], Awaitable[str]],
    set_model_label: Callable[[str], None],
    set_permission_profile_label: Callable[[str], None] | None = None,
    build_settings_content: Callable[[], Awaitable[object]],
    terminal_diagnostics: Callable[[], str],
    hotkeys: Callable[[], str],
    on_approval: AgentScreenApprovalHandler | None = None,
    build_resume_surface: Callable[[], ScreenSurfaceView] | None = None,
    activate_continuity: Callable[[object], Awaitable[str]] | None = None,
    build_delete_surface: Callable[[], ScreenSurfaceView] | None = None,
    delete_continuity: Callable[[object], Awaitable[str]] | None = None,
    build_fork_surface: Callable[[], ScreenSurfaceView] | None = None,
    fork_session: (
        Callable[[object], Awaitable[ScreenSurfaceForkResult]] | None
    ) = None,
    build_rename_surface: Callable[[], ScreenSurfaceView] | None = None,
    rename_session: Callable[[str | None], Awaitable[str]] | None = None,
    build_agent_tree_surface: Callable[[], ScreenSurfaceView] | None = None,
    build_side_question_surface: Callable[[str], ScreenSurfaceView] | None = None,
    command_catalog: ScreenSurfaceCommandCatalog | None = None,
    model_selector_profile: SessionModelSelectorSurfaceProfile = (
        SessionModelSelectorSurfaceProfile()
    ),
    build_reasoning_selector: Callable[[], ScreenSurfaceView | None] | None = None,
    select_reasoning_level: Callable[[str], Awaitable[str]] | None = None,
    is_running: Callable[[], bool] = lambda: False,
) -> ScreenSurfaceWorkflowPorts:
    """Bind a structural Agent session to the existing screen-surface workflow."""

    active_session = session_provider or (lambda: session)
    active_approval = approval_interaction_provider or (lambda: None)
    live_catalog = command_catalog or ConversationCommandCatalog()

    async def presentation_command_catalog() -> ScreenSurfaceCommandCatalog:
        if command_catalog is not None:
            return command_catalog
        return await snapshot_conversation_command_catalog(
            _agent_session_commands_provider(active_session())
        )

    async def format_session_commands(query: str) -> str:
        catalog = await presentation_command_catalog()
        return format_commands(catalog.commands(), query=query)

    async def build_command_selector():
        return command_catalog_surface_view(await presentation_command_catalog())

    async def refresh_model_label() -> None:
        label = (await get_session_model_identity(active_session())).label
        if label is not None:
            set_model_label(label)

    async def decide_approval(
        payload: ApprovalSurfaceDecision | None = None,
    ) -> bool | None:
        if on_approval is None:
            return True
        event: dict[str, object] = {}
        if payload is not None:
            event = {
                "action_id": payload.action_id,
                "action": payload.action,
                "outcome": payload.outcome,
                "approved": payload.approved,
                "scope": payload.scope,
                "raw_note": payload.raw_note,
            }
        return await on_approval(event)

    def build_permissions_surface() -> ScreenSurfaceView:
        interaction = active_approval()
        if interaction is None:
            raise RuntimeError("Session permissions are not available.")
        return build_permissions_surface_view(
            interaction.permissions_snapshot(),
            profile_snapshot=interaction.permission_profile_snapshot(),
        )

    async def apply_permission_action(action: str) -> bool:
        interaction = active_approval()
        if interaction is None:
            return False
        accepted = await interaction.apply_permission_action(action)
        if accepted and set_permission_profile_label is not None:
            set_permission_profile_label(permission_profile_id(interaction))
        return accepted

    return ScreenSurfaceWorkflowPorts(
        select_model=select_model,
        refresh_model_label=refresh_model_label,
        command_catalog=live_catalog,
        normalize_command=normalize_standard_conversation_surface_command,
        format_models=lambda query: format_available_session_models(
            active_session(),
            query=query,
        ),
        models_info_body=strip_available_models_heading,
        format_commands=format_session_commands,
        build_model_selector=lambda: build_session_model_selector_surface(
            active_session(),
            profile=model_selector_profile,
        ),
        build_command_selector=build_command_selector,
        build_settings_content=build_settings_content,
        terminal_diagnostics=terminal_diagnostics,
        hotkeys=hotkeys,
        decide_approval=decide_approval,
        normalize_interactive_command=(
            normalize_standard_conversation_interactive_command
            if (
                build_resume_surface is not None
                or build_delete_surface is not None
                or build_fork_surface is not None
                or build_rename_surface is not None
            )
            else None
        ),
        build_resume_surface=build_resume_surface,
        activate_continuity=activate_continuity,
        build_delete_surface=build_delete_surface,
        delete_continuity=delete_continuity,
        build_fork_surface=build_fork_surface,
        fork_session=fork_session,
        build_rename_surface=build_rename_surface,
        rename_session=rename_session,
        build_agent_tree_surface=build_agent_tree_surface,
        build_permissions_surface=build_permissions_surface,
        apply_permission_action=apply_permission_action,
        build_side_question_surface=build_side_question_surface,
        build_reasoning_selector=build_reasoning_selector,
        select_reasoning_level=select_reasoning_level,
        is_running=is_running,
    )


def _agent_session_commands_provider(
    session: object,
) -> Callable[[], object] | None:
    getter = getattr(session, "list_commands", None)
    return getter if callable(getter) else None


def permission_profile_id(
    interaction: SessionApprovalInteractionPort | None,
) -> str:
    if interaction is None:
        return "standard"
    snapshot = interaction.permission_profile_snapshot()
    effective = getattr(snapshot, "effective_profile", None)
    profile_id = getattr(effective, "profile_id", None)
    return profile_id if isinstance(profile_id, str) and profile_id else "standard"


class AgentScreenApprovalSurface(Protocol):
    """Approval controls supplied by an Agent conversation screen surface."""

    def open_approval(
        self,
        *,
        action: str,
        risk: str = "",
        requester: str = "",
        cwd: str = "",
        environment: str = "",
        grant_summary: str = "",
        action_id: str | None = None,
        allow_session: bool = False,
        options: tuple[ApprovalChoice, ...] = (),
    ) -> None: ...

    def dismiss_approval(self, action_id: str) -> None: ...

    def clear_approval_surfaces(self) -> None: ...


async def handle_agent_screen_approval(
    interaction: SessionApprovalInteractionPort | None,
    event: dict[str, object],
) -> bool:
    """Forward a screen decision through the explicit interaction port."""

    if interaction is None:
        return False
    action_id = event.get("action_id")
    if not isinstance(action_id, str):
        return False
    outcome = event.get("outcome")
    if outcome not in {
        "allow_once",
        "allow_session",
        "allow_project",
        "allow_user",
        "deny",
        "abort",
    }:
        scope = event.get("scope", "once")
        outcome = (
            "allow_session"
            if bool(event.get("approved")) and scope == "session"
            else "allow_once"
            if bool(event.get("approved"))
            else "deny"
        )
    reason = event.get("reason")
    return await interaction.respond(
        action_id,
        outcome=cast(ApprovalOutcome, outcome),
        reason=reason if isinstance(reason, str) else None,
    )


def bind_agent_screen_approval_presenter(
    interaction: SessionApprovalInteractionPort | None,
    surface: AgentScreenApprovalSurface,
    *,
    default_action: str = "Approve tool call",
) -> Cleanup:
    """Bind a Session approval port to an existing screen surface."""

    if interaction is None:
        return _no_cleanup

    def present(payload: dict[str, object]) -> None:
        action = payload.get("action")
        risk = payload.get("risk")
        actor_id = payload.get("actor_id")
        cwd = payload.get("cwd")
        environment = payload.get("environment")
        grant_summary = payload.get("grant_summary")
        action_id = payload.get("action_id")
        approval_options = payload.get("approval_options")
        options = _approval_choices(approval_options)
        allow_session = any(
            option.value == "allow_session" for option in options
        )
        surface.open_approval(
            action=action if isinstance(action, str) else default_action,
            risk=risk if isinstance(risk, str) else "",
            requester=actor_id if isinstance(actor_id, str) else "",
            cwd=cwd if isinstance(cwd, str) else "",
            environment=environment if isinstance(environment, str) else "",
            grant_summary=(
                grant_summary if isinstance(grant_summary, str) else ""
            ),
            action_id=action_id if isinstance(action_id, str) else None,
            allow_session=allow_session,
            options=options,
        )

    lease = interaction.bind_presenter(
        present,
        dismisser=surface.dismiss_approval,
    )
    return lease.close


def _approval_choices(value: object) -> tuple[ApprovalChoice, ...]:
    if isinstance(value, str) or not isinstance(value, (list, tuple)):
        return ()
    choices: list[ApprovalChoice] = []
    for raw in value:
        if raw == "allow_once":
            choices.append(
                ApprovalChoice("allow_once", "Allow this action once", "y")
            )
            continue
        if raw == "allow_session":
            choices.append(
                ApprovalChoice(
                    "allow_session",
                    "Allow matching actions for this session",
                    "s",
                    "session",
                )
            )
            continue
        if raw == "deny":
            choices.append(
                ApprovalChoice(
                    "deny",
                    "Deny and let the agent continue",
                    "n",
                    "deny",
                )
            )
            continue
        if not isinstance(raw, dict):
            continue
        outcome = raw.get("outcome")
        label = raw.get("label")
        shortcut = raw.get("shortcut")
        tone = raw.get("tone", "allow")
        if (
            isinstance(outcome, str)
            and isinstance(label, str)
            and isinstance(shortcut, str)
            and tone in {"allow", "session", "persistent", "deny"}
        ):
            choices.append(
                ApprovalChoice(
                    value=outcome,
                    label=label,
                    shortcut=shortcut,
                    tone=tone,
                )
            )
    return tuple(choices)


def current_agent_runtime_session(runtime: object, fallback: object) -> object:
    """Resolve the current runtime session without depending on a Product host."""

    getter = getattr(runtime, "get_current_session", None)
    if callable(getter):
        current = getter()
        if current is not None:
            return current
    current = getattr(runtime, "current_session", None)
    return current if current is not None else fallback


def bind_agent_screen_session_transition(
    runtime: object,
    surface: AgentScreenApprovalSurface,
    *,
    on_rebind: Callable[[object], object | Awaitable[object]] | None = None,
) -> Cleanup:
    """Close transient surfaces before or after a runtime session transition."""

    subscribe = getattr(runtime, "subscribe_after_session_invalidate", None)
    if not callable(subscribe):
        subscribe = getattr(runtime, "subscribe_before_session_invalidate", None)
    if not callable(subscribe):
        unsubscribe = _no_cleanup
    else:
        subscribed = subscribe(lambda: _clear_agent_screen_surfaces(surface))
        unsubscribe = subscribed if callable(subscribed) else _no_cleanup

    set_rebind = getattr(runtime, "set_rebind_session", None)
    if callable(set_rebind) and on_rebind is not None:
        set_rebind(on_rebind)

    def cleanup() -> None:
        try:
            unsubscribe()
        finally:
            if callable(set_rebind) and on_rebind is not None:
                set_rebind(None)

    return cleanup


async def refresh_agent_screen_session(
    *,
    runtime: object,
    app: ScreenConversationApp,
    session: object,
    approval_interaction: SessionApprovalInteractionPort | None,
    event_source: RebindableEventSource,
) -> None:
    """Install a newly active Agent session into an existing screen app."""

    snapshot = await load_agent_conversation_startup_view(
        runtime=runtime,
        session=session,
    )
    manager = getattr(session, "session_manager")
    tool_resolver = getattr(session, "get_tool_definition", None)
    history = agent_session_history_records(
        manager.get_branch(),
        tool_definition_resolver=(tool_resolver if callable(tool_resolver) else None),
    )
    _apply_screen_startup_labels(app, snapshot)
    app.state.session_id = snapshot.session_observability_id
    app.state.permission_profile = permission_profile_id(approval_interaction)
    app.install_resumed_history(history)
    recovery = get_resume_model_recovery(session)
    if recovery is not None:
        app.add_status(recovery.message)
    event_source.rebind(session)
    app.request_render("product")


def _clear_agent_screen_surfaces(surface: AgentScreenApprovalSurface) -> None:
    close = getattr(surface, "close_surface", None)
    if callable(close):
        close()
    surface.clear_approval_surfaces()


PlainAppFactory = Callable[
    [object, StableEmit],
    PlainConversationApp,
]


class AgentPlainConversationRenderer(
    PlainConversationRenderer,
    PlainConversationProjectionPort,
    Protocol,
):
    def render_header(
        self,
        *,
        project_label: str,
        cwd: str,
        branch: str | None,
        session_label: str | None,
        model_label: str | None,
    ) -> None: ...


class _PlainStartupAppFactory(Protocol):
    def __call__(
        self,
        *,
        cwd: str,
        event_renderer: object,
        emit: StableEmit,
        trace: TraceFn,
        now: Callable[[], float],
    ) -> PlainConversationApp: ...


@dataclass(frozen=True, slots=True)
class AgentPlainConversationApplicationBinding:
    """Prepare shared Agent plain state around a Product renderer and app."""

    session: object
    renderer: AgentPlainConversationRenderer
    startup: ConversationStartupView
    interaction_context: InteractionContext
    build_app: PlainAppFactory
    trace: TraceFn

    @classmethod
    async def run_startup(
        cls,
        *,
        session: object,
        renderer: AgentPlainConversationRenderer,
        load_startup: Callable[[], Awaitable[ConversationStartupView]],
        build_app: _PlainStartupAppFactory,
        trace: TraceFn,
        stdin: TextIO,
        stdout: TextIO,
    ) -> int:
        startup = await load_startup()
        binding = cls(
            session=session, renderer=renderer, startup=startup,
            interaction_context=session_interaction_log_context(
                session_id=startup.session_observability_id, cwd=startup.cwd, mode="tui",
            ),
            build_app=lambda event_renderer, emit: build_app(
                cwd=startup.cwd, event_renderer=event_renderer, emit=emit,
                trace=trace, now=time.monotonic,
            ),
            trace=trace,
        )
        return await binding.run(stdin=stdin, stdout=stdout)

    async def run(self, *, stdin: TextIO, stdout: TextIO) -> int:
        return await run_prepared_plain_conversation(
            self.prepare(), stdin=stdin, stdout=stdout,
            prompt_runner=run_non_interactive_prompt_loop,
        )

    def prepare(self) -> PreparedPlainConversationRun:
        event_renderer = build_agent_plain_conversation_projection(
            self.renderer,
            tool_definition_resolver=getattr(self.session, "get_tool_definition", None),
        )
        def on_start() -> None:
            if notice := getattr(self.session, "_plugin_startup_notice", None):
                self.renderer.render_status(notice)
            recovery = get_resume_model_recovery(self.session)
            if recovery is not None:
                self.renderer.render_status(recovery.message)
            _trace_start(self.trace, self.startup, interactive=False)

        return PreparedPlainConversationRun(
            event_source=self.session,
            event_listener=event_renderer.handle,
            interaction_context=self.interaction_context,
            build_app=lambda emit: self.build_app(event_renderer, emit),
            render_header=lambda: self.renderer.render_header(
                project_label=self.startup.project_label,
                cwd=self.startup.cwd,
                branch=self.startup.branch,
                session_label=self.startup.session_label,
                model_label=self.startup.model_label,
            ),
            trace=self.trace,
            on_start=on_start,
        )


@dataclass(frozen=True, slots=True)
class AgentTerminalApplication(Generic[_ScreenAppT, SurfaceT]):
    """Own the terminal launch from route selection through prepared conversation cleanup."""

    load_startup: Callable[..., Awaitable[ConversationStartupView]]
    get_continuity: Callable[[object], _ScreenContinuityComposition | None]
    bind_continuity: Callable[..., Awaitable[_ScreenContinuityComposition]]
    default_session_directory: Callable[[], Path]
    app_type: type[_ScreenAppT]
    build_controls: Callable[..., AgentScreenControls[SurfaceT]]
    present: Callable[[_ScreenAppT, object], None]
    completion_provider: Callable[..., Awaitable[object]]
    build_plain: Callable[..., tuple[AgentPlainConversationRenderer, _PlainStartupAppFactory]]
    trace: TraceFn
    product_id: str
    resume_command_prefix: tuple[str, ...]
    report_rebind_problem: _AgentScreenRebindProblemReporter
    error_prefix: str
    allow_session_reload: bool = False

    async def run(
        self,
        *,
        runtime: object,
        session: object,
        stdin: TextIO,
        stdout: TextIO,
        stderr: TextIO,
        verbose: bool,
        profile: ConversationScreenRunProfile,
        clipboard_declared: bool,
        startup_app: _ScreenAppT | None = None,
        screen_runner: ActionHostScreenRunner = run_action_host_conversation_screen,
    ) -> int:
        load_startup = partial(self.load_startup, runtime=runtime, session=session)

        async def run_screen() -> int:
            return await AgentScreenSessionBinding.run_startup(
                runtime=runtime, session=session, load_startup=load_startup,
                get_continuity=self.get_continuity, bind_continuity=self.bind_continuity,
                default_session_directory=self.default_session_directory,
                startup_app=startup_app, app_type=self.app_type,
                build_controls=partial(
                    self.build_controls, runtime=runtime, session=session, stderr=stderr, verbose=verbose,
                ),
                present=self.present, completion_provider=self.completion_provider,
                profile=profile, trace=self.trace, stdin=stdin, stdout=stdout,
                screen_runner=screen_runner, product_id=self.product_id,
                clipboard_declared=clipboard_declared, resume_command_prefix=self.resume_command_prefix,
                report_rebind_problem=self.report_rebind_problem,
            )

        async def run_plain() -> int:
            active = session
            while True:
                successor: list[object] = []
                options = {"restart_plain": successor.append} if self.allow_session_reload else {}
                try:
                    renderer, build_app = self.build_plain(
                        runtime=runtime, session=active, stdout=stdout, stderr=stderr, verbose=verbose,
                        **options,
                    )
                    code = await AgentPlainConversationApplicationBinding.run_startup(
                        session=active, renderer=renderer,
                        load_startup=partial(self.load_startup, runtime=runtime, session=active),
                        build_app=build_app, trace=self.trace, stdin=stdin, stdout=stdout,
                    )
                except (Exception, asyncio.CancelledError):
                    if active is session and not successor:
                        raise
                    stderr.write(RECOVERY + "\n")
                    return 1
                if code or not successor:
                    return code
                active, = successor
                if getattr(runtime, "get_current_session")() is not active:
                    stderr.write(RECOVERY + "\n")
                    return 1

        return await run_tui_launch_shell(
            stdin=stdin, stdout=stdout, stderr=stderr, verbose=verbose,
            profile=TuiLaunchProfile(run_screen, run_plain, self.error_prefix),
        )


class _ScreenResumeHistory(_DisplayedResumeHistory, _ResumeViewHistory, Protocol):
    pass


class _ObservedResumeInput(
    _PublishedResumeInput[_ResumeContinuationSession[Any]], Protocol
):
    @property
    def input_lookup_query(self) -> object: ...


class _ResumeOutcome(Protocol):
    @property
    def input_record_id(self) -> str | None: ...

    @property
    def status(self) -> str: ...


class _PreparedResume(Protocol):
    @property
    def continuation(self) -> _ObservedResumeInput: ...

    @property
    def session(self) -> AgentProductSession: ...

    @property
    def consumed(self) -> bool: ...

    async def consume(self) -> object: ...
    async def abort(self) -> None: ...
    async def run_first_input(self) -> None: ...


_HistoryT = TypeVar("_HistoryT", bound=_ScreenResumeHistory)
_HistoryCo = TypeVar("_HistoryCo", bound=_ScreenResumeHistory, covariant=True)
_QueryT = TypeVar("_QueryT")


class _ResumeRuntime(Protocol[_HistoryCo]):
    @property
    def current_session(self) -> AgentProductSession | None: ...

    def resolve_discovered_session_source(self, session_ref: str | Path) -> ResolvedDiscoveredSessionFile: ...

    async def dispose_session_runtime(self) -> None: ...

    async def preview_resume_history(self, session_id: str | Path) -> _HistoryCo: ...

    def resume_history_view_scope(
        self, session_ref: str | Path, history: _DisplayedResumeHistory, *,
        require_current_view: Callable[[], None] | None = None,
    ) -> AbstractContextManager[None]: ...

_PreparedT = TypeVar("_PreparedT", bound=_PreparedResume)
RESUME_RECOVERY_REQUIRED = "The submitted input needs recovery before another input."


def resume_recovery_message(status: str, *, saved_input: bool) -> str:
    if status == "conflict":
        return "Saved input identity conflicts with history. Recovery is required before another input."
    if not saved_input:
        return "Saved input state is unknown. Recovery is required before another input."
    outcome = (
        "First model result is unknown."
        if status == "unknown"
        else f"First model call recorded as {status.removeprefix('observed_')}."
    )
    return f"Saved input found. {outcome} Recovery is required before another input."


class ResumeHistoryActions(Generic[_PreparedT, _HistoryT, _QueryT]):
    """Own display transition and cleanup around a Product's native Resume."""

    def __init__(
        self,
        *,
        runtime: _ResumeRuntime[_HistoryT],
        target: Path,
        history: _HistoryT | None,
        recent_records: tuple[AgentTranscriptRecord, ...],
        app: ScreenConversationApp,
        prepare_input: Callable[[ConversationTextAction, Callable[[_QueryT], None]], Awaitable[_PreparedT]] | None,
        query_type: type[_QueryT],
        observe_outcome: Callable[[_HistoryT, _QueryT], _ResumeOutcome],
        stderr: TextIO,
        events: RebindableEventSource,
        build_live: Callable[[], ConversationActionHost],
        workspace_command: str | None = None,
        allow_session_reload: bool = False,
    ) -> None:
        self._runtime = runtime
        self._target = target
        self._history = history
        self._prepare_input = prepare_input
        self._query_type = query_type
        self._observe_outcome = observe_outcome
        self._query: _QueryT | None = None
        self._recovery: _ResumeOutcome | None = None
        self._app = app
        self._events = events
        self._records = agent_session_history_records(
            recent_records if history is None else history.selected_records
        )
        self._prepared: _PreparedT | None = None
        self._phase: Literal[
            "history", "preparing", "active", "recovery_required", "closed"
        ] = "history"
        self._task: asyncio.Task[object] | None = None
        self._presenter = ConversationActionResultPresenter(
            target=app,
            stderr=stderr,
            traceback_policy=ConversationTracebackPolicy(False),
        )
        self._workspace_command = workspace_command
        self._allow_session_reload = allow_session_reload
        self._live = build_live()

    def _can_prepare_input(self) -> bool:
        if self._history is None:
            self._error(
                "Writable continuation is unavailable until the selected "
                "history can be fully verified."
            )
            return False
        if self._prepare_input is None:
            raise RuntimeError("Verified Resume history has no input preparer")
        return True

    def _observe_input(self, query: _QueryT) -> None:
        if type(query) is not self._query_type or self._query is not None:
            raise ValueError("Resume input identity observation differs from the first input")
        self._query = query

    async def _prepare_history_input(
        self, action: ConversationTextAction, current_view: Callable[[], None]
    ) -> _PreparedT:
        history = self._history
        prepare_input = self._prepare_input
        assert history is not None and prepare_input is not None
        with self._runtime.resume_history_view_scope(
            self._target, history, require_current_view=current_view,
        ):
            return await prepare_input(action, self._observe_input)

    def _committed_history_records(
        self, prepared: _PreparedT
    ) -> tuple[DisplayRecord, ...]:
        history = self._history
        assert history is not None
        continuation = prepared.continuation
        return continuation.session._resume_transcript._project_committed_resume_history_view(
            continuation.attempt_id,
            continuation.input_record_id,
            target=self._target,
            history=history,
            input_changed=lambda: self._query != continuation.input_lookup_query,
            project=agent_session_history_records,
        )

    async def _observe_recovery(self) -> str:
        """Refresh the displayed branch through its original read entry."""
        self._recovery = None
        if self._query is None:
            return RESUME_RECOVERY_REQUIRED
        try:
            refreshed = await self._runtime.preview_resume_history(self._target)
            if self._history is None:
                raise ValueError("Resume recovery history target changed")
            require_resume_history_extension(self._history, refreshed)
            self._recovery = self._observe_outcome(refreshed, self._query)
            if self._recovery.input_record_id is not None:
                self._records = agent_session_history_records(refreshed.selected_records)
        except Exception:
            return "Unable to verify the saved input. Recovery is required before another input."
        return resume_recovery_message(
            self._recovery.status, saved_input=self._recovery.input_record_id is not None,
        )

    def _error(self, message: str) -> None:
        self._presenter.present(
            HostActionResult(error_message=message),
            failure_status=lambda value: value,
        )

    def materialize(self) -> tuple[DisplayRecord, ...]:
        prepared = self._prepared
        if prepared is not None:
            session = prepared.session
            if session is not None and self._runtime.current_session is session:
                self._records = agent_session_history_records(
                    session.session_manager.get_active_entries(),
                )
        return self._records

    async def submit(self, action: ConversationTextAction) -> int | None:
        intent = parse_conversation_intent(action.text)
        if isinstance(intent, QuitIntent):
            return 0
        if self._phase == "active":
            return await self._live.submit(action)
        if self._phase != "history":
            self._error(RESUME_RECOVERY_REQUIRED)
            return None
        if intent is None:
            return None
        if (
            not isinstance(intent, PromptIntent) or matches_workspace_command(action.text, self._workspace_command)
            or (self._allow_session_reload and matches_session_reload(action.text))
        ):
            self._error("This command needs an active session.")
            return None
        if not self._can_prepare_input():
            return None
        self._phase = "preparing"
        self._task = asyncio.current_task()
        self._app.begin_run()
        try:

            def current_view() -> None:
                if (
                    self._phase != "preparing"
                    or self._task is None
                    or self._task.cancelling()
                ):
                    raise asyncio.CancelledError(
                        "Resume history view is no longer current"
                    )

            prepared = await self._prepare_history_input(action, current_view)
            self._prepared = prepared
            # Install persisted history instead of resubmitting or echoing its input.
            self._records = self._committed_history_records(prepared)
            await prepared.consume()
            self._app.install_resumed_history(self._records)
            self._app.state.model_label = model_identity_data(
                prepared.session.agent.model
            ).label
            self._events.rebind(prepared.session)
            if self._events.last_rebind_error is not None:
                raise RuntimeError(
                    "Unable to subscribe to the current session"
                ) from self._events.last_rebind_error
            await prepared.run_first_input()
            self._phase = (
                "active"
                if prepared.session.execution_available
                else "recovery_required"
            )
            if self._phase == "active":
                self._app.state.input_capabilities = ConversationInputCapabilities()
            else:
                message = await self._observe_recovery()
                await self._runtime.dispose_session_runtime()
                self._app.install_resumed_history(self._records)
                self._error(message)
        except BaseException as error:
            if self._phase != "closed":
                self._phase = "recovery_required"
            try:
                message = (
                    await self._observe_recovery()
                    if self._phase != "closed"
                    else RESUME_RECOVERY_REQUIRED
                )
            finally:
                try:
                    if self._prepared is not None:
                        if self._prepared.consumed:
                            await self._runtime.dispose_session_runtime()
                        else:
                            await self._prepared.abort()
                except BaseException as cleanup:
                    error.add_note(f"Native Resume cleanup retained: {cleanup!r}")
            self._app.install_resumed_history(self._records)
            self._error(
                "Request cancelled."
                if isinstance(error, asyncio.CancelledError)
                else str(error)
            )
            if self._phase != "closed":
                self._error(message)
            if isinstance(error, asyncio.CancelledError):
                raise
        finally:
            self._task = None
            self._app.complete_run()
        return None

    async def steer(self, action: ConversationTextAction) -> int | None:
        if self._phase == "active":
            return await self._live.steer(action)
        self._error("Wait for the first continuation input to finish.")
        return None

    async def follow_up(self, action: ConversationTextAction) -> int | None:
        if self._phase == "active":
            return await self._live.follow_up(action)
        self._error("Wait for the first continuation input to finish.")
        return None

    async def abort(self) -> None:
        if self._task is not None:
            self._task.cancel()
        elif self._phase == "active":
            await self._live.abort()

    def close(self) -> None:
        self._phase = "closed"
        if self._task is not None:
            self._task.cancel()


class _RecentResumeRecords(Protocol):
    @property
    def records(self) -> tuple[AgentTranscriptRecord, ...]: ...


def prepare_resume_history_screen(
    *,
    runtime: _ResumeRuntime[_HistoryT],
    session_ref: str | Path,
    history: _HistoryT | _RecentResumeRecords,
    history_type: type[_HistoryT],
    query_type: type[_QueryT],
    observe_outcome: Callable[[_HistoryT, _QueryT], _ResumeOutcome],
    app: ScreenConversationApp,
    prepare_input: Callable[
        [ConversationTextAction, Callable[[_QueryT], None]], Awaitable[_PreparedT]
    ] | None,
    surface: PreparedScreenSurfacePort,
    stderr: TextIO,
    profile: ConversationScreenRunProfile,
    approval_interaction: SessionApprovalInteractionPort | None,
    build_controller: SessionConversationControllerFactory,
    selected_session_error: str,
) -> PreparedScreenConversationRun:
    """Prepare one history-to-live transition on an unselected application runtime."""

    if runtime.current_session is not None:
        raise ValueError(selected_session_error)
    target = runtime.resolve_discovered_session_source(session_ref).path
    events = RebindableEventSource(None)
    controller = bind_agent_screen_controller(
        app, build_controller=build_controller, session=None,
        runtime=runtime, cwd=app.state.cwd, verbose=False,
    )
    actions = ResumeHistoryActions(
        workspace_command=getattr(controller, "workspace_command", None),
        allow_session_reload=getattr(controller, "session_reload", None) is not None,
        runtime=runtime,
        target=target,
        history=history if isinstance(history, history_type) else None,
        recent_records=history.records,
        app=app,
        prepare_input=prepare_input,
        query_type=query_type,
        observe_outcome=observe_outcome,
        stderr=stderr,
        events=events,
        build_live=lambda: build_agent_screen_action_host(
            presenter=app,
            controller=controller,
            stderr=stderr,
            verbose=False,
        ),
    )

    def bind() -> Callable[[], None]:
        approval_cleanup = bind_agent_screen_approval_presenter(
            approval_interaction,
            cast(AgentScreenApprovalSurface, surface),
            default_action="Approve resumed session",
        )

        def cleanup() -> None:
            try:
                approval_cleanup()
            finally:
                actions.close()

        return cleanup

    return PreparedScreenConversationRun(
        app=app,
        action_host=actions,
        surface=surface,
        event_source=events,
        event_listener_factory=lambda: cooperative_agent_screen_event_listener(
            build_agent_screen_conversation_projection(app)
        ),
        interaction_context=nullcontext(),
        profile=profile,
        should_exit=lambda text: isinstance(
            parse_conversation_intent(text), QuitIntent
        ),
        trace=lambda name, **data: None,
        input_capabilities=ConversationInputCapabilities(steer=False, follow_up=False),
        history_records=actions.materialize(),
        transcript_source_factory=lambda: MaterializedTranscriptSource(
            materialize_records=actions.materialize,
            active_window_state=app.state,
        ),
        bind_presenter=bind,
    )


def _screen_should_exit(text: str) -> bool:
    return isinstance(parse_conversation_intent(text), QuitIntent)


def _trace_start(
    trace: TraceFn,
    startup: ConversationStartupView,
    *,
    interactive: bool,
) -> None:
    trace(
        "tui.start",
        interactive=interactive,
        model=startup.model_label,
        cwd=startup.cwd,
        branch=startup.branch,
        session=startup.session_label,
    )


def _trace_installed_history(
    trace: TraceFn,
    history: InstalledConversationHistory,
) -> None:
    trace(
        "tui.resume_history",
        record_count=history.record_count,
        active_record_count=history.active_record_count,
        evicted_record_count=history.evicted_record_count,
        trimmed=history.trimmed,
    )


__all__ = [
    "AgentPlainConversationApplicationBinding",
    "AgentScreenApprovalHandler",
    "AgentScreenApprovalSurface",
    "AgentScreenConversationApplicationBinding",
    "AgentScreenSdkPreparation",
    "PrepareAgentSession",
    "bind_agent_screen_approval_presenter",
    "bind_agent_screen_session_transition",
    "build_agent_screen_surface_workflow_ports",
    "current_agent_runtime_session",
    "handle_agent_screen_approval",
    "load_agent_conversation_startup_view",
    "refresh_agent_screen_session",
]
