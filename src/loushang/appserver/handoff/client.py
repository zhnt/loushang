"""Client for one offer or receipt, on a new local management stream."""

import asyncio
import re
from collections.abc import Awaitable, Callable
from secrets import token_bytes

from ..framing import AppByteTransportV1, _SizedFramedStream
from ..protocol import InvalidAppMessageError, MuxSelectorV1


async def exchange(
    transport: AppByteTransportV1, key: bytes, consent: Callable[[int, str], Awaitable[None]],
    *, code: str | None = None, attachment: str = "", generation: int = 0,
    show: Callable[[str], None] | None = None,
) -> str:
    frames = _SizedFramedStream(transport, max_payload=544, io_timeout=5)
    registration = token_bytes(16)
    try:
        async with asyncio.timeout(205 if code is None else 65):
            if code is None:
                if show is None:
                    raise ValueError
                await frames.send(b"G1" + key + registration + generation.to_bytes(8, "big")
                                  + attachment.encode("ascii"))
                ticket = await asyncio.wait_for(frames.receive(), 5)
                if ticket[:1] != b"T" or len(ticket) != 17:
                    raise InvalidAppMessageError
                show("T1-" + ticket[1:].hex())
            else:
                if not re.fullmatch("T1-[0-9a-f]{32}", code):
                    raise ValueError
                await frames.send(b"J1" + key + registration + bytes.fromhex(code[3:]))
            prompt = await frames.receive()
            pid = int.from_bytes(prompt[1:5], "big")
            if prompt[:1] != b"P" or not 0 < pid < 2**31:
                raise InvalidAppMessageError
            name = prompt[5:].decode()
            MuxSelectorV1(name=name)
            async with asyncio.timeout(55):
                await consent(pid, name)
            await frames.send(b"Y" + registration)
            if await frames.receive() != (b"K" if code is None else b"A" + prompt[5:]):
                raise InvalidAppMessageError
            return name
    finally:
        await frames.close()
