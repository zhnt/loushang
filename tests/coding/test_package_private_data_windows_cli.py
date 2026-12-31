"""The Windows private-data command must bind the existing Product client."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

import loushang.coding.cli.plugin_private_data as cli
from loushang.coding.package import product_runtime
from loushang.harness.cli import package_lifecycle
from loushang.harness.package_product.migration.coding import (
    snapshot_member as layout_binding,
)


def test_windows_private_data_status_uses_product_client(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(package_lifecycle, "_private_data_operator_platform", lambda *_: "windows")
    record = SimpleNamespace(to_dict=lambda: {"status": "retained"})
    with (
        patch.object(layout_binding, "resolve_coding_plugin_lifecycle_state_layout") as layout,
        patch.object(product_runtime, "open_coding_windows_arch_backup_candidate_client") as open_client,
        patch.object(
            product_runtime, "_FRESH_BOOTSTRAP",
            replace(product_runtime._FRESH_BOOTSTRAP, read_installed_version=lambda: "2.0.0"),
        ),
    ):
        open_client.return_value.status.return_value = record
        assert cli.main(
            (
                "--workspace",
                str(tmp_path),
                "--plugin-id",
                "coding.arch.default",
                "backup-status",
            )
        ) == 0
    open_client.assert_called_once_with(
        tmp_path, layout=layout.return_value, runtime_version="2.0.0"
    )
    assert json.loads(capsys.readouterr().out) == {
        "backupRetention": {"status": "retained"}
    }


def test_windows_restore_confirmation_needs_original_plan(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(package_lifecycle, "_private_data_operator_platform", lambda *_: "windows")
    with (
        patch.object(layout_binding, "resolve_coding_plugin_lifecycle_state_layout"),
        patch.object(product_runtime, "open_coding_windows_arch_backup_candidate_client") as open_client,
        patch.object(
            product_runtime, "_FRESH_BOOTSTRAP",
            replace(product_runtime._FRESH_BOOTSTRAP, read_installed_version=lambda: "2.0.0"),
        ),
    ):
        assert cli.main(
            (
                "--workspace",
                str(tmp_path),
                "--plugin-id",
                "coding.arch.default",
                "restore-confirm",
                "--backup-id",
                "a" * 64,
            )
        ) == 1
    open_client.return_value.restore_confirm.assert_not_called()
    assert "operation_refused" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("action", "method", "field", "extra"),
    (
        ("restore-preview", "restore_preview", "restorePlan", ()),
        (
            "backup-expiry-preview", "backup_expiry_preview", "backupExpiryPlan",
            ("--confirmation-id", "arch-restore-confirm:" + "c" * 64),
        ),
        (
            "restore-confirm-verify", "restore_confirm_verify", "restoreConfirmation",
            ("--confirmation-id", "arch-restore-confirm:" + "c" * 64),
        ),
    ),
)
def test_windows_restore_and_expiry_reads_use_read_product(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    action: str,
    method: str,
    field: str,
    extra: tuple[str, ...],
) -> None:
    from contextlib import contextmanager

    from loushang.coding.package.product_runtime import _SOURCE_CATALOGS
    from loushang.harness.cli.package_lifecycle import PrivateDataOperatorProfile
    from loushang.harness.package_product import _coding_windows_private_sdk as clients
    from loushang.harness.package_product import _private_data_custody as custody
    from loushang.harness.workspace.paths import read_workspace_directory_identity

    identity = read_workspace_directory_identity(tmp_path)
    assert identity is not None
    layout = SimpleNamespace(scope_id="workspace:" + "a" * 64, historical_origin=None)
    client = object.__new__(clients.CodingWindowsArchBackupCandidateClientV1)
    for name, value in (
        ("workspace", tmp_path), ("layout", layout), ("workspace_identity", identity),
    ):
        object.__setattr__(client, name, value)
    object.__setattr__(client, "_source_catalogs", _SOURCE_CATALOGS)
    product = object()
    plan = SimpleNamespace(to_dict=lambda: {"plan": action}, fingerprint="exact-proof")
    observed = []

    @contextmanager
    def hold_read_product(
        checked_layout, *, workspace, workspace_scope, source_catalogs, topology, check_completed,
    ):
        assert checked_layout is layout and workspace == tmp_path
        assert workspace_scope is clients._workspace_scope_id
        assert source_catalogs is _SOURCE_CATALOGS and topology is clients._TOPOLOGY
        observed.append("enter")
        try:
            yield product
            assert check_completed.__self__ is client
            check_completed()
            observed.append("workspace checked")
        finally:
            observed.append("close")

    def preview(*args):
        assert args[0] == client.installation_key and args[1] == "b" * 64
        observed.append("preview")
        return plan

    def verify(restore_plan, confirmation_id):
        assert restore_plan is plan and confirmation_id == extra[1]
        observed.append("preview")
        return plan

    def construct(checked_layout, checked_product):
        assert checked_layout is layout and checked_product is product
        return SimpleNamespace(preview=preview, verify_confirmation=verify)

    def refuse_write(*args, **kwargs):
        pytest.fail("Preview opened writable Product")

    monkeypatch.setattr(package_lifecycle, "_private_data_operator_platform", lambda *_: "windows")
    monkeypatch.setattr(layout_binding, "resolve_coding_plugin_lifecycle_state_layout", lambda *a, **kw: layout)
    monkeypatch.setattr(product_runtime, "open_coding_windows_arch_backup_candidate_client", lambda *a, **kw: client)
    monkeypatch.setattr(
        product_runtime, "_FRESH_BOOTSTRAP",
        replace(product_runtime._FRESH_BOOTSTRAP, read_installed_version=lambda: "2.0.0"),
    )
    monkeypatch.setattr(clients, "coding_fenced_product_exists", lambda _: True)
    object.__setattr__(client, "_open_application", refuse_write)
    monkeypatch.setattr(custody, "hold_windows_private_data_read_product", hold_read_product)
    monkeypatch.setattr(type(client), "_restore_preview_owner", staticmethod(construct))
    monkeypatch.setattr(type(client), "_expiry_preview_owner", staticmethod(construct))

    argument = "b" * 64
    if action == "restore-confirm-verify":
        monkeypatch.setattr(type(client), "_require_restore_plan", lambda *_: None)
        monkeypatch.setattr(PrivateDataOperatorProfile, "read_windows_restore_confirmation_target", lambda *_: plan)
        argument = plan
    assert getattr(client, method)(argument, *extra[1:]) is plan
    assert cli.main((
        "--workspace", str(tmp_path), "--plugin-id", "coding.arch.default",
        action, "--backup-id", "b" * 64, *extra,
    )) == 0
    assert observed == ["enter", "preview", "workspace checked", "close"] * 2
    document = {field: {"plan": action}}
    if action != "restore-confirm-verify":
        document["fingerprint"] = "exact-proof"
    assert json.loads(capsys.readouterr().out) == document
