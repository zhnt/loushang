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
                (sys.executable, "-c", "import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())"),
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


@pytest.mark.parametrize("authorized", [False, True])
def test_large_explicit_input_is_complete_before_eof(tmp_path, authorized):
    import hashlib

    payload = "文\n".encode() * 200_000

    async def scenario():
        async with service(authorized) as backend:
            result = await backend.execute(ExecRequest(
                (sys.executable, "-c",
                 "import sys,hashlib; print(hashlib.sha256(sys.stdin.buffer.read()).hexdigest())"),
                cwd=str(tmp_path), stdin=payload.decode(), timeout_seconds=5,
                effective_environment=tuple(os.environ.items()),
            ))
            assert result.exit_code == 0
            assert result.stdout.strip() == hashlib.sha256(payload).hexdigest()

    asyncio.run(scenario())


@pytest.mark.parametrize("authorized", [False, True])
def test_stop_interrupts_blocked_input_after_first_output(tmp_path, authorized):
    from types import SimpleNamespace

    async def scenario():
        signal = SimpleNamespace(aborted=False)

        def observe(chunk):
            if "ready" in chunk.text:
                signal.aborted = True

        async with service(authorized) as backend:
            async with asyncio.timeout(4):
                result = await backend.execute(ExecRequest(
                    (sys.executable, "-c", "import time; print('ready',flush=True); time.sleep(8)"),
                    cwd=str(tmp_path), stdin="x" * (1024 * 1024), timeout_seconds=6,
                    effective_environment=tuple(os.environ.items()),
                ), signal=signal, on_update=observe)
            assert result.cancelled and not result.timed_out
            assert result.stdout.strip() == "ready"

    asyncio.run(scenario())


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX pipeline syntax")
@pytest.mark.parametrize("authorized", [False, True])
def test_shell_redirection_and_pipeline_override_default_eof(tmp_path, authorized):
    (tmp_path / "source").write_bytes(b"private input\n")

    async def scenario():
        async with service(authorized) as backend:
            result = await backend.execute(ExecRequest(
                ("/bin/sh", "-c", "cat <source | tr a-z A-Z"),
                cwd=str(tmp_path), timeout_seconds=5,
                effective_environment=tuple(os.environ.items()),
            ))
            assert result.exit_code == 0
            assert result.stdout == "PRIVATE INPUT\n"

    asyncio.run(scenario())
