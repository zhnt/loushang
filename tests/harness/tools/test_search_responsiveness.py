from __future__ import annotations

from pathlib import Path

import pytest

from loushang.harness.tools.workspace import ToolContext


def _tool_context_provider(*, cwd: str):
    def _provider(*, tool_call_id: str) -> ToolContext:
        return ToolContext(tool_call_id=tool_call_id, cwd=cwd)

    return _provider


@pytest.mark.parametrize("tool_name", ["find", "grep"])
@pytest.mark.parametrize("async_port", [False, True])
def test_search_traversal_keeps_parallel_work_responsive(
    tmp_path, monkeypatch, tool_name, async_port
) -> None:
    import asyncio
    import threading

    from loushang.harness.tools.workspace import (
        create_find_tool_definition,
        create_grep_tool_definition,
        create_ls_tool_definition,
    )
    from loushang.harness.tools.workspace.wrapper import wrap_tool_definition
    from loushang.harness.workspace.operations import LOCAL_TOOL_OPERATIONS

    target = tmp_path / "result.txt"
    target.write_text("needle\n", encoding="utf-8")
    started = threading.Event()
    release = threading.Event()
    owner_thread = threading.get_ident()

    def slow_walk(path, pattern):
        assert threading.get_ident() != owner_thread, (
            "recursive search must not block the event-loop thread"
        )
        started.set()
        assert release.wait(5), "parallel work did not release the search"
        yield target

    monkeypatch.setattr(Path, "rglob", slow_walk)

    class AsyncSearchPort:
        def __getattr__(self, name):
            return getattr(LOCAL_TOOL_OPERATIONS, name)

        async def walk_files(self, path):
            # Session capability adapters resolve on their owning event loop.
            assert threading.get_ident() == owner_thread
            return LOCAL_TOOL_OPERATIONS.walk_files(path)

    operations = AsyncSearchPort() if async_port else LOCAL_TOOL_OPERATIONS
    factory = (
        create_find_tool_definition
        if tool_name == "find"
        else create_grep_tool_definition
    )
    runtime_tool = wrap_tool_definition(
        factory(operations=operations),
        context_provider=_tool_context_provider(cwd=str(tmp_path)),
    )

    async def run():
        search = asyncio.create_task(
            runtime_tool.execute(
                "search",
                {"path": ".", "pattern": "*.txt" if tool_name == "find" else "needle"},
            )
        )
        try:
            if not await asyncio.to_thread(started.wait, 1):
                await search
                pytest.fail("search did not start")
            parallel_ls = wrap_tool_definition(
                create_ls_tool_definition(),
                context_provider=_tool_context_provider(cwd=str(tmp_path)),
            )
            listing = await asyncio.wait_for(parallel_ls.execute("ls", {}), 1)
            assert "result.txt" in listing.content[0].text
            assert not search.done()
        finally:
            release.set()
        return await asyncio.wait_for(search, 2)

    result = asyncio.run(run())
    assert "result.txt" in result.content[0].text
