"""Opt-in trust policy, migration and Product acceptance journeys."""

import asyncio
import json
import os
from unittest.mock import Mock

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from loushang.coding.ui.product_binding import build_coding_ui_controller
from loushang.harness.package_product import release_trust
from loushang.harness.package_product.release_trust.files import sidecar
from loushang.harness.package_product.release_trust.statement import TrustError, sign
from loushang.harness.plugin_management.service import PluginManagementService
from tests.coding.probe_distribution import release, send, use
from tests.coding.test_package_external_data_wheel import (
    _p2_cli,
    _p2_session,
    _p2_workspace,
)

pytestmark = pytest.mark.skipif(os.name != "posix", reason="POSIX fenced Product")


def credential(key, publisher="team"):
    return dict(publisher=publisher, notBefore=0, expires=4000000000, revoked=False,
                publicKey=key.public_key().public_bytes_raw().hex())


def write_policy(home, *keys, plugins=None, local=()):
    path = home / ".loushang-plugin-trust.json"
    path.write_text(json.dumps(dict(schemaVersion=1, plugins={"reviewpack": "team"} if plugins is None else plugins,
                                    unsignedLocal=list(local), keys=keys)))
    path.chmod(0o600)
    return path


def test_policy(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    key = Ed25519PrivateKey.generate()
    row = credential(key)
    release_id = "reviewpack", "1", "0" * 64
    proof = sign(key, "team", *release_id)
    assert "compatibility" in release_trust.observe().require(*release_id, None)
    with pytest.raises(TrustError, match="publisher_not_configured"):
        release_trust.observe().require(*release_id, proof)
    for override, reason in ((dict(revoked=True), "revoked_key"), (dict(expires=2), "expired_key"),
                             (dict(notBefore=3900000000), "key_not_yet_valid"),
                             (dict(publisher="other"), "untrusted_key")):
        write_policy(tmp_path, {**row, **override})
        with pytest.raises(TrustError, match=reason):
            release_trust.observe().require(*release_id, proof)
    write_policy(tmp_path, row)
    policy = release_trust.observe()
    assert "verified publisher team" in policy.require(*release_id, proof)
    with pytest.raises(TrustError, match="signature_required"):
        policy.require(*release_id, None)
    with pytest.raises(TrustError, match="release_identity_mismatch"):
        policy.require(*release_id, sign(key, "other", *release_id))
    with pytest.raises(TrustError, match="release_identity_mismatch"):
        policy.require("reviewpack", "2", "0" * 64, proof)
    changed = proof[:-5] + ("A" if proof[-5] != "A" else "B") + proof[-4:]
    with pytest.raises(TrustError, match="invalid_signature"):
        policy.require(*release_id, changed)
    for invalid in ("", proof + ".", proof + "=", "x" * 4097):
        with pytest.raises(TrustError, match="invalid_proof"):
            policy.require(*release_id, invalid)
    path = write_policy(tmp_path, row, row)
    assert release_trust.observe().invalid
    path.write_text("{")
    with pytest.raises(TrustError, match="invalid_policy"):
        release_trust.observe().require(*release_id, None)
    write_policy(tmp_path, plugins={}, local=("reviewpack",))
    assert "compatibility" in release_trust.observe().require(*release_id, None)
    with pytest.raises(TrustError):
        release_trust.observe().require(*release_id, proof)


def signed(root, key, version):
    wheel, digest = release(root / version, root / "dist", "skill", version, f"Revision {version}", lambda *_: None)
    sidecar(wheel).write_text(sign(key, "team", "reviewpack", version, digest))
    return wheel, digest


def test_rotation_and_revoke(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    world, _, settings = _p2_workspace(tmp_path, monkeypatch)
    controller = build_coding_ui_controller(session=object(), plugin_workspace=world)
    old, new = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
    one, first = signed(tmp_path, old, "1")
    two, second = signed(tmp_path, new, "2")
    write_policy(tmp_path, credential(old))
    assert "verified publisher" in send(controller, f"verify {one}")
    assert "Installed" in send(controller, f"apply install {one} {first}")
    send(controller, "enable reviewpack")
    held = _p2_session(world, settings, tmp_path / "held")
    sessions = [held]
    try:
        assert "Revision 1" in use(held, "skill")
        assert "untrusted_key" in send(controller, f"update {two}", error=True)
        code, _, error = _p2_cli(world, "--update-package", str(two), "--package-scope", "project")
        assert code and "untrusted_key" in error, error
        write_policy(tmp_path, credential(old), credential(new))
        assert "Updated" in send(controller, f"apply update {two} {second}")
        token, = [line[9:] for line in send(controller, "rollbacks reviewpack").splitlines()
                  if line.startswith("/plugins rollback ")]
        one.unlink()
        sidecar(one).unlink()
        write_policy(tmp_path, dict(credential(old), revoked=True), credential(new))
        observe = Mock(wraps=release_trust.observe)
        with monkeypatch.context() as context:
            context.setattr(release_trust, "observe", observe)
            report = send(controller, "rollbacks reviewpack")
            assert "revoked_key" in report and "/plugins rollback " not in report
            observe.assert_called_once()
        send(controller, token, error=True)
        assert "Revision 1" in use(held, "skill")
        fresh = _p2_session(world, settings, tmp_path / "fresh")
        sessions.append(fresh)
        assert "Revision 2" in use(fresh, "skill")
        write_policy(tmp_path, credential(old), dict(credential(new), revoked=True))
        denied = _p2_session(world, settings, tmp_path / "denied")
        sessions.append(denied)
        assert not any(item.name == "review" for item in denied.resource_bundle.skills)
        assert "Revision 2" in use(fresh, "skill")
        send(controller, "disable reviewpack")
        send(controller, "enable reviewpack", error=True)
        assert "revoked_key" in send(controller, "rollbacks reviewpack")
        command, = [line[9:] for line in send(controller, "rollbacks reviewpack").splitlines()
                    if line.startswith("/plugins rollback ")]
        send(controller, command)
        send(controller, "enable reviewpack")
        restored = _p2_session(world, settings, tmp_path / "restored")
        sessions.append(restored)
        assert "Revision 1" in use(restored, "skill")
    finally:
        for session in sessions:
            asyncio.run(session.dispose())


def test_failed_migration(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    world, _, settings = _p2_workspace(tmp_path, monkeypatch)
    controller = build_coding_ui_controller(session=object(), plugin_workspace=world)
    one, _ = release(tmp_path / "1", tmp_path / "dist", "skill", "1", "Before", lambda *_: None)
    send(controller, f"install {one}")
    send(controller, "enable reviewpack")
    held = _p2_session(world, settings, tmp_path / "held")
    try:
        key = Ed25519PrivateKey.generate()
        two, _ = signed(tmp_path, key, "2")
        policy = write_policy(tmp_path, credential(key))
        original = PluginManagementService.submit

        def withdraw(service, command):
            write_policy(tmp_path, dict(credential(key), revoked=True))
            return original(service, command)

        with monkeypatch.context() as context:
            context.setattr(PluginManagementService, "submit", withdraw)
            send(controller, f"update {two}", error=True)
        policy.unlink()
        report = send(controller, "rollbacks reviewpack")
        assert "current 1 " in report and "signature_required" in report, report
        assert "Before" in use(held, "skill")
        assert "signature_required" in send(controller, f"update {one}", error=True)
        write_policy(tmp_path, credential(key))
        three, _ = signed(tmp_path, key, "3")
        send(controller, f"update {three}")
        assert "Selected version: 3" in send(controller, "versions reviewpack")
    finally:
        asyncio.run(held.dispose())


def test_replay_boundary(tmp_path, monkeypatch):
    from loushang.harness.plugin_management.ledger import PluginDesiredStateLedger
    from tests.harness.plugin_management.test_management_service import (
        _command,
        _package,
    )

    ledger = PluginDesiredStateLedger(tmp_path / "desired.jsonl", instance_id_factory=lambda: "instance")
    operation = tmp_path / "operations.jsonl"
    authorize = Mock(return_value=None)
    service = PluginManagementService(desired_state=ledger, operation_journal_path=operation, admit_revision=authorize)
    install = _command(action="install", revision=0, package=_package(), operation=1)
    service.submit(install)
    authorize.assert_called_once_with(_package())
    authorize.reset_mock()
    stale = service.submit(_command(action="enable", revision=0, operation=2))
    assert stale.result.error_code == "plugin_inventory_revision_conflict"
    authorize.assert_not_called()
    enable = _command(action="enable", revision=1, operation=3)
    with monkeypatch.context() as patch:
        patch.setattr(ledger, "commit", Mock(side_effect=OSError("interrupt after acceptance")))
        with pytest.raises(OSError):
            service.submit(enable)
    authorize.assert_called_once_with(_package())
    authorize.reset_mock()
    authorize.side_effect = TrustError("revoked_key")
    reopened = PluginManagementService(desired_state=ledger, operation_journal_path=operation, admit_revision=authorize)
    reopened.recover()
    assert reopened.submit(enable).result.disposition == "succeeded"
    assert ledger.snapshot().inventory_revision == 2
    reopened.submit(_command(action="disable", revision=2, operation=4))
    authorize.assert_not_called()
    with pytest.raises(TrustError, match="revoked_key"):
        reopened.submit(_command(action="enable", revision=3, operation=5))
    assert ledger.snapshot().inventory_revision == 3
    reopened.submit(_command(action="remove", revision=3, operation=6))
    assert ledger.snapshot().inventory_revision == 4


def test_reader_reuses_only_parsing(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    key = Ed25519PrivateKey.generate()
    row = credential(key)
    path = write_policy(tmp_path, row)
    release_id = "reviewpack", "1", "0" * 64
    proof = sign(key, "team", *release_id)
    reader = release_trust.PolicyReader()
    counts = {}
    for name in ("_parse", "read_file", "verify"):
        counts[name] = Mock(wraps=getattr(release_trust, name))
        monkeypatch.setattr(release_trust, name, counts[name])
    for _ in range(4):
        assert "verified" in release_trust.observe(reader).require(*release_id, proof)
    assert [f.call_count for f in counts.values()] == [1, 4, 4]
    path.chmod(0o644)
    with pytest.raises(TrustError, match="invalid_policy"):
        release_trust.observe(reader).require(*release_id, proof)
    path.chmod(0o600)
    with monkeypatch.context() as patch:
        patch.setattr(release_trust.time, "time", lambda: row["expires"])
        with pytest.raises(TrustError, match="expired_key"):
            release_trust.observe(reader).require(*release_id, proof)
    counts["_parse"].assert_called_once()
    write_policy(tmp_path, dict(row, revoked=True))
    with pytest.raises(TrustError, match="revoked_key"):
        release_trust.observe(reader).require(*release_id, proof)
    assert counts["_parse"].call_count == 2
