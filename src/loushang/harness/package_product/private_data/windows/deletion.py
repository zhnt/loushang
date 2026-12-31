"""Product-bound Windows deletion of one confirmed Coding Arch private root.

The owner holds the Product's offline gate across every filesystem effect and
durable phase. It accepts only the currently observed Arch cache shape.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product.private_data.installation import _ROOTS
from loushang.harness.package_product.private_data.windows.confirmation import (
    CodingWindowsArchPrivateDataConfirmationOwner as CodingWindowsArchPrivateDataConfirmationOwner,
)
from loushang.harness.package_product.private_data.windows.deletion_journal import (
    CodingWindowsArchPrivateDataDeletionJournal,
    CodingWindowsArchPrivateDataDeletionTransaction,
)
from loushang.harness.package_product.private_data.windows.owners import (
    WindowsProductDeletionOwner,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataDeletionEventV1,
    CodingArchPrivateDataTargetSnapshotV1,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataDeletionOwner(
    WindowsProductDeletionOwner[
        CodingPluginLifecycleStateLayout,
        CodingArchPrivateDataTargetSnapshotV1,
        CodingArchPrivateDataDeletionEventV1,
    ]
):
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner

    _roots = _ROOTS
    _journal_type = CodingWindowsArchPrivateDataDeletionJournal
    _transaction_type = CodingWindowsArchPrivateDataDeletionTransaction
    _confirmation_type = CodingWindowsArchPrivateDataConfirmationOwner


__all__ = ["CodingWindowsArchPrivateDataDeletionOwner"]


_seen_exports: set[int] = set()
for _export in (
    CodingWindowsArchPrivateDataDeletionOwner,
):
    _restore_identity(_export, __name__, "loushang.coding.package_private_data_windows_deletion_owner", _seen_exports)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_private_deletion"
)
