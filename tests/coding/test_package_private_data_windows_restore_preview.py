"""Portable evidence selection for Windows Arch restore preview."""

from __future__ import annotations

import stat
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import pytest

import loushang.harness.package_product.private_data.custody as _private_data_custody
from loushang.harness.package_product._coding_posix_private_deletion_journal import (
    CodingArchPrivateDataDeletionEventV1,
)
from loushang.harness.package_product._coding_private_backup_records import (
    CodingArchPrivateDataBackupReceiptV1,
    backup_id,
)
from loushang.harness.package_product._coding_private_snapshot import (
    CodingArchPrivateDataTargetSnapshotV1,
)
from loushang.harness.package_product._coding_windows_private_restore_preview import (
    CodingWindowsArchPrivateDataRestorePreview,
)
from loushang.harness.plugin_management.private_data_deletion import (
    PluginPrivateDataDeletionConfirmationV1,
    PluginPrivateDataDeletionPlanV1,
    PluginPrivateDataDeletionReceiptV1,
    latest_deleted_target_receipt,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1


def _deletion_event(
    key: PluginInstallationKeyV1,
    target: CodingArchPrivateDataTargetSnapshotV1,
    *,
    revision: int,
    completed: bool,
) -> CodingArchPrivateDataDeletionEventV1:
    plan = PluginPrivateDataDeletionPlanV1(
        key, "coding.arch.private-data:windows-v1", target.target_id
    )
    confirmation = PluginPrivateDataDeletionConfirmationV1(
        plan_fingerprint=plan.fingerprint,
        confirmation_id=f"windows-restore-preview:{revision}",
    )
    receipt = (
        PluginPrivateDataDeletionReceiptV1(
            installation_key=key,
            owner_id=plan.owner_id,
            target_id=plan.target_id,
            plan_fingerprint=plan.fingerprint,
            confirmation_id=confirmation.confirmation_id,
            receipt_id=f"windows-restore-deletion:{revision}",
            disposition="deleted",
        )
        if completed
        else None
    )
    return CodingArchPrivateDataDeletionEventV1(
        revision,
        "completed" if completed else "started",
        plan,
        confirmation,
        target,
        receipt,
    )


def test_windows_restore_requires_latest_matching_completed_deletion() -> None:
    key = PluginInstallationKeyV1(
        product_id="coding",
        installation_scope="workspace",
        scope_id="workspace:" + "a" * 64,
        plugin_id="coding.arch.default",
    )
    target = CodingArchPrivateDataTargetSnapshotV1(
        "b" * 64, (1, 2, stat.S_IFDIR | 0o700, 0, 3), ()
    )
    backup_identifier = backup_id(key, target)
    backup = CodingArchPrivateDataBackupReceiptV1(
        installation_key=key,
        source_target_id=target.target_id,
        backup_id=backup_identifier,
        file_count=0,
        byte_count=0,
        receipt_id="arch-backup:" + backup_identifier,
    )
    completed = _deletion_event(key, target, revision=3, completed=True)
    assert (
        latest_deleted_target_receipt((completed,), key, backup.source_target_id)
        == completed.receipt
    )

    pending = _deletion_event(key, target, revision=4, completed=False)
    assert (
        latest_deleted_target_receipt(
            (completed, pending), key, backup.source_target_id
        )
        is None
    )

    later_target = CodingArchPrivateDataTargetSnapshotV1(
        "b" * 64, (1, 99, stat.S_IFDIR | 0o700, 0, 4), ()
    )
    later = _deletion_event(key, later_target, revision=6, completed=True)
    assert (
        latest_deleted_target_receipt((completed, later), key, backup.source_target_id)
        is None
    )


def test_windows_restore_preview_borrows_descriptor_inside_read_fence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    preview_type = CodingWindowsArchPrivateDataRestorePreview
    targets = preview_type._targets
    layout = SimpleNamespace(scope_id="workspace:" + "a" * 64)
    key = targets.roots.installation_key(layout.scope_id)
    backup_id = "b" * 64
    trace = []

    def resolve_root(_roots, checked_layout, checked_key):
        assert checked_layout is layout and checked_key == key
        trace.append("resolve-root")
        return tmp_path

    @contextmanager
    def read_fence(owner, *, label, read_only):
        assert owner is product and label == "Windows Coding Arch" and read_only
        trace.append("enter-read")
        yield
        trace.append("exit-read")

    @contextmanager
    def borrow_descriptor():
        trace.append("borrow")
        yield 37
        trace.append("release")

    def inspect(_preview, root, checked_key, checked_backup, *, borrow_state, state_root):
        assert (root, checked_key, checked_backup) == (tmp_path, key, backup_id)
        assert state_root == tmp_path / "product-state"
        with borrow_state() as descriptor:
            assert descriptor == 37
            trace.append("inspect")
        return proof

    proof = object()
    product = SimpleNamespace(
        epoch_runtime=SimpleNamespace(
            control_root=tmp_path, borrow_existing_product_state_root_descriptor=borrow_descriptor
        )
    )
    monkeypatch.setattr(type(targets.roots), "installation_root", resolve_root)
    def require_bound(_targets, checked_layout, owner, *, read_only):
        assert checked_layout is layout and owner is product and read_only
        trace.append("bound")

    monkeypatch.setattr(type(targets), "require_bound", require_bound)
    monkeypatch.setattr(_private_data_custody, "windows_private_data_read_fence", read_fence)
    monkeypatch.setattr(preview_type, "_preview_restore", inspect)

    preview = preview_type(layout, product)
    with pytest.raises(ValueError, match="restore backup ID is invalid"):
        preview.preview(key, "invalid")
    assert trace == ["bound", "resolve-root"]

    trace.clear()
    assert preview.preview(key, backup_id) is proof
    assert trace == [
        "resolve-root", "bound", "enter-read", "borrow", "inspect", "release", "exit-read",
    ]
