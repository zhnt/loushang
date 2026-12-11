from __future__ import annotations

from functools import partial
from typing import Any, TextIO

from loushang.coding.composition.continuity import (
    bind_coding_configured_continuity,
    get_coding_configured_continuity_composition,
)
from loushang.coding.ui.completion import coding_inline_completion_provider
from loushang.coding.ui.plugin_theme import apply_coding_plugin_theme_to_screen
from loushang.coding.ui.product_binding import (
    bind_coding_screen_debug,
    build_coding_ui_controller,
)
from loushang.coding.ui.screen_app import ScreenCodingTuiApp
from loushang.coding.ui.screen_input import CODING_SCREEN_RUN_PROFILE
from loushang.coding.ui.screen_surfaces import ScreenSurfaceManager
from loushang.coding.ui.startup import load_coding_tui_startup_view
from loushang.foundation.observability import get_log
from loushang.foundation.platform_paths import resolve_platform_paths
from loushang.harness.continuity import StableContinuityReference
from loushang.harness.diagnostics import observability_runtime
from loushang.harnesstui.conversation.agent_application import (
    AgentScreenControls,
    AgentScreenSdkPreparation,
    AgentScreenSessionBinding,
    AgentTerminalApplication,
    handle_agent_screen_approval,
)
from loushang.harnesstui.conversation.agent_binding import (
    build_agent_screen_action_host,
)
from loushang.harnesstui.conversation.application_host import ActionHostScreenRunner
from loushang.harnesstui.conversation.host import (
    ConversationScreenRunProfile,
    run_action_host_conversation_screen,
)
from loushang.harnesstui.conversation.intents import PromptIntent

log = get_log(__name__).bind(component="CodingUiMode")
_sdk_log = get_log("loushang.coding.interaction.sdk_warmup").bind(component="CodingSdkWarmup")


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
    application = AgentTerminalApplication(
        load_startup=load_coding_tui_startup_view,
        get_continuity=get_coding_configured_continuity_composition,
        bind_continuity=bind_coding_configured_continuity,
        default_session_directory=lambda: resolve_platform_paths().data / "sessions",
        app_type=ScreenCodingTuiApp,
        build_controls=_bind_screen_controls,
        present=apply_coding_plugin_theme_to_screen,
        completion_provider=coding_inline_completion_provider,
        build_plain=_build_plain_presentation,
        trace=_trace,
        product_id="coding",
        resume_command_prefix=("loushang", "--resume"),
        report_rebind_problem=_report_rebind_problem,
        error_prefix="■ Error: ",
    )
    return await application.run(
        runtime=runtime, session=session, stdin=stdin, stdout=stdout, stderr=stderr,
        verbose=verbose, profile=screen_run_profile, startup_app=startup_app,
        clipboard_declared=screen_run_profile is CODING_SCREEN_RUN_PROFILE,
        screen_runner=prepared_screen_runner or run_action_host_conversation_screen,
    )


def _bind_screen_controls(
    binding: AgentScreenSessionBinding,
    cwd: str,
    app: ScreenCodingTuiApp,
    continuity_reference: StableContinuityReference,
    *,
    runtime: Any,
    session: Any,
    stderr: TextIO,
    verbose: bool,
) -> AgentScreenControls[ScreenSurfaceManager]:
    controller = build_coding_ui_controller(
        runtime=runtime,
        session=session,
        verbose=verbose,
        plugin_workspace=cwd,
        on_bash_record=app.append_command_execution_record,
    )

    sdk_warmup = AgentScreenSdkPreparation.attach(
        app=app, session_provider=binding.current_session, task_name="coding-sdk-warmup",
        record_failure=lambda event, error: _sdk_log.debug_event(
            "tui", event, exceptionType=type(error).__name__,
        ),
    )
    action_host = build_agent_screen_action_host(
        presenter=app,
        controller=controller,
        stderr=stderr,
        verbose=verbose,
        debug=bind_coding_screen_debug(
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


def _build_plain_presentation(
    *, runtime: Any, session: Any, stdout: TextIO, stderr: TextIO, verbose: bool,
):
    from loushang.coding.presentation.tui.plain import PlainCodingUiRenderer
    from loushang.coding.ui.plain_app import build_plain_coding_tui_app

    renderer = PlainCodingUiRenderer(stdout=stdout, stderr=stderr, verbose=verbose)
    return renderer, partial(
        build_plain_coding_tui_app, runtime=runtime, session=session, renderer=renderer,
        stderr=stderr, verbose=verbose, enable_debug=observability_runtime.enable_session_debug,
        disable_debug=observability_runtime.disable_session_debug,
    )


def _trace(name: str, **data: Any) -> None:
    log.debug_event("tui", name, **data)
