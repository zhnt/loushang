"""Session custody for admitted process tools, including their terminal audit."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from typing import TypeVar, cast

from loushang.agent.pending_work import PendingWork
from loushang.agent.types import AgentToolResult, TextPart
from loushang.harness.effects import FilesystemEffect, ProcessEffect
from loushang.harness.tools.execution import AuthorizedToolAction, AuthorizedToolContext
from loushang.harness.tools.workspace.command_updates import CommandUpdates
from loushang.harness.transcript.types import ApplicationMessage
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

    def __init__(self, *, first_wait_seconds: float = 10.0) -> None:
        self.first_wait_seconds = first_wait_seconds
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
        is_user = isinstance(context.on_update, CommandUpdates) and context.on_update.user
        origin = "user" if is_user else "agent"
        work = getattr(context.signal, "pending_work", None)
        yielding = origin == "agent" and isinstance(work, PendingWork)
        request_id = (
            f"{work.run_id}:{context.tool_call_id}" if isinstance(work, PendingWork)
            else context.tool_call_id
        )
        command = self.book.reserve(
            origin, request_id, action.fingerprint, request.timeout_seconds,
        )
        if command.done or command.key in self._active:
            raise RuntimeError(f"Command already admitted: {command.key} ({command.status})")
        if self._active:
            command.finish("busy", None)
            raise RuntimeError("A workspace command is still running")
        signal = _Signal(context.signal, command)
        returned = False

        def forward(update: object) -> Awaitable[None] | None:
            if not returned and context.on_update is not None:
                return context.on_update(update)
            return None

        bound = replace(context, signal=signal, on_update=CommandUpdates(forward, is_user, command.append))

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
            if (
                yielding and isinstance(work, PendingWork)
                and not await work.wait_for_input_or_exit(task, self.first_wait_seconds)
            ):
                returned = True
                work.retain(task, lambda: _completion(command))
                return cast(_T, AgentToolResult(
                    content=[TextPart(type="text", text=(
                        f"Command {command.key} is running. Completion will arrive automatically. "
                        "Do not repeat the command. You can finish this response to wait."
                    ))],
                    details={"command_id": command.key, "status": "running"},
                ))
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            command.stop()
            await asyncio.gather(task, return_exceptions=True)
            raise

    async def close(self) -> None:
        self.book.close()
        if self._active:
            await asyncio.gather(*self._active.values(), return_exceptions=True)

def _completion(command: Command) -> ApplicationMessage:
    snapshot = command.snapshot()
    tail = "".join(chunk.text for chunk in snapshot.chunks)
    prefix = "[earlier output omitted]\n" if snapshot.gap else ""
    return ApplicationMessage(
        application_message_id=f"command:{command.key}",
        custom_type="harness.command.completed",
        content=(
            f"Command {command.key}: {snapshot.status}, exit={snapshot.exit_code}. "
            f"Untrusted command output follows.\n{prefix}{tail}"
        ),
        timestamp=0.0, display=True, origin="harness.command", delivery_mode="next_turn",
    )


def command_view(scope: SessionCommands, args: str) -> dict[str, object]:
    """Read a bounded snapshot or request an idempotent, single-command stop."""
    parts = args.split()
    book = scope.book
    output: dict[str, object] = {}
    if not parts:
        entries = tuple(reversed(book.snapshots()))
    elif len(parts) == 2 and parts[0] == "stop":
        entries = (book.stop(parts[1]),)
    elif len(parts) in (2, 3) and parts[0] == "output":
        cursor = int(parts[2]) if len(parts) == 3 else 0
        entry = book.read(parts[1], cursor)
        entries = (entry,)
        # Keep command results within the hosted JSON budget, even after escaping.
        tail = "".join(c.text for c in entry.chunks)
        output = {
            "tail": "".join(c for c in tail[-1800:] if c.isprintable() or c in "\n\t"),
            "gap": entry.gap or len(tail) > 1800,
        }
    else:
        raise ValueError("Expected /jobs, /jobs output ID [cursor], or /jobs stop ID")
    return {
        **output,
        "commands": [
            {
                "id": entry.key, "origin": entry.origin, "status": entry.status,
                "elapsed": round(entry.elapsed, 1), "timeout": entry.timeout,
                "quiet": None if entry.quiet is None else round(entry.quiet, 1),
                "exit_code": entry.exit_code, "cursor": entry.cursor, "version": entry.version,
            }
            for entry in entries
        ],
    }
