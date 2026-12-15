from __future__ import annotations

import asyncio

import pytest

from loushang.agent.agent import AbortSignal
from loushang.agent.pending_work import PendingWork
from loushang.agent.types import AgentToolResult
from loushang.harness.session.command_execution import SessionCommands
from loushang.harness.tools.execution import AuthorizedToolAction, AuthorizedToolContext
from loushang.harness.tools.workspace.command_updates import CommandUpdates
from loushang.harness.workspace.exec import ExecRequest


def action():
    return AuthorizedToolAction(
        tool_name="bash", authorization_arguments={}, execution_arguments={
            "request": ExecRequest(("unit",)),
        }, cwd=None, fingerprint="digest",
    )


@pytest.mark.parametrize("wake", ["steer", "budget"])
def test_yield_then_single_completion(wake):
    async def scenario():
        work = PendingWork()
        signal = AbortSignal()
        signal.pending_work = work
        commands = SessionCommands(first_wait_seconds=30 if wake == "steer" else 0)
        release = asyncio.Event()
        started = asyncio.Event()
        updates = []

        async def run(context):
            started.set()
            await release.wait()
            context.on_update.chunk("stdout", "late")
            context.on_update("should not reach a returned tool")
            return AgentToolResult(content=[], details={})

        invocation = asyncio.create_task(commands.execute(
            action(), AuthorizedToolContext(tool_call_id="call", signal=signal, on_update=updates.append), run,
        ))
        await started.wait()
        if wake == "steer":
            work.wake()
        result = await asyncio.wait_for(invocation, 1)
        assert result.details["status"] == "running"
        work.consumed()
        assert work.pending and not await work.collect(settle=False)
        release.set()
        messages = await asyncio.wait_for(work.collect(settle=True), 1)
        assert len(messages) == 1 and "late" in messages[0].content
        assert work.pending
        work.acknowledge(messages[0])
        assert not updates
        assert not await work.collect(settle=True)
        assert commands.book.read(result.details["command_id"]).status == "succeeded"

    asyncio.run(scenario())


def test_user_shell_stays_foreground_and_targeted_stop_does_not_abort_turn():
    async def scenario():
        signal = AbortSignal()
        signal.pending_work = PendingWork()
        commands = SessionCommands(first_wait_seconds=0)
        started = asyncio.Event()
        release = asyncio.Event()

        async def run(context):
            started.set()
            await release.wait()
            assert context.signal.aborted
            raise RuntimeError("stopped")

        invocation = asyncio.create_task(commands.execute(
            action(), AuthorizedToolContext(tool_call_id="call", signal=signal, on_update=CommandUpdates(None, user=True)), run,
        ))
        await started.wait()
        entry, = commands.book.snapshots()
        assert entry.origin == "user" and not invocation.done()
        commands.book.stop(entry.key)
        release.set()
        with pytest.raises(RuntimeError, match="stopped"):
            await invocation
        assert not signal.aborted and not signal.pending_work.pending
        assert commands.book.read(entry.key).status == "cancelled"

    asyncio.run(scenario())


def test_unconfirmed_cleanup_is_lost_even_if_backend_later_returns():
    async def scenario():
        commands = SessionCommands(drain_seconds=0.01)
        started = asyncio.Event()
        release = asyncio.Event()

        async def stalled(context):
            started.set()
            try:
                await release.wait()
            except asyncio.CancelledError:
                await release.wait()
            return AgentToolResult(content=[], details={})

        task = asyncio.create_task(commands.execute(
            action(), AuthorizedToolContext(tool_call_id="call"), stalled,
        ))
        await started.wait()
        try:
            with pytest.raises(RuntimeError, match="cleanup unconfirmed"):
                await commands.close()
            assert commands.book.snapshots()[0].status == "lost"
        finally:
            release.set()
            with pytest.raises(RuntimeError, match="cleanup unconfirmed"):
                await task
        assert commands.book.snapshots()[0].status == "lost"
        await commands.close()

    asyncio.run(scenario())


def test_turn_abort_releases_yielded_command_through_its_owner():
    async def scenario():
        work = PendingWork()
        signal = AbortSignal()
        signal.pending_work = work
        commands = SessionCommands(first_wait_seconds=0)
        started = asyncio.Event()

        async def run(context):
            started.set()
            while not context.signal.aborted:
                await asyncio.sleep(0)
            raise RuntimeError("aborted")

        invocation = asyncio.create_task(commands.execute(
            action(), AuthorizedToolContext(tool_call_id="tool", signal=signal), run,
        ))
        await started.wait()
        result = await invocation
        assert result.details["status"] == "running"
        await asyncio.wait_for(work.close(), 1)
        assert not work.pending
        assert commands.book.snapshots()[0].status == "cancelled"
        assert not await work.collect(settle=True)

    asyncio.run(scenario())
