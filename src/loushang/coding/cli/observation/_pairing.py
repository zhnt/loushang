"""On-demand local activity binding for an already running terminal."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol, TextIO

from ._operations import Operations
from ._projection import ActivityView
from ._service import ServiceBindings

if TYPE_CHECKING:
    from loushang.harnesstui.mux.model import HostedMuxState
    from loushang.harnesstui.mux.shell import HostedMuxShellV1


class _Reader(Protocol):
    async def read(self) -> tuple[int, ...]: ...
    async def close(self) -> None: ...


class _Server(Protocol):
    async def serve(self) -> None: ...
    def revoke(self) -> None: ...
    async def close(self) -> None: ...


class _Runner(Protocol):
    async def __call__(
        self, shell: HostedMuxShellV1, *, stdin: TextIO, stdout: TextIO, startup_deadline: float,
    ) -> int: ...


@dataclass(frozen=True)
class ProtocolBindings:
    reader: Callable[[asyncio.StreamReader, asyncio.StreamWriter], _Reader]
    server: Callable[[asyncio.StreamReader, asyncio.StreamWriter, ActivityView], _Server]


async def _watch(protocol: ProtocolBindings, report: Callable[[str], None]) -> None:
    from ._local import channel

    async with channel(None, lambda code: report(f"Pair within 120s: {code}")) as streams:
        reader = protocol.reader(*streams)
        previous = None
        try:
            while True:
                cursors = await reader.read()
                if cursors != previous:
                    changed: list[str] = [] if previous is None else [
                        str(i) for i, cursor in enumerate(cursors, 1) if cursor != previous[i - 1]
                    ]
                    report(f"Read only | sessions: {len(cursors)} | last change: {', '.join(changed) or '-'}")
                    previous = cursors
                await asyncio.sleep(1)
        finally:
            await reader.close()


def observe_once(protocol: ProtocolBindings, stdout: TextIO) -> int:
    try:
        asyncio.run(_watch(protocol, lambda line: print(line, file=stdout, flush=True)))
    except KeyboardInterrupt:
        return 130
    except Exception:
        print("Activity disconnected", file=stdout, flush=True)
        return 1
    return 0


class Pairing:
    def __init__(
        self, shell: HostedMuxShellV1, protocol: Callable[[], ProtocolBindings],
        service: Callable[[], ServiceBindings] | None = None,
    ) -> None:
        self._operations = Operations(shell, service) if service else None
        self.shell, self._protocol = shell, protocol
        self._status = "/activity watch | share CODE | stop"
        self.task: asyncio.Task[None] | None = None
        self.view: ActivityView | None = None
        self._server: _Server | None = None

    def _report(self, message: str) -> None:
        self._status = self.shell.notice = message

    def command(self, args: list[str]) -> None:
        if self._operations and (self._operations.work or args[:1] in (["service"], ["confirm"], ["handoff"])):
            if self.task and not self.task.done():
                self.shell.notice = "Activity busy | /activity stop"
            else:
                self._operations.command(args)
            return
        if not args:
            self.shell.notice = self._status
        elif args == ["stop"]:
            self.stop()
        elif self.task and not self.task.done():
            self.shell.notice = "Activity busy | /activity stop"
        elif args == ["watch"]:
            self._begin(None)
        elif len(args) == 2 and args[0] == "share" and not self.shell.state.snapshot_required:
            self._begin(args[1])
        else:
            self.shell.notice = "/activity watch | share CODE | stop"

    def _begin(self, code: str | None) -> None:
        self._report("Activity pairing")
        if code is not None:
            self.view = ActivityView(self.shell, self.shell.state)
            self.shell.activity = self.poll
        work = self._run(code)
        try:
            self.task = asyncio.create_task(work)
        except Exception:
            work.close()
            self._revoke()
            self._report("Activity unavailable")

    def poll(self, state: HostedMuxState | None) -> None:
        if self.view and self.view.current(state):
            self.view.confirm()
        else:
            self.stop()

    def _revoke(self) -> None:
        self.shell.activity = None
        if self.view:
            self.view.close()
            self.view = None
        if self._server:
            self._server.revoke()
            self._server = None

    def stop(self) -> None:
        self._revoke()
        if self.task and not self.task.done() and not self.task.cancelling():
            self.task.cancel()
        self._report("Activity stopped")

    async def _run(self, code: str | None) -> None:
        from ._local import channel

        try:
            protocol = self._protocol()
            if code is None:
                await _watch(protocol, self._report)
            else:
                async with channel(code, self._report) as (reader, writer):
                    view = self.view
                    if view is None or not view.current(self.shell.state):
                        return
                    server = self._server = protocol.server(reader, writer, view)
                    try:
                        self._report("Sharing activity | /activity stop")
                        await server.serve()
                    finally:
                        await server.close()
        except Exception:
            self._report("Activity unavailable or disconnected")
        else:
            self._report("Activity disconnected")
        finally:
            self._revoke()

    async def close(self) -> None:
        self.shell.activity_command = None
        if self._operations and self._operations.work:
            await self._operations.close()
        if self.task:
            self.stop()
            await asyncio.gather(self.task, return_exceptions=True)


def bind_activity(
    runner: _Runner, protocol: Callable[[], ProtocolBindings],
    service: Callable[[], ServiceBindings] | None = None,
) -> _Runner:
    async def run(
        shell: HostedMuxShellV1, *, stdin: TextIO, stdout: TextIO, startup_deadline: float,
    ) -> int:
        pairing = Pairing(shell, protocol, service)
        shell.activity_command = pairing.command
        try:
            return await runner(shell, stdin=stdin, stdout=stdout, startup_deadline=startup_deadline)
        finally:
            await pairing.close()

    return run
