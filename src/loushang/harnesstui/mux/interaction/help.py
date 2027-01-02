"""Format local shortcuts and the current capability summary."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...conversation.input_policy import ConversationCapabilities


_HELP = """Enter sends a turn when idle, or steers when running; Alt+Enter queues a follow-up. Alt+Up edits queued input.
/jobs lists workspace commands. /jobs output ID shows recent output. /jobs stop ID stops only that command.
Shift+Enter inserts a newline. // sends text beginning with a literal slash.
Tab / Shift+Tab or Ctrl+B n/p selects another Session window.
Ctrl+B 1..9 selects a window. Each window retains its own local draft.
PageUp / PageDown scrolls history, or the open read-only details.
/plugins shows Session plugins. Use ↑↓ to select, Space to activate, Enter for details.
F1 or /help opens this help. Esc closes details without changing a draft.
Details and the picker consume ordinary keys; Ctrl+B remains a mux shortcut.
F2 or /question opens the first pending approval. Each new action needs its own review.
Ctrl+B q or /choice shows a user question when idle. Esc, then reply in the composer.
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


def help_page(foreground: bool, capabilities: ConversationCapabilities, submission_id: str | None) -> str:
    exit_help = (
        "/exit, /detach or Ctrl+B d ends this application; work does not continue in background."
        if foreground else
        "/detach or Ctrl+B d disconnects this terminal; accepted work continues."
    )
    management_help = (
        "--mux selects a named mux; this foreground application has no background management endpoint."
        if foreground else
        "Use lmux new -s NAME, lmux ls, lmux attach -t NAME, "
        "lmux close -t NAME and lmux stop --server NAME for management. "
        "lmux create --continue explicitly resumes an original create operation."
    )
    summary = "\n\nCurrent capabilities (presentation, not permission):\n" + "\n".join(
        f"{entry.operation}: {entry.availability} ({entry.reason})" for entry in capabilities.entries
    )
    if submission_id:
        summary = f"Submission ID {submission_id}\n" + summary
    return _HELP.format(exit_help=exit_help, management_help=management_help) + summary
