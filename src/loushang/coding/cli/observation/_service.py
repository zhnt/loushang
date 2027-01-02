"""One consent dialog and its bounded service lease. No control transport is passed."""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from secrets import token_bytes
from typing import Protocol, TextIO

from ._local import channel, peer_process


class Lease(Protocol):
    async def stop(self) -> None: ...
    async def close(self) -> None: ...
    async def renew(self, registration: bytes) -> None: ...


class Sender(Lease, Protocol):
    async def approve(self, challenge: bytes) -> None: ...


class Recipient(Lease, Protocol):
    async def ready(self) -> None: ...
    async def read(self) -> tuple[int, ...]: ...


@dataclass(frozen=True)
class ServiceBindings:
    claim: Callable[[bytes, bytes], Awaitable[tuple[Recipient, bytes]]]
    offer: Callable[[str, int, int, bytes, bytes], Awaitable[tuple[Sender, bytes]]] | None
    give: Callable[
        [str, int, Callable[[str], None], Callable[[int, str], Awaitable[None]]], Awaitable[str],
    ] | None = None


async def _send(writer: asyncio.StreamWriter, data: bytes) -> None:
    if writer.is_closing():
        raise ConnectionError
    writer.write(data)
    await asyncio.wait_for(writer.drain(), 5)


class Operation:
    def __init__(
        self, protocol: ServiceBindings, show: Callable[[str], None], alive: Callable[[], bool],
        *, ask: Callable[[], Awaitable[None]] | None = None,
    ) -> None:
        self.protocol, self.show, self.alive = protocol, show, alive
        self.ask = ask
        self.pending: asyncio.Event | None = None
        self.active = self.committed = False
        self.stopping = asyncio.Event()
        self.registration = token_bytes(16)
        self.port: Lease | None = None
        self.reader: Recipient | None = None
        self.status = "Pairing"

    def _current(self) -> None:
        if self.stopping.is_set() or not self.alive():
            raise ConnectionError

    def _report(self, text: str) -> None:
        self._current()
        self.status = text
        self.show(text)

    async def _consent(self, pid: int, action: str, source: asyncio.StreamReader) -> None:
        self.pending = asyncio.Event()
        try:
            self._report(f"{action} service activity | PID {pid} | counts & changes only | "
                         "30 min max | /activity confirm")
            if self.ask:
                await self.ask()
            else:
                await self.pending.wait()
            self._current()
            if source.at_eof():
                raise ConnectionError
        finally:
            self.pending = None

    async def _share(
        self, code: str, attachment: str, generation: int,
    ) -> None:
        offer = self.protocol.offer
        if not offer or not code.startswith("S1-"):
            raise ValueError
        async with channel(code[3:], self._report, service=True) as (source, output):
            async with asyncio.timeout(55):
                pid = peer_process(output)
                hello = await asyncio.wait_for(source.readexactly(18), 5)
                if hello[:2] != b"S1":
                    raise ValueError
                self._current()
                manager, introduction = await offer(
                    attachment, generation, pid, self.registration, hello[2:],
                )
                self.port = manager
                await _send(output, introduction)
                challenge = await source.readexactly(16)
                await self._consent(pid, "Share", source)
                await manager.approve(challenge)
                self._current()
                await _send(output, b"K")
        self._report(f"Sharing service activity with PID {pid}")

    async def _watch(self) -> None:
        async with channel(
            None, lambda code: self._report(f"Service activity | pair within 120s: S1-{code}"),
            service=True,
        ) as (source, output):
            async with asyncio.timeout(55):
                pid = peer_process(output)
                await _send(output, b"S1" + self.registration)
                intro = await asyncio.wait_for(source.readexactly(52), 5)
                await self._consent(pid, "Watch", source)
                reader, challenge = await self.protocol.claim(intro, self.registration)
                self.reader = self.port = reader
                await _send(output, challenge)
                if await source.readexactly(1) != b"K":
                    raise ValueError
                await reader.ready()

    async def handoff(self, attachment: str, generation: int, retire: Callable[[], None]) -> None:
        async def confirm(pid: int, name: str) -> None:
            self.pending = asyncio.Event()
            try:
                self._report(f"Give control of {name} to PID {pid}? /activity confirm")
                await self.pending.wait()
                self._current()
                self.committed = True
            finally:
                self.pending = None

        try:
            assert self.protocol.give is not None
            await self.protocol.give(attachment, generation, self._report, confirm)
            self.show("Control transferred")
            retire()
        except Exception:
            self.show("Transfer unconfirmed | verify control before continuing")
            if self.committed and not self.alive():
                retire()

    async def run(self, code: str | None, attachment: str = "", generation: int = 0) -> None:
        try:
            if code is None:
                await self._watch()
            else:
                await self._share(code, attachment, generation)
            assert self.port is not None
            self.active = True
            loop = asyncio.get_running_loop()
            renew = loop.time() + 4
            previous = None
            while self.alive() and not self.stopping.is_set():
                if loop.time() >= renew:
                    await self.port.renew(self.registration)
                    renew = loop.time() + 4
                if self.reader:
                    if not self.alive() or self.stopping.is_set():
                        break
                    values = await self.reader.read()
                    if not self.alive() or self.stopping.is_set():
                        break
                    if previous != values:
                        indices: list[str] = [] if previous is None else [
                            str(i) for i, v in enumerate(values, 1) if v != previous[i-1]
                        ]
                        self._report(f"Service activity | read only | sessions {len(values)} | "
                                     f"last change {', '.join(indices) or '-'}")
                        previous = values
                with contextlib.suppress(TimeoutError):
                    await asyncio.wait_for(self.stopping.wait(), 1)
            await self.port.stop()
            self.show("Service activity stopped")
        except asyncio.CancelledError:
            if self.active and self.port is not None:
                with contextlib.suppress(Exception):
                    await self.port.stop()
                    self.show("Service activity stopped")
            raise
        except Exception:
            self.show("Service activity disconnected | stop unconfirmed")
        finally:
            if self.port is not None:
                await self.port.close()


def standalone(protocol: ServiceBindings, stdin: TextIO, stdout: TextIO) -> int:
    async def ask() -> None:
        loop = asyncio.get_running_loop()
        signal = loop.create_future()
        fd = stdin.fileno()
        def ready() -> None:
            if not signal.done():
                signal.set_result(None)
        loop.add_reader(fd, ready)
        try:
            await signal
            if stdin.readline().strip() != "/activity confirm":
                raise PermissionError
        finally:
            loop.remove_reader(fd)

    op = Operation(protocol, lambda msg: print(msg, file=stdout, flush=True), lambda: True, ask=ask)
    try:
        asyncio.run(op.run(None))
    except KeyboardInterrupt:
        return 130
    return 1
