"""Read-only Product proof for restoring a Windows Arch private-data backup.

An archive being readable does not grant write authority. This preview binds
the exact retained bytes to the latest completed deletion and an absent target.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product._private_data_custody import (
    WindowsProductRestoreHistoryPreview,
    _WindowsPrivateDataProduct,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1

from .private_data_deletion_preview import CodingArchPrivateDataTargetSnapshotV1
from .private_data_restore_confirmation import (
    CodingArchPrivateDataRestoreConfirmationV1,
)
from .private_data_restore_records import CodingArchPrivateDataRestorePlanV1
from .private_data_windows_preview import _ARCH_TARGET_ACCESS as _ARCH_TARGET_ACCESS
from .private_data_windows_restore_journal import (
    _CodingWindowsRestoreEvidence,
    _CodingWindowsRestoreReader,
)


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataRestorePreview(
    _CodingWindowsRestoreEvidence,
    WindowsProductRestoreHistoryPreview[
        CodingPluginLifecycleStateLayout, CodingArchPrivateDataTargetSnapshotV1, _CodingWindowsRestoreReader,
    ],
):
    layout: CodingPluginLifecycleStateLayout
    product: _WindowsPrivateDataProduct

    _restore_history_reader = staticmethod(lambda *args: _CodingWindowsRestoreReader(*args))

    def preview(
        self, key: PluginInstallationKeyV1, backup_id: str
    ) -> CodingArchPrivateDataRestorePlanV1:
        return self._preview_installation(key, backup_id)

    def verify_confirmation(
        self, plan: CodingArchPrivateDataRestorePlanV1, confirmation_id: str
    ) -> CodingArchPrivateDataRestoreConfirmationV1:
        return self._read_restore_history(lambda history: history.verify_confirmation(plan, confirmation_id))


__all__ = ["CodingWindowsArchPrivateDataRestorePreview"]
