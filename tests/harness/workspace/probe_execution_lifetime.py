"""Explicit 11H2 checks for the ordinary local process path and Session exclusion."""

from __future__ import annotations

import asyncio
import sys

import pytest

from loushang.agent.types import AgentToolResult
from loushang.harness.effects import FilesystemEffect
from loushang.harness.session.command_execution import SessionCommands
from loushang.harness.tools.execution import AuthorizedToolAction, AuthorizedToolContext
from loushang.harness.workspace.exec import ExecRequest, ExecService
from loushang.harness.workspace.exec import service as backend


@pytest.mark.parametrize("outcome", ["idle", "release", "error"])
def test_cancel_during_post_exit_drain(tmp_path, monkeypatch, outcome):
    """Wait for the actual output task, even if its caller is cancelled twice."""
    async def scenario():
        draining = asyncio.Event()
        started = asyncio.Event()
        release = asyncio.Event()
        readers = []
        processes = []
        drain = backend._drain_output_tasks
        failure = RuntimeError("output delivery failed")

        async def observe(process, tasks, **kwargs):
            processes.append(process)
            readers.extend(tasks)
            draining.set()
            return await drain(process, tasks, **kwargs)

        async def update(chunk):
            assert chunk.text.strip() == "ready"
            started.set()
            await release.wait()
            if outcome == "error":
                raise failure

        monkeypatch.setattr(backend, "_drain_output_tasks", observe)
        operation = asyncio.create_task(ExecService().execute(
            ExecRequest((sys.executable, "-c", "print('ready')"), cwd=str(tmp_path)),
            on_update=update,
        ))
        try:
            async with asyncio.timeout(10):
                await started.wait()
                await draining.wait()
                process, = processes
                assert process.returncode == 0
                assert not readers[0].done()
                operation.cancel()
                if outcome != "idle":
                    await asyncio.sleep(0)
                    operation.cancel()
                    release.set()
                expected = RuntimeError if outcome == "error" else asyncio.CancelledError
                with pytest.raises(expected) as caught:
                    await operation
                if outcome == "error":
                    assert caught.value is failure
                assert all(task.done() for task in readers)
                assert process.stdout._transport.is_closing()
                assert process.stderr._transport.is_closing()
        finally:
            release.set()
            if not operation.done():
                operation.cancel()
            await asyncio.gather(operation, *readers, return_exceptions=True)

    asyncio.run(scenario())


def test_lost_command_keeps_writer_excluded_until_cleanup(tmp_path):
    async def scenario():
        commands = SessionCommands(drain_seconds=0.01)
        started = asyncio.Event()
        release = asyncio.Event()
        target = tmp_path / "must-not-write"
        command = AuthorizedToolAction("bash", {}, {"request": ExecRequest(("unit",))}, None, "cmd")
        writer = AuthorizedToolAction(
            "write", {}, {}, None, "write", effects=(FilesystemEffect("write", (str(target),)),),
        )

        async def stalled(context):
            started.set()
            try:
                await release.wait()
            except asyncio.CancelledError:
                await release.wait()
            return AgentToolResult(content=[], details={})

        async def write(context):
            target.touch()

        task = asyncio.create_task(commands.execute(
            command, AuthorizedToolContext(tool_call_id="cmd"), stalled,
        ))
        try:
            await asyncio.wait_for(started.wait(), 2)
            with pytest.raises(RuntimeError, match="cleanup unconfirmed"):
                await commands.close()
            assert commands.book.snapshots()[0].status == "lost"
            with pytest.raises(RuntimeError, match="still running"):
                await commands.execute(writer, AuthorizedToolContext(tool_call_id="write"), write)
            assert not target.exists()
        finally:
            release.set()
            await asyncio.gather(task, return_exceptions=True)
        with pytest.raises(RuntimeError, match="cleanup unconfirmed"):
            await task
        await commands.close()
        item, = commands.book.snapshots()
        assert item.status == "lost"

    asyncio.run(scenario())
