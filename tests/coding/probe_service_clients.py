"""Opt-in Rust desktop to real managed lmux integration, both directions."""

from __future__ import annotations

import asyncio
import json
import os
from uuid import uuid4

import pytest

from loushang.coding.cli import lmux
from loushang.harnesstui.mux import terminal
from tests.coding.test_lmux_command import managed_cli as managed_cli
from tests.coding.test_lmux_command import mux_workspace as mux_workspace


def test_service_clients(managed_cli, tmp_path, monkeypatch):
    executable = os.getenv("LOUSHANG_SERVICE_PROBE")
    if not executable:
        pytest.skip("link gui/tests/observation_service.rs against AppClient with frontend")
    _, commands = managed_cli
    visited = []

    async def screen(shell, **kwargs):
        await shell.start()
        root = commands[-1].creation._coordinator._starter._layout.paths.connection
        children = []

        async def launch(*args):
            child = await asyncio.create_subprocess_exec(
                executable, *args, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                env={**os.environ, "LOUSHANG_APP_RECORD_ROOT": str(root)},
            )
            children.append(child)
            return child

        async def expect(expected):
            for _ in range(200):
                if expected in shell.notice:
                    return
                await asyncio.sleep(0.05)
            pytest.fail(f"wanted {expected} in {shell.notice}")

        try:
            async with asyncio.timeout(65):
                for index in (1, 2):
                    child = await launch("watch")
                    code = (await child.stdout.readline()).decode().strip()
                    assert code.startswith("S1-")
                    shell._command("/activity service share " + code)
                    assert await child.stdout.readline() == f"confirm {os.getpid()}\n".encode()
                    await expect(f"PID {child.pid}")
                    shell._command("/activity confirm")
                    await expect(f"{index} Sharing service activity")
                    assert (await child.stdout.readline()).startswith(b"sample ")
                shell._command("/activity stop 1")
                await expect("1 Service activity stopped")
                assert await children[0].wait() == 0
                await asyncio.sleep(16)
                assert children[1].returncode is None
                for _ in range(16):
                    assert (await children[1].stdout.readline()).startswith(b"sample ")
                shell._command("/activity stop 2")
                await expect("2 Service activity stopped")
                assert await children[1].wait() == 0
                await shell.poll()
                shell._command("/activity service watch")
                await expect("S1-")
                first, second = str(uuid4()), str(uuid4())
                child = await launch("share", first, str(tmp_path), shell.notice.split()[-1])
                for view, action in ((first, "snapshot"), (second, "snapshot"), (first, "close")):
                    data = {"operation": "live", "workspace": str(tmp_path), "viewId": view, "action": action, "input": {}}
                    child.stdin.write((json.dumps(data) + "\n").encode())
                await child.stdin.drain()
                await expect(f"PID {child.pid}")
                shell._command("/activity confirm")
                assert await child.stdout.readline() == f"confirm {os.getpid()}\n".encode()
                assert await child.stdout.readline() == b"ready\n"
                await expect("read only")
                child.stdin.write(b"close\n")
                await child.stdin.drain()
                assert await child.wait() == 0
                await expect("disconnected")
                await shell.poll()
                visited.append(True)
                return 0
        finally:
            for child in children:
                if child.returncode is None:
                    child.kill()
                    await child.wait()

    monkeypatch.setattr(terminal, "run_hosted_mux_shell", screen)
    assert lmux.main(["new", "-s", "dev", "--service-activity"]) == 0, commands[-1].failure
    assert visited


def test_negotiation_loss_never_retries_creation(managed_cli, monkeypatch):
    from loushang.appserver import local
    from loushang.appserver.framing import AppConnectionClosedError
    from loushang.appserver.remote_client import RemoteAppClientV1

    authenticated, sent, created = [], [], []
    authenticate = local.authenticate_local_client

    async def drop_answer(*args):
        frames = await authenticate(*args)
        authenticated.append(True)

        class Boundary:
            async def send(self, packet):
                sent.append(packet)
                await frames.send(packet)

            async def receive(self):
                raise AppConnectionClosedError()

        return Boundary()

    async def unexpected(*args):
        created.append(True)
        raise AssertionError

    monkeypatch.setattr(local, "authenticate_local_client", drop_answer)
    monkeypatch.setattr(RemoteAppClientV1, "create_managed_mux", unexpected)
    assert lmux.main(["new", "-s", "dev", "--service-activity"]) != 0
    assert authenticated == [True]
    assert sent == [b"app/activity/1" + os.getpid().to_bytes(4, "big")]
    assert not created


def test_standalone_observer_routes_before_discovery(monkeypatch):
    import sys

    from loushang.coding.cli import lmux_command

    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(lmux_command, "observe_service", lambda i, o: 17)
    monkeypatch.setattr(lmux, "_load_command", lambda: pytest.fail("unexpected host access"))
    assert lmux.main(["observe", "--service-activity"]) == 17
