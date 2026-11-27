"""Product-bound Windows candidate backup for the current Coding Arch shape.

This owner retains and verifies bytes. It grants no deletion, restore, expiry,
or ordinary Session routing authority. An incomplete stage stays as debt.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product._backup_topology import (
    read_windows_private_backup_retention,
)
from loushang.harness.package_product._private_data_custody import WindowsProductBackup
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._private_data_backup_windows import (
    WindowsPrivateArchiveIO,
)
from loushang.harness.plugin_management._private_data_records import (
    _valid_digest as _digest,
)
from loushang.harness.plugin_management.application import (
    PluginBackupRetentionSnapshotV1,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1

from .installation_private_data import coding_arch_workspace_installation_key
from .private_data_backup_records import (
    _RETENTION_REVISION_DOMAIN,
    _RETENTION_REVISION_PREFIX,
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

    def __post_init__(self) -> None:
        require_coding_arch_backup_writer(self.product)
        self._targets.require_bound(self.layout, self.product)

    def retain(
        self, key: PluginInstallationKeyV1
    ) -> CodingArchPrivateDataBackupReceiptV1:
        return self._retain_backup(key)

    def verify(
        self, key: PluginInstallationKeyV1, backup_id_value: str
    ) -> CodingArchPrivateDataBackupReceiptV1:
        return self._verify_backup(key, backup_id_value)

    def snapshot(self) -> PluginBackupRetentionSnapshotV1:
        """Project verified archives and receipt-backed expiry conservatively."""

        from .private_data_backup_expiry_records import _tombstone_name
        from .private_data_windows_backup_expiry_journal import (
            CodingWindowsArchBackupExpiryTransaction,
        )

        key = coding_arch_workspace_installation_key(self.layout.scope_id)
        return read_windows_private_backup_retention(
            self.product,
            key,
            tree_io=self._archive_io.io,
            read_expiry=CodingWindowsArchBackupExpiryTransaction.read_history,
            tombstone_name=lambda latest: _tombstone_name(
                latest.plan, latest.confirmation
            ),
            retained_receipts=lambda tombstone, pending: self._archive_io.retained_receipts(
                self._backup_parent(key), key,
                package_root=lambda: self.layout.package_root,
                is_archive_name=_digest,
                allowed_tombstone=tombstone,
                pending_backup_id=pending,
            ),
            revision_domain=_RETENTION_REVISION_DOMAIN,
            revision_prefix=_RETENTION_REVISION_PREFIX,
            label="Windows Coding Arch",
        )


__all__ = ["CodingWindowsArchPrivateDataBackupOwner"]
