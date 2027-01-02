"""Route explicit Hosted commands to the existing operation owners."""

from __future__ import annotations

import shlex
from secrets import token_hex
from typing import TYPE_CHECKING

from loushang.appserver.protocol import (
    MuxMemberCloseV1,
    SessionOpenSpecV1,
    SessionScopeV1,
)

from .._session_commands import MODEL_COMMANDS, command_name
from .approvals import decide

if TYPE_CHECKING:
    from ..model import HostedMuxState
    from ..shell import HostedMuxShellV1


LOCAL_COMMANDS = (
    "help", "question", "choice", "refresh", "sessions", "resume", "new", "new-with", "close",
    "steer", "followup", "approve", "deny", "interrupt", "detach", "exit",
    "commands", "command-result",
    *MODEL_COMMANDS,
)


def dispatch(shell: HostedMuxShellV1, text: str) -> bool:
    """Return true when the caller must wait for acknowledgement to clear input."""
    if text.startswith("!!"):
        text = "/shell-context " + text[2:].strip()
    elif text.startswith("!"):
        text = "/shell " + text[1:].strip()
    name = command_name(text)
    if name == "goal" and shell.goals:
        shell.goals.submit(shell, text)
        return False
    if name == "activity" and shell.activity_command:
        shell.activity_command(text.split()[1:])
        return False
    if name in MODEL_COMMANDS:
        if not shell._session_commands.models_available:
            raise ValueError("unsupported action")
        shell._session_commands.submit_model(name, text[len(name) + 1:].strip())
        return False
    if name in {"commands", "command-result"} or name not in LOCAL_COMMANDS:
        if shell._session_commands.client is None and name not in LOCAL_COMMANDS:
            raise ValueError("unsupported action")
        shell._session_commands.submit(text)
        return False
    parts = shlex.split(text)
    command, args = parts[0], parts[1:]
    if command in {"/detach", "/exit"} and not args:
        shell.exit_requested = True
    elif command == "/help" and not args:
        shell.screen.show_help()
    elif command == "/choice" and not args:
        shell._user_choice.open(shell)
    elif command == "/question" and not args:
        shell._target()
        shell.screen.show_approval()
    elif command == "/refresh" and not args:
        shell._refresh()
    elif command in {"/sessions", "/resume"} and len(args) <= 1:
        shell.screen.dismiss_details()
        shell.picker.open(args[0] if args else None)
    elif command in {"/new", "/new-with", "/resume"} and args:
        choice = None
        if command == "/new-with":
            if len(args) < 2:
                raise ValueError("new-with requires a composition set")
            choice = args.pop(1)
        scope = SessionScopeV1("user_home" if args[0] == "global" else args[0])
        fingerprint = shell._scopes[scope]
        if command == "/resume" and len(args) != 3:
            raise ValueError("resume requires explicit identity")
        spec = SessionOpenSpecV1(
            shell._product_id,
            args[1] if command == "/resume" else token_hex(16),
            scope,
            fingerprint,
            "Resumed" if command == "/resume" else " ".join(args[1:]) or "Session",
            args[2] if command == "/resume" else None,
            composition_set=choice,
        )
        shell._membership(lambda: shell._controller.open_member(spec))
    elif command == "/close" and args == ["--yes"]:
        _, window = shell._target()
        request = MuxMemberCloseV1(
            shell._selector, window.member_id, close_session=True
        )

        async def close_member() -> HostedMuxState:
            await shell._client.close_member(request)
            return await shell._controller.refresh_snapshot()

        shell._membership(close_member)
    elif command in {"/steer", "/followup"} and args:
        return shell._turn(" ".join(args), mode="steer" if command == "/steer" else "followup")
    elif command == "/interrupt" and not args:
        _, window = shell._target()
        if not shell._session_commands.interrupt(window):
            shell._turn("", mode="interrupt")
    elif command in {"/approve", "/deny"} and not args:
        return decide(shell, approve=command == "/approve")
    else:
        raise ValueError("unsupported action")
    return False
