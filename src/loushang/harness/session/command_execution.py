"""Session custody for admitted process tools, including their terminal audit."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from typing import TypeVar

from loushang.harness.effects import FilesystemEffect, ProcessEffect
from loushang.harness.tools.execution import AuthorizedToolAction, AuthorizedToolContext
from loushang.harness.workspace.exec import ExecRequest
from loushang.harness.workspace.exec.commands import Command, CommandBook

_T = TypeVar("_T")


@dataclass
class _Signal:
    parent: object | None
    command: Command

    @property
    def aborted(self) -> bool:
        return self.command.aborted or bool(getattr(self.parent, "aborted", False))


class SessionCommands:
    """Own command admission separately from the observer or tool waiter."""

    def __init__(self) -> None:
        self.book = CommandBook()
        self._active: dict[str, asyncio.Task[object]] = {}
        self._writers = 0

    async def execute(
        self,
        action: AuthorizedToolAction,
        context: AuthorizedToolContext,
        invoke: Callable[[AuthorizedToolContext], Awaitable[_T]],
    ) -> _T:
        request = action.execution_arguments.get("request")
        if action.tool_name not in {"bash", "shell"} or not isinstance(request, ExecRequest):
            exclusive = any(
                isinstance(effect, ProcessEffect)
                or (isinstance(effect, FilesystemEffect) and effect.operation != "read")
                for effect in action.effects
            )
            if not exclusive:
                return await invoke(context)
            if self._active:
                raise RuntimeError("A workspace command is still running")
            self._writers += 1
            try:
                return await invoke(context)
            finally:
                self._writers -= 1

        if self._writers:
            raise RuntimeError("Workspace mutation in progress")
        origin = "user" if context.user_command else "agent"
        command = self.book.reserve(
            origin, context.tool_call_id, action.fingerprint, request.timeout_seconds,
        )
        if command.done or command.key in self._active:
            raise RuntimeError(f"Command already admitted: {command.key} ({command.status})")
        if self._active:
            command.finish("busy", None)
            raise RuntimeError("A workspace command is still running")
        signal = _Signal(context.signal, command)
        bound = replace(context, signal=signal, command_output=command.append)

        async def run() -> _T:
            try:
                if signal.aborted:
                    raise asyncio.CancelledError
                result = await invoke(bound)
            except BaseException as error:
                details = getattr(error, "tool_result_details", None)
                info = details if isinstance(details, dict) else {}
                status = "failed"
                if info.get("timed_out") or isinstance(error, TimeoutError):
                    status = "timed_out"
                elif info.get("cancelled") or signal.aborted or isinstance(error, asyncio.CancelledError):
                    status = "cancelled"
                command.finish(status, info.get("exit_code"))
                raise
            else:
                command.finish("succeeded", 0)
                return result
            finally:
                self._active.pop(command.key, None)

        task = asyncio.create_task(run(), name=f"workspace-command-{command.key}")
        self._active[command.key] = task
        try:
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            command.stop()
            await asyncio.gather(task, return_exceptions=True)
            raise

    async def close(self) -> None:
        self.book.close()
        if self._active:
            await asyncio.gather(*self._active.values(), return_exceptions=True)
