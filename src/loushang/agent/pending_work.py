"""Run-local, event-driven rendezvous for tools that return before settlement."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from uuid import uuid4

from loushang.agent.types import AgentMessage


class PendingWork:
    def __init__(self, default_timeout: float | None = None) -> None:
        self.default_timeout = default_timeout
        self.run_id = uuid4().hex
        self._work: dict[asyncio.Task[object], Callable[[], AgentMessage]] = {}
        self._release: dict[asyncio.Task[object], Callable[[], Awaitable[None]]] = {}
        self._claimed: dict[int, asyncio.Task[object]] = {}
        self._input = asyncio.Event()

    def wake(self) -> None:
        self._input.set()

    def consumed(self) -> None:
        self._input.clear()

    async def wait_for_input_or_exit(
        self, task: asyncio.Task[object], seconds: float,
    ) -> bool:
        wake = asyncio.create_task(self._input.wait())
        try:
            await asyncio.wait((task, wake), timeout=seconds, return_when=asyncio.FIRST_COMPLETED)
        finally:
            wake.cancel()
            await asyncio.gather(wake, return_exceptions=True)
        return task.done()

    def retain(
        self, task: asyncio.Task[object], message: Callable[[], AgentMessage],
        *, release: Callable[[], Awaitable[None]] | None = None,
    ) -> None:
        self._work[task] = message
        if release is not None:
            self._release[task] = release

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

    @property
    def pending(self) -> bool:
        return bool(self._work)

    async def close(self) -> None:
        tasks = tuple(task for task in self._work if task not in self._release)
        releases = tuple(self._release.values())
        self._release.clear()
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
