"""Separate management streams. Neither carries a business operation."""

import asyncio
from collections.abc import Callable, Coroutine
from typing import Any, TypeVar

from ..framing import _SizedFramedStream
from ..protocol import InvalidAppMessageError
from .authority import Handoff

_T = TypeVar("_T")


async def _before(
    expected: Coroutine[Any, Any, _T], invalidated: Coroutine[Any, Any, object],
) -> _T:
    """Wake on EOF, early input or peer revocation even when a prompt is idle."""
    event = asyncio.create_task(expected)
    closed = asyncio.create_task(invalidated)
    try:
        await asyncio.wait({closed, event}, return_when=asyncio.FIRST_COMPLETED)
        if closed.done():
            raise InvalidAppMessageError()
        return event.result()
    finally:
        closed.cancel()
        event.cancel()
        await asyncio.gather(closed, event, return_exceptions=True)


async def serve(
    port: Handoff, data: bytes, pid: int, reader: asyncio.StreamReader,
    stream: _SizedFramedStream, alive: Callable[[], bool],
) -> None:
    giving = data.startswith(b"G1")
    registration = data[34:50]
    if giving and 58 < len(data) <= 186:
        intent = port.offer(data[58:].decode("ascii"), int.from_bytes(data[50:58], "big"),
                            pid, alive)
    elif not giving and len(data) == 66:
        intent = port.join(data[50:], pid, alive)
    else:
        raise InvalidAppMessageError()
    claimed = False
    try:
        async with asyncio.timeout(200 if giving else 65):
            if giving:
                await stream.send(b"T" + intent.locator)
                other = await _before(intent.recipient(), reader.read(1))
            else:
                other = intent.sender
            name = intent.name.encode("utf8")
            # Reject any input already queued before this prompt.
            if getattr(reader, "_buffer", None) or reader.at_eof():
                raise InvalidAppMessageError()
            await stream.send(b"P" + other.to_bytes(4, "big") + name)
            answer = await _before(stream.receive(), intent.published())
            if answer != b"Y" + registration or getattr(reader, "_buffer", None):
                raise InvalidAppMessageError()
            intent.confirm(giving=giving)
            if giving:
                await _before(intent.published(), reader.read(1))
                await stream.send(b"K")
            else:
                await _before(intent.approved(), reader.read(1))
                await stream.send(b"A" + name)
                claimed = True
    finally:
        if not claimed:
            intent.cancel()
