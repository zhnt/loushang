"""Native archival codec and expiry history for the deployed Arch format."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product.private_data.archive import (
    _archive_io as _archive_io,
)
from loushang.harness.package_product.private_data.coding_topology import (
    require_coding_arch_backup_writer,
)
from loushang.harness.package_product.private_data.retention import _RETENTION
from loushang.harness.package_product.private_data.windows.owners import (
    WindowsProductBackup,
)
from loushang.harness.package_product.private_data.windows.target import (
    _ARCH_TARGET_ACCESS as _ARCH_TARGET_ACCESS,
)
from loushang.harness.package_product.private_data.windows.target import (
    _native_io as _native_io,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupReceiptV1,
    CodingArchPrivateDataTargetSnapshotV1,
)
from loushang.harness.plugin_management._private_data_expiry import (
    PrivateDataBackupExpiryEventWire,
)
from loushang.harness.sdk_surface import _restore_module_identities


def _read_expiry_history(
    state_root: Path, fd: int,
) -> tuple[tuple[PrivateDataBackupExpiryEventWire, ...], int | None]:
    from loushang.harness.package_product.private_data.windows.expiry_journal import (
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


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_private_archive"
)
