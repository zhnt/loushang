"""Native Product expiry receipts backed by the shared Windows transaction.

Bind Arch request, archive and recovery policies to the existing owner.
The borrowed Restore transaction supplies the offline scope and state handle.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product.private_data.archive import _archive_io
from loushang.harness.package_product.private_data.windows.owners import (
    WindowsBorrowedArchiveExpiryJournal,
)
from loushang.harness.package_product.private_data.windows.restore_journal import (
    CodingWindowsArchPrivateDataRestoreJournal as CodingWindowsArchPrivateDataRestoreJournal,
)
from loushang.harness.package_product.private_data.windows.restore_journal import (
    CodingWindowsArchPrivateDataRestoreTransaction as CodingWindowsArchPrivateDataRestoreTransaction,
)
from loushang.harness.package_product.private_data.windows.target import (
    _bind_arch_private_data_product as _bind_arch_private_data_product,
)
from loushang.harness.package_product.private_data.windows.target import (
    _native_io,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupExpiryConfirmationV1,
    CodingArchPrivateDataBackupExpiryPlanV1,
    CodingArchPrivateDataBackupReceiptV1,
    CodingArchPrivateDataTargetSnapshotV1,
    CodingWindowsArchBackupArchiveSnapshotV1,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupExpiryReceiptV1 as CodingArchPrivateDataBackupExpiryReceiptV1,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingWindowsArchBackupExpiryEventV1 as CodingWindowsArchBackupExpiryEventV1,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    _expiry_tombstone_name as _tombstone_name,
)
from loushang.harness.plugin_management._private_data_expiry_windows import (
    WindowsPrivateExpiryEvidence,
    WindowsPrivateExpiryTransaction,
)
from loushang.harness.resources.packages._private_receipts_windows import (
    WindowsPrivateReceiptIO,
)
from loushang.harness.resources.packages._private_tree_windows import (
    PrivateWindowsTreeIO,
)
from loushang.harness.resources.packages.plugin_lifecycle._windows_product_receipt import (
    _receipt_io,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities

_LABEL = "Windows Coding Arch"
_EVENT_PREFIX = "arch-backup-expiry-"


class _CodingWindowsExpiryEvidence(
    WindowsPrivateExpiryEvidence[
        CodingArchPrivateDataBackupExpiryPlanV1,
        CodingWindowsArchBackupArchiveSnapshotV1,
        CodingArchPrivateDataTargetSnapshotV1,
        CodingArchPrivateDataBackupReceiptV1,
    ],
):
    __slots__ = ()
    layout: CodingPluginLifecycleStateLayout
    _label: ClassVar[str] = _LABEL
    _archive_io = _archive_io
    _plan_type = CodingArchPrivateDataBackupExpiryPlanV1
    _archive_type = CodingWindowsArchBackupArchiveSnapshotV1


@dataclass(frozen=True, slots=True)
class CodingWindowsArchBackupExpiryTransaction(
    _CodingWindowsExpiryEvidence,
    WindowsPrivateExpiryTransaction[
        CodingArchPrivateDataBackupExpiryPlanV1,
        CodingArchPrivateDataBackupExpiryConfirmationV1,
        CodingWindowsArchBackupArchiveSnapshotV1,
        CodingWindowsArchBackupExpiryEventV1,
        CodingArchPrivateDataTargetSnapshotV1,
        CodingArchPrivateDataBackupReceiptV1,
    ]
):
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner
    restore: CodingWindowsArchPrivateDataRestoreTransaction

    # Retain the original ClassVar entry on the public dataclass.
    _label: ClassVar[str] = _LABEL  # type: ignore[misc]
    _tree_io: ClassVar[PrivateWindowsTreeIO] = _native_io
    _tombstone_name = staticmethod(_tombstone_name)

    _confirmation_type = CodingArchPrivateDataBackupExpiryConfirmationV1
    _event_factory = CodingWindowsArchBackupExpiryEventV1
    _event_prefix: ClassVar[str] = _EVENT_PREFIX
    _max_events: ClassVar[int]
    _max_event_bytes: ClassVar[int]
    _receipt_io: ClassVar[WindowsPrivateReceiptIO] = _receipt_io

    _bind_product = staticmethod(lambda layout, product: _bind_arch_private_data_product(layout, product))


@dataclass(frozen=True, slots=True)
class CodingWindowsArchBackupExpiryJournal(
    WindowsBorrowedArchiveExpiryJournal[
        CodingPluginLifecycleStateLayout,
        CodingWindowsArchPrivateDataRestoreTransaction,
        CodingWindowsArchBackupExpiryTransaction,
    ]
):
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner

    _bind_product = staticmethod(_bind_arch_private_data_product)
    _restore_journal = CodingWindowsArchPrivateDataRestoreJournal
    _create_expiry = CodingWindowsArchBackupExpiryTransaction


__all__ = [
    "CodingWindowsArchBackupExpiryEventV1",
    "CodingWindowsArchBackupExpiryJournal",
    "CodingWindowsArchBackupExpiryTransaction",
]


_seen_exports: set[int] = set()
for _export in (
    _CodingWindowsExpiryEvidence,
    CodingWindowsArchBackupExpiryTransaction,
    CodingWindowsArchBackupExpiryJournal,
):
    _restore_identity(_export, __name__, "loushang.coding.package_private_data_windows_backup_expiry_journal", _seen_exports)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_private_expiry_journal"
)
