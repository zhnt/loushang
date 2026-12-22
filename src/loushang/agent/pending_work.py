"""Run-local, event-driven rendezvous for tools that return before settlement."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any, Literal
from uuid import uuid4

from loushang.agent.types import AgentMessage, AgentTool, AgentToolResult, TextPart
from loushang.ai.types import ToolResultMessage


class _WaitTool:
    name = "wait_for_work"
    description = "Wait for a deferred tool result in this run. User input can interrupt the wait."
    label = "Wait for work"
    execution_mode: Literal["sequential"] = "sequential"
    prepare_arguments = None
    parameters = {
        "type": "object", "additionalProperties": False,
        "properties": {"work_id": {"type": "string"}}, "required": ["work_id"],
    }

    def __init__(self, owner: PendingWork) -> None:
        self._owner = owner

    async def execute(
        self, tool_call_id: str, params: dict[str, Any],
        signal: object | None = None, on_update: object | None = None,
    ) -> AgentToolResult[Any]:
        if getattr(signal, "pending_work", None) is not self._owner:
            raise ValueError("Work unavailable")
        return await self._owner.wait_result(tool_call_id, params["work_id"])


class PendingWork:
    def __init__(self, default_timeout: float | None = None) -> None:
        self.default_timeout = default_timeout
        self.run_id = uuid4().hex
        self._work: dict[asyncio.Task[object], Callable[[], AgentMessage]] = {}
        self._release: dict[asyncio.Task[object], Callable[[], Awaitable[None]]] = {}
        self._claimed: dict[int, asyncio.Task[object]] = {}
        self._input = asyncio.Event()
        self._batch_callbacks: list[Callable[[], None]] | None = None
        self._waitable: dict[str, tuple[asyncio.Task[object], Callable[[], str]]] = {}
        self._waiting: dict[str, tuple[str, str]] = {}

    def start_batch(self, size: int) -> None:
        self._batch_callbacks = [] if size > 1 else None

    def on_batch_end(self, callback: Callable[[], None]) -> bool:
        if self._batch_callbacks is None:
            return False
        self._batch_callbacks.append(callback)
        return True

    def end_batch(self) -> None:
        callbacks, self._batch_callbacks = self._batch_callbacks, None
        for callback in callbacks or ():
            callback()

    def wake(self) -> None:
        self._input.set()

    def consumed(self) -> None:
        self._input.clear()

    async def wait_for_input_or_exit(
        self, task: asyncio.Task[object], seconds: float,
    ) -> bool:
        # Clear any stale signal before installing a fresh waiter so a prior
        # unconsumed wake cannot short-circuit this wait.
        self._input.clear()
        wake = asyncio.create_task(self._input.wait())
        try:
            await asyncio.wait((task, wake), timeout=seconds, return_when=asyncio.FIRST_COMPLETED)
        finally:
            wake.cancel()
            await asyncio.gather(wake, return_exceptions=True)
            # Consume the wake signal so it cannot leak into the next wait.
            self._input.clear()
        return task.done()

    def retain(
        self, task: asyncio.Task[object], message: Callable[[], AgentMessage],
        *, waitable: tuple[str, Callable[[], str]] | None = None,
        release: Callable[[], Awaitable[None]] | None = None,
    ) -> None:
        if waitable is not None:
            key, describe = waitable
            self._waitable[key] = (task, describe)
        self._work[task] = message
        if release is not None:
            self._release[task] = release

    def tools(self, base: list[AgentTool[Any]] | None) -> list[AgentTool[Any]] | None:
        if not self._waitable or any(t.name == _WaitTool.name for t in base or ()):
            return base
        return [*(base or ()), _WaitTool(self)]

    async def wait_result(self, call: str, key: str) -> AgentToolResult[Any]:
        entry = self._waitable.get(key)
        if entry is None or key in self._waiting:
            raise ValueError("Work unavailable or already claimed")
        task, describe = entry
        done = await self.wait_for_input_or_exit(task, 30)
        if done:
            text = describe()
            self._waiting[key] = (call, text)
        else:
            text = f"Work {key} is still running. Completion will arrive automatically."
        return AgentToolResult(
            content=[TextPart(type="text", text=text)], details={"work_id": key, "done": done},
        )

    def commit_waits(self, results: list[ToolResultMessage]) -> None:
        # A rejected or rewritten wait cannot consume the original delivery.
        for key, (call, text) in self._waiting.items():
            if any(
                not result.is_error and result.tool_name == _WaitTool.name
                and result.tool_call_id == call
                and result.content == [TextPart(type="text", text=text)]
                for result in results
            ):
                task, _ = self._waitable.pop(key)
                if not task.cancelled():
                    task.exception()
                self._work.pop(task, None)
                self._release.pop(task, None)
        self._waiting.clear()

    async def collect(self, *, settle: bool) -> list[AgentMessage]:
        if not self._work:
            return []
        if settle and not any(task.done() for task in self._work):
            wake = asyncio.create_task(self._input.wait())
            try:
                await asyncio.wait((*self._work, wake), return_when=asyncio.FIRST_COMPLETED)
            finally:
                wake.cancel()
                await asyncio.gather(wake, return_exceptions=True)
        # A single loop consumer retries uncommitted deliveries on the next read.
        self._claimed.clear()
        messages = []
        for task, produce in tuple(self._work.items()):
            if task.done():
                if not task.cancelled():
                    task.exception()
                message = produce()
                messages.append(message)
                self._claimed[id(message)] = task
        return messages

    def acknowledge(self, message: AgentMessage) -> None:
        task = self._claimed.pop(id(message), None)
        if task is not None:
            self._work.pop(task, None)
            self._release.pop(task, None)
            for key, (target, _) in tuple(self._waitable.items()):
                if target is task:
                    del self._waitable[key]

    @property
    def pending(self) -> bool:
        return bool(self._work)

    async def close(self) -> None:
        tasks = tuple(task for task in self._work if task not in self._release)
        releases = tuple(self._release.values())
        self._release.clear()
        self._waiting.clear()
        self._waitable.clear()
        self._work.clear()
        self._claimed.clear()
        for task in tasks:
            if not task.done():
                task.cancel()
        if tasks or releases:
            settled = await asyncio.gather(
                *(release() for release in releases), *tasks, return_exceptions=True,
            )
            for outcome in settled[:len(releases)]:
                if isinstance(outcome, BaseException):
                    raise outcome
