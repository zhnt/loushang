from __future__ import annotations

from dataclasses import dataclass, field

from loushang.harnesstui.conversation.agent_binding import (
    agent_tool_block_to_record,
)
from loushang.harnesstui.plain.renderer import (
    PlainConversationGlyphs,
    PlainConversationProfile,
    PlainConversationRenderer,
)
from loushang.tui.render import MarkdownBlock as MarkdownBlock

_INTERRUPTION_MESSAGE = (
    "Conversation interrupted - tell the model what to do differently. "
    "Something went wrong? Hit `/feedback` to report the issue."
)


_GLYPHS = PlainConversationGlyphs(
    user_prompt="› ",
    assistant="• ",
    item="• ",
    error="■ Error: ",
    interruption="■ ",
    rule="─",
)

_CODING_PLAIN_CONVERSATION_PROFILE = PlainConversationProfile(
    title="Loushang TUI",
    interruption_message=_INTERRUPTION_MESSAGE,
    glyphs=_GLYPHS,
    line_mapper=_GLYPHS.transcript_line,
    tool_block_projector=agent_tool_block_to_record,
)


@dataclass
class PlainCodingUiRenderer(PlainConversationRenderer):
    """Coding presentation profile over the shared plain renderer."""

    profile: PlainConversationProfile = field(
        default=_CODING_PLAIN_CONVERSATION_PROFILE,
        init=False,
        repr=False,
    )

__all__ = ["PlainCodingUiRenderer"]
