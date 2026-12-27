"""End-to-end author and consumer with independent homes and local test TLS."""

import asyncio
import json
import os
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

import pytest

from loushang.coding.authoring.plugin_smoke import (
    _OFFLINE_MODEL,
    _build_authoring_session,
)
from loushang.coding.session.manager import SessionManager
from loushang.coding.ui.product_binding import build_coding_ui_controller
from loushang.harness.plugin_authoring._offline_smoke import _latest_message
from tests.coding.probe_distribution import send
from tests.coding.probe_team import repo as repo
from tests.coding.probe_trust import write_policy
from tests.coding.test_package_external_data_wheel import (
    PackageProductRetentionSettlementOwner,
    PackageRetentionHandoffJournal,
    _p2_workspace,
    resolve_coding_package_epoch_layout,
)

pytestmark = pytest.mark.skipif(os.name != "posix", reason="POSIX Product")


def test_independent_journey(tmp_path, monkeypatch, repo):
    author, consumer = tmp_path / "author", tmp_path / "consumer"
    for directory in (author, consumer):
        directory.mkdir(mode=0o700)
    monkeypatch.setenv("HOME", str(author))
    monkeypatch.setenv("LOUSHANG_HOME", str(author / "app"))
    signer = "loushang.coding.authoring.plugin_sign"
    cli = "loushang.plugin"

    def run(module, *args):
        return subprocess.run([sys.executable, "-I", "-B", "-m", module, *args], cwd=author,
                              check=True, capture_output=True, text=True, timeout=240).stdout

    key = author / "private.pem"
    public = run(signer, "keygen", key).split()[1]
    row = dict(publisher="authors", publicKey=public, notBefore=0, expires=4000000000, revoked=False)
    plugins = dict(analyze="authors", simplify="authors", toolkit="authors")
    write_policy(author, row, plugins=plugins)
    writer = build_coding_ui_controller(session=object(), plugin_workspace=author)
    wheels = {}
    for plugin, kind, version in (("analyze", "skill", "1"), ("simplify", "prompt", "1"),
                                  ("toolkit", "bundle", "1"), ("toolkit", "bundle", "2")):
        root = author / (plugin + version)
        run(cli, "init", root, "--template", kind, "--plugin-id", plugin, "--version", version)
        for path in root.rglob("*.md"):
            path.write_text(path.read_text() + f"\n验证 {plugin} {version} {path.relative_to(root)}\n")
        report = json.loads(run(cli, "check", root, "--output-dir", author / "dist", "--json"))
        assert report["stages"]["productUse"] == "passed", report
        path = Path(report["artifactPath"])
        digest = report["artifactSha256"]
        run(signer, "sign", key, "authors", path)
        assert sha256(path.read_bytes()).hexdigest() == digest
        assert "verified publisher authors" in send(writer, f"verify {path}")
        wheels[plugin, version] = path, digest
    send(writer, f"publish {repo.root} " + " ".join(str(path) for path, _ in wheels.values()))
    assert not repo.calls
    monkeypatch.setenv("HOME", str(consumer))
    write_policy(consumer, row, plugins=plugins)
    repo.config.rename(consumer / repo.config.name)
    world, layout, settings = _p2_workspace(consumer, monkeypatch)
    controller = build_coding_ui_controller(session=object(), plugin_workspace=world)
    local = send(controller, f"browse {author / 'dist'}")
    remote = send(controller, "remote team")
    for path, digest in wheels.values():
        assert digest in local and digest in remote and sha256((repo.root / path.name).read_bytes()).hexdigest() == digest
    pin = remote.split()[-2]
    for plugin in ("analyze", "simplify"):
        path, digest = wheels[plugin, "1"]
        send(controller, f"apply install {path} {digest}")
        send(controller, f"enable {plugin}")
    send(controller, f"remote-apply install team {pin} " + wheels["toolkit", "1"][1])
    send(controller, "enable toolkit")
    journal = PackageRetentionHandoffJournal(
        resolve_coding_package_epoch_layout(layout).control_root / "product-state" / "handoff.jsonl"
    )
    operations = []

    def interrupt(owner, receipt, *, desired_receipt):
        operations.append(receipt.request.operation_id)
        raise OSError("interrupt after Desired")

    def history():
        return [item.receipt.state for item in journal.records() if item.receipt is not None
                and item.receipt.request.operation_id == operations[0]]

    def session(label):
        return _OFFLINE_MODEL.hold_session(
            SessionManager, lambda manager, model: _build_authoring_session(manager, model, settings),
            workspace=world, session_dir=consumer / label,
        )

    async def prove(pair, version, *, full=False):
        manager, active = pair
        targets = [("toolkit-review", "toolkit", version)]
        if full:
            targets.extend([("toolkit-plan", "toolkit", version), ("analyze", "analyze", "1"),
                            ("simplify", "simplify", "1")])
        for name, plugin, release in targets:
            for skill in (True, False):
                if (plugin == "analyze" and not skill) or (plugin == "simplify" and skill):
                    continue
                relative = f"skills/{name}/SKILL.md" if skill else f"prompts/{name}.md"
                command = (f"/skill:{name}" if skill else f"/{name}") + " inspect"

                def ids():
                    return [item.payload.snapshot_id for item in manager.get_entries()
                            if item.kind == "model.input.prepared"]

                before = ids()
                await active.prompt(command)
                after = ids()
                assert after[:-1] == before and after[-1] not in before
                rebuilt = manager.rebuild_model_input(after[-1])
                for surface in (rebuilt.logical_input, rebuilt.prepared_payload):
                    _latest_message(surface, f"验证 {plugin} {release} {relative}", command, len(after))

    async def exercise():
        async with session("initial") as old:
            await prove(old, "1", full=True)
            with monkeypatch.context() as context:
                context.setattr(PackageProductRetentionSettlementOwner, "settle", interrupt)
                await asyncio.to_thread(send, controller, f"remote-apply update team {pin} " + wheels["toolkit", "2"][1],
                                        error=True)
            assert len(operations) == 1 and history()[-1] == "desired_committed"
            assert len(repo.calls) == 5
            async with session("after-crash") as current:
                await prove(current, "2", full=True)
                assert history()[-1] == "settled" and history().count("settled") == 1
                await prove(old, "1")
                options = await asyncio.to_thread(send, controller, "rollbacks toolkit")
                choice, = [line[9:] for line in options.splitlines() if line.startswith("/plugins rollback ")]
                await asyncio.to_thread(send, controller, choice)
                async with session("restored") as restored:
                    await prove(restored, "1", full=True)
                await prove(current, "2")
        assert len(repo.calls) == 5

    asyncio.run(exercise())
    write_policy(consumer, dict(row, revoked=True), plugins=plugins)
    before = len(repo.calls)
    assert "revoked_key" in send(controller, f"remote-apply update team {pin} " + wheels["toolkit", "2"][1], error=True)
    assert len(repo.calls) == before + 1
    assert "Unavailable · revoked_key" in send(controller, "rollbacks toolkit")
