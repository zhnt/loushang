"""Product-bound Windows candidate backup for the current Coding Arch shape.

This owner retains and verifies bytes. It grants no deletion, restore, expiry,
or ordinary Session routing authority. An incomplete stage stays as debt.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product._coding_private_retention import _RETENTION
from loushang.harness.package_product._coding_windows_private_archive import (
    _archive_io,
    _read_expiry_history,
)
from loushang.harness.package_product._coding_windows_private_target import (
    _ARCH_TARGET_ACCESS,
)
from loushang.harness.package_product._coding_windows_private_target import (
    _native_io as _native_io,
)
from loushang.harness.package_product._private_data_custody import WindowsProductBackup
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupReceiptV1,
    CodingArchPrivateDataTargetSnapshotV1,
)

from .product_backup_types import require_coding_arch_backup_writer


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


__all__ = ["CodingWindowsArchPrivateDataBackupOwner"]
