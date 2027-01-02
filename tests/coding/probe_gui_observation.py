"""Explicit 11I3 acceptance. Pair the actual clients without a running model."""

from __future__ import annotations

import asyncio
import os
from contextlib import asynccontextmanager

import pytest

from loushang.appserver.protocol import (
    AppErrorCodeV1,
    AppServiceError,
    MuxAttachV1,
    SessionScopeV1,
)
from loushang.coding.cli import lmux, observation
from loushang.coding.cli.lmux_command import _protocol
from loushang.harnesstui.mux.shell import HostedMuxShellV1
from tests.appservice.test_client_scope import _fixture
from tests.appservice.test_runtime import FINGERPRINT


def test_explicit_observe(monkeypatch):
    monkeypatch.setattr(lmux, "_observe", lambda out: 42)
    monkeypatch.setattr(lmux, "_load_command", lambda: pytest.fail("managed Host loaded"))
    assert lmux.main(["observe"]) == 42
    with pytest.raises(SystemExit):
        lmux.main(["observe", "-t", "dev"])


@asynccontextmanager
async def _terminal():
    service, _, first, second, selector, _, session = await _fixture()
    shell = HostedMuxShellV1(
        first, selector=selector, product_id="coding", scopes=((SessionScopeV1.CWD, FINGERPRINT),),
    )
    try:
        await shell.start()
        with pytest.raises(AppServiceError) as busy:
            await second.attach_mux(MuxAttachV1(selector))
        assert busy.value.code is AppErrorCodeV1.ALREADY_ATTACHED
        yield shell, session
    finally:
        await shell.close()
        await service.close()



@asynccontextmanager
async def _rust(*args):
    path = os.getenv("LOUSHANG_OBSERVER_PROBE")
    if not path:
        pytest.skip("build gui/tests/observation_pipe.rs and set LOUSHANG_OBSERVER_PROBE")
    child = await asyncio.create_subprocess_exec(path, *args, stdout=asyncio.subprocess.PIPE)
    try:
        async with asyncio.timeout(12):
            yield child
            assert await child.wait() == 0
    finally:
        if child.returncode is None:
            child.kill()
            await child.wait()


def test_terminal_shares_to_independent_desktop():
    async def scenario():
        async with _terminal() as (shell, session), _rust("watch") as child:
            pair = observation.Pairing(shell, _protocol)
            shell.activity_command = pair.command
            try:
                code = (await child.stdout.readline()).decode().strip()
                shell._command("/activity share " + code)
                for expected in (0, 1):
                    reading = asyncio.create_task(child.stdout.readline())
                    while not reading.done():
                        await shell.poll()
                        await asyncio.sleep(0.02)
                    assert reading.result().decode().strip() == f"sample [{expected}]"
                    await session.emit(text="private")
                shell._command("/refresh")
                assert not pair.view
            finally:
                await pair.close()

    asyncio.run(scenario())


def test_independent_desktop_shares_to_running_terminal():
    async def scenario():
        async with _terminal() as (shell, session):
            pair = observation.Pairing(shell, _protocol)
            shell.activity_command = pair.command
            try:
                shell._command("/activity watch")
                await asyncio.sleep(0)
                code = shell.notice.split()[-1]
                assert code.startswith(f"{os.getpid()}-")
                async with _rust("share", code):
                    await session.emit(text="local only")
                    await shell.poll()
                    assert shell.state.windows[0].last_cursor == 1
                    while "Read only" not in shell.notice:
                        await asyncio.sleep(0.02)
                    assert "sessions: 2" in shell.notice
                    assert "184467440" not in shell.notice
                    await pair.task
                    assert "disconnected" in shell.notice
                assert not shell.exit_requested
            finally:
                await pair.close()

    asyncio.run(scenario())


def test_busy_and_revoked_address():
    async def scenario():
        async with _terminal() as (shell, _session):
            pair = observation.Pairing(shell, _protocol)
            shell.activity_command = pair.command
            shell._command("/activity watch")
            await asyncio.sleep(0)
            code = shell.notice.split()[-1]
            shell._command("/activity watch")
            assert "busy" in shell.notice
            shell._command("/activity stop")
            await asyncio.gather(pair.task, return_exceptions=True)
            for invalid in (code, "invalid"):
                shell._command("/activity share " + invalid)
                await pair.task
                assert "disconnected" in shell.notice
                assert shell.activity is None
            await pair.close()

    asyncio.run(scenario())


@pytest.mark.parametrize("failure", ["stale", "unavailable", "close"])
def test_one_confirmation_per_request_and_revocation(monkeypatch, failure):
    async def scenario():
        async with _terminal() as (shell, _session):
            view = observation.ActivityView(shell, shell.state)
            view.confirm()
            waiting = asyncio.create_task(view.prepare())
            await asyncio.sleep(0)
            assert not waiting.done()
            view.confirm()
            await waiting
            assert view.read() == (0,)
            with pytest.raises(RuntimeError):
                view.read()

            async def failed_poll(_controller):
                if failure == "unavailable":
                    raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
                shell.state.snapshot_required = True
                return shell.state

            share = observation.Pairing(shell, _protocol)
            share.view = view
            shell.activity = share.poll
            monkeypatch.setattr(type(shell._controller), "poll", failed_poll)
            if failure == "close":
                await shell.close()
            else:
                await shell.poll()
            assert shell.activity is None
            with pytest.raises(RuntimeError):
                await view.prepare()
            with pytest.raises(RuntimeError):
                view.read()

    asyncio.run(scenario())


def test_activity_input_local_even_on_bad_code(monkeypatch):
    from loushang.tui.input import InputEvent

    async def scenario():
        async with _terminal() as (shell, session):
            pair = observation.Pairing(shell, _protocol)
            shell.activity_command = pair.command
            history = []
            monkeypatch.setattr(type(shell.screen.composer), "add_history", lambda _, text: history.append(text))
            shell.handle(InputEvent(kind="text", text="/activity share invalid"))
            shell.handle(InputEvent(kind="key", key="enter"))
            await pair.task
            assert "disconnected" in shell.notice
            assert not shell.screen.composer.value
            assert not history and not session.calls
            await pair.close()

    asyncio.run(scenario())
