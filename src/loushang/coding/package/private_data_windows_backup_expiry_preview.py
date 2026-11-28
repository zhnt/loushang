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
    _CodingWindowsExpiryEvidence,
)
from .private_data_windows_preview import _ARCH_TARGET_ACCESS
from .private_data_windows_restore_journal import _CodingWindowsRestoreReader


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataBackupExpiryPreview(_CodingWindowsExpiryEvidence):
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner

    def __post_init__(self) -> None:
        _ARCH_TARGET_ACCESS.require_bound(self.layout, self.product, read_only=True)

    def preview(
        self,
        key: PluginInstallationKeyV1,
        backup_id: str,
        confirmation_id: str,
    ) -> CodingArchPrivateDataBackupExpiryPlanV1:
        """Bind exact Product, restore, archive, and independent confirmation."""

        with (
            _ARCH_TARGET_ACCESS.hold_read(self.layout, self.product, read_only=True),
            self.product.epoch_runtime.borrow_existing_product_state_root_descriptor() as fd,
        ):
            restore = _CodingWindowsRestoreReader(self.layout, self.product, fd)
            try:
                return self._plan_expiry(
                    restore, key, backup_id, confirmation_id,
                    snapshot=lambda: restore._capture_desired()[0],
                )
            finally:
                restore._close()


__all__ = ["CodingWindowsArchPrivateDataBackupExpiryPreview"]
