"""Ephemeral rendezvous. No lookup by Mux, client, or session."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from secrets import token_bytes
from typing import Generic, TypeVar

from loushang.appserver.protocol import AppErrorCodeV1, AppServiceError

_Slot = TypeVar("_Slot")


def require(ok: bool) -> None:
    if not ok:
        raise AppServiceError(AppErrorCodeV1.PERMISSION_DENIED)


class Registry(Generic[_Slot]):
    def __init__(self) -> None:
        self.pending: dict[bytes, Offer[_Slot]] = {}


class Offer(Generic[_Slot]):
    def __init__(
        self, table: Registry[_Slot], source: _Slot, name: str, sender: int,
        valid: Callable[[], bool], remove: Callable[[], None],
    ) -> None:
        require(len(table.pending) < 8 and 0 < sender < 2**31)
        self.source, self.name, self.sender = source, name, sender
        self.locator = token_bytes(16)
        self._table, self._valid, self._remove = table, valid, remove
        self._peer = 0
        self._alive: Callable[[], bool] | None = None
        self._release: Callable[[], None] | None = None
        self._received = asyncio.Event()
        self._approved = asyncio.Event()
        self._done = asyncio.Event()
        self._success = self.moving = False
        self._loop = asyncio.get_running_loop()
        self._timer = self._loop.call_later(120, self.cancel)
        table.pending[self.locator] = self

    def _check(self) -> None:
        require(not self._done.is_set() and self._loop.time() < self._timer.when()
                and self._valid() and (self._alive is None or self._alive()))

    def join(
        self, pid: int, alive: Callable[[], bool], release: Callable[[], None],
    ) -> None:
        self._check()
        require(not self._peer and 0 < pid < 2**31 and pid != self.sender and alive())
        self._peer, self._alive, self._release = pid, alive, release
        self._timer.cancel()
        self._timer = self._loop.call_later(55, self.cancel)

    def confirm(self, *, giving: bool) -> None:
        self._check()
        require(bool(self._peer) and giving == self._received.is_set()
                and not self._approved.is_set())
        if giving:
            self._timer.cancel()
            self._timer = self._loop.call_later(10, self.cancel)
            self._approved.set()
        else:
            self._received.set()

    async def recipient(self) -> int:
        await self._received.wait()
        self._check()
        return self._peer

    async def approved(self) -> None:
        await self._approved.wait()
        self._check()

    async def published(self) -> None:
        await self._done.wait()
        require(self._success)

    def ready(self) -> None:
        self._check()
        require(self._approved.is_set() and not self.moving)

    def begin(self) -> None:
        self.moving = True
        self._timer.cancel()
        self._remove()

    def publish(self) -> None:
        require(self.moving and not self._done.is_set() and self._alive is not None and self._alive())
        self._success = True
        self.finish()

    def cancel(self) -> None:
        if not self.moving:
            self.finish()

    def finish(self) -> None:
        if self._done.is_set():
            return
        self._timer.cancel()
        self._table.pending.pop(self.locator, None)
        if not self.moving:
            self._remove()
        if self._release is not None:
            self._release()
        self._done.set()
        self._approved.set()
        self._received.set()


class Port(Generic[_Slot]):
    def __init__(
        self, offer: Callable[[str, int, int, Callable[[], bool]], Offer[_Slot]],
        join: Callable[[bytes, int, Callable[[], bool]], Offer[_Slot]],
    ) -> None:
        self.offer = offer
        self.join = join
