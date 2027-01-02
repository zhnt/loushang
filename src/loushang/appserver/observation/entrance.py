"""Bounded ownership of the dedicated local streams of one opted-in controller."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from secrets import token_bytes

from ..framing import AsyncioStreamTransportV1
from ..protocol import AppErrorCodeV1, AppServiceError
from . import wire
from .authority import SharingV1
from .service import Admission
from .service_wire import Endpoint, Introduction, frames, require

Handler = Callable[[asyncio.StreamReader, asyncio.StreamWriter], None]
Serve = Callable[[bytes, Handler], Awaitable[asyncio.Server]]


class Entrance:
    def __init__(
        self, authority: SharingV1, pid: int, owner: int, serve: Serve,
        identity: Callable[[asyncio.StreamWriter], int],
    ) -> None:
        self._intro = Introduction(Endpoint(owner, token_bytes(16)), token_bytes(32))
        self._admission = Admission(authority, pid, self._intro.value)
        self._serve, self._identity = serve, identity
        self._closed = False
        self._server: asyncio.Server | None = None
        self._streams: dict[asyncio.StreamWriter, asyncio.Task[None] | None] = {}
        self._pending = 0
        self._window = 0.0
        self._count = 0

    async def start(self) -> bytes:
        server = self._server = await self._serve(self._intro.endpoint.address, self._admit)
        if self._closed:
            server.close()
            await server.wait_closed()
            raise AppServiceError(AppErrorCodeV1.SERVICE_CLOSED)
        return b"A" + self._intro.encode()

    def _admit(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        now = asyncio.get_running_loop().time()
        if now >= self._window:
            self._window, self._count = now + 1, 0
        if self._closed or len(self._streams) >= 20 or self._pending >= 4 or self._count >= 32:
            writer.transport.abort()
            return
        self._count += 1
        self._pending += 1
        self._streams[writer] = None
        work = self._run(reader, writer)
        try:
            task = asyncio.create_task(work)
        except BaseException:
            work.close()
            self._pending -= 1
            del self._streams[writer]
            writer.transport.abort()
            raise
        self._streams[writer] = task
        task.add_done_callback(lambda done: self._retire(writer, done))

    def _retire(self, writer: asyncio.StreamWriter, task: asyncio.Task[None]) -> None:
        if not task.cancelled() and task.exception() is None:
            self._streams.pop(writer, None)

    async def _run(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        pipe = AsyncioStreamTransportV1(reader, writer)
        stream = frames(pipe)
        try:
            try:
                pid = self._identity(writer)
                async with asyncio.timeout(wire.TIMEOUT):
                    data = await stream.receive()
            finally:
                self._pending -= 1
            require(not self._closed and len(self._streams) - self._pending <= 16)
            await self._admission.serve(data, pid, reader, writer, stream, pipe)
        except (AppServiceError, TimeoutError, OSError, ValueError, KeyError):
            pass
        finally:
            await self._settle(writer)

    @staticmethod
    async def _settle(writer: asyncio.StreamWriter) -> None:
        writer.close()
        try:
            async with asyncio.timeout(wire.TIMEOUT):
                await writer.wait_closed()
        except (ConnectionError, OSError):
            if not writer.transport.is_closing():
                raise

    def fence(self) -> None:
        self._closed = True
        if self._server is not None:
            self._server.close()
        self._admission.fence()
        for writer in self._streams:
            writer.close()

    async def close(self) -> None:
        self.fence()
        if self._server is not None:
            await self._server.wait_closed()
        tasks = [task for task in self._streams.values() if task is not None]
        await asyncio.gather(*tasks, return_exceptions=True)
        for writer in tuple(self._streams):
            writer.transport.abort()
            await self._settle(writer)
            self._streams.pop(writer, None)
