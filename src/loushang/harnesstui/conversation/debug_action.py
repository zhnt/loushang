"""Product-neutral sequencing and presentation for terminal debug actions."""

from __future__ import annotations

import traceback
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from functools import partial
from typing import TYPE_CHECKING, Generic, TypeVar

from loushang.harness.host.types import HostActionResult
from loushang.harnesstui.conversation.intents import ConversationIntent, DebugIntent
from loushang.harnesstui.conversation.run_context import StableEmit

if TYPE_CHECKING:
    from loushang.harnesstui.conversation.action_presentation import (
        ConversationActionResultPort,
    )

EnableResultT = TypeVar("EnableResultT")
DebugScopes = tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ScreenDebugActions(Generic[EnableResultT]):
    """Effects and status presentation for a screen's debug command."""

    enable: Callable[[DebugScopes], EnableResultT]
    disable: Callable[[], None]
    enabled_status: Callable[[EnableResultT, DebugScopes], str]
    on_error: Callable[[Exception, str], object]
    disabled_status: str = "Debug logging disabled."


@dataclass(frozen=True, slots=True)
class DebugActionCopy(Generic[EnableResultT]):
    """Product-owned status copy and stable-write labels."""

    enabled_status: Callable[[EnableResultT, DebugScopes], str]
    disabled_status: str
    enabled_emit_label: str
    disabled_emit_label: str


@dataclass(frozen=True, slots=True)
class DebugActionPorts(Generic[EnableResultT]):
    """Product effects used by the shared debug action sequence."""

    enable: Callable[[DebugScopes], EnableResultT]
    disable: Callable[[], None]
    on_enabled: Callable[[EnableResultT, DebugScopes], None]
    on_disabled: Callable[[], None]
    emit: StableEmit
    render_status: Callable[[str], None]


@dataclass(frozen=True, slots=True)
class DebugActionHandler(Generic[EnableResultT]):
    """Run enable/disable effects, callbacks, and one stable status write."""

    copy: DebugActionCopy[EnableResultT]
    ports: DebugActionPorts[EnableResultT]

    async def handle(self, *, enabled: bool, scopes: DebugScopes) -> None:
        status = _apply_debug_action(
            enabled=enabled,
            scopes=scopes,
            enable=self.ports.enable,
            disable=self.ports.disable,
            enabled_status=self.copy.enabled_status,
            disabled_status=self.copy.disabled_status,
            on_enabled=self.ports.on_enabled,
            on_disabled=self.ports.on_disabled,
        )
        await self.ports.emit(
            lambda: self.ports.render_status(status()),
            label=self.copy.enabled_emit_label if enabled else self.copy.disabled_emit_label,
        )


def _apply_debug_action(
    *,
    enabled: bool,
    scopes: DebugScopes,
    enable: Callable[[DebugScopes], EnableResultT],
    disable: Callable[[], None],
    enabled_status: Callable[[EnableResultT, DebugScopes], str],
    disabled_status: str,
    on_enabled: Callable[[EnableResultT, DebugScopes], None] | None = None,
    on_disabled: Callable[[], None] | None = None,
) -> Callable[[], str]:
    """Apply one debug change and defer formatting until its host writes status."""
    if not enabled:
        disable()
        if on_disabled is not None:
            on_disabled()
        return lambda: disabled_status
    result = enable(scopes)
    if on_enabled is not None:
        on_enabled(result, scopes)
    return partial(enabled_status, result, scopes)


def bind_screen_debug_action(
    dispatch: Callable[[ConversationIntent], Awaitable[ConversationActionResultPort]],
    *,
    actions: ScreenDebugActions[EnableResultT],
    verbose: bool,
) -> Callable[[ConversationIntent], Awaitable[ConversationActionResultPort]]:
    """Route screen debug through the same effect as the plain terminal."""
    async def handle(intent: ConversationIntent) -> ConversationActionResultPort:
        if not isinstance(intent, DebugIntent):
            return await dispatch(intent)
        try:
            status = _apply_debug_action(
                enabled=intent.enabled,
                scopes=intent.scopes,
                enable=actions.enable,
                disable=actions.disable,
                enabled_status=actions.enabled_status,
                disabled_status=actions.disabled_status,
            )
            return HostActionResult(status_message=status())
        except Exception as error:
            message = str(error) or error.__class__.__name__
            actions.on_error(error, message)
            return HostActionResult(
                error_message=message,
                traceback_text=traceback.format_exc() if verbose else None,
            )

    return handle


__all__ = [
    "DebugActionCopy",
    "DebugActionHandler",
    "DebugActionPorts",
    "DebugScopes",
    "ScreenDebugActions",
    "bind_screen_debug_action",
]
