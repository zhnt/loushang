"""The explicit Windows Worker operator entry stays platform gated."""

from __future__ import annotations

import json
import os
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

import loushang.coding.cli.package_worker_windows_candidate as cli
from loushang.coding.package import product_runtime
from loushang.harness.cli import worker_candidate
from loushang.harness.package_product import _worker_product_authority
from loushang.harness.resources.packages.plugin_lifecycle.journal import (
    PackageLifecycleJournal,
)


def _candidate_application(product: object) -> SimpleNamespace:
    return SimpleNamespace(
        runtime_owner=SimpleNamespace(product_owner=product), close=lambda: None
    )


def _bind_test_product(product: object, **overrides):
    """Keep real command dispatch while supplying a test Product to the operator."""
    operator_type = worker_candidate.NativeWorkerCandidateOperator
    run = operator_type.run

    def dispatch(operator, argv, *, load_actions, **kwargs):
        return run(
            operator, argv,
            load_actions=lambda: replace(load_actions(), product_type=type(product), **overrides),
            **kwargs,
        )

    return patch.object(operator_type, "run", dispatch)


@pytest.mark.parametrize("windows_candidate", (True, False))
def test_windows_worker_candidate_cli_requires_native_platform(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    windows_candidate: bool,
) -> None:
    monkeypatch.setattr(worker_candidate, "os", SimpleNamespace(name="posix"))
    args = ["--workspace", str(tmp_path)]
    if windows_candidate:
        args.append("--windows-candidate")
    args.extend(("recover-crash", "--attempt-id", "a" * 32))
    with patch.object(type(product_runtime._FRESH_BOOTSTRAP), "open_installed_application") as opened:
        assert cli.main(args) == 1
    opened.assert_not_called()
    assert "windows_worker_candidate_platform_closed" in capsys.readouterr().err
    assert tuple(tmp_path.iterdir()) == ()


def test_windows_worker_explicit_operator_command_needs_no_candidate_switch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(worker_candidate, "os", SimpleNamespace(name="nt"))
    product = object()
    application = _candidate_application(product)
    action = Mock(return_value={"workerSelection": "checked"})
    layout = Mock()
    with (
        patch.object(worker_candidate.platform, "machine", return_value="AMD64"),
        patch.object(product_runtime, "_FRESH_BOOTSTRAP", replace(product_runtime._FRESH_BOOTSTRAP, resolve_layout=layout)),
        _bind_test_product(product, execute=action),
        patch.object(type(product_runtime._FRESH_BOOTSTRAP), "open_installed_application", return_value=application),
    ):
        assert (
            cli.main(
                (
                    "--workspace",
                    str(tmp_path),
                    "candidate-status",
                    "--plugin-id",
                    "demo",
                )
            )
            == 0
        )
    layout.assert_called_once_with(tmp_path)
    action.assert_called_once()
    assert '"workerSelection": "checked"' in capsys.readouterr().out


def test_windows_candidate_capture_uses_source_without_opening_application(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(worker_candidate, "os", SimpleNamespace(name="nt"))
    bootstrap_type = type(product_runtime._FRESH_BOOTSTRAP)
    source_catalog_type = type(product_runtime._FRESH_BOOTSTRAP.source_catalogs)
    wheel = tmp_path / "candidate.whl"
    binding = SimpleNamespace(to_dict=lambda: {"artifactDigest": "a" * 64})
    layout = Mock()
    with (
        patch.object(worker_candidate.platform, "machine", return_value="AMD64"),
        patch.object(product_runtime, "_FRESH_BOOTSTRAP", replace(product_runtime._FRESH_BOOTSTRAP, resolve_layout=layout)),
        patch.object(bootstrap_type, "open_installed_application") as opened,
        patch.object(source_catalog_type, "capture_worker", return_value=binding) as capture,
    ):
        result = cli.main((
            "--workspace", str(tmp_path), "candidate-capture", "--wheel", str(wheel),
            "--contribution-id", "query-provider", "--owner-id", "coding",
        ))

    assert result == 0
    layout.assert_called_once_with(tmp_path)
    opened.assert_not_called()
    assert capture.call_args.args == (wheel, layout.return_value)
    admission = capture.call_args.kwargs["admission"]
    assert admission.native_platform == "windows-amd64"
    assert admission.contribution_id == "query-provider"
    assert admission.owner_id == "coding"
    assert json.loads(capsys.readouterr().out) == {
        "workerCandidateBinding": {"artifactDigest": "a" * 64},
        "productAdmission": "not_checked",
        "productUse": "not_checked",
    }


def test_windows_worker_update_reports_required_opt_in_revocation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(worker_candidate, "os", SimpleNamespace(name="nt"))

    product = SimpleNamespace(state_root=tmp_path)
    application = _candidate_application(product)
    selected = SimpleNamespace(
        selection=SimpleNamespace(
            package_revision=SimpleNamespace(package_content_digest="a" * 64),
            desired_state="installed_enabled",
        )
    )

    layout = Mock()
    with (
        patch.object(worker_candidate.platform, "machine", return_value="AMD64"),
        patch.object(product_runtime, "_FRESH_BOOTSTRAP", replace(product_runtime._FRESH_BOOTSTRAP, resolve_layout=layout)),
        _bind_test_product(product),
        patch.object(type(product_runtime._FRESH_BOOTSTRAP), "open_installed_application", return_value=application),
        patch.object(_worker_product_authority, "CodingWindowsWorkerProductOptInOwner") as opt_in,
        patch.object(PackageLifecycleJournal, "request", return_value=None),
        patch.object(
            worker_candidate,
            "_capture_worker_candidate_installations",
            return_value=(None, SimpleNamespace(inventory_revision=1), (selected,)),
        ),
    ):
        opt_in.return_value.current.return_value = SimpleNamespace(action="allow")
        assert (
            cli.main(
                (
                    "--workspace",
                    str(tmp_path),
                    "candidate-update",
                    "--plugin-id",
                    "demo",
                    "--from-artifact-digest",
                    "a" * 64,
                    "--artifact-digest",
                    "b" * 64,
                    "--operation-id",
                    "update-demo",
                    "--expected-inventory-revision",
                    "1",
                )
            )
            == 1
        )
    output = capsys.readouterr()
    assert output.out == ""
    assert "windows_worker_candidate_opt_in_revoke_required" in output.err
    assert tuple(tmp_path.iterdir()) == ()


@pytest.mark.parametrize("matching_review", (True, False))
def test_windows_worker_release_install_checks_review_before_publishing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    matching_review: bool,
) -> None:
    from loushang.harness.package_product._coding_worker_windows_backend_release import (
        CodingWindowsWorkerBackendMaterialReviewV1,
    )
    from loushang.harness.package_product._coding_worker_windows_installed_backend import (
        CodingWindowsWorkerInstalledBackendV1,
    )
    from loushang.harness.package_product.product_worker_candidate import (
        NativeWorkerReleaseInput,
    )

    monkeypatch.setattr(worker_candidate, "os", SimpleNamespace(name="nt"))
    product = object()
    wheel = b"frozen-wheel"
    review = SimpleNamespace(review_id="review:current")
    material = SimpleNamespace(review=review)
    native = SimpleNamespace(
        approval_generation=7,
        native_closure=lambda: SimpleNamespace(to_dict=lambda: {"platform": "windows-amd64"}),
    )
    application = _candidate_application(product)
    review_id = review.review_id if matching_review else "review:stale"

    layout = Mock()
    with (
        patch.object(worker_candidate.platform, "machine", return_value="AMD64"),
        patch.object(product_runtime, "_FRESH_BOOTSTRAP", replace(product_runtime._FRESH_BOOTSTRAP, resolve_layout=layout)),
        _bind_test_product(product),
        patch.object(type(product_runtime._FRESH_BOOTSTRAP), "open_installed_application", return_value=application),
        patch.object(NativeWorkerReleaseInput, "read", return_value=wheel) as read,
        patch.object(CodingWindowsWorkerBackendMaterialReviewV1, "_inspect_material", return_value=material) as inspect,
        patch.object(CodingWindowsWorkerInstalledBackendV1, "_install", return_value=native) as install,
    ):
        status = cli.main((
            "--workspace", str(tmp_path), "release-install",
            "--wheel", "candidate.whl", "--review-id", review_id,
        ))

    read.assert_called_once_with("candidate.whl")
    inspect.assert_called_once_with(product, loushang_wheel=wheel)
    output = capsys.readouterr()
    if matching_review:
        assert status == 0
        install.assert_called_once_with(product, loushang_wheel=wheel, review_id=review_id)
        assert json.loads(output.out) == {
            "nativeClosure": {"platform": "windows-amd64"},
            "approvalGeneration": 7,
        }
    else:
        assert status == 1
        install.assert_not_called()
        assert output.out == ""
        assert "windows_worker_candidate_recovery_unavailable" in output.err


@pytest.mark.skipif(os.name != "nt", reason="requires native Windows")
def test_native_windows_worker_operator_accepts_command_without_candidate_switch(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    product = object()
    application = _candidate_application(product)
    action = Mock(return_value={"workerSelection": "checked"})
    layout = Mock()
    with (
        patch.object(product_runtime, "_FRESH_BOOTSTRAP", replace(product_runtime._FRESH_BOOTSTRAP, resolve_layout=layout)),
        _bind_test_product(product, execute=action),
        patch.object(type(product_runtime._FRESH_BOOTSTRAP), "open_installed_application", return_value=application),
    ):
        assert (
            cli.main(
                (
                    "--workspace",
                    str(tmp_path),
                    "candidate-status",
                    "--plugin-id",
                    "demo",
                )
            )
            == 0
        )
    layout.assert_called_once_with(tmp_path)
    action.assert_called_once()
    assert action.call_args.args[1].windows_candidate is False
    assert '"workerSelection": "checked"' in capsys.readouterr().out
