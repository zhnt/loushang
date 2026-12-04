"""Product-bound Windows candidate backup for the current Coding Arch shape.

This owner retains and verifies bytes. It grants no deletion, restore, expiry,
or ordinary Session routing authority. An incomplete stage stays as debt.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product._private_data_custody import WindowsProductBackup
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._private_data_backup_windows import (
    WindowsPrivateArchiveIO,
)
from loushang.harness.plugin_management._private_data_expiry import (
    PrivateDataBackupExpiryEventWire,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1

from .private_data_backup_expiry_records import _RETENTION
from .private_data_backup_records import (
    CodingArchPrivateDataBackupReceiptV1,
    backup_manifest_codec,
    backup_parent,
)
from .private_data_deletion_preview import CodingArchPrivateDataTargetSnapshotV1
from .private_data_windows_preview import (
    _ARCH_TARGET_ACCESS,
    _capture_windows_target_snapshot,
    _native_io,
)
from .product_backup_types import require_coding_arch_backup_writer

_archive_io = WindowsPrivateArchiveIO(
    _native_io,
    backup_manifest_codec(windows=True),
    lambda path, expected: _capture_windows_target_snapshot(
        path, expected_root=expected
    ),
)


def _read_expiry_history(
    state_root: Path, fd: int,
) -> tuple[tuple[PrivateDataBackupExpiryEventWire, ...], int | None]:
    from .private_data_windows_backup_expiry_journal import (
        CodingWindowsArchBackupExpiryTransaction,
    )

    return CodingWindowsArchBackupExpiryTransaction.read_history(state_root, fd)


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataBackupOwner(
    WindowsProductBackup[
        CodingPluginLifecycleStateLayout,
        CodingArchPrivateDataTargetSnapshotV1,
        CodingArchPrivateDataBackupReceiptV1,
    ]
):
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner
    _targets = _ARCH_TARGET_ACCESS
    _archive_io = _archive_io
    _archive_parent_for = staticmethod(backup_parent)
    _require_writer = staticmethod(require_coding_arch_backup_writer)
    _retention = _RETENTION
    _expiry_history = staticmethod(_read_expiry_history)

    def retain(
        self, key: PluginInstallationKeyV1
    ) -> CodingArchPrivateDataBackupReceiptV1:
        return self._retain_backup(key)

    def verify(
        self, key: PluginInstallationKeyV1, backup_id_value: str
    ) -> CodingArchPrivateDataBackupReceiptV1:
        return self._verify_backup(key, backup_id_value)


__all__ = ["CodingWindowsArchPrivateDataBackupOwner"]
