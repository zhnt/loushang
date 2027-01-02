"""Separate explicit control and read clients for the local activity profile."""

from __future__ import annotations

import asyncio

from ..framing import AppByteTransportV1
from . import wire
from ._lifetime import _Endpoint
from .service_wire import Introduction, require


class _Lease(_Endpoint):
    def __init__(self, transport: AppByteTransportV1) -> None:
        super().__init__(transport)
        self._registration: bytes | None = None
        self._ready = False

    async def _request(self, data: bytes) -> bytes:
        async with asyncio.timeout(wire.TIMEOUT):
            await self._frames.send(data)
            return await self._frames.receive()

    async def renew(self, registration: bytes) -> None:
        async def pulse() -> None:
            require(self._ready and registration == self._registration)
            require(await self._request(b"L" + registration) == b"K")

        await self._exchange(pulse)

    async def stop(self) -> None:
        async def stop_once() -> None:
            require(self._ready and await self._request(b"X") == b"K")
            self._ready = False

        await self._exchange(stop_once)
        await self.close()


class Manager(_Lease):
    async def propose(
        self, control: Introduction, attachment_id: str, generation: int, pid: int,
        sender: bytes, recipient: bytes,
    ) -> Introduction:
        async def offer() -> Introduction:
            require(self._registration is None and len(sender) == len(recipient) == 16)
            self._registration = sender
            answer = await self._request(
                b"M1" + control.value + pid.to_bytes(4, "big") + sender + recipient
                + generation.to_bytes(8, "big") + attachment_id.encode("ascii")
            )
            require(len(answer) == 33 and answer[:1] == b"I")
            return Introduction(control.endpoint, answer[1:])

        return await self._exchange(offer)

    async def approve(self, challenge: bytes) -> None:
        async def confirm() -> None:
            require(self._registration is not None and not self._ready and len(challenge) == 16)
            require(await self._request(b"Y" + challenge) == b"K")
            self._ready = True

        await self._exchange(confirm)


class Receiver(_Lease):
    def __init__(self, transport: AppByteTransportV1) -> None:
        super().__init__(transport)
        self._receipt: bytes | None = None
        self._previous: tuple[int, ...] | None = None

    async def claim(self, invitation: Introduction, registration: bytes) -> bytes:
        async def join() -> bytes:
            require(self._registration is None and len(registration) == 16)
            self._registration = registration
            data = await self._request(b"O1" + invitation.value + registration)
            require(len(data) == 17 and data[:1] == b"C")
            return data[1:]

        return await self._exchange(join)

    async def ready(self) -> None:
        async def wait() -> None:
            require(self._registration is not None and not self._ready)
            async with asyncio.timeout(60):
                self._receipt = wire.parse_ready(await self._frames.receive())
                self._ready = True

        await self._exchange(wait)

    async def read(self) -> tuple[int, ...]:
        async def pull() -> tuple[int, ...]:
            receipt = self._receipt
            require(self._ready and receipt is not None)
            assert receipt is not None
            answer = await self._request(wire.request(receipt))
            next_receipt, values = wire.parse_data(answer, self._previous)
            require(receipt != next_receipt)
            self._receipt, self._previous = next_receipt, values
            return values

        return await self._exchange(pull)
