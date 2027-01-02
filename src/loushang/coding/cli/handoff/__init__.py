"""Terminal consent without passing a locator in shell arguments or history."""

import asyncio
from collections.abc import Awaitable, Callable
from typing import TextIO


async def _read(stdin: TextIO, stdout: TextIO, prompt: str) -> str:
    loop = asyncio.get_running_loop()
    ready: asyncio.Future[None] = loop.create_future()
    fd = stdin.fileno()

    def wake() -> None:
        if not ready.done():
            ready.set_result(None)

    print(prompt, file=stdout, flush=True)
    loop.add_reader(fd, wake)
    try:
        await asyncio.wait_for(ready, 120)
        return stdin.readline(80).strip()
    finally:
        loop.remove_reader(fd)


async def receive(
    claim: Callable[[str, Callable[[int, str], Awaitable[None]]], Awaitable[str]],
    stdin: TextIO, stdout: TextIO,
) -> str:
    async def consent(pid: int, name: str) -> None:
        if await _read(stdin, stdout, f"Take control of {name} from PID {pid}? Type yes") != "yes":
            raise PermissionError

    code = await _read(stdin, stdout, "Enter handoff code")
    return await claim(code, consent)
