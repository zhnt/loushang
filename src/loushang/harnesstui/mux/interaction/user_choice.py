"""A read-only view of a Session question. Answers use the ordinary composer."""

from __future__ import annotations

from typing import TYPE_CHECKING

from loushang.appserver.protocol import (
    AppErrorCodeV1,
    AppServiceError,
    UserChoicePromptV1,
)

if TYPE_CHECKING:
    from ..shell import HostedMuxShellV1


def _details(prompt: UserChoicePromptV1) -> str:
    lines = [prompt.question, ""]
    for option in prompt.options:
        lines.append(f"[{option.id}] {option.label}")
        if option.description:
            lines.append(f"  {option.description}")
    lines.extend(("", "Esc to return. Type your answer as a normal message."))
    return "\n".join(lines)


class UserChoiceReader:
    def __init__(self) -> None:
        self._pending = False

    def open(self, shell: HostedMuxShellV1) -> None:
        if self._pending or shell.screen.details_visible:
            return
        control, window, current = shell.view_target()
        if window.running or window.pending_interaction_id is not None:
            shell.notice = "View the question after the turn finishes."
            return
        identity, cursor, revision = window.identity, window.last_cursor, shell.input_revision

        def valid() -> bool:
            return (
                current() and not shell.exit_requested and not window.running
                and shell.state.attachment_id == control.attachment_id
                and shell.state.controller_generation == control.controller_generation
                and window.member_id == control.member_id and window.identity == identity
                and window.last_cursor == cursor and window.pending_interaction_id is None
            )

        def available() -> bool:
            return valid() and shell.input_revision == revision and not shell.screen.details_visible

        async def read() -> None:
            try:
                if not available():
                    return
                value = await shell._client.snapshot_session(control)
                if not available():
                    return
                if value.identity != identity or value.cursor != cursor or value.running:
                    shell.notice = "Session changed. Check again when idle."
                    return
                window.has_user_choice = value.user_choice is not None
                if value.user_choice is None:
                    shell.notice = "No pending user choice."
                    return
                shell.screen.show_user_choice(_details(value.user_choice), valid)
            except AppServiceError as error:
                if available():
                    if error.code in {
                        AppErrorCodeV1.ATTACHMENT_LAGGED, AppErrorCodeV1.STALE_ATTACHMENT,
                        AppErrorCodeV1.SNAPSHOT_REQUIRED,
                    }:
                        shell.state.snapshot_required = True
                    shell._failed(error)
            except Exception:
                if available():
                    shell.notice = "User choice unavailable."
            finally:
                self._pending = False

        shell._actions.submit(read)
        self._pending = True
