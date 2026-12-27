"""Manual author journeys. Run with the locally installed candidate and no live providers."""

import json
import os
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from unittest.mock import Mock

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from loushang.coding.authoring import plugin_cli, release
from loushang.harness.cli._discovery.team import catalog
from loushang.harness.package_product.release_trust.files import sidecar
from loushang.plugin.authoring.coding import bundle, verification
from tests.coding.probe_composite import project
from tests.coding.probe_distribution import release as build
from tests.coding.probe_trust import credential, write_policy

pytestmark = pytest.mark.skipif(os.name != "posix", reason="POSIX local release")


def test_installed(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "app"))
    monkeypatch.delenv("PYTHONPATH", raising=False)
    installed = Path(sys.executable).with_name("loushang-plugin")
    key = tmp_path / "sensitive-key-path.pem"

    def command(*args, code=0):
        result = subprocess.run([installed, *args], capture_output=True, text=True, cwd=tmp_path, timeout=360)
        assert result.returncode == code, result
        assert str(key) not in result.stdout + result.stderr and "PRIVATE KEY" not in result.stdout + result.stderr
        return result.stdout

    def run(*args, code=0):
        result = json.loads(command(*args, "--json", code=code))
        assert result["status"] == ("failed" if code else "passed") and result["schemaVersion"] == 1
        return result

    assert "release PROJECT" in command("--help")
    command("sign", key, "--sensitive", code=2)
    public = run("keygen", key)["publicKey"]
    run("keygen", key, code=1)
    assert key.stat().st_mode & 0o077 == 0
    row = dict(publisher="team", publicKey=public, notBefore=0, expires=4000000000, revoked=False)
    plugins = dict(one="team", two="team")
    write_policy(tmp_path, row, plugins=plugins)
    output = tmp_path / "repo"
    command("init", "one", "--template", "skill")
    report = run("release", "one", output, "--key-file", key, "--publisher", "team")
    wheel, = output.glob("*.whl")
    body = wheel.read_bytes()
    assert report["artifacts"][0]["sha256"] == sha256(body).hexdigest()
    assert run("verify", wheel)["artifacts"] == report["artifacts"]
    second = tmp_path / "two"
    command("init", second, "--template", "prompt")
    check = json.loads(command("check", second, "--output-dir", tmp_path / "out", "--json"))
    other = Path(check["artifactPath"])
    run("verify", other, code=1)
    rejected = tmp_path / "unsigned"
    run("publish", rejected, other, code=1)
    assert not (rejected / "index.json").exists()
    key.chmod(0o644)
    run("sign", key, "team", other, code=1)
    key.chmod(0o600)
    run("sign", key, "team", other)
    run("sign", key, "team", other, code=1)
    combined = tmp_path / "both"
    run("publish", combined, other, wheel)
    run("publish", combined, other, code=1)
    index = catalog.parse((combined / "index.json").read_bytes())
    assert set(index.proofs) == {check["artifactSha256"], sha256(body).hexdigest()}
    for path in (wheel, other):
        assert sidecar(combined / path.name).read_bytes() == sidecar(path).read_bytes()
        assert path.read_bytes() == (combined / path.name).read_bytes()
    write_policy(tmp_path, dict(row, revoked=True), plugins=plugins)
    run("verify", wheel, code=1)
    write_policy(tmp_path, credential(Ed25519PrivateKey.generate()), plugins=plugins)
    run("verify", wheel, code=1)
    write_policy(tmp_path, row, plugins=plugins)
    wheel.write_bytes(b"bad")
    run("verify", wheel, code=1)


def test_once(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("HOME", str(tmp_path))
    key = tmp_path / "private.pem"
    root = tmp_path / "project"
    project(root, "1")
    public, _ = release.generate_key(key)
    row = dict(publisher="team", publicKey=public, notBefore=0, expires=4000000000, revoked=False)
    write_policy(tmp_path, row, plugins={"toolkit": "team"})
    metadata = Mock(wraps=verification.read_metadata)
    monkeypatch.setattr(verification, "read_metadata", metadata)
    package = Mock(wraps=bundle.package)
    monkeypatch.setattr(bundle, "package", package)
    sign = Mock(wraps=release.sign_release)
    monkeypatch.setattr(release, "sign_release", sign)
    target = tmp_path / "release"
    args = ["--publisher", "team", "--key-file", str(key), "--json"]
    assert plugin_cli.main(["release", str(tmp_path / "missing"), str(target), *args]) == 1
    assert json.loads(capsys.readouterr().out)["failedStage"] == "check"
    sign.assert_not_called()
    metadata.reset_mock()
    assert plugin_cli.main(["release", str(root), str(target), *args]) == 0
    report = json.loads(capsys.readouterr().out)
    metadata.assert_called_once()
    package.assert_called_once()
    sign.assert_called_once()
    digest = report["artifacts"][0]["sha256"]
    assert digest == sign.call_args.args[-1] and digest == sha256(next(target.glob("*.whl")).read_bytes()).hexdigest()
    assert digest in catalog.parse((target / "index.json").read_bytes()).proofs


def test_compatibility_and_refusal(tmp_path, monkeypatch, capsys):
    from loushang.plugin.__main__ import main as offline

    monkeypatch.setenv("HOME", str(tmp_path))
    wheel, _ = build(tmp_path / "one", tmp_path / "out", "skill", "1", "test", lambda *_: None)
    args = ["validate-coding-wheel", str(wheel)]
    assert offline(args) == 0
    expected = capsys.readouterr()
    assert plugin_cli.main(args) == 0
    assert capsys.readouterr() == expected
    key = tmp_path / "key"
    public, _ = release.generate_key(key)
    row = dict(publisher="team", publicKey=public, notBefore=0, expires=4000000000, revoked=False)
    write_policy(tmp_path, row)
    assert plugin_cli.main(["sign", str(key), "team", str(wheel)]) == 0
    target = tmp_path / "rejected"
    with pytest.raises(ValueError):
        release._publish(target, [wheel], {"sha256": "0" * 64})
    assert not (target / "index.json").exists()
