from __future__ import annotations

import time
from functools import partial
from pathlib import Path
from typing import Any, TextIO

from loushang.coding.composition.continuity import (
    bind_coding_configured_continuity,
    get_coding_configured_continuity_composition,
)
from loushang.coding.interaction.sdk_warmup import CodingSdkWarmup
from loushang.coding.ui.completion import coding_inline_completion_provider
from loushang.coding.ui.plugin_theme import apply_coding_plugin_theme_to_screen
from loushang.coding.ui.product_binding import (
    ScreenCodingDebugBinding,
    build_coding_ui_controller,
    build_screen_coding_action_host,
)
from loushang.coding.ui.screen_app import ScreenCodingTuiApp
from loushang.coding.ui.screen_input import CODING_SCREEN_RUN_PROFILE
from loushang.coding.ui.screen_surfaces import ScreenSurfaceManager
from loushang.coding.ui.startup import load_coding_tui_startup_view
from loushang.foundation.observability import get_log, log_context
from loushang.foundation.platform_paths import resolve_platform_paths
from loushang.harness.continuity import StableContinuityReference
from loushang.harness.diagnostics import observability_runtime
from loushang.harnesstui.conversation.agent_application import (
    AgentPlainConversationApplicationBinding,
    AgentScreenControls,
    AgentScreenSessionBinding,
    current_agent_runtime_session,
    handle_agent_screen_approval,
)
from loushang.harnesstui.conversation.application_host import ActionHostScreenRunner
from loushang.harnesstui.conversation.host import (
    ConversationScreenRunProfile,
    run_action_host_conversation_screen,
)
from loushang.harnesstui.conversation.intents import PromptIntent
from loushang.harnesstui.conversation.run_context import StableEmit
from loushang.tui import CompletionProvider
from loushang.tui.launch import TuiLaunchProfile, run_tui_launch_shell

log = get_log(__name__).bind(component="CodingUiMode")


async def run_coding_tui(
    *,
    runtime: Any,
    session: Any,
    stdin: TextIO,
    stdout: TextIO,
    stderr: TextIO,
    verbose: bool = False,
    screen_run_profile: ConversationScreenRunProfile = CODING_SCREEN_RUN_PROFILE,
    startup_app: ScreenCodingTuiApp | None = None,
    prepared_screen_runner: ActionHostScreenRunner | None = None,
) -> int:
    return await run_tui_launch_shell(
        stdin=stdin,
        stdout=stdout,
        stderr=stderr,
        profile=TuiLaunchProfile(
            run_screen=partial(
                _run_screen_interactive_tui,
                runtime=runtime,
                session=session,
                stdin=stdin,
                stdout=stdout,
                stderr=stderr,
                verbose=verbose,
                screen_run_profile=screen_run_profile,
                startup_app=startup_app,
                prepared_screen_runner=prepared_screen_runner,
            ),
            run_plain=partial(
                _run_plain_tui,
                runtime=runtime,
                session=session,
                stdin=stdin,
                stdout=stdout,
                stderr=stderr,
                verbose=verbose,
            ),
            error_prefix="■ Error: ",
        ),
        verbose=verbose,
    )


async def _run_screen_interactive_tui(
    *,
    runtime: Any,
    session: Any,
    stdin: TextIO,
    stdout: TextIO,
    stderr: TextIO,
    verbose: bool,
    screen_run_profile: ConversationScreenRunProfile,
    startup_app: ScreenCodingTuiApp | None = None,
    prepared_screen_runner: ActionHostScreenRunner | None = None,
) -> int:
    current = current_agent_runtime_session(runtime, session)
    snapshot = await load_coding_tui_startup_view(runtime=runtime, session=session)
    composition = get_coding_configured_continuity_composition(runtime)
    if composition is None:
        composition = await bind_coding_configured_continuity(
            runtime,
            settings_manager=getattr(current, "settings_manager", None),
            session_dir=getattr(
                runtime,
                "session_dir",
                resolve_platform_paths().data / "sessions",
            ),
            cwd=snapshot.cwd,
            diagnostics_service=getattr(current, "diagnostics_service", None),
        )
    binding = AgentScreenSessionBinding(runtime=runtime, session=session)
    return await binding.run(
        startup=snapshot,
        startup_app=startup_app,
        app_type=ScreenCodingTuiApp,
        acquire_continuity=composition.hub.reference,
        build_controls=partial(
            _bind_screen_controls, binding=binding, runtime=runtime, session=session,
            stderr=stderr, verbose=verbose, cwd=snapshot.cwd,
        ),
        present=apply_coding_plugin_theme_to_screen,
        load_completion=_load_screen_completion,
        profile=screen_run_profile,
        trace=_trace,
        stdin=stdin,
        stdout=stdout,
        now=time.monotonic,
        screen_runner=prepared_screen_runner or run_action_host_conversation_screen,
        product_id="coding",
        clipboard_declared=screen_run_profile is CODING_SCREEN_RUN_PROFILE,
        resume_command_prefix=("loushang", "--resume"),
        report_rebind_problem=_report_rebind_problem,
    )


def _bind_screen_controls(
    app: ScreenCodingTuiApp,
    continuity_reference: StableContinuityReference,
    *,
    binding: AgentScreenSessionBinding,
    runtime: Any,
    session: Any,
    stderr: TextIO,
    verbose: bool,
    cwd: str,
) -> AgentScreenControls[ScreenSurfaceManager]:
    controller = build_coding_ui_controller(
        runtime=runtime,
        session=session,
        verbose=verbose,
        plugin_workspace=cwd,
        on_bash_record=app.append_command_execution_record,
    )

    sdk_warmup = CodingSdkWarmup.attach(app=app, session_provider=binding.current_session)
    action_host = build_screen_coding_action_host(
        presenter=app,
        controller=controller,
        stderr=stderr,
        verbose=verbose,
        debug=ScreenCodingDebugBinding(
            current_session=binding.current_session,
            current_cwd=lambda: app.state.cwd,
            enable=observability_runtime.enable_session_debug,
            disable=observability_runtime.disable_session_debug,
        ),
    )
    def build_surface(status_provider):
        return ScreenSurfaceManager(
            app=app,
            session=session,
            runtime=runtime,
            continuity_reference=continuity_reference,
            status_provider=status_provider,
            goal_command=lambda text: controller.dispatch(PromptIntent(text)),
            on_approval=lambda event: handle_agent_screen_approval(
                binding.current_approval(),
                event,
            ),
            approval_interaction_provider=binding.current_approval,
            on_model_changed=sdk_warmup.observe_current,
        )

    return AgentScreenControls(
        action_host=action_host,
        build_surface=build_surface,
        get_operations=controller.get_operations,
        sdk_preparation=sdk_warmup,
    )


def _report_rebind_problem(code: str, error: Exception) -> None:
    log.problem(
        f"coding_ui_{code}",
        source="tui",
        message=str(error) or error.__class__.__name__,
        recoverable=True,
        exc=error,
    )


async def _run_plain_tui(
    *,
    runtime: Any,
    session: Any,
    stdin: TextIO,
    stdout: TextIO,
    stderr: TextIO,
    verbose: bool,
) -> int:
    from loushang.coding.presentation.tui.plain import PlainCodingUiRenderer
    from loushang.coding.ui.plain_app import build_plain_coding_tui_app

    renderer = PlainCodingUiRenderer(stdout=stdout, stderr=stderr, verbose=verbose)
    snapshot = await load_coding_tui_startup_view(runtime=runtime, session=session)

    def build_app(event_renderer: Any, emit: StableEmit):
        return build_plain_coding_tui_app(
            runtime=runtime,
            session=session,
            renderer=renderer,
            event_renderer=event_renderer,
            stderr=stderr,
            verbose=verbose,
            cwd=snapshot.cwd,
            emit=emit,
            trace=_trace,
            now=time.monotonic,
            enable_debug=observability_runtime.enable_session_debug,
            disable_debug=observability_runtime.disable_session_debug,
        )

    return await AgentPlainConversationApplicationBinding(
        session=session,
        renderer=renderer,
        startup=snapshot,
        interaction_context=log_context(
            session_id=snapshot.session_observability_id,
            cwd=snapshot.cwd,
            mode="tui",
        ),
        build_app=build_app,
        trace=_trace,
    ).run(stdin=stdin, stdout=stdout)


def _trace(name: str, **data: Any) -> None:
    log.debug_event("tui", name, **data)


async def _load_screen_completion(session: object, cwd: str) -> object:
    return await _load_completion_provider(session, base_path=Path(cwd))


async def _load_completion_provider(session: Any, *, base_path: Path | None) -> Any:
    try:
        return await coding_inline_completion_provider(session, base_path=base_path)
    except Exception as error:
        log.problem(
            "coding_ui_completion_provider_failed",
            source="tui",
            message=str(error) or error.__class__.__name__,
            recoverable=True,
            exc=error,
        )
        return CompletionProvider(())
