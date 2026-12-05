from __future__ import annotations

from loushang.coding.ui.screen_input import CODING_CONVERSATION_INPUT_POLICY
from loushang.harnesstui.conversation.info import format_conversation_hotkeys
from loushang.harnesstui.conversation.input_policy import (
    ConversationInputCapabilities,
    ConversationInputPolicy,
)
from loushang.tui.keybindings import KeybindingConfig, KeybindingManager


def format_hotkeys(
    keybindings: KeybindingManager | KeybindingConfig | None = None,
    *,
    policy: ConversationInputPolicy = CODING_CONVERSATION_INPUT_POLICY,
    capabilities: ConversationInputCapabilities = ConversationInputCapabilities(),
) -> str:
    return format_conversation_hotkeys(keybindings, policy=policy, capabilities=capabilities)


__all__ = ["format_hotkeys"]
