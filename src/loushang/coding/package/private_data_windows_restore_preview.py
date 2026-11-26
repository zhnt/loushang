"""Read-only Product proof for restoring a Windows Arch private-data backup.

An archive being readable does not grant write authority. This preview binds
the exact retained bytes to the latest completed deletion and an absent target.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1

from .private_data_restore_records import CodingArchPrivateDataRestorePlanV1
from .private_data_windows_preview import CodingWindowsArchPrivateDataReadPreview
from .private_data_windows_restore_journal import _CodingWindowsRestoreEvidence


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataRestorePreview(_CodingWindowsRestoreEvidence):
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner

    def __post_init__(self) -> None:
        CodingWindowsArchPrivateDataReadPreview(self.layout, self.product)

    def preview(
        self, key: PluginInstallationKeyV1, backup_id: str
    ) -> CodingArchPrivateDataRestorePlanV1:
        root = self._root_for(key)
        if len(backup_id) != 64 or any(
            character not in "0123456789abcdef" for character in backup_id
        ):
            raise ValueError("Windows Coding Arch restore backup ID is invalid")

        with CodingWindowsArchPrivateDataReadPreview(self.layout, self.product)._offline():
            return self._preview_restore(
                root, key, backup_id,
                borrow_state=self.product.epoch_runtime.borrow_product_state_root_descriptor,
            )


__all__ = ["CodingWindowsArchPrivateDataRestorePreview"]
