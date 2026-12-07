"""Native archival codec and expiry history for the deployed Arch format."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from loushang.harness.package_product._coding_backup_topology import (
    require_coding_arch_backup_writer,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product._coding_private_retention import _RETENTION
from loushang.harness.package_product._private_data_custody import WindowsProductBackup
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupReceiptV1,
    CodingArchPrivateDataTargetSnapshotV1,
    backup_manifest_codec,
)
from loushang.harness.plugin_management._private_data_backup_windows import (
    WindowsPrivateArchiveIO,
)
from loushang.harness.plugin_management._private_data_expiry import (
    PrivateDataBackupExpiryEventWire,
)
from loushang.harness.sdk_surface import _restore_identity

from ._coding_windows_private_target import (
    _ARCH_TARGET_ACCESS,
    _capture_windows_target_snapshot,
    _native_io,
)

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
    from loushang.harness.package_product._coding_windows_private_expiry_journal import (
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
    _require_writer = staticmethod(require_coding_arch_backup_writer)
    _retention = _RETENTION
    _expiry_history = staticmethod(_read_expiry_history)


_restore_identity(
    CodingWindowsArchPrivateDataBackupOwner, __name__,
    "loushang.coding.package_private_data_windows_backup", set(),
)
