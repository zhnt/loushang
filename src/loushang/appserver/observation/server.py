"""Bind one explicit application decision to one already admitted child pipe."""

from __future__ import annotations

import asyncio
from asyncio import sleep
from collections.abc import Awaitable, Callable
from secrets import token_bytes
from typing import Never

from ..framing import AppConnectionClosedError, AsyncioStreamTransportV1
from ..protocol import AppErrorCodeV1, AppServiceError, InvalidAppMessageError
from . import MuxObservationV1, wire
from ._lifetime import _Endpoint

_Issue = Callable[[], MuxObservationV1]
_IDLE = 30.0
_INTERVAL = 0.25


class ObservationApprovalV1:
    """The host verifies exclusive inheritance and captures the original attachment."""

    def __init__(self, recipient: AsyncioStreamTransportV1, issue: _Issue) -> None:
        if type(recipient) is not AsyncioStreamTransportV1 or not callable(issue):
            raise TypeError("expected a dedicated local pipe and grant factory")
        self._recipient: AsyncioStreamTransportV1 | None = recipient
        self._issue: _Issue | None = issue

    def __reduce__(self) -> Never:
        raise TypeError("observation approval cannot be copied")

    def revoke(self) -> None:
        self._recipient = None
        self._issue = None

    def _claim(self, transport: AsyncioStreamTransportV1) -> _Issue:
        target, issue = self._recipient, self._issue
        self.revoke()
        if target is not transport or issue is None:
            raise AppServiceError(AppErrorCodeV1.PERMISSION_DENIED)
        return issue


class ObservationServerV1(_Endpoint):
    """Single-use. The host retains this connection for revocation and cleanup."""

    def __init__(
        self, transport: AsyncioStreamTransportV1, approval: ObservationApprovalV1,
        *, before_read: Callable[[], Awaitable[None]] | None = None,
    ) -> None:
        if type(approval) is not ObservationApprovalV1:
            raise AppServiceError(AppErrorCodeV1.PERMISSION_DENIED)
        self._issue: _Issue | None = approval._claim(transport)
        super().__init__(transport)
        self._before_read = before_read
        self._pipe = transport
        self._view: MuxObservationV1 | None = None

    def revoke(self) -> None:
        """Fence new submissions synchronously. Await close to settle the pipe."""
        self._fence()

    def _fence(self) -> None:
        super()._fence()
        self._issue = None
        self._before_read = None
        if self._view is not None:
            self._view.close()
            self._view = None

    async def serve(self) -> None:
        """Serve one peer until EOF, refusal, fault or host revocation."""
        try:
            await self._exchange(self._serve)
        except AppConnectionClosedError:
            return

    async def _serve(self) -> None:
        async with asyncio.timeout(wire.TIMEOUT):
            if await self._frames.receive() != wire.HELLO or self._issue is None:
                raise InvalidAppMessageError()
            issue, self._issue = self._issue, None
            self._view = issue()
            del issue
            receipt = token_bytes(16)
            await self._frames.send(wire.ready(receipt))

        loop = asyncio.get_running_loop()
        earliest = loop.time()
        previous: tuple[int, ...] | None = None
        while True:
            async with asyncio.timeout(_IDLE):
                if await self._frames.receive() != wire.request(receipt):
                    raise InvalidAppMessageError()
            delay = earliest - loop.time()
            if delay > 0:
                await sleep(delay)
            if self._before_read is not None:
                async with asyncio.timeout(4.0):
                    await self._before_read()
            if self._closed or self._view is None:
                raise AppConnectionClosedError()
            receipt = token_bytes(16)
            # No await or shared writer between the authority check and submission.
            values = self._view.read()
            frame = self._frames.encode_frame(wire.data(receipt, values, previous))
            self._pipe.write_nowait(frame)
            previous = values
            earliest = loop.time() + _INTERVAL
            async with asyncio.timeout(wire.TIMEOUT):
                await self._pipe.drain()
