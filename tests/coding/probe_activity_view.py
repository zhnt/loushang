"""Opt-in integration of lmux input, local desktop registration and idle polls."""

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


def test_original_registration_only(managed_cli, tmp_path, monkeypatch):
    executable = os.getenv("LOUSHANG_VIEW_PROBE")
    if not executable:
        pytest.skip("build gui/tests/observation_view.rs and set LOUSHANG_VIEW_PROBE")
    _, commands = managed_cli
    verified = []

    async def screen(shell, **kwargs):
        await shell.start()
        shell._command("/activity watch")
        await asyncio.sleep(0)
        code = shell.notice.split()[-1]
        first, second = str(uuid4()), str(uuid4())
        root = commands[-1].creation._coordinator._starter._layout.paths.connection
        child = await asyncio.create_subprocess_exec(
            executable, first, str(tmp_path), code, stdin=asyncio.subprocess.PIPE,
            env={**os.environ, "LOUSHANG_APP_RECORD_ROOT": str(root)},
        )
        try:
            for view, action in ((first, "snapshot"), (second, "snapshot"), (first, "close")):
                data = {"operation": "live", "workspace": str(tmp_path), "viewId": view, "action": action, "input": {}}
                child.stdin.write((json.dumps(data) + "\n").encode())
            await child.stdin.drain()
            async with asyncio.timeout(20):
                while child.returncode is None:
                    await shell.poll()
                    shell._command("/activity")
                    if "Read only" in shell.notice:
                        verified.append(True)
                    await asyncio.sleep(0.05)
                assert await child.wait() == 0
            return 0
        finally:
            if child.returncode is None:
                child.kill()
                await child.wait()

    monkeypatch.setattr(terminal, "run_hosted_mux_shell", screen)
    assert lmux.main(["new", "-s", "dev"]) == 0, commands[-1].failure
    assert verified
