"""Pull-only client for the sole recipient of an inherited private channel."""

from __future__ import annotations

import asyncio

from ..framing import AppByteTransportV1
from ..protocol import InvalidAppMessageError
from . import wire
from ._lifetime import _Endpoint


class ObservationClientV1(_Endpoint):
    def __init__(self, transport: AppByteTransportV1) -> None:
        super().__init__(transport)
        self._receipt: bytes | None = None
        self._previous: tuple[int, ...] | None = None

    async def read(self) -> tuple[int, ...]:
        """Pull one snapshot, without retrying or opening a control connection."""
        return await self._exchange(self._read_once)

    async def _read_once(self) -> tuple[int, ...]:
        if self._receipt is None:
            async with asyncio.timeout(wire.TIMEOUT):
                await self._frames.send(wire.HELLO)
                self._receipt = wire.parse_ready(await self._frames.receive())
        async with asyncio.timeout(wire.TIMEOUT):
            await self._frames.send(wire.request(self._receipt))
            receipt, values = wire.parse_data(await self._frames.receive(), self._previous)
            if receipt == self._receipt:
                raise InvalidAppMessageError()
            self._receipt, self._previous = receipt, values
            return values
