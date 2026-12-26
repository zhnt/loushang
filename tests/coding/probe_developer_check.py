"""Explicit Phase 5C author verification probes. Run with the managed pytest wrapper."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest

from loushang.plugin.__main__ import main
from loushang.plugin.authoring.cli import product_check
from loushang.plugin.authoring.coding import verification
from loushang.plugin.authoring.coding.project import METADATA, DataProject
from loushang.plugin.authoring.coding.verification import PRODUCT_STAGES, check_project


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "Test Plugin"
    DataProject("skill", "reviewpack", "review", "1").create(root)
    return root


@pytest.mark.skipif(os.name != "posix", reason="disposable Product")
@pytest.mark.parametrize("kind", ["skill", "prompt"])
def test_author_to_verified_wheel(kind, tmp_path, monkeypatch, capsys):
    root = tmp_path / "My Plugin"
    home = tmp_path / "untouched"
    monkeypatch.setenv("LOUSHANG_HOME", str(home))
    args = ["init", str(root), "--template", kind, "--plugin-id", "reviewpack",
            "--resource-name", "review", "--version", "2.1"]
    assert main(args) == 0
    source = root / ("skills/review/SKILL.md" if kind == "skill" else "prompts/review.md")
    source.write_text(source.read_text() + "\nCompare the diff with the spec. $ARGUMENTS\n")
    before = source.read_bytes()
    assert main(args) == 1
    capsys.readouterr()
    output = tmp_path / "verified"
    capture = Mock(wraps=verification.inspect_coding_data_wheel)
    monkeypatch.setattr(verification, "inspect_coding_data_wheel", capture)
    assert main(["check", str(root), "--json", "--output-dir", str(output)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["status"] == "passed" and report["workspace"] == "disposable"
    assert set(report["stages"].values()) == {"passed"}
    artifact = output / "reviewpack-2.1-py3-none-any.whl"
    assert hashlib.sha256(artifact.read_bytes()).hexdigest() == report["artifactSha256"]
    capture.assert_called_once()
    assert not capture.call_args.args[0].exists()
    assert source.read_bytes() == before and not (root / "dist").exists()
    assert not home.exists() and os.environ["LOUSHANG_HOME"] == str(home)


@pytest.mark.parametrize("bad", [
    b'{}', b'{"schemaVersion":1,"schemaVersion":1}', b'x' * 16385,
    b'{"schemaVersion":true,"kind":"skill","pluginId":"a","resourceName":"a","version":"1"}',
    b'{"schemaVersion":1,"kind":"skill","pluginId":"a","resourceName":"../a","version":"1"}',
])
def test_invalid_metadata(project, bad):
    (project / METADATA).write_bytes(bad)
    check = Mock()
    report = check_project(project, check)
    assert report.failed_stage == "source"
    check.assert_not_called()


def test_no_replace_and_one_build(project, tmp_path, monkeypatch):
    profile = DataProject.load(project).profile
    compile_once = Mock(wraps=profile.compile_artifacts)
    instrumented = replace(profile, compile_artifacts=compile_once)
    monkeypatch.setattr("loushang.plugin.authoring.coding.project.SKILL", instrumented)
    wheel = tmp_path / "reviewpack-1-py3-none-any.whl"
    wheel.write_bytes(b"keep")
    report = check_project(project, lambda *_: None, tmp_path)
    compile_once.assert_called_once()
    assert report.failed_stage == "export" and report.output is None
    assert wheel.read_bytes() == b"keep"


def test_drift_before_smoke(project, monkeypatch):
    inspect = verification.inspect_coding_data_wheel

    def changed(path):
        facts = inspect(path)
        return replace(facts, identity=replace(facts.identity, digest="0" * 64))

    monkeypatch.setattr(verification, "inspect_coding_data_wheel", changed)
    check = Mock()
    assert check_project(project, check).error_code == "artifact_mismatch"
    check.assert_not_called()


@pytest.mark.skipif(os.name != "posix", reason="POSIX smoke adapter")
@pytest.mark.parametrize("mode", ["digest", "malformed", "timeout", "setup", "selection", "use", "exit"])
def test_untrusted_evidence(mode, project, tmp_path, monkeypatch):
    output = tmp_path / "out"
    calls = []

    def run(argv, **kwargs):
        path = Path(argv[5])
        calls.append(path)
        assert kwargs["cwd"] == str(path.parent)
        data = dict(status="passed", workspace="disposable", modelTransport="offline",
                    artifactSha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                    productAdmission="passed", productSelection="passed", productUse="passed")
        if mode == "timeout":
            raise subprocess.TimeoutExpired(argv, 180)
        if mode == "setup":
            data.update(status="failed", failedStage="workspace_setup", errorCode="product_cutover_refused",
                        productAdmission="not_checked", productSelection="not_checked", productUse="not_checked")
        if mode == "digest":
            data.update(artifactSha256="0" * 64)
        if mode == "selection":
            data.update(status="failed", failedStage="product_selection", errorCode="resource_not_selected",
                        productSelection="failed", productUse="not_checked")
        if mode == "use":
            data.update(status="failed", failedStage="product_use", errorCode="resource_use_unproven",
                        productUse="failed")
        payload = b"not json" if mode == "malformed" else json.dumps(data).encode()
        code = int(mode == "exit" or data["status"] == "failed")
        return subprocess.CompletedProcess(argv, code, payload)

    monkeypatch.setattr(product_check.subprocess, "run", run)
    report = check_project(project, product_check.check_disposable_product, output)
    assert len(calls) == 1 and not calls[0].exists() and not output.exists()
    if mode in {"selection", "use"}:
        assert report.failed_stage == ("productSelection" if mode == "selection" else "productUse")
        assert report.stages["productAdmission"] == "passed"
    else:
        assert report.failed_stage == "verification"
        assert all(report.stages[step] == "not_checked" for step in PRODUCT_STAGES)


@pytest.mark.parametrize("fail_first", [True, False])
def test_cleanup_failure(project, tmp_path, monkeypatch, fail_first):
    output = tmp_path / "out"
    cleanup = verification.TemporaryDirectory.cleanup

    def fail(self):
        cleanup(self)
        raise OSError("simulated cleanup failure")

    def check(*_):
        if fail_first:
            raise verification.ProjectError("primary", "primary")
        return None

    monkeypatch.setattr(verification.TemporaryDirectory, "cleanup", fail)
    report = check_project(project, check, output)
    assert report.cleanup_failed and not output.exists()
    assert report.error_code == ("primary" if fail_first else "cleanup_failed")
    assert report.stages["productUse"] == ("not_checked" if fail_first else "passed")


@pytest.mark.skipif(os.name != "posix", reason="symlink support")
def test_reject_linked_directory(project):
    source = project / "skills"
    source.rename(project / "other")
    source.symlink_to(project / "other")
    assert check_project(project, Mock()).failed_stage == "source"
