"""Best-effort SDK preparation for the currently selected Coding model."""

from __future__ import annotations

from collections.abc import Callable

from loushang.foundation.observability import get_log
from loushang.harnesstui.conversation.agent_application import (
    _AgentScreenSdkPreparation,
)
from loushang.harnesstui.conversation.screen_app import ScreenConversationApp

_log = get_log(__name__).bind(component="CodingSdkWarmup")


class CodingSdkWarmup(_AgentScreenSdkPreparation):
    """Bind Coding's diagnostic identity to the shared screen SDK waiter."""

    _sdk_preparation_task_name = "coding-sdk-warmup"

    @classmethod
    def attach(
        cls, *, app: ScreenConversationApp, session_provider: Callable[[], object]
    ) -> CodingSdkWarmup:
        return super().attach(app=app, session_provider=session_provider)

    def _record_sdk_preparation_failure(self, event: str, error: Exception) -> None:
        _log.debug_event("tui", event, exceptionType=type(error).__name__)


__all__ = ["CodingSdkWarmup"]
