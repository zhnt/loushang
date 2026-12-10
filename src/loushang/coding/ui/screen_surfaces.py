from __future__ import annotations

from collections.abc import Awaitable, Callable
from functools import partial
from typing import Any, cast

from loushang.coding.interaction.settings_profile import (
    CODING_SETTING_BINDINGS,
    CODING_SETTING_COPY,
)
from loushang.coding.ui.screen_app import ScreenCodingTuiApp
from loushang.coding.ui.screen_input import CODING_CONVERSATION_INPUT_POLICY
from loushang.harness.continuity import StableContinuityReference
from loushang.harness.host.types import HostActionResult
from loushang.harness.session import SessionApprovalInteractionPort
from loushang.harnesstui.conversation.agent_surfaces import (
    AgentScreenSurfaceWorkflow,
)
from loushang.harnesstui.selection.binding import (
    SessionModelSelectorSurfaceProfile,
)
from loushang.harnesstui.selection.binding import (
    select_session_model_preference as select_available_model,
)
from loushang.harnesstui.settings.workflow import SettingsPageView
from loushang.harnesstui.status.provider import StatusProvider
from loushang.harnesstui.surface.view import ScreenSurfaceView
from loushang.harnesstui.surface.workflow import (
    ScreenSurfaceCommandCatalog,
)

build_coding_settings_page = partial(
    SettingsPageView.for_session, bindings=CODING_SETTING_BINDINGS, copy=CODING_SETTING_COPY,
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


class ScreenSurfaceManager(AgentScreenSurfaceWorkflow):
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
        self.status_provider = status_provider
        self._on_model_changed = on_model_changed
        super().__init__(
            app=app,
            session=session,
            runtime=runtime,
            continuity_reference=continuity_reference,
            approval_interaction_provider=approval_interaction_provider,
            select_model=lambda current, value: select_available_model(
                current, query=value, on_model_changed=on_model_changed,
            ),
            build_settings_content=self._build_settings_content,
            input_policy=CODING_CONVERSATION_INPUT_POLICY,
            on_approval=on_approval,
            command_catalog=command_catalog,
            model_selector_profile=_CODING_MODEL_SELECTOR_PROFILE,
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
