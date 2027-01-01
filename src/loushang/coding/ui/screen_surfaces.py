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
from loushang.harnesstui.status.provider import StatusProvider
from loushang.harnesstui.surface.view import ScreenSurfaceView
from loushang.harnesstui.surface.workflow import (
    ScreenSurfaceCommandCatalog,
)
from loushang.tui import InputIntent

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
        super().__init__(
            app=app,
            session=session,
            runtime=runtime,
            continuity_reference=continuity_reference,
            approval_interaction_provider=approval_interaction_provider,
            status_provider=status_provider,
            settings_bindings=CODING_SETTING_BINDINGS,
            settings_copy=CODING_SETTING_COPY,
            on_model_changed=on_model_changed,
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

    async def handle_surface_intent(self, intent: InputIntent[str]) -> int | None:
        if intent.kind == "select" and isinstance(self.current, ScreenSurfaceView):
            from loushang.coding.interaction.session_plugins import EmbeddedPlugins

            picker = self.current.content
            if isinstance(picker, EmbeddedPlugins):
                await picker.activate(intent.text)
                self.app.request_render()
                return None
        return await super().handle_surface_intent(intent)


__all__ = ["ScreenSurfaceManager"]
