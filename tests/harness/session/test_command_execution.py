"""Session command admission, tool ordering and completion delivery."""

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


def test_yielded_command_only_delays_its_batch_sibling():
    """Returning running must not let a sibling race the unfinished process."""
    from loushang.harness.tools.execution import PreparedToolAction
    from loushang.harness.tools.workspace.authorization import (
        WorkspaceToolAuthorizationGateway,
    )

    async def scenario():
        commands = SessionCommands(first_wait_seconds=0)
        gateway = WorkspaceToolAuthorizationGateway(policy_evaluator=None, commands=commands)
        signal = AbortSignal()
        work = signal.pending_work = PendingWork()
        work.start_batch(2)
        release = asyncio.Event()
        launches = []

        async def run(admitted, context):
            launches.append(context.tool_call_id)
            await release.wait()
            return AgentToolResult(content=[], details={})

        def execute(call_id, owner=signal):
            return gateway.execute(
                PreparedToolAction("bash", {}, action().execution_arguments, None),
                run, AuthorizedToolContext(tool_call_id=call_id, signal=owner),
            )

        first = await execute("first")
        assert first.details["status"] == "running"
        retry = await asyncio.wait_for(execute("first"), 1)
        assert retry.details == first.details
        foreign = AbortSignal()
        foreign.pending_work = PendingWork()
        with pytest.raises(RuntimeError, match="still running"):
            await asyncio.wait_for(execute("foreign", foreign), 1)
        second = asyncio.create_task(execute("second"))
        await asyncio.sleep(0)
        assert not second.done() and launches == ["first"]
        release.set()
        await asyncio.wait_for(second, 1)
        work.end_batch()
        assert not commands.pending_batch
        assert launches == ["first", "second"]
        assert [entry.status for entry in commands.book.snapshots()] == ["succeeded"] * 2

    asyncio.run(scenario())


@pytest.mark.parametrize("mutation", ["edit", "write"])
def test_yielded_command_delays_batch_mutation_but_allows_read(tmp_path, mutation):
    """File tools can read during a yielded command but must wait to mutate."""
    from loushang.harness.tools.execution import ToolExecutionHost
    from loushang.harness.tools.workspace import (
        ToolContext,
        create_edit_tool_definition,
        create_read_tool_definition,
        create_write_tool_definition,
    )
    from loushang.harness.tools.workspace.authorization import (
        WorkspaceToolAuthorizationGateway,
    )
    from loushang.harness.tools.workspace.wrapper import wrap_tool_definition

    async def scenario():
        commands = SessionCommands(first_wait_seconds=0)
        host = ToolExecutionHost(WorkspaceToolAuthorizationGateway(None, commands=commands))
        signal = AbortSignal()
        work = signal.pending_work = PendingWork()
        work.start_batch(3)
        release = asyncio.Event()
        target = tmp_path / "notes.txt"
        target.write_text("before", encoding="utf-8")

        async def run(context):
            await release.wait()
            return AgentToolResult(content=[], details={})

        def tool(create):
            return wrap_tool_definition(
                create(), execution_host=host,
                context_provider=lambda *, tool_call_id: ToolContext(
                    tool_call_id=tool_call_id, cwd=str(tmp_path),
                ),
            )

        first = await commands.execute(
            action(), AuthorizedToolContext(tool_call_id="first", signal=signal), run,
        )
        assert first.details["status"] == "running"
        read = tool(create_read_tool_definition)
        result = await asyncio.wait_for(read.execute("read", {"path": target.name}, signal), 1)
        assert result.content[0].text == "before"
        if mutation == "edit":
            writer = tool(create_edit_tool_definition)
            args = {"edits": [{"oldText": "before", "newText": "after"}]}
        else:
            writer = tool(create_write_tool_definition)
            args = {"content": "after"}
        pending = asyncio.create_task(writer.execute(mutation, {"path": target.name, **args}, signal))
        await asyncio.sleep(0)
        assert not pending.done() and target.read_text(encoding="utf-8") == "before"
        release.set()
        await asyncio.wait_for(pending, 1)
        work.end_batch()
        assert target.read_text(encoding="utf-8") == "after"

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


def test_wait_interruption_and_uncommitted_result_preserve_delivery():
    async def scenario():
        work = PendingWork()
        signal = AbortSignal()
        signal.pending_work = work
        commands = SessionCommands(first_wait_seconds=0)
        release = asyncio.Event()

        async def run(context):
            await release.wait()
            context.on_update.chunk("stderr", "final-output")
            return AgentToolResult(content=[], details={})

        initial = await commands.execute(
            action(), AuthorizedToolContext(tool_call_id="first", signal=signal), run,
        )
        key = initial.details["command_id"]
        tool, = work.tools([])
        assert work.tools([tool]) == [tool]
        with pytest.raises(ValueError, match="unavailable"):
            await tool.execute("foreign", {"work_id": key}, AbortSignal())
        with pytest.raises(ValueError, match="unavailable"):
            await tool.execute("unknown", {"work_id": "missing"}, signal)
        waiting = asyncio.create_task(tool.execute("second", {"work_id": key}, signal))
        asyncio.get_running_loop().call_soon(work.wake)
        returned = await asyncio.wait_for(waiting, 1)
        assert not returned.details["done"]
        assert commands.book.read(key).status == "running"
        work.consumed()
        release.set()
        final = await tool.execute("third", {"work_id": key}, signal)
        assert final.details["done"]
        assert "final-output" in final.content[0].text
        with pytest.raises(ValueError, match="claimed"):
            await tool.execute("duplicate", {"work_id": key}, signal)
        # A failed append must not lose the terminal message.
        work.commit_waits([])
        message, = await work.collect(settle=False)
        assert "final-output" in message.content
        work.acknowledge(message)
        assert not work.pending and not work.tools([])
        assert not await work.collect(settle=True)

    asyncio.run(scenario())


def test_busy_and_retries_do_not_create_phantom_records_or_lose_first_stop():
    from dataclasses import replace

    async def scenario():
        commands = SessionCommands(first_wait_seconds=30)
        signal = AbortSignal()
        signal.pending_work = PendingWork()
        ctx = AuthorizedToolContext(tool_call_id="stable", signal=signal)
        started = asyncio.Event()
        release = asyncio.Event()
        launches = []

        async def late_exit(context):
            launches.append(context.tool_call_id)
            started.set()
            await release.wait()
            return AgentToolResult(content=[], details={"exit_code": 0})

        task = asyncio.create_task(commands.execute(action(), ctx, late_exit))
        await started.wait()
        entry, = commands.book.snapshots()
        retry = await commands.execute(action(), ctx, late_exit)
        assert retry.details == {"command_id": entry.key, "status": "running"}
        with pytest.raises(ValueError, match="Mismatched"):
            await commands.execute(replace(action(), fingerprint="changed"), ctx, late_exit)
        with pytest.raises(RuntimeError, match="still running"):
            await commands.execute(action(), replace(ctx, tool_call_id="second"), late_exit)
        assert len(commands.book.snapshots()) == 1
        assert launches == ["stable"]
        commands.book.stop(entry.key)
        release.set()
        with pytest.raises(RuntimeError, match="Command aborted") as stopped:
            await task
        assert stopped.value.tool_result_details["cancelled"]
        assert commands.book.read(entry.key).status == "cancelled"
        assert not signal.aborted

    asyncio.run(scenario())
