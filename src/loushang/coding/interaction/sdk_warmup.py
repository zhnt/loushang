"""Best-effort SDK preparation for the currently selected Coding model."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from loushang.ai.sdk_import import builtin_sdk_for_model, load_sdk_symbols
from loushang.ai.sdk_import import is_sdk_loaded as _sdk_loaded
from loushang.foundation.observability import get_log
from loushang.harnesstui.conversation.application_host import _ScreenSdkPreparation
from loushang.harnesstui.conversation.screen_app import ScreenConversationApp

_log = get_log(__name__).bind(component="CodingSdkWarmup")


def _current_builtin_sdk(session: object) -> tuple[str, str] | None:
    model = getattr(getattr(session, "agent", None), "model", None)
    return builtin_sdk_for_model(model)


class CodingSdkWarmup(_ScreenSdkPreparation):
    """Own one visible preparation task for a live Coding screen."""

    _sdk_preparation_task_name = "coding-sdk-warmup"
    _selection_failure_event = "sdk_warmup.selection_failed"
    _load_failure_event = "sdk_warmup.failed"

    def __init__(
        self,
        *,
        app: ScreenConversationApp,
        session_provider: Callable[[], object],
    ) -> None:
        super().__init__(app=app)
        self.session_provider = session_provider

    @classmethod
    def attach(
        cls, *, app: ScreenConversationApp, session_provider: Callable[[], object]
    ) -> CodingSdkWarmup:
        warmup = cls(app=app, session_provider=session_provider)
        app.on_session_ready = warmup.after_ready
        return warmup

    def _select_sdk_preparation(self) -> tuple[str, str] | None:
        return _current_builtin_sdk(self.session_provider())

    def _sdk_preparation_loaded(self, package: str) -> bool:
        return _sdk_loaded(package)

    def _load_sdk_preparation(self, api: str) -> Awaitable[object]:
        return load_sdk_symbols(api)

    def _record_sdk_preparation_failure(self, event: str, error: Exception) -> None:
        _log.debug_event("tui", event, exceptionType=type(error).__name__)


__all__ = ["CodingSdkWarmup"]
