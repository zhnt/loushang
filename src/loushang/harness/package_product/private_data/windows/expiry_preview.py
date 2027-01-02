"""Read-only Windows candidate for independently confirmed Arch backup expiry."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product.private_data.custody import (
    _WindowsPrivateDataProduct,
)
from loushang.harness.package_product.private_data.windows.expiry_journal import (
    _CodingWindowsExpiryEvidence,
)
from loushang.harness.package_product.private_data.windows.restore_journal import (
    _CodingRestoreHistoryPreview,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupExpiryPlanV1,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities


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


_seen_exports: set[int] = set()
for _export in (
    CodingWindowsArchPrivateDataBackupExpiryPreview,
):
    _restore_identity(_export, __name__, "loushang.coding.package_private_data_windows_backup_expiry_preview", _seen_exports)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_private_expiry_preview"
)
