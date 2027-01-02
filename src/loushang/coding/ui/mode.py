from __future__ import annotations

from collections.abc import Callable
from functools import partial
from typing import TYPE_CHECKING, Any, TextIO

from loushang.coding.composition.continuity import (
    bind_coding_configured_continuity,
    get_coding_configured_continuity_composition,
)
from loushang.coding.interaction.model_selection import ensure_usable_session_model
from loushang.coding.ui.completion import coding_inline_completion_provider
from loushang.coding.ui.plugin_theme import apply_coding_plugin_theme_to_screen
from loushang.coding.ui.product_binding import (
    bind_coding_screen_debug,
    build_coding_ui_controller,
)
from loushang.coding.ui.screen_app import ScreenCodingTuiApp
from loushang.coding.ui.screen_input import CODING_SCREEN_RUN_PROFILE
from loushang.coding.ui.screen_surfaces import ScreenSurfaceManager
from loushang.foundation.observability import get_log
from loushang.foundation.platform_paths import resolve_platform_paths
from loushang.harness.continuity import StableContinuityReference
from loushang.harness.diagnostics import observability_runtime
from loushang.harnesstui.conversation.agent_application import (
    AgentScreenControls,
    AgentScreenSessionBinding,
    AgentTerminalApplication,
    load_agent_conversation_startup_view,
)
from loushang.harnesstui.conversation.application_host import ActionHostScreenRunner
from loushang.harnesstui.conversation.host import (
    ConversationScreenRunProfile,
    run_action_host_conversation_screen,
)

if TYPE_CHECKING:
    from loushang.coding.interaction.session_plugins import EmbeddedPlugins
    from loushang.harness.cli.plugin_listing import PluginComparison

log = get_log(__name__).bind(component="CodingUiMode")
_sdk_log = get_log("loushang.coding.interaction.sdk_warmup").bind(component="CodingSdkWarmup")


load_coding_tui_startup_view = partial(
    load_agent_conversation_startup_view, prepare_session=ensure_usable_session_model,
)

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
        allow_session_reload=True,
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
    surfaces: ScreenSurfaceManager | None = None

    def bind_surfaces(manager: ScreenSurfaceManager) -> ScreenSurfaceManager:
        nonlocal surfaces
        surfaces = manager
        return manager

    def show_plugins(picker: EmbeddedPlugins) -> None:
        from loushang.harnesstui.surface.view import ScreenSurfaceView

        if surfaces is None or surfaces.current is not None or app.composer.value:
            raise RuntimeError("The command target changed")
        surfaces.open(ScreenSurfaceView(
            title="Plugins", purpose="command", content=picker,
            footer="/plugins manage · Workspace plugins", presentation="bottom-exclusive",
            preferred_height=11,
        ))
        app.request_render()

    def present(rows: tuple[PluginComparison, ...], check: Callable[[], None]) -> None:
        from loushang.coding.interaction.plugin_browser import PluginBrowserContent

        host = surfaces
        if host is None or host.current is not None:
            raise RuntimeError("Another surface is active")

        def require_draft_target() -> None:
            check()
            if surfaces is not host or app.composer.value:
                raise RuntimeError("The command target changed")

        require_draft_target()
        host.open(PluginBrowserContent(rows, host, require_draft_target).view)
        app.request_render()

    return binding.bind_controls(
        app=app, stderr=stderr, verbose=verbose,
        build_controller=partial(
            build_coding_ui_controller, present_plugins=present, present_session_plugins=show_plugins,
        ), cwd=cwd,
        build_debug=lambda: bind_coding_screen_debug(
            current_session=binding.current_session,
            current_cwd=lambda: app.state.cwd,
            enable=observability_runtime.enable_session_debug,
            disable=observability_runtime.disable_session_debug,
        ),
        sdk_task_name="coding-sdk-warmup",
        record_sdk_failure=lambda event, error: _sdk_log.debug_event(
            "tui", event, exceptionType=type(error).__name__,
        ),
        build_surface=lambda status, goal_command, approval, approval_provider, model_changed: bind_surfaces(
            ScreenSurfaceManager(
                app=app, session=session, runtime=runtime,
                continuity_reference=continuity_reference, status_provider=status,
                goal_command=goal_command, on_approval=approval,
                approval_interaction_provider=approval_provider,
                on_model_changed=model_changed,
            )
        ),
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
    restart_plain: Callable[[object], None] | None = None,
):
    from loushang.coding.presentation.tui.plain import PlainCodingUiRenderer
    from loushang.coding.ui.plain_app import build_plain_coding_tui_app

    renderer = PlainCodingUiRenderer(stdout=stdout, stderr=stderr, verbose=verbose)
    return renderer, partial(
        build_plain_coding_tui_app, runtime=runtime, session=session, renderer=renderer,
        build_controller=partial(build_coding_ui_controller, restart_plain=restart_plain),
        stderr=stderr, verbose=verbose, enable_debug=observability_runtime.enable_session_debug,
        disable_debug=observability_runtime.disable_session_debug,
    )


def _trace(name: str, **data: Any) -> None:
    log.debug_event("tui", name, **data)
