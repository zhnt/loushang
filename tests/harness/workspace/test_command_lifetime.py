from __future__ import annotations

import asyncio
import os
import sys
import time
from contextlib import asynccontextmanager

import pytest

from loushang.harness.workspace.exec import (
    AuthorizedProcessExecBackend,
    ExecRequest,
    ExecService,
)
from loushang.harness.workspace.process.host import ProcessHost


@asynccontextmanager
async def service(authorized):
    if not authorized:
        yield ExecService()
        return
    host = ProcessHost()

    class Launcher:
        async def start(self, request, **kwargs):
            return await host.start(request)

    try:
        yield ExecService(backend=AuthorizedProcessExecBackend(Launcher()))
    finally:
        await host.close()


@pytest.mark.parametrize("authorized", [False, True])
@pytest.mark.parametrize("content", [None, "", "hello\n"])
def test_input_is_explicit(tmp_path, authorized, content, monkeypatch):
    # Supply a readable parent descriptor without changing pytest's own stdin.
    spawn = asyncio.create_subprocess_exec
    source = tmp_path / "parent"
    source.write_bytes(b"private")

    async def launch(*args, **kwargs):
        with source.open("rb") as parent:
            if kwargs.get("stdin") is None:
                kwargs["stdin"] = parent
            return await spawn(*args, **kwargs)

    monkeypatch.setattr(asyncio, "create_subprocess_exec", launch)

    async def scenario():
        async with service(authorized) as exec_service:
            result = await exec_service.execute(ExecRequest(
                (sys.executable, "-c", "import sys; sys.stdout.write(sys.stdin.read())"),
                cwd=str(tmp_path), stdin=content, timeout_seconds=3,
                effective_environment=tuple(os.environ.items()),
            ))
            assert result.exit_code == 0
            assert result.stdout == (content or "")

    asyncio.run(scenario())


@pytest.mark.parametrize("authorized", [False, True])
def test_timeout_applies_while_input_is_blocked(tmp_path, authorized):
    async def scenario():
        async with service(authorized) as exec_service:
            start = time.monotonic()
            result = await exec_service.execute(ExecRequest(
                (sys.executable, "-c", "import time; time.sleep(3)"),
                cwd=str(tmp_path), stdin="x" * (1024 * 1024), timeout_seconds=0.2,
                effective_environment=tuple(os.environ.items()),
            ))
            assert result.timed_out
            assert time.monotonic() - start < 2.5

    asyncio.run(scenario())
