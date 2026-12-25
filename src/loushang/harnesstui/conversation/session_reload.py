"""Local-only dispatch of the explicit Session replacement variant."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from loushang.harness.host.types import HostActionResult

RECOVERY = "Session reload interrupted. Reopen the saved conversation with --resume."


def matches_session_reload(text: str) -> bool:
    words = text.split(maxsplit=3)
    return words[:2] == ["/reload", "session"] or words[:3] == ["/follow", "/reload", "session"]


@dataclass(frozen=True)
class SessionReload:
    current: Callable[[], object]
    reopen: Callable[[object], Awaitable[object | None]] | None
    restart_plain: Callable[[object], None] | None = None

    async def submit(self, text: str, *, attached: bool) -> HostActionResult:
        if attached or not text.isprintable() or text.split() != ["/reload", "session"]:
            return HostActionResult(error_message="Use /reload session without attachments.")
        unavailable = HostActionResult(error_message="Session reload is unavailable.")
        if self.reopen is None:
            return unavailable
        try:
            original = self.current()
            commands = getattr(original, "list_commands")()
            matches = [
                item for item in commands
                if item.name == "reload" or "reload" in getattr(item, "aliases", ())
            ]
            if (
                len(matches) != 1 or matches[0].name != "reload"
                or matches[0].source != "builtin" or getattr(matches[0], "conflict_group", None)
            ):
                return unavailable
        except Exception:
            return unavailable

        try:
            replacement = await self.reopen(original)
            if replacement is None:
                return HostActionResult(error_message="Reload declined. Use an idle, saved local Session.")
            if replacement is original or self.current() is not replacement:
                return HostActionResult(error_message=RECOVERY, exit_code=1)
            if self.restart_plain is not None:
                self.restart_plain(replacement)
                return HostActionResult(exit_code=0, status_message="Session reloaded.")
            return HostActionResult(status_message="Session reloaded with the current workspace selection.")
        except (Exception, asyncio.CancelledError):
            return HostActionResult(error_message=RECOVERY, exit_code=1)
