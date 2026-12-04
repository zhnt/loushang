"""Read-only Product proof for restoring a Windows Arch private-data backup.

An archive being readable does not grant write authority. This preview binds
the exact retained bytes to the latest completed deletion and an absent target.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product._private_data_custody import (
    _WindowsPrivateDataProduct,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1

from .private_data_restore_confirmation import (
    CodingArchPrivateDataRestoreConfirmationV1,
)
from .private_data_restore_records import CodingArchPrivateDataRestorePlanV1
from .private_data_windows_preview import _ARCH_TARGET_ACCESS
from .private_data_windows_restore_journal import (
    _CodingWindowsRestoreEvidence,
    _CodingWindowsRestoreReader,
)


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataRestorePreview(_CodingWindowsRestoreEvidence):
    layout: CodingPluginLifecycleStateLayout
    product: _WindowsPrivateDataProduct

    def __post_init__(self) -> None:
        _ARCH_TARGET_ACCESS.require_bound(self.layout, self.product, read_only=True)

    def preview(
        self, key: PluginInstallationKeyV1, backup_id: str
    ) -> CodingArchPrivateDataRestorePlanV1:
        return self._preview_installation(key, backup_id)

    def verify_confirmation(
        self, plan: CodingArchPrivateDataRestorePlanV1, confirmation_id: str
    ) -> CodingArchPrivateDataRestoreConfirmationV1:
        return _ARCH_TARGET_ACCESS.read_history(
            self.layout, self.product, create=_CodingWindowsRestoreReader,
            read=lambda history: history.verify_confirmation(plan, confirmation_id),
        )


__all__ = ["CodingWindowsArchPrivateDataRestorePreview"]
