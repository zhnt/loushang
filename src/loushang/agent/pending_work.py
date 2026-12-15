"""Run-local, event-driven rendezvous for tools that return before settlement."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from uuid import uuid4

from loushang.agent.types import AgentMessage


class PendingWork:
    def __init__(self) -> None:
        self.run_id = uuid4().hex
        self._work: dict[asyncio.Task[object], Callable[[], AgentMessage]] = {}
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

    def retain(self, task: asyncio.Task[object], message: Callable[[], AgentMessage]) -> None:
        self._work[task] = message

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
        messages = []
        for task, produce in tuple(self._work.items()):
            if task.done():
                if not task.cancelled():
                    task.exception()
                messages.append(produce())
                del self._work[task]
        return messages

    @property
    def pending(self) -> bool:
        return bool(self._work)

    async def close(self) -> None:
        tasks = tuple(self._work)
        self._work.clear()
        for task in tasks:
            if not task.done():
                task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
