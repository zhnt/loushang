"""Opt-in Linux PTY check. Run against a locally installed wheel with the managed wrapper."""

from __future__ import annotations

import asyncio
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4

import pytest

from loushang.appserver.protocol import (
    MuxAttachV1,
    MuxDetachV1,
    MuxSelectorV1,
    SessionSnapshotRequestV1,
    TranscriptRecordKindV1,
)
from tests.tui.terminal_process_support import spawn_terminal_process

from ._g18_native_probe import _managed_observation, managed_read_observation
from .test_mux_product_terminal import _see
from .test_mux_terminal_process import _terminal_environment


@pytest.mark.skipif(sys.platform != "linux", reason="Linux native lmux")
@pytest.mark.parametrize("gap", [False, True])
def test_first_message_and_reconnect(standalone_workspace, gap):
    tmp_path = standalone_workspace
    env = _terminal_environment(tmp_path)
    env.pop("LOUSHANG_TMPDIR", None)
    home = Path(env["LOUSHANG_HOME"])
    assert home == tmp_path / "platform"
    home.mkdir(mode=0o700)
    trace = home / "lmux-test-observations"
    trace.mkdir(mode=0o700)
    entry = str(Path(__file__).with_name("_lmux_product_entry.py"))
    lmux = str(Path(sys.executable).with_name("lmux"))
    drivers = []

    def launch(argv):
        driver = spawn_terminal_process(argv, cwd=tmp_path, env=env, columns=80, rows=24)
        drivers.append(driver)
        return driver

    try:
        gap_entry = str(Path(__file__).with_name("_lmux_gap_entry.py"))
        driver = launch([sys.executable, "-I", gap_entry] if gap else
                        [sys.executable, "-I", entry, "new", "-s", "perf"])
        _see(driver, "perf |")
        assert "planned_creation" not in driver.raw_output
        assert "create-status --server" in driver.raw_output
        assert "Type a message" in driver.raw_output
        nonce = uuid4().hex
        driver.write(f"reply {nonce}\r")
        _see(driver, "LMUX_REPLY_" + nonce)
        prompts = [nonce]
        if gap:
            _see(driver, "F5 refresh")
            following = uuid4().hex
            driver.write(f"reply {following}\r")
            _see(driver, "Send blocked")
            driver.write("\x1b[15~")
            _see(driver, "Synced")
            assert following in driver.raw_output and "LMUX_REPLY_" + following not in driver.raw_output
            driver.write("\r")
            _see(driver, "LMUX_REPLY_" + following)
            prompts.append(following)
        observed = managed_read_observation(env, "first-member")
        assert len(observed["members"]) == 1
        driver.write("/detach\r")
        assert driver.wait(timeout=20) == 0
        second = launch([lmux, "attach", "-t", "perf"])
        _see(second, "LMUX_REPLY_" + nonce)
        assert "Type a message to start" not in second.raw_output
        assert managed_read_observation(env, "first-member")["members"] == observed["members"]
        second.write("/detach\r")
        assert second.wait(timeout=20) == 0

        async def check_history(connection, mux, target, deadline):
            assert target["members"] == observed["members"]
            client = connection.client
            async with asyncio.timeout(deadline - time.monotonic()):
                view = await client.attach_mux(MuxAttachV1(MuxSelectorV1(mux_space_id=mux.mux_space_id)))
                try:
                    snapshot = await client.snapshot_session(SessionSnapshotRequestV1(
                        view.attachment_id, view.controller_generation, mux.members[0].member_id,
                    ))
                    assert [(r.kind, r.text) for r in snapshot.records] == [
                        record for prompt in prompts for record in (
                            (TranscriptRecordKindV1.USER, "reply " + prompt),
                            (TranscriptRecordKindV1.ASSISTANT, "LMUX_REPLY_" + prompt),
                        )
                    ]
                finally:
                    await client.detach_mux(MuxDetachV1(view.attachment_id, view.controller_generation))

        _managed_observation(env, "first-member", name="perf", verify=check_history)
    finally:
        try:
            for terminal in drivers:
                terminal.close(timeout=10)
        finally:
            subprocess.run([lmux, "stop", "--all", "--yes"], cwd=tmp_path,
                           env=env, timeout=45, check=True)


@pytest.mark.parametrize("argv,automatic,json_plan", [
    ([], True, False),
    (["--json"], True, True),
    (["new", "-s", "dev", "--empty"], False, False),
    (["new", "-s", "dev", "--json"], True, True),
])
def test_plan_precedes_reservation(standalone_workspace, monkeypatch, capsys, argv, automatic, json_plan):
    import json

    from loushang.apphost.managed._files import ManagedStorageError
    from loushang.apphost.managed.registry import ManagedRegistryV1
    from loushang.coding.cli import lmux
    from loushang.coding.cli.lmux_command import ManagedMuxCommand

    monkeypatch.chdir(standalone_workspace)
    monkeypatch.setenv("LOUSHANG_HOME", str(standalone_workspace / "platform"))
    monkeypatch.setenv("LOUSHANG_RUNTIME_DIR", str(standalone_workspace / "runtime"))
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    originals = []
    policies = []
    new = ManagedMuxCommand._new

    def prepare(owner, *args):
        policies.append(owner.first_prompt)
        return new(owner, *args)

    def reservation(owner, intent, **kwargs):
        originals.append((intent, capsys.readouterr().out))
        raise ManagedStorageError("unavailable")

    monkeypatch.setattr(ManagedMuxCommand, "_new", prepare)
    monkeypatch.setattr(ManagedRegistryV1, "reserve_mux", reservation)
    assert lmux.main(argv) == 1
    assert policies == [automatic]
    (intent, before), = originals
    after = capsys.readouterr().out
    if json_plan:
        assert not after
    else:
        assert "planned_creation" not in before
        assert f"lmux create-status --server {intent.service.service_id} --operation {intent.operation_id}" in before
    plan = json.loads(before if json_plan else after)
    assert plan["status"] == "planned_creation"
    assert plan["operationId"] == intent.operation_id and plan["serviceId"] == intent.service.service_id
    assert plan["automaticReplay"] is False


@pytest.mark.skipif(sys.platform != "linux", reason="Linux native lmux")
def test_explicit_first_tab_stays_manual(standalone_workspace):
    root = standalone_workspace
    env = _terminal_environment(root)
    env.pop("LOUSHANG_TMPDIR", None)
    assert Path(env["LOUSHANG_HOME"]) == root / "platform"
    lmux = str(Path(sys.executable).with_name("lmux"))
    driver = spawn_terminal_process(
        [lmux, "new", "-s", "dev", "--empty", "--json"], cwd=root, env=env, columns=80, rows=24,
    )
    try:
        _see(driver, "dev |")
        assert "planned_creation" in driver.raw_output
        assert "Start with /new cwd" in driver.raw_output
        assert "Type a message" not in driver.raw_output
        driver.write("/new cwd Work\r")
        _see(driver, "*1")
        assert len(managed_read_observation(env, "first-member", name="dev")["members"]) == 1
        driver.write("/goal status\r")
        _see(driver, "Goal not_ready")
        driver.write("\x1b")
        _see(driver, "Check /goal status")
        driver.write("/detach\r")
        assert driver.wait(timeout=20) == 0
    finally:
        try:
            driver.close(timeout=10)
        finally:
            subprocess.run([lmux, "stop", "--all", "--yes"], cwd=root,
                           env=env, timeout=45, check=True)
