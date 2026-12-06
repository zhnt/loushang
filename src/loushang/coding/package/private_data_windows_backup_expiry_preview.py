"""Read-only Windows candidate for independently confirmed Arch backup expiry."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.coding.package.epoch_layout import CodingPluginLifecycleStateLayout
from loushang.harness.package_product._private_data_custody import (
    _WindowsPrivateDataProduct,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupExpiryPlanV1,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1

from .private_data_windows_backup_expiry_journal import (
    _CodingWindowsExpiryEvidence,
)
from .private_data_windows_restore_journal import _CodingRestoreHistoryPreview


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataBackupExpiryPreview(
    _CodingWindowsExpiryEvidence, _CodingRestoreHistoryPreview,
):
    layout: CodingPluginLifecycleStateLayout
    product: _WindowsPrivateDataProduct

    def preview(
        self,
        key: PluginInstallationKeyV1,
        backup_id: str,
        confirmation_id: str,
    ) -> CodingArchPrivateDataBackupExpiryPlanV1:
        """Bind exact Product, restore, archive, and independent confirmation."""

        return self._read_restore_history(
            lambda restore: self._preview_expiry_from_history(restore, key, backup_id, confirmation_id),
        )


__all__ = ["CodingWindowsArchPrivateDataBackupExpiryPreview"]
