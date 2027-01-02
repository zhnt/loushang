from __future__ import annotations

import asyncio

import pytest

from loushang.harness.workspace.exec.commands import CommandBook


def test_tail_and_generation_are_scoped():
    book = CommandBook()
    command = book.reserve("agent", "a", "digest", 3)
    assert book.reserve("agent", "a", "digest", 3) is command
    with pytest.raises(ValueError):
        book.reserve("agent", "a", "other", 3)
    for _ in range(280):
        command.append("stdout", "字" * 200)
    view = book.read(command.key)
    assert view.gap and sum(len(c.text.encode()) for c in view.chunks) <= 65536
    assert not book.read(command.key, view.cursor).chunks
    with pytest.raises(KeyError):
        CommandBook().stop(command.key)
    book.stop(command.key)
    assert command.aborted
    command.finish("cancelled", None)
    book.stop(command.key)
    command.finish("failed", 1)
    assert book.read(command.key).status == "cancelled"


def test_observer_timeout_leaves_execution_alive():
    async def scenario():
        book = CommandBook()
        command = book.reserve("user", "b", "d", None)
        version = command.version
        await command.wait(version, 0)
        assert not command.aborted
        command.finish("succeeded", 0)
        await command.wait(version, None)
        assert command.done

    asyncio.run(scenario())


def test_capacity_retains_pending_results_and_allows_control():
    book = CommandBook()
    commands = [book.reserve("agent", str(i), "x", 10) for i in range(4)]
    with pytest.raises(RuntimeError):
        book.reserve("agent", "overflow", "x", 10)
    book.stop(commands[0].key)
    assert commands[0].aborted
    book.close()
    assert all(c.aborted for c in commands)
    with pytest.raises(RuntimeError):
        book.reserve("user", "late", "x", 1)


def test_history_capacity_also_bounds_simultaneous_completions():
    book = CommandBook()
    for index in range(32):
        book.reserve("agent", str(index), "digest", None).finish("succeeded", 0)
    commands = [book.reserve("agent", str(index), "digest", None) for index in range(32, 36)]
    for command in reversed(commands):
        command.finish("succeeded", 0)
    assert len(book.snapshots()) == 32
    assert all(book.read(command.key).status == "succeeded" for command in commands)
