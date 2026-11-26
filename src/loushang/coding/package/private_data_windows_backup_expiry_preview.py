"""Read-only Windows candidate for independently confirmed Arch backup expiry."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1

from .private_data_backup_expiry_records import CodingArchPrivateDataBackupExpiryPlanV1
from .private_data_windows_backup_expiry_journal import (
    CodingWindowsArchBackupExpiryTransaction,
)
from .private_data_windows_preview import CodingWindowsArchPrivateDataReadPreview
from .private_data_windows_restore_journal import (
    CodingWindowsArchPrivateDataRestoreJournal,
)


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataBackupExpiryPreview:
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner

    def __post_init__(self) -> None:
        CodingWindowsArchPrivateDataReadPreview(self.layout, self.product)

    def preview(
        self,
        key: PluginInstallationKeyV1,
        backup_id: str,
        confirmation_id: str,
    ) -> CodingArchPrivateDataBackupExpiryPlanV1:
        """Bind exact Product, restore, archive, and independent confirmation."""

        with CodingWindowsArchPrivateDataRestoreJournal(
            self.layout, self.product
        ).transaction() as restore:
            return CodingWindowsArchBackupExpiryTransaction(
                self.layout, self.product, restore
            )._preview_plan(key, backup_id, confirmation_id)


__all__ = ["CodingWindowsArchPrivateDataBackupExpiryPreview"]
