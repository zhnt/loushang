"""Product-neutral presentation of local conversation information."""

from __future__ import annotations

import inspect
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Generic, TypeVar

from loushang.harnesstui.conversation.input_policy import (
    CONVERSATION_FOLLOW_UP_ACTION,
    CONVERSATION_QUEUE_EDIT_LAST_ACTION,
    DEFAULT_CONVERSATION_INPUT_POLICY,
    ConversationInputCapabilities,
    ConversationInputPolicy,
    conversation_keybinding_manager,
)
from loushang.harnesstui.conversation.run_context import StableEmit
from loushang.tui import InfoPanel
from loushang.tui.keybindings import KeybindingConfig, KeybindingManager

InfoPanelPresenter = Callable[[InfoPanel], bool | Awaitable[bool]]
IntentT = TypeVar("IntentT")


@dataclass(frozen=True, slots=True)
class ConversationInfoPresenter:
    """Present local information inline or through an optional modal port."""

    emit: StableEmit
    render_status: Callable[[str], None]
    render_panel: Callable[[InfoPanel], None] | None = None
    present_panel: InfoPanelPresenter | None = None

    async def show(
        self,
        title: str,
        text: str,
        *,
        label: str,
        modal: bool = False,
    ) -> None:
        if modal and self.present_panel is not None:
            panel = InfoPanel.from_text(
                title=title,
                text=text,
                footer="Press Enter to continue.",
            )
            handled = self.present_panel(panel)
            if inspect.isawaitable(handled):
                handled = await handled
            if handled:
                return
        await self.emit(lambda: self._render(title, text), label=label)

    def _render(self, title: str, text: str) -> None:
        if self.render_panel is None:
            self.render_status(text)
            return
        self.render_panel(InfoPanel.from_text(title=title, text=text, footer=""))


@dataclass(frozen=True, slots=True)
class ConversationLocalActionResult:
    """Presentation-ready result of one Product-bound local action."""

    text: str | None = None
    exit_code: int | None = None


LocalActionHandler = Callable[
    [IntentT],
    Awaitable[ConversationLocalActionResult],
]


@dataclass(frozen=True, slots=True)
class ConversationLocalActionBinding(Generic[IntentT]):
    """Bind an intent type to a local action and optional information panel."""

    key: str
    intent_type: type[object]
    handle: LocalActionHandler[IntentT]
    title: str = ""
    label: str = ""
    modal: bool = False
    deferred: bool = False


class ConversationLocalActionRegistry(Generic[IntentT]):
    """Resolve and present declarative local Product actions."""

    def __init__(
        self,
        *,
        bindings: tuple[ConversationLocalActionBinding[IntentT], ...],
        presenter: ConversationInfoPresenter,
    ) -> None:
        self._bindings = bindings
        self._presenter = presenter
        self._by_key = {binding.key: binding for binding in bindings}
        if len(self._by_key) != len(bindings):
            raise ValueError("conversation local action keys must be unique")

    def immediate_action(self, intent: IntentT) -> str | None:
        return self._action(intent, deferred=False)

    def deferred_action(self, intent: IntentT) -> str | None:
        return self._action(intent, deferred=True)

    async def handle(
        self,
        _text_action: object,
        intent: IntentT,
        action: str | None,
    ) -> int | None:
        if action is None:
            return None
        binding = self._by_key.get(action)
        if binding is None or not isinstance(intent, binding.intent_type):
            return None
        result = await binding.handle(intent)
        if result.text is not None:
            await self._presenter.show(
                binding.title,
                result.text,
                label=binding.label,
                modal=binding.modal,
            )
        return result.exit_code

    def _action(self, intent: IntentT, *, deferred: bool) -> str | None:
        for binding in self._bindings:
            if binding.deferred is deferred and isinstance(intent, binding.intent_type):
                return binding.key
        return None


def bind_conversation_hotkeys(
    read_session: Callable[[], object],
    *,
    policy: ConversationInputPolicy = DEFAULT_CONVERSATION_INPUT_POLICY,
    read_capabilities: Callable[[], ConversationInputCapabilities] = ConversationInputCapabilities,
) -> Callable[[], str]:
    """Read the current Session settings and live input state when help is shown."""
    def current_hotkeys() -> str:
        settings = getattr(read_session(), "settings_manager", None)
        read_keybindings = getattr(settings, "get_keybindings", None)
        keybindings = read_keybindings() if callable(read_keybindings) else None
        return format_conversation_hotkeys(
            keybindings, policy=policy, capabilities=read_capabilities(),
        )

    return current_hotkeys


def format_conversation_hotkeys(
    keybindings: KeybindingManager | KeybindingConfig | None = None,
    *,
    policy: ConversationInputPolicy = DEFAULT_CONVERSATION_INPUT_POLICY,
    capabilities: ConversationInputCapabilities = ConversationInputCapabilities(),
) -> str:
    manager = conversation_keybinding_manager(keybindings)
    submit_key = _action_key(manager, "tui.input.submit")
    follow_up_key = _action_key(manager, CONVERSATION_FOLLOW_UP_ACTION)
    newline_key = _action_key(
        manager,
        "tui.input.newLine",
        preferred="ctrl+j",
    )
    cancel_keys = _action_keys(
        manager,
        "tui.select.cancel",
        separator="-",
    )
    edit_queue_key = _action_key(
        manager,
        CONVERSATION_QUEUE_EDIT_LAST_ACTION,
        separator="-",
    )
    primary_mode = policy.resolve_running_submit(capabilities)
    primary_description = {
        "steer": "steer current run",
        "follow_up": "queue follow-up",
        None: "input unavailable",
    }[primary_mode]
    follow_up_description = (
        "queue follow-up" if capabilities.follow_up else "follow-up unavailable"
    )
    return "\n".join(
        [
            "Hotkeys:",
            f"Idle {submit_key}: submit prompt",
            f"Running {submit_key}: {primary_description}",
            f"Running {follow_up_key}: {follow_up_description}",
            f"{newline_key}: insert newline",
            f"{cancel_keys}: abort running request",
            f"{edit_queue_key}: edit queued messages",
            "/quit or /exit: quit",
        ]
    )


def _action_key(
    manager: KeybindingManager,
    action: str,
    *,
    preferred: str | None = None,
    separator: str = "+",
) -> str:
    keys = manager.keys_for(action)
    if preferred is not None and preferred in keys:
        return _format_key(preferred, separator=separator)
    return _format_key(keys[0], separator=separator) if keys else "Unbound"


def _action_keys(
    manager: KeybindingManager,
    action: str,
    *,
    separator: str = "+",
) -> str:
    keys = manager.keys_for(action)
    return (
        "/".join(_format_key(key, separator=separator) for key in keys)
        if keys
        else "Unbound"
    )


def _format_key(key: str, *, separator: str = "+") -> str:
    names = {
        "escape": "Esc",
        "enter": "Enter",
        "up": "Up",
        "down": "Down",
        "left": "Left",
        "right": "Right",
    }
    modifiers = {
        "ctrl": "Ctrl",
        "shift": "Shift",
        "alt": "Alt",
        "super": "Super",
    }
    parts = key.split("+")
    if len(parts) == 1:
        return names.get(key, key.upper() if len(key) == 1 else key.title())
    return separator.join(
        [
            *(modifiers.get(part, part.title()) for part in parts[:-1]),
            names.get(
                parts[-1],
                parts[-1].upper() if len(parts[-1]) == 1 else parts[-1].title(),
            ),
        ]
    )


__all__ = [
    "ConversationInfoPresenter",
    "ConversationLocalActionBinding",
    "ConversationLocalActionRegistry",
    "ConversationLocalActionResult",
    "InfoPanelPresenter",
    "LocalActionHandler",
    "bind_conversation_hotkeys",
    "format_conversation_hotkeys",
]
