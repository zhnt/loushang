"""Read-only Product proof for restoring a Windows Arch private-data backup.

An archive being readable does not grant write authority. This preview binds
the exact retained bytes to the latest completed deletion and an absent target.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product.private_data.custody import (
    _WindowsPrivateDataProduct,
)
from loushang.harness.package_product.private_data.windows.restore_journal import (
    _CodingRestoreHistoryPreview,
    _CodingWindowsRestoreEvidence,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataRestoreConfirmationV1,
    CodingArchPrivateDataRestorePlanV1,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataRestorePreview(
    _CodingWindowsRestoreEvidence, _CodingRestoreHistoryPreview,
):
    layout: CodingPluginLifecycleStateLayout
    product: _WindowsPrivateDataProduct

    def preview(
        self, key: PluginInstallationKeyV1, backup_id: str
    ) -> CodingArchPrivateDataRestorePlanV1:
        return self._preview_installation(key, backup_id)

    def verify_confirmation(
        self, plan: CodingArchPrivateDataRestorePlanV1, confirmation_id: str
    ) -> CodingArchPrivateDataRestoreConfirmationV1:
        return self._read_restore_history(lambda history: history.verify_confirmation(plan, confirmation_id))


__all__ = ["CodingWindowsArchPrivateDataRestorePreview"]


_seen_exports: set[int] = set()
for _export in (
    CodingWindowsArchPrivateDataRestorePreview,
):
    _restore_identity(_export, __name__, "loushang.coding.package_private_data_windows_restore_preview", _seen_exports)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_private_restore_preview"
)
