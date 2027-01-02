"""One exchange at a time. Closing retains ownership across waiter cancellation."""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Coroutine
from typing import Any, TypeVar

from ..framing import AppByteTransportV1, AppConnectionClosedError, _SizedFramedStream
from ..protocol import AppErrorCodeV1, AppServiceError
from . import wire

_T = TypeVar("_T")


def _observe(task: asyncio.Task[None]) -> None:
    if not task.cancelled():
        task.exception()


class _Endpoint:
    def __init__(self, transport: AppByteTransportV1) -> None:
        self._frames = _SizedFramedStream(
            transport, max_payload=wire.MAX_PAYLOAD, io_timeout=wire.TIMEOUT,
        )
        self._closed = False
        self._active: asyncio.Task[object] | None = None
        self._closing: asyncio.Task[None] | None = None

    async def _exchange(self, operation: Callable[[], Coroutine[Any, Any, _T]]) -> _T:
        if self._closed:
            raise AppConnectionClosedError()
        if self._active is not None:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        work = operation()
        try:
            task = asyncio.create_task(work)
        except BaseException:
            work.close()
            await self.close()
            raise
        self._active = task
        try:
            # Distinguish peer revocation from cancellation of the caller.
            await asyncio.wait({task})
            if self._closed or task.cancelled():
                raise AppConnectionClosedError()
            return task.result()
        except asyncio.CancelledError:
            await self.close()
            raise
        except Exception:
            await self.close()
            raise AppConnectionClosedError() from None
        finally:
            self._active = None

    def _fence(self) -> None:
        self._closed = True
        if self._active is not None and not self._active.done():
            self._active.cancel()

    async def close(self) -> None:
        self._fence()
        task = self._closing
        if task is None or (task.done() and (task.cancelled() or task.exception())):
            work = self._settle(self._active)
            try:
                task = asyncio.create_task(work)
            except BaseException:
                work.close()
                raise
            task.add_done_callback(_observe)
            self._closing = task
        # Keep the same cleanup task if an adapter delays cancellation.
        done, _ = await asyncio.wait({task}, timeout=wire.TIMEOUT)
        if not done:
            raise AppServiceError(AppErrorCodeV1.CLEANUP_INCOMPLETE)
        await asyncio.shield(task)

    async def _settle(self, active: asyncio.Task[object] | None) -> None:
        try:
            try:
                await self._frames.close()
            finally:
                if active is not None:
                    await asyncio.gather(active, return_exceptions=True)
        except Exception:
            raise AppServiceError(AppErrorCodeV1.CLEANUP_INCOMPLETE) from None
