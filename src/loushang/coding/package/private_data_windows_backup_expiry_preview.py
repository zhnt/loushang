"""Read-only Windows candidate for independently confirmed Arch backup expiry."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product._private_data_custody import (
    WindowsProductRestoreHistoryPreview,
    _WindowsPrivateDataProduct,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1

from .private_data_backup_expiry_records import CodingArchPrivateDataBackupExpiryPlanV1
from .private_data_deletion_preview import CodingArchPrivateDataTargetSnapshotV1
from .private_data_windows_backup_expiry_journal import (
    _CodingWindowsExpiryEvidence,
)
from .private_data_windows_preview import _ARCH_TARGET_ACCESS
from .private_data_windows_restore_journal import _CodingWindowsRestoreReader


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataBackupExpiryPreview(
    _CodingWindowsExpiryEvidence,
    WindowsProductRestoreHistoryPreview[
        CodingPluginLifecycleStateLayout, CodingArchPrivateDataTargetSnapshotV1, _CodingWindowsRestoreReader,
    ],
):
    layout: CodingPluginLifecycleStateLayout
    product: _WindowsPrivateDataProduct

    _targets = _ARCH_TARGET_ACCESS
    _restore_history_reader = staticmethod(lambda *args: _CodingWindowsRestoreReader(*args))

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
