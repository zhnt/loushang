"""Offline Windows candidate for receipt-backed Arch backup expiry.

The archive is renamed through its verified handle before individual members
are deleted. Durable Product receipts permit exact retry after either effect.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product.private_data.windows.expiry_journal import (
    CodingWindowsArchBackupExpiryJournal,
    CodingWindowsArchBackupExpiryTransaction,
)
from loushang.harness.package_product.private_data.windows.owners import (
    WindowsProductBackupExpiryOwner,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupExpiryConfirmationV1,
    CodingArchPrivateDataBackupExpiryPlanV1,
    CodingArchPrivateDataBackupExpiryReceiptV1,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataBackupExpiryOwner(
    WindowsProductBackupExpiryOwner[
        CodingPluginLifecycleStateLayout,
        CodingArchPrivateDataBackupExpiryPlanV1,
        CodingArchPrivateDataBackupExpiryConfirmationV1,
        CodingArchPrivateDataBackupExpiryReceiptV1,
    ]
):
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner

    _journal_type = CodingWindowsArchBackupExpiryJournal
    _transaction_type = CodingWindowsArchBackupExpiryTransaction


__all__ = ["CodingWindowsArchPrivateDataBackupExpiryOwner"]


_seen_exports: set[int] = set()
for _export in (
    CodingWindowsArchPrivateDataBackupExpiryOwner,
):
    _restore_identity(_export, __name__, "loushang.coding.package_private_data_windows_backup_expiry_owner", _seen_exports)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_private_expiry"
)
