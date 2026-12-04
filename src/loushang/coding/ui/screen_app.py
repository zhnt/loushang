from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import ClassVar

from loushang.harness.tools.output_preview import (
    drop_tool_timing_tail_line as drop_tool_timing_tail_line,
)
from loushang.harness.tools.output_preview import (
    prefers_tail_tool_output as prefers_tail_tool_output,
)
from loushang.harnesstui.conversation.screen_frame import ScreenFrameCopy
from loushang.harnesstui.conversation.screen_state import ScreenConversationState
from loushang.harnesstui.conversation.theme import (
    terminal_transcript_theme as _terminal_transcript_theme,
)
from loushang.harnesstui.conversation.transcript_display import (
    TranscriptDisplayProjectionProfile,
    WrappedToolPreview,
)
from loushang.harnesstui.conversation.transcript_display import (
    _preview_wrapped_rows as _preview_wrapped_rows,
)
from loushang.harnesstui.conversation.transcript_display import (
    compact_absolute_display_paths as compact_absolute_display_paths,
)
from loushang.harnesstui.conversation.transcript_presentation import (
    ConversationTranscriptCopy,
    ConversationTranscriptPresentationProfile,
    ProfiledScreenConversationApp,
    ScreenConversationPresentationProfile,
)
from loushang.harnesstui.conversation.transcript_style import (
    apply_transcript_style as apply_coding_transcript_style,
)
from loushang.tui import Composer, LoushangWelcomePanel, loushang_welcome_theme
from loushang.tui.cell_width import (
    TAB_WIDTH as TAB_WIDTH,
)
from loushang.tui.cell_width import (
    strip_control_sequences as strip_control_sequences,
)
from loushang.tui.cell_width import (
    truncate_to_width as truncate_to_width,
)
from loushang.tui.cell_width import (
    wrap_cells as wrap_cells,
)
from loushang.tui.theme import ThemeResolver
from loushang.tui.transcript import ToolExecutionRecord as ToolExecutionRecord
from loushang.tui.ui_parts.transcript import DEFAULT_STABLE_TRANSCRIPT_CACHE_ENTRY_LIMIT

DEFAULT_ACTIVE_TRANSCRIPT_LINE_BUDGET = 320
DEFAULT_STABLE_RENDER_CACHE_ENTRY_LIMIT = DEFAULT_STABLE_TRANSCRIPT_CACHE_ENTRY_LIMIT
DEFAULT_TOOL_PREVIEW_SCREEN_ROWS = 7
_TOOL_PREVIEW_HINT = "ctrl + t to view transcript"

_CODING_SCREEN_FRAME_COPY = ScreenFrameCopy(
    working_label="Working",
    steer_label="Messages to be submitted after next tool call",
    steer_hint="press esc to interrupt and send immediately",
    followup_label="Queued follow-up inputs",
    followup_hint="alt + ↑ edit last queued message",
)


def _coding_compaction_summary(summary: str) -> str:
    return f"Compacted summary:\n\n{summary.strip()}"


_TOOL_PREVIEW = WrappedToolPreview(
    max_rows=DEFAULT_TOOL_PREVIEW_SCREEN_ROWS,
    command_inset=7,  # Four-cell rail, shell prompt, and terminal autowrap safety.
    output_inset=5,  # Four-cell rail and terminal autowrap safety.
    omission_marker=lambda hidden: f"… +{hidden} lines ({_TOOL_PREVIEW_HINT})",
    compact_marker=lambda rows: f"ctrl+t · +{rows}",
)
_project_coding_tool_name = _TOOL_PREVIEW.project_name
_project_coding_tool_command = _TOOL_PREVIEW.project_command
_project_coding_tool_output = _TOOL_PREVIEW.project_output


def _collapse_coding_tool_preview(
    text: str, *, width: int, max_rows: int, tail: bool,
) -> str:
    return _TOOL_PREVIEW.collapse(text, width=width, max_rows=max_rows, tail=tail)


def _coding_welcome_panel(
    state: ScreenConversationState,
    *,
    theme: ThemeResolver | None,
) -> LoushangWelcomePanel:
    return LoushangWelcomePanel(
        directory=state.cwd,
        session=state.session_label or "",
        model=state.model_label or "",
        theme=theme,
    )


_CODING_TRANSCRIPT_DISPLAY_PROJECTION = TranscriptDisplayProjectionProfile[str](
    project_tool_name=_project_coding_tool_name,
    project_tool_output=_project_coding_tool_output,
    suppress_duplicate_tool_command=True,
    tool_record_width_inset=2,
    project_tool_command=_project_coding_tool_command,
)

_CODING_TRANSCRIPT_PRESENTATION_PROFILE = ConversationTranscriptPresentationProfile[
    str
](
    copy=ConversationTranscriptCopy(
        user_prompt_prefix="› ",
        assistant_prefix="• ",
        error_prefix="■ Error: ",
        context_compaction_prefix="• ",
        tool_success_prefix="• Ran ",
        tool_error_prefix="■ Ran ",
        worked_divider="─",
        tool_command_prefix="  │ ",
        tool_first_output_prefix="  └ ",
        tool_continuation_prefix="    ",
    ),
    project_record=_CODING_TRANSCRIPT_DISPLAY_PROJECTION.project_record,
    record_render_width=_CODING_TRANSCRIPT_DISPLAY_PROJECTION.record_render_width,
    style_line=apply_coding_transcript_style,
)

_CODING_SCREEN_PRESENTATION_PROFILE = ScreenConversationPresentationProfile[str](
    transcript=_CODING_TRANSCRIPT_PRESENTATION_PROFILE,
    transcript_context=lambda state: state.cwd,
    frame_copy=_CODING_SCREEN_FRAME_COPY,
    welcome_panel=_coding_welcome_panel,
)


@dataclass(slots=True)
class ScreenCodingTuiApp(ProfiledScreenConversationApp):
    """Coding product binding over the shared profiled conversation screen."""

    screen_presentation_profile: ClassVar[
        ScreenConversationPresentationProfile[str]
    ] = _CODING_SCREEN_PRESENTATION_PROFILE
    composer: Composer = field(
        default_factory=lambda: Composer(prompt="› ", continuation_prompt="  ")
    )
    transcript_theme: ThemeResolver = field(default_factory=_terminal_transcript_theme)
    welcome_theme: ThemeResolver | None = field(default_factory=loushang_welcome_theme)
    active_transcript_line_budget: int = DEFAULT_ACTIVE_TRANSCRIPT_LINE_BUDGET
    compaction_summary_formatter: Callable[[str], str] = field(
        default=_coding_compaction_summary,
        repr=False,
    )


__all__ = ["ScreenCodingTuiApp"]
