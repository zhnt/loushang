"""Local Chromium, real foreground Web, managed AppHost and lmux interoperability."""

from __future__ import annotations

import asyncio
import os

import pytest

from loushang.coding.cli import lmux
from loushang.harnesstui.mux import terminal
from tests.coding.test_lmux_command import managed_cli as managed_cli
from tests.coding.test_lmux_command import mux_workspace as mux_workspace


def test_browser_terminal_both_directions(managed_cli, monkeypatch):
    program = os.environ.get("LOUSHANG_BROWSER_PROBE")
    setup = os.environ.get("LOUSHANG_BROWSER_SETUP")
    if not program or not setup:
        pytest.skip("link gui/tests/web_fixture.rs and set browser probe paths")
    _, commands = managed_cli
    done = []

    async def screen(shell, **kwargs):
        await shell.start()
        origin = commands[-1].creation._coordinator._starter._layout.paths.connection
        env = {**os.environ, "LOUSHANG_APP_RECORD_ROOT": str(origin)}
        if "BROWSER_TMP" in env:
            env["TMPDIR"] = env.pop("BROWSER_TMP")
        child = None

        async def browser(mode):
            return await asyncio.create_subprocess_exec(
                "node", program, mode, env=env,
                stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            )

        async def expect(text):
            for _ in range(900):
                if child.returncode is not None and text != "disconnected":
                    pytest.fail(f"browser exited before {text}, status {shell.notice.split('|')[0]}")
                if text in shell.notice:
                    return
                await asyncio.sleep(0.05)
            pytest.fail(f"expected {text} in {shell.notice}")

        async def close_page():
            child.stdin.write(b"close\n")
            await child.stdin.drain()
            assert await child.stdout.readline() == b"closed\n"
            assert await child.wait() == 0

        try:
            async with asyncio.timeout(140):
                child = await browser("watch")
                code = (await child.stdout.readline()).decode().strip()
                assert code.startswith("S1-")
                shell._command("/activity service share " + code)
                await expect("Share service activity")
                shell._command("/activity confirm")
                assert await child.stdout.readline() == b"ready\n"
                await close_page()
                await expect("disconnected")
                await shell.poll()

                prepare = await asyncio.create_subprocess_exec(setup, env=env)
                assert await prepare.wait() == 0
                child = await browser("share")
                shell._command("/activity service watch")
                await expect("S1-")
                child.stdin.write((shell.notice.split()[-1] + "\n").encode())
                await child.stdin.drain()
                await expect("Watch service activity")
                shell._command("/activity confirm")
                assert await child.stdout.readline() == b"ready\n"
                await expect("read only")
                await close_page()
                await expect("disconnected")
                await shell.poll()
                done.append(True)
                return 0
        finally:
            if child and child.returncode is None:
                child.terminate()
                await child.wait()

    monkeypatch.setattr(terminal, "run_hosted_mux_shell", screen)
    assert lmux.main(["new", "-s", "dev", "--service-activity"]) == 0, commands[-1].failure
    assert done
