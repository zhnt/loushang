"""One real service and one live Mux across all six directed pairs."""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

import pytest

from loushang.apphost.managed.contracts import ManagedServiceKeyV1
from loushang.coding.cli import lmux
from loushang.harnesstui.mux import terminal


def _child():
    from loushang.apphost.managed import defaults

    defaults.linux_machine_key = lambda **k: "a" * 32
    sys.stdin.isatty = sys.stdout.isatty = lambda: True

    async def screen(shell, **kwargs):
        await shell.start()
        assert shell.state.windows
        print("ready", flush=True, file=kwargs["stdout"])
        shell._command("/activity handoff")
        sent = confirmed = False
        started = asyncio.get_running_loop().time()
        async with asyncio.timeout(105):
            while not shell.exit_requested:
                if not sent and asyncio.get_running_loop().time() - started > 10:
                    raise AssertionError("terminal did not start transfer")
                if not sent and "T1-" in shell.notice:
                    print(shell.notice.split()[-1], flush=True, file=kwargs["stdout"])
                    sent = True
                elif not confirmed and "Give control" in shell.notice:
                    confirmed = True
                    shell._command("/activity confirm")
                if confirmed and not shell.exit_requested:
                    await shell.poll()
                if "unconfirmed" in shell.notice:
                    raise AssertionError("terminal transfer unconfirmed")
                await asyncio.sleep(0.05)
        assert sent and confirmed
        print("closed", flush=True, file=kwargs["stdout"])
        return 0

    terminal.run_hosted_mux_shell = screen
    return lmux.main(["receive", "--server", sys.argv[1]])


if __name__ == "__main__":
    raise SystemExit(_child())


if __name__ != "__main__":
    from tests.coding.test_lmux_command import managed_cli as managed_cli
    from tests.coding.test_lmux_command import mux_workspace as mux_workspace


def test_all_directions(managed_cli, monkeypatch):
    program = os.environ.get("LOUSHANG_BROWSER_PROBE")
    setup = os.environ.get("LOUSHANG_BROWSER_SETUP")
    if not program or not setup:
        pytest.skip("link the Rust handoff and Web fixture programs")
    _, commands = managed_cli
    visits = []

    async def screen(shell, **kwargs):
        await shell.start()
        command = commands[-1]
        origin = command.creation._coordinator._starter._layout.paths.connection
        identity = ManagedServiceKeyV1("coding", command.defaults.namespace.platform_home).service_id
        env = {**os.environ, "LOUSHANG_APP_RECORD_ROOT": str(origin)}
        if "BROWSER_TMP" in env:
            env["TMPDIR"] = env.pop("BROWSER_TMP")
        children = []
        desktop = str(Path(setup).with_name("handoff"))

        async def launch(*args):
            child = await asyncio.create_subprocess_exec(
                *args, env=env, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            )
            children.append(child)
            return child

        async def expect(child, prefix):
            line = await asyncio.wait_for(child.stdout.readline(), 45)
            if not line.startswith(prefix):
                pytest.fail(f"after {visits} expected {prefix}, exit {child.returncode}")

        try:
            async with asyncio.timeout(260):
                prepare = await launch(setup)
                assert await prepare.wait() == 0
                previous = None
                for role in ("first", "web", "terminal", "desktop", "terminal", "web", "last"):
                    if role == "web":
                        child = await launch("node", program, "handoff")
                    elif role == "terminal":
                        child = await launch(sys.executable, str(Path(__file__).resolve()), identity)
                        await expect(child, b"Enter handoff")
                    else:
                        child = await launch(desktop, role)
                    if previous:
                        code = await asyncio.wait_for(previous.stdout.readline(), 12)
                        if not code.startswith(b"T1-"):
                            pytest.fail("no transfer offer")
                        child.stdin.write(code)
                        await child.stdin.drain()
                        if role == "terminal":
                            await expect(child, b"Take control")
                            child.stdin.write(b"yes\n")
                            await child.stdin.drain()
                    await expect(child, b"ready")
                    visits.append(role)
                    print("received", role, flush=True)
                    if previous:
                        await expect(previous, b"closed")
                        assert await previous.wait() == 0
                    previous = child
                await expect(previous, b"closed")
                assert await previous.wait() == 0
                await shell.poll()
                return 0
        finally:
            for child in children:
                if child.returncode is None:
                    child.terminate()
                    try:
                        await asyncio.wait_for(child.wait(),5)
                    except TimeoutError:
                        child.kill()
                        await child.wait()

    monkeypatch.setattr(terminal, "run_hosted_mux_shell", screen)
    status = lmux.main(["new", "-s", "dev", "--service-activity"])
    if commands[-1].failure:
        raise commands[-1].failure
    assert status == 0 and len(visits) == 7
