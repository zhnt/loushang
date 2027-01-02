"""Hosted presentation through the existing shared conversation and TUI editor."""

from __future__ import annotations

import json
import unicodedata
from collections.abc import Callable, Mapping
from dataclasses import replace
from typing import TYPE_CHECKING

from loushang.tui import Composer
from loushang.tui.cell_width import strip_control_sequences, truncate_to_width
from loushang.tui.core import RenderConstraints, RenderLine, RenderResult
from loushang.tui.input import InputEvent
from loushang.tui.theme import ThemeResolver
from loushang.tui.ui_parts.text_pager import TextPager

from ..conversation.screen_app import ScreenConversationApp
from ..conversation.screen_frame import ScreenFrameCopy, ScreenFramePresentation
from ..conversation.screen_state import ScreenConversationState
from ..selection.model import ModelSelectorSurface
from ..selection.plugins import SessionPluginPicker, plugin_picker
from ..status.line import StatusLineSettings
from .projection import project_active_conversation

if TYPE_CHECKING:
    from .shell import HostedMuxShellV1

_HELP = """Enter sends a turn when idle, or steers when running; Alt+Enter queues a follow-up. Alt+Up edits queued input.
/jobs lists workspace commands. /jobs output ID shows recent output. /jobs stop ID stops only that command.
Shift+Enter inserts a newline. // sends text beginning with a literal slash.
Tab / Shift+Tab or Ctrl+B n/p selects another Session window.
Ctrl+B 1..9 selects a window. Each window retains its own local draft.
PageUp / PageDown scrolls history, or the open read-only details.
/plugins shows Session plugins. Use ↑↓ to select, Space to activate, Enter for details.
F1 or /help opens this help. Esc closes details without changing a draft.
Details and the picker consume ordinary keys; Ctrl+B remains a mux shortcut.
F2 or /question opens the current approval details.
/commands lists Session commands. /command-result ID retrieves a known submission.
F3 or /sessions [cwd|user_home|global] discovers saved Sessions.
In the picker: Tab scope, arrows select, n next page, r refresh, Enter resume.
global means admitted user_home, not a union or filesystem-wide search.
/approve requires all current details to have been presented, then an explicit command.
/deny rejects the current approval without requiring a review.
/interrupt or Ctrl+C interrupts the selected Session.
/steer <text> sends steering; /followup <text> sends a follow-up.
/new cwd|user_home [title] creates a scoped Session in this mux.
/new-with cwd|user_home SET [title] requests a Product composition set.
/resume <scope> <continuity> <session> opens an explicit saved identity.
/refresh checks the latest state without resending anything.
When out of sync, press F5 in the editor to refresh and keep a matching Session draft.
/close --yes closes this member and its execution, not the application.
{exit_help}
Ctrl+D with an empty editor or terminal EOF also exits. Image paste is unavailable.
{management_help}
Application restart restores history and membership, not in-flight execution.
"""


def safe_text(text: str) -> str:
    return "".join(
        char
        for char in strip_control_sequences(text)
        if char in "\n\t" or unicodedata.category(char) != "Cc"
    )


class _HostedFramePresentation(ScreenFramePresentation):
    def working_line(
        self, state: ScreenConversationState, *, elapsed_seconds: float
    ) -> None:
        # v1 does not carry a remote start timestamp. The footer/status render
        # authoritative running state without inventing an elapsed duration.
        return None


class HostedMuxScreenV1(ScreenConversationApp):
    def __init__(self, shell: HostedMuxShellV1, *, transcript_theme: ThemeResolver | None = None) -> None:
        self.shell = shell
        self._view_key: object = None
        self._view_revision = 0
        self._detail: TextPager | None = None
        self._choice_picker: ModelSelectorSurface | SessionPluginPicker | None = None
        self._select_choice: Callable[[str], None] | None = None
        self._detail_key: tuple[object, ...] | None = None
        self._reviewed_key: tuple[object, ...] | None = None
        self._help_capabilities: object = None
        super().__init__(
            model_label="Hosted",
            cwd="",
            branch=None,
            session_label=None,
            composer=Composer(max_undo_depth=16),
            transcript_theme=transcript_theme,
        )

    def _create_frame_presentation(self) -> ScreenFramePresentation:
        return _HostedFramePresentation(
            ScreenFrameCopy("Working", "Steer", "", "Follow-up", "")
        )

    def bind_editor(self, composer: Composer) -> None:
        self.composer = composer
        # The shared frame retains its editor between renders, including after
        # terminal restore. Rebind it now so pruning/close releases old history.
        self._bottom_frame_component.composer = composer

    def _approval_key(self) -> tuple[object, ...] | None:
        mux, window = self.shell.state, self.shell.state.active_window
        if mux.snapshot_required or window is None:
            return None
        if not (window.pending_interaction_id and window.pending_interaction_text):
            return None
        return (
            mux.attachment_id, mux.controller_generation, window.member_id, window.session_id,
            window.pending_interaction_id,
            window.pending_interaction_text,
        )

    def show_help(self) -> None:
        exit_help = (
            "/exit, /detach or Ctrl+B d ends this application; work does not continue in background."
            if self.shell.exit_ends_application else
            "/detach or Ctrl+B d disconnects this terminal; accepted work continues."
        )
        management_help = (
            "--mux selects a named mux; this foreground application has no background management endpoint."
            if self.shell.exit_ends_application else
            "Use lmux new -s NAME, lmux ls, lmux attach -t NAME, "
            "lmux close -t NAME and lmux stop --server NAME for management. "
            "lmux create --continue explicitly resumes an original create operation."
        )
        capabilities = self.shell.current_capabilities()
        summary = "\n\nCurrent capabilities (presentation, not permission):\n" + "\n".join(
            f"{entry.operation}: {entry.availability} ({entry.reason})" for entry in capabilities.entries
        )
        window = self.shell.state.active_window
        if window and window.submission_id:
            summary = f"Submission ID {window.submission_id}\n" + summary
        self._help_capabilities = capabilities
        self._detail, self._detail_key = TextPager("Hosted help", _HELP.format(exit_help=exit_help, management_help=management_help) + summary), None

    def show_command_details(self, title: str, body: str) -> None:
        self.dismiss_details()
        self._detail = TextPager(safe_text(title), safe_text(body))

    def show_command_result(self, title: str, data: Mapping[str, object]) -> None:
        if title == "Session command" and data.get("command") == "plugins":
            message = data.get("message")
            if isinstance(message, str):
                self.show_command_details("Session plugins", message + "\n/plugins status · Full details")
                return
        self.show_command_details(title, json.dumps(data, indent=2, ensure_ascii=False))

    def show_plugins(self, data: Mapping[str, object], select: Callable[[str], None]) -> bool:
        picker = plugin_picker(data)
        if picker is None:
            return False
        self.dismiss_details()
        self._choice_picker, self._select_choice = picker, select
        return True

    @property
    def _model_picker(self) -> ModelSelectorSurface | None:
        """Expose only the model selection surface to model-specific callers."""
        return self._choice_picker if isinstance(self._choice_picker, ModelSelectorSurface) else None

    def show_model_picker(self, picker: ModelSelectorSurface, select: Callable[[str], None]) -> None:
        self.dismiss_details()
        self._choice_picker, self._select_choice = picker, select
        picker.focus()

    def show_approval(self) -> None:
        self._help_capabilities = None
        key = self._approval_key()
        if key is None:
            raise ValueError("no current approval details")
        self._detail = TextPager(
            "Approval details — Esc back, then /approve or /deny", str(key[-1])
        )
        self._detail_key = key

    def approval_presented(self) -> bool:
        self._sync_details()
        key = self._approval_key()
        return key is not None and key == self._reviewed_key

    def dismiss_details(self) -> None:
        self._help_capabilities = None
        self._detail, self._detail_key = None, None
        self._choice_picker, self._select_choice = None, None
        # The detail surface replaced the conversation frame. Rebuild that
        # frame even when its underlying transcript cursor did not change.
        self._view_key = None

    def invalidate_binding(self) -> None:
        """Explicit rebind/refresh revokes presentation, unlike ordinary Esc."""
        self.dismiss_details()
        self._reviewed_key = None

    def _sync_details(self) -> None:
        if self._reviewed_key is not None and self._reviewed_key != self._approval_key():
            self._reviewed_key = None
        if self._detail_key is not None and self._detail_key != self._approval_key():
            self._detail = TextPager(
                "Approval expired",
                "Authority or pending action changed. Press Esc to return; inspect the current action again.",
            )
            self._detail_key = self._reviewed_key = None

    def handle_details(self, event: InputEvent) -> bool:
        self._sync_details()
        if self._choice_picker is not None:
            if event.kind == "key" and event.key in {"esc", "escape"}:
                self.dismiss_details()
            elif (intent := self._choice_picker.handle_input(event)) is not None and intent.kind == "select":
                select = self._select_choice
                self.dismiss_details()
                if select is not None:
                    select(intent.text)
            return True
        if self._detail is None:
            return False
        if event.kind == "key" and event.key in {"esc", "escape"}:
            self.dismiss_details()
        else:
            self._detail.handle_input(event)
        return True

    def render(self, constraints: RenderConstraints) -> RenderResult:
        mux = self.shell.state
        capabilities = self.shell.current_capabilities()
        self.shell.refresh_capability_completions()
        if self._help_capabilities is not None and self._help_capabilities != capabilities:
            self.show_help()
        window = mux.active_window
        key = (
            mux.attachment_id, mux.snapshot_required,
            self.shell.notice, (window.submission_id, window.lookup_status) if window else None,
            mux.active_index,
            self._approval_key(),
            None
            if window is None
            else (window.last_cursor, window.scroll_anchor, window.title, window.model_label, window.request_presentation),
        )
        if key != self._view_key:
            self._view_key = key
            self._view_revision += 1
            # Sanitize the terminal copy, never the authoritative transcript.
            windows = mux.windows.copy()
            if window is not None:
                records = window.records if window.scroll_anchor is None else window.records[:window.scroll_anchor]
                windows[mux.active_index] = replace(
                    window,
                    title=safe_text(window.title),
                    records=[replace(record, text=safe_text(record.text)) for record in records],
                    assistant_draft=safe_text(window.assistant_draft) if window.scroll_anchor is None else "",
                )
            self.state = project_active_conversation(replace(mux, windows=windows))
            self.state.records_revision = self._view_revision
            self.state.model_label = safe_text(window.model_label) if window and window.model_label else "Hosted"
            self.state.permission_profile = None
            self.state.statusline_settings = StatusLineSettings(
                workspace=False, branch=False, permissions=False, runtime=not mux.snapshot_required,
            )
            if self._approval_key() is not None:
                # Show the current approval in place of the older delivery receipt.
                self.state.request_presentation = None
                self.state.status_message = "Approval pending: F2 details; /approve /deny"
            else:
                notice = self.shell.notice
                if window and not mux.snapshot_required and notice.startswith("cwd / user_home"):
                    if window.joined_running:
                        notice = "running; earlier partial output is not in the v1 snapshot"
                    elif window.submission_id:
                        prefix = "/command-result" if self.shell._session_commands.client else "Submission ID"
                        notice = f"{prefix} {window.submission_id}"
                if window and window.lookup_status and not mux.snapshot_required:
                    notice = window.lookup_status
                self.state.status_message = safe_text(notice)
        # Eligibility can change without a transcript/cache-key change.
        self.state.capabilities = capabilities
        tabs = " ".join(
            f"{'*' if index == mux.active_index else ''}{index + 1}"
            f"{'!' if item.pending_interaction_id else '+' if item.unread else '~' if item.running else ''}"
            for index, item in enumerate(mux.windows)
        )
        footer = f"{safe_text(mux.mux_name)} | {tabs or '/resume'}"
        if mux.snapshot_required:
            if self.shell._membership_pending:
                footer = "Refreshing…"
            else:
                modal = self.shell.picker.visible or self._detail is not None or self._choice_picker is not None
                footer = ("Esc then " if modal else "") + "F5 refresh | /refresh"
            footer += f" | {safe_text(mux.mux_name)} | snapshot_required"
        elif summary := self.shell._session_commands.job_summary():
            footer += " | " + summary
        footer += " | /help " + ("/exit ends app" if self.shell.exit_ends_application else "/detach")
        row = RenderLine(truncate_to_width(footer, max_width=max(1, constraints.width - 1)))
        if constraints.max_height == 1:
            return RenderResult.from_lines((row,), constraints=constraints)
        inner = replace(
            constraints,
            max_height=constraints.max_height - 1,
            visible_height=max(1, (constraints.visible_height or constraints.max_height) - 1),
        )
        self._sync_details()
        if self.shell.picker.visible:
            rendered = self.shell.picker.render(inner)
        elif self._choice_picker is not None:
            rendered = self._choice_picker.render(inner)
        elif self._detail is not None:
            rendered = self._detail.render(inner)
        else:
            rendered = super().render(inner)
        if self._detail_key is not None and self._detail is not None and self._detail.fully_presented:
            self._reviewed_key = self._detail_key
        return RenderResult.from_lines((*rendered.lines, row), constraints=constraints, cursor=rendered.cursor)
