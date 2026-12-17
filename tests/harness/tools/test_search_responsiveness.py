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


def _grep_tool_with_operations(
    operations, *, cwd: Path, operation_binding=None, options=None
):
    from loushang.harness.tools.workspace import create_grep_tool_definition
    from loushang.harness.tools.workspace.wrapper import wrap_tool_definition

    def _provider(*, tool_call_id: str) -> ToolContext:
        return ToolContext(
            tool_call_id=tool_call_id,
            cwd=str(cwd),
            operation_binding=operation_binding,
        )

    return wrap_tool_definition(
        create_grep_tool_definition(operations=operations, options=options),
        context_provider=_provider,
    )


@pytest.mark.parametrize("single_file", [False, True])
def test_grep_sync_read_text_keeps_parallel_work_responsive(
    tmp_path, single_file
) -> None:
    import asyncio
    import threading

    from loushang.harness.tools.workspace import create_ls_tool_definition
    from loushang.harness.tools.workspace.wrapper import wrap_tool_definition
    from loushang.harness.workspace.operations import LOCAL_TOOL_OPERATIONS

    target = tmp_path / "result.txt"
    target.write_text("needle\n", encoding="utf-8")
    started = threading.Event()
    release = threading.Event()
    owner_thread = threading.get_ident()

    class BlockingReadOperations:
        def __getattr__(self, name):
            return getattr(LOCAL_TOOL_OPERATIONS, name)

        def read_text(self, path, *, newline=None):
            assert threading.get_ident() != owner_thread, (
                "synchronous read_text must not run on the event-loop thread"
            )
            started.set()
            assert release.wait(5), "parallel work did not release the grep read"
            return LOCAL_TOOL_OPERATIONS.read_text(path, newline=newline)

    runtime_tool = _grep_tool_with_operations(BlockingReadOperations(), cwd=tmp_path)

    async def run():
        search = asyncio.create_task(
            runtime_tool.execute(
                "grep-blocking-read",
                {
                    "path": "result.txt" if single_file else ".",
                    "pattern": "needle",
                    "literal": True,
                },
            )
        )
        try:
            if not await asyncio.to_thread(started.wait, 1):
                await search
                pytest.fail("grep did not reach read_text")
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
    assert "result.txt:1:needle" in result.content[0].text


def test_grep_session_capability_port_offloads_sync_read_text(tmp_path) -> None:
    import asyncio
    import threading

    from loushang.harness.session.workspace_capability_ports import (
        SessionWorkspaceCapabilityPorts,
    )
    from loushang.harness.tools.workspace import GrepToolOptions
    from loushang.harness.tools.workspace.factory import ToolsOptions
    from loushang.harness.workspace.operations import LOCAL_TOOL_OPERATIONS

    target = tmp_path / "result.txt"
    target.write_text("needle\n", encoding="utf-8")
    owner_thread = threading.get_ident()
    read_threads: list[int] = []

    class SyncSearchOperations:
        def __getattr__(self, name):
            return getattr(LOCAL_TOOL_OPERATIONS, name)

        def read_text(self, path, *, newline=None):
            read_threads.append(threading.get_ident())
            return LOCAL_TOOL_OPERATIONS.read_text(path, newline=newline)

    async def ensure_mounted() -> None:
        return None

    ports = SessionWorkspaceCapabilityPorts(ensure_mounted)
    sync_operations = SyncSearchOperations()
    ports._tool_options = ToolsOptions(
        find_operations=sync_operations,
        grep_operations=sync_operations,
    )
    runtime_tool = _grep_tool_with_operations(
        None,
        cwd=tmp_path,
        operation_binding=ports.operation_bindings["grep_operations"],
        options=GrepToolOptions(external_tool_policy="never"),
    )

    result = asyncio.run(
        runtime_tool.execute(
            "grep-session-port",
            {"path": "result.txt", "pattern": "needle", "literal": True},
        )
    )
    assert "result.txt:1:needle" in result.content[0].text
    assert read_threads and all(tid != owner_thread for tid in read_threads)


@pytest.mark.parametrize("context", [0, 1])
def test_grep_fallback_checks_abort_signal_during_scan_and_render(
    tmp_path, context
) -> None:
    import asyncio
    from types import SimpleNamespace

    from loushang.harness.workspace.operations import LOCAL_TOOL_OPERATIONS

    for name in ("a.txt", "b.txt", "c.txt"):
        (tmp_path / name).write_text("before\nneedle\nafter\n", encoding="utf-8")
    signal = SimpleNamespace(aborted=False)
    read_paths: list[str] = []

    class AbortingReadOperations:
        def __getattr__(self, name):
            return getattr(LOCAL_TOOL_OPERATIONS, name)

        def read_text(self, path, *, newline=None):
            read_paths.append(Path(path).name)
            if context == 0 or len(read_paths) >= 2:
                signal.aborted = True
            return LOCAL_TOOL_OPERATIONS.read_text(path, newline=newline)

    runtime_tool = _grep_tool_with_operations(AbortingReadOperations(), cwd=tmp_path)

    with pytest.raises(RuntimeError, match="Operation aborted"):
        asyncio.run(
            runtime_tool.execute(
                "grep-abort",
                {"path": ".", "pattern": "needle", "literal": True, "context": context},
                signal=signal,
            )
        )
    expected_reads = 1 if context == 0 else 2
    assert len(read_paths) == expected_reads


def test_grep_context_rereads_each_matched_file_at_most_once(tmp_path) -> None:
    import asyncio

    from loushang.harness.workspace.operations import LOCAL_TOOL_OPERATIONS

    target = tmp_path / "app.py"
    target.write_text("needle\nbefore\nneedle\nneedle\n", encoding="utf-8")
    read_paths: list[str] = []

    class CountingReadOperations:
        def __getattr__(self, name):
            return getattr(LOCAL_TOOL_OPERATIONS, name)

        def read_text(self, path, *, newline=None):
            read_paths.append(Path(path).name)
            return LOCAL_TOOL_OPERATIONS.read_text(path, newline=newline)

    runtime_tool = _grep_tool_with_operations(CountingReadOperations(), cwd=tmp_path)
    result = asyncio.run(
        runtime_tool.execute(
            "grep-context-dedup",
            {"path": ".", "pattern": "needle", "literal": True, "context": 1},
        )
    )
    assert result.content[0].text.splitlines() == [
        "app.py:1:needle",
        "app.py-2-before",
        "app.py-2-before",
        "app.py:3:needle",
        "app.py-4-needle",
        "app.py-3-needle",
        "app.py:4:needle",
    ]
    # One read during the search pass, and at most one cached re-read for all
    # context windows of that file during rendering (previously 1 + 3 reads).
    assert read_paths == ["app.py", "app.py"]


def test_grep_large_file_matching_keeps_heartbeat_responsive(tmp_path) -> None:
    import asyncio

    lines = ["padding line %d" % i for i in range(60_000)]
    lines.append("needle")
    (tmp_path / "large.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    runtime_tool = _grep_tool_with_operations(None, cwd=tmp_path)
    heartbeats = 0
    stop = False

    async def heartbeat() -> None:
        nonlocal heartbeats
        while not stop:
            heartbeats += 1
            await asyncio.sleep(0)

    async def run():
        nonlocal stop
        beat = asyncio.create_task(heartbeat())
        try:
            return await asyncio.wait_for(
                runtime_tool.execute(
                    "grep-large-file",
                    {
                        "path": "large.txt",
                        "pattern": r"needl[e]",
                        "literal": False,
                    },
                ),
                5,
            )
        finally:
            stop = True
            await beat

    result = asyncio.run(run())
    assert "large.txt:60001:needle" in result.content[0].text
    assert heartbeats > 1
