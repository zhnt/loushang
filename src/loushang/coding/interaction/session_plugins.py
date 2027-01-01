"""Bind the current Embedded Session to the plugin picker and plain commands."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import replace

from loushang.coding.session.plugin_activation import (
    SessionPlugins,
    activation_target,
    details,
)
from loushang.harness.host.types import HostActionResult
from loushang.harnesstui.selection.plugins import SessionPluginPicker

_Dispatch = Callable[[str, bool], Awaitable[HostActionResult | None]]


class EmbeddedPlugins(SessionPluginPicker):
    def __init__(self, session: SessionPlugins, current: Callable[[], object]) -> None:
        self.session = session
        self.current = current
        super().__init__(session.session_plugin_states(), details())

    def check(self) -> None:
        if self.current() is not self.session:
            raise RuntimeError("Session changed")
        commands = getattr(self.session, "list_commands", None)
        if commands and any(
            item.name == "plugins" or "plugins" in getattr(item, "aliases", ())
            for item in commands()
        ):
            raise RuntimeError("Command conflict")

    async def activate(self, key: str) -> HostActionResult:
        try:
            self.check()
            outcome = await self.session.activate_session_plugin(key, self.check)
            self.feedback = f"{key.upper()} {outcome} in this Session."
            return HostActionResult(status_message=self.feedback)
        except (RuntimeError, ValueError):
            self.feedback = "Cannot activate in this Session. Reopen /plugins to check availability."
            return HostActionResult(error_message=self.feedback)
        finally:
            if self.current() is self.session:
                self.states = self.session.session_plugin_states()


def bind_session_plugins(
    workspace: _Dispatch, current: Callable[[], object],
    present: Callable[[EmbeddedPlugins], None] | None,
) -> _Dispatch:
    async def dispatch(text: str, attachments: bool) -> HostActionResult | None:
        session = current()
        args = text.removeprefix("/plugins ")
        if args.split()[:1] == ["activate"]:
            key = activation_target(args)
            if attachments or key is None or not isinstance(session, SessionPlugins):
                return HostActionResult(error_message="Use /plugins activate arch or /plugins activate lsp.")
            return await EmbeddedPlugins(session, current).activate(key)
        result = await workspace(text, attachments)
        if (text not in {"/plugins", "/plugins status"} or attachments
                or not isinstance(session, SessionPlugins) or current() is not session or not result):
            return result
        picker = EmbeddedPlugins(session, current)
        try:
            picker.check()
        except RuntimeError:
            return HostActionResult(error_message="Session or command changed. Reopen /plugins.")
        if present and text == "/plugins":
            present(picker)
            return result
        summary = " · ".join(f"{name.upper()} {state}" for name, state in picker.states.items())
        return replace(result, status_message=(
            f"{result.status_message or ''}\nSession plugins · {summary}\n"
            "/plugins activate arch | lsp · Arch requires coding-architecture."
        ).strip())

    return dispatch
