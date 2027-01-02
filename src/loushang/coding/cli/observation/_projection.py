"""One request borrows one subsequent successful control poll."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from loushang.harnesstui.mux.model import HostedMuxState
    from loushang.harnesstui.mux.shell import HostedMuxShellV1


class ActivityView:
    def __init__(self, shell: HostedMuxShellV1, state: HostedMuxState) -> None:
        self._shell = shell
        self._state = state
        self._generation = state.controller_generation
        self._attachment = state.attachment_id
        self._confirmed = asyncio.Event()
        self._closed = False

    def current(self, state: HostedMuxState | None) -> bool:
        return (
            not self._closed and not self._shell.exit_requested
            and state is self._state and self._shell.state is state
            and state.controller_generation == self._generation
            and state.attachment_id == self._attachment
            and not state.snapshot_required
        )

    def confirm(self) -> None:
        self._confirmed.set()

    async def prepare(self) -> None:
        if self._closed:
            raise RuntimeError("observation ended")
        self._confirmed.clear()
        await self._confirmed.wait()

    def read(self) -> tuple[int, ...]:
        if not self.current(self._state) or not self._confirmed.is_set():
            raise RuntimeError("activity unavailable")
        self._confirmed.clear()
        return tuple(window.last_cursor for window in self._state.windows)

    def close(self) -> None:
        self._closed = True
        self._confirmed.set()
