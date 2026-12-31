"""Coding Arch policy and versioned records for POSIX backup expiry."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product.private_data.installation import _ROOTS
from loushang.harness.package_product.private_data.posix.owners import (
    PosixProductBackupExpiryOwner,
)
from loushang.harness.package_product.private_data.posix.restore import (
    _archive_restore,
)
from loushang.harness.package_product.private_data.retention import (
    _tombstone_name as _tombstone_name,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupExpiryConfirmationV1,
    CodingArchPrivateDataBackupExpiryEventV1,
    CodingArchPrivateDataBackupExpiryJournal,
    CodingArchPrivateDataBackupExpiryReceiptV1,
    CodingArchPrivateDataBackupReceiptV1,
    CodingArchPrivateDataRestoreConfirmationV1,
    CodingArchPrivateDataRestoreEventV1,
    CodingArchPrivateDataTargetSnapshotV1,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupExpiryPlanV1 as CodingArchPrivateDataBackupExpiryPlanV1,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataBackupExpiryOwner(
    PosixProductBackupExpiryOwner[
        CodingPluginLifecycleStateLayout,
        CodingArchPrivateDataTargetSnapshotV1,
        CodingArchPrivateDataBackupReceiptV1,
        CodingArchPrivateDataRestoreEventV1,
        CodingArchPrivateDataRestoreConfirmationV1,
        CodingArchPrivateDataBackupExpiryPlanV1,
        CodingArchPrivateDataBackupExpiryConfirmationV1,
        CodingArchPrivateDataBackupExpiryEventV1,
        CodingArchPrivateDataBackupExpiryReceiptV1,
    ]
):
    layout: CodingPluginLifecycleStateLayout
    product: PosixLocalWheelProductSessionOwner

    _roots = _ROOTS
    _plan_type = CodingArchPrivateDataBackupExpiryPlanV1
    _archive_for = staticmethod(_archive_restore)
    _journal = CodingArchPrivateDataBackupExpiryJournal
    _confirmation_type = CodingArchPrivateDataBackupExpiryConfirmationV1
    _tombstone_name = staticmethod(_tombstone_name)


__all__ = [
    "CodingArchPrivateDataBackupExpiryOwner",
    "CodingArchPrivateDataBackupExpiryPlanV1",
]


_restore_identity(CodingArchPrivateDataBackupExpiryOwner, __name__, "loushang.coding.package_private_data_backup_expiry", set())


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_posix_private_expiry"
)
