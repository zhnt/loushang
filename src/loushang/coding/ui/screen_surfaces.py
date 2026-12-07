from __future__ import annotations

from collections.abc import Awaitable, Callable
from functools import partial
from typing import Any, cast

from loushang.coding.presentation.tui.model_selection import select_available_model
from loushang.coding.ui.screen_app import ScreenCodingTuiApp
from loushang.coding.ui.screen_input import CODING_CONVERSATION_INPUT_POLICY
from loushang.coding.ui.settings_page import build_coding_settings_page
from loushang.harness.continuity import StableContinuityReference
from loushang.harness.host.types import HostActionResult
from loushang.harness.session import SessionApprovalInteractionPort
from loushang.harnesstui.conversation.agent_application import (
    current_agent_runtime_session,
)
from loushang.harnesstui.conversation.agent_surfaces import (
    bind_agent_screen_session_usage,
    build_standard_agent_screen_surface_workflow_ports,
)
from loushang.harnesstui.conversation.info import bind_conversation_hotkeys
from loushang.harnesstui.selection.binding import (
    SessionModelSelectorSurfaceProfile,
    bind_reasoning_selection,
)
from loushang.harnesstui.status.provider import StatusProvider
from loushang.harnesstui.surface.view import ScreenSurfaceView
from loushang.harnesstui.surface.workflow import (
    STANDARD_SCREEN_SURFACE_WORKFLOW_COPY,
    ScreenSurfaceCommandCatalog,
    ScreenSurfaceWorkflow,
)

_CODING_MODEL_SELECTOR_PROFILE = SessionModelSelectorSurfaceProfile(
    subtitle=(
        "Choose a model for this session · legacy: loushang --model <provider:model>"
    ),
    presentation="bottom-exclusive",
)


def _matches_goal_control(text: str) -> bool:
    from loushang.coding.interaction.goal import is_goal_control

    return is_goal_control(text)


def _build_goal_control_surface(
    text: str, *,
    command: Callable[[str], Awaitable[object]],
    request_render: Callable[[], object],
) -> ScreenSurfaceView:
    from loushang.coding.interaction.goal import GoalControlSurface

    return GoalControlSurface(
        cast(Callable[[str], Awaitable[HostActionResult]], command), text, request_render,
    ).view(footer="Esc to close · original execution remains owned by the Session")


class ScreenSurfaceManager(ScreenSurfaceWorkflow):
    """Coding product adapter over the shared surface interaction host."""

    def __init__(
        self,
        *,
        app: ScreenCodingTuiApp,
        session: Any,
        runtime: Any | None = None,
        continuity_reference: StableContinuityReference | None = None,
        status_provider: StatusProvider,
        on_approval: Callable[[dict[str, Any]], Awaitable[bool | None]] | None = None,
        approval_interaction_provider: (
            Callable[[], SessionApprovalInteractionPort | None] | None
        ) = None,
        command_catalog: ScreenSurfaceCommandCatalog | None = None,
        on_model_changed: Callable[[], None] | None = None,
        goal_command: Callable[[str], Awaitable[object]] | None = None,
    ) -> None:
        self.session = session
        self.runtime = runtime
        self.status_provider = status_provider
        self._on_model_changed = on_model_changed
        self._usage_snapshot = bind_agent_screen_session_usage(app, self._current_session)
        build_reasoning, select_reasoning = bind_reasoning_selection(
            app, self._current_session
        )
        ports = build_standard_agent_screen_surface_workflow_ports(
            session,
            runtime=runtime,
            continuity_reference=continuity_reference,
            session_provider=self._current_session,
            approval_interaction_provider=approval_interaction_provider,
            select_model=lambda value: select_available_model(
                self._current_session(), query=value, on_model_changed=on_model_changed
            ),
            set_model_label=lambda label: setattr(app.state, "model_label", label),
            set_session_label=lambda label: setattr(app.state, "session_label", label),
            set_permission_profile_label=lambda label: setattr(
                app.state,
                "permission_profile",
                label,
            ),
            build_settings_content=self._build_settings_content,
            terminal_diagnostics=self._terminal_diagnostics,
            hotkeys=bind_conversation_hotkeys(
                self._current_session,
                policy=CODING_CONVERSATION_INPUT_POLICY,
                read_capabilities=lambda: self.coding_app.state.input_capabilities,
            ),
            request_render=app.request_render,
            on_approval=on_approval,
            command_catalog=command_catalog,
            model_selector_profile=_CODING_MODEL_SELECTOR_PROFILE,
            build_reasoning_selector=build_reasoning,
            select_reasoning_level=select_reasoning,
            is_running=lambda: app.state.running,
        )
        self.command_catalog = ports.command_catalog
        super().__init__(
            app=app,
            ports=ports,
            copy=STANDARD_SCREEN_SURFACE_WORKFLOW_COPY,
            local_surface_route=(
                (_matches_goal_control, partial(
                    _build_goal_control_surface,
                    command=goal_command,
                    request_render=app.request_render,
                ))
                if goal_command is not None else None
            ),
        )

    @property
    def coding_app(self) -> ScreenCodingTuiApp:
        app = self.app
        if not isinstance(app, ScreenCodingTuiApp):  # pragma: no cover - constructor
            raise TypeError("Coding surface manager requires ScreenCodingTuiApp")
        return app

    def _terminal_diagnostics(self) -> str:
        provider = self.coding_app.terminal_diagnostics_provider
        return (
            provider()
            if provider is not None
            else "Terminal diagnostics are not available outside an active TUI session."
        )

    def _current_session(self) -> object:
        if self.runtime is None:
            return self.session
        return current_agent_runtime_session(self.runtime, self.session)

    async def _build_settings_content(self) -> object:
        session = self._current_session()
        return await build_coding_settings_page(
            session=session,
            status_provider=self.status_provider,
            usage_provider=self._usage_snapshot,
            settings_manager=getattr(session, "settings_manager", None),
            statusline_preview=self.coding_app.statusline_preview_snapshot,
            on_model_changed=self._on_model_changed,
        )


__all__ = ["ScreenSurfaceManager"]
