"""Terminal-local controls for independently stoppable service activity."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import TYPE_CHECKING

from ._projection import ActivityView
from ._service import Operation, ServiceBindings

if TYPE_CHECKING:
    from loushang.harnesstui.mux.model import HostedMuxState
    from loushang.harnesstui.mux.shell import HostedMuxShellV1


class Operations:
    def __init__(self, shell: HostedMuxShellV1, protocol: Callable[[], ServiceBindings]) -> None:
        self.shell, self.protocol = shell, protocol
        self._serial = 0
        self._sources: dict[int, ActivityView] = {}
        self.work: dict[int, tuple[Operation, asyncio.Task[None]]] = {}

    def command(self, args: list[str]) -> None:
        if args == ["confirm"]:
            for op, _ in self.work.values():
                if op.pending and not op.stopping.is_set():
                    op.pending.set()
                    return
            self.shell.notice = "No pending service confirmation"
        elif not args:
            self.shell.notice = " | ".join(f"{i} {op.status}" for i, (op, _) in self.work.items())
        elif args[0] == "stop":
            for number, (op, task) in tuple(self.work.items()):
                if len(args) == 1 or args[1:] == [str(number)]:
                    if op.committed:
                        self.shell.notice = "Final confirmation sent | awaiting control status"
                        continue
                    op.stopping.set()
                    op.status = "Stopping"
                    self.shell.notice = f"{number} stopping | confirmation pending"
                    if not op.active and not task.cancelling():
                        task.cancel()
        elif len(self.work) >= 8 or any(not op.active or op.stopping.is_set() for op, _ in self.work.values()):
            self.shell.notice = "Service activity busy"
        elif args == ["handoff"]:
            self._start(None, handoff=True)
        elif args == ["service", "watch"] and not any(op.reader for op, _ in self.work.values()):
            self._start(None)
        elif len(args) == 3 and args[:2] == ["service", "share"]:
            self._start(args[-1])
        else:
            self.shell.notice = "/activity service watch | service share CODE | handoff | confirm | stop N"

    def _poll(self, state: HostedMuxState | None) -> None:
        for key, view in self._sources.items():
            if not self.work[key][0].committed and not view.current(state):
                view.close()
                self.command(["stop", str(key)])

    def _start(self, code: str | None, *, handoff: bool = False) -> None:
        protocol = self.protocol()
        if (code and not protocol.offer) or (handoff and not protocol.give):
            self.shell.notice = "Start lmux new or attach with --service-activity to share"
            return
        self._serial += 1
        key = self._serial
        shell, state = self.shell, self.shell.state
        view = ActivityView(shell, state) if code or handoff else None

        if view:
            self._sources[key] = view
            shell.activity = self._poll

        def report(message: str) -> None:
            if not shell.exit_requested:
                shell.notice = f"{key} {message}"

        def active() -> bool:
            return view.current(shell.state) if view else not shell.exit_requested

        op = Operation(protocol, report, active)

        def retire() -> None:
            if shell.state is state:
                shell.exit_requested = True

        task = asyncio.create_task(
            op.handoff(state.attachment_id, state.controller_generation, retire)
            if handoff else op.run(code, state.attachment_id, state.controller_generation)
        )
        self.work[key] = (op, task)

        def done(finished: asyncio.Task[None]) -> None:
            self.work.pop(key, None)
            if self._sources.pop(key, None) and not self._sources:
                shell.activity = None
            if finished.cancelled():
                report("Pairing cancelled")
            elif finished.exception() is not None:
                report("Service activity cleanup incomplete")

        task.add_done_callback(done)
        report("Service activity pairing")

    async def close(self) -> None:
        self.command(["stop"])
        for op, task in self.work.values():
            if op.committed:
                task.cancel()
        await asyncio.gather(*(task for _, task in self.work.values()), return_exceptions=True)
