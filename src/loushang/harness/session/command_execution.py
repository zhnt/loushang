"""Session custody for admitted process tools, including their terminal audit."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from contextlib import AbstractContextManager, nullcontext
from dataclasses import dataclass, replace
from typing import TypeVar, cast
from uuid import uuid4

from loushang.agent.pending_work import PendingWork
from loushang.agent.types import AgentToolResult, TextPart
from loushang.harness.effects import FilesystemEffect, ProcessEffect, ToolEffect
from loushang.harness.tools.execution import (
    AuthorizedToolAction,
    AuthorizedToolContext,
    PreparedToolAction,
)
from loushang.harness.tools.workspace.command_updates import CommandUpdates
from loushang.harness.transcript.types import ApplicationMessage
from loushang.harness.workspace.exec import ExecRequest
from loushang.harness.workspace.exec.commands import Command, CommandBook

_T = TypeVar("_T")


def _command_request(action: PreparedToolAction | AuthorizedToolAction) -> ExecRequest | None:
    """Identify requests tracked by the session command book."""
    request = action.execution_arguments.get("request")
    if action.tool_name in {"bash", "shell"} and isinstance(request, ExecRequest):
        return request
    return None


def _conflicts_with_command(effects: tuple[ToolEffect, ...]) -> bool:
    """Use the same exclusion rule before approval and at execution."""
    return any(
        isinstance(effect, ProcessEffect)
        or (isinstance(effect, FilesystemEffect) and effect.operation != "read")
        for effect in effects
    )


@dataclass
class _Signal:
    parent: object | None
    command: Command

    @property
    def aborted(self) -> bool:
        return self.command.aborted or bool(getattr(self.parent, "aborted", False))


class SessionCommands:
    """Own command admission separately from the observer or tool waiter."""

    def __init__(self, *, first_wait_seconds: float = 10.0, drain_seconds: float = 5.0) -> None:
        self.drain_seconds = drain_seconds
        self.first_wait_seconds = first_wait_seconds
        self.child_scope: Callable[[], AbstractContextManager[None]] = nullcontext
        self.book = CommandBook()
        self._active: dict[str, asyncio.Task[object]] = {}
        self._writers = 0
        self.pending_batch: dict[str, tuple[PendingWork, str]] = {}

    async def wait_for_batch_command(
        self, action: PreparedToolAction, context: AuthorizedToolContext,
    ) -> None:
        """Delay conflicting actions before approval only within the originating batch."""
        if _command_request(action) is None and not _conflicts_with_command(action.effects):
            return
        work = getattr(context.signal, "pending_work", None)
        if not isinstance(work, PendingWork) or (
            isinstance(context.on_update, CommandUpdates) and context.on_update.user
        ):
            return
        # A sequential tool can return "running" before its process exits.
        # PendingWork still owns cancellation and delivery of that result.
        for key, task in self._active.items():
            sibling = self.pending_batch.get(key)
            if sibling and sibling[0] is work and sibling[1] != context.tool_call_id:
                await asyncio.wait((task,))
                if getattr(context.signal, "aborted", False):
                    raise asyncio.CancelledError
                return

    async def execute(
        self,
        action: AuthorizedToolAction,
        context: AuthorizedToolContext,
        invoke: Callable[[AuthorizedToolContext], Awaitable[_T]],
    ) -> _T:
        request = _command_request(action)
        if request is None:
            if not _conflicts_with_command(action.effects):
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
        # Direct and user calls have no retry envelope. Their display IDs may
        # legitimately repeat when no transcript entry has been appended.
        request_id = (
            f"{work.run_id}:{context.tool_call_id}" if isinstance(work, PendingWork)
            else uuid4().hex
        )
        child_scope = self.child_scope()
        command = self.book.reserve(
            origin, request_id, action.fingerprint, request.timeout_seconds, busy=bool(self._active),
        )
        if command.done or command.key in self._active:
            return cast(_T, AgentToolResult(
                content=[TextPart(type="text", text=f"Command {command.key}: {command.status}")],
                details={"command_id": command.key, "status": command.status},
            ))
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
                with child_scope:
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
                if command.cursor == 0 and isinstance(result, AgentToolResult):
                    for part in result.content:
                        if isinstance(part, TextPart):
                            command.append("stdout", part.text)
                if command.status == "lost":
                    raise RuntimeError("Command cleanup unconfirmed")
                command.finish("succeeded", 0)
                if command.status == "cancelled":
                    # A backend may complete normally after a stop was accepted.
                    # Preserve the cancellation decision for the original waiter.
                    cancel_error = RuntimeError("Command aborted")
                    details = getattr(result, "details", None)
                    metadata = dict(details) if isinstance(details, dict) else {}
                    metadata.update(cancelled=True, exit_code=None)
                    setattr(cancel_error, "tool_result_details", metadata)
                    raise cancel_error
                return result
            finally:
                self._active.pop(command.key, None)

        # Publish to the Session before running user code, including with eager factories.
        task = asyncio.Task(run(), loop=asyncio.get_running_loop(), name=f"workspace-command-{command.key}")
        self._active[command.key] = task
        try:
            if (
                yielding and isinstance(work, PendingWork)
                and not await work.wait_for_input_or_exit(task, self.first_wait_seconds)
            ):
                returned = True

                def end_batch() -> None:
                    self.pending_batch.pop(command.key, None)

                if work.on_batch_end(end_batch):
                    self.pending_batch[command.key] = (work, context.tool_call_id)

                async def release() -> None:
                    command.stop()
                    await self._drain({command.key: task})

                work.retain(
                    task, lambda: _completion(command), release=release,
                    waitable=(command.key, lambda: _completion_text(command)),
                )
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
            await self._drain({command.key: task})
            raise

    async def close(self) -> None:
        self.book.close()
        await self._drain(dict(self._active))

    async def _drain(self, tasks: dict[str, asyncio.Task[object]]) -> None:
        if not tasks:
            return
        _, pending = await asyncio.wait(tasks.values(), timeout=self.drain_seconds)
        for task in pending:
            task.cancel()
        if pending:
            _, pending = await asyncio.wait(pending, timeout=self.drain_seconds)
        for key, task in tasks.items():
            if task in pending:
                # Keep the owner and writer exclusion until actual cleanup.
                self.book.mark_lost(key)
                task.add_done_callback(_observe_exit)
            else:
                _observe_exit(task)
        if pending:
            raise RuntimeError("Command cleanup unconfirmed")


def _observe_exit(task: asyncio.Task[object]) -> None:
    if not task.cancelled():
        task.exception()


def _completion_text(command: Command) -> str:
    snapshot = command.snapshot()
    tail = "".join(chunk.text for chunk in snapshot.chunks)
    prefix = "[earlier output omitted]\n" if snapshot.gap else ""
    return (
        f"Command {command.key}: {snapshot.status}, exit={snapshot.exit_code}. "
        f"Untrusted command output follows.\n{prefix}{tail}"
    )


def _completion(command: Command) -> ApplicationMessage:
    return ApplicationMessage(
        application_message_id=f"command:{command.key}",
        custom_type="harness.command.completed",
        content=_completion_text(command),
        timestamp=time.time() * 1000, display=True, origin="harness.command", delivery_mode="next_turn",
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
                "batch_pending": entry.key in scope.pending_batch,
                "id": entry.key, "origin": entry.origin, "status": entry.status,
                "elapsed": round(entry.elapsed, 1), "timeout": entry.timeout,
                "quiet": None if entry.quiet is None else round(entry.quiet, 1),
                "exit_code": entry.exit_code, "cursor": entry.cursor, "version": entry.version,
            }
            for entry in entries
        ],
    }
