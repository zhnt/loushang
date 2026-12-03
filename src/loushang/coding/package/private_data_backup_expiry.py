"""Coding Arch policy and versioned records for POSIX backup expiry."""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product._private_data_custody import (
    PosixProductBackupExpiryOwner,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)

from .installation_private_data import _ROOTS
from .private_data_backup import CodingArchPrivateDataBackupReceiptV1
from .private_data_backup_expiry_journal import (
    CodingArchPrivateDataBackupExpiryConfirmationV1,
    CodingArchPrivateDataBackupExpiryEventV1,
    CodingArchPrivateDataBackupExpiryJournal,
    CodingArchPrivateDataBackupExpiryReceiptV1,
)
from .private_data_backup_expiry_records import (
    CodingArchPrivateDataBackupExpiryPlanV1,
    require_expiry_acceptance,
)
from .private_data_backup_expiry_records import _tombstone_name as _tombstone_name
from .private_data_deletion_preview import CodingArchPrivateDataTargetSnapshotV1
from .private_data_restore import _archive_restore
from .private_data_restore_confirmation import (
    CodingArchPrivateDataRestoreConfirmationV1,
)
from .private_data_restore_journal import CodingArchPrivateDataRestoreEventV1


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
    _require_acceptance = staticmethod(partial(require_expiry_acceptance, label="Coding Arch"))
    _tombstone_name = staticmethod(_tombstone_name)


__all__ = [
    "CodingArchPrivateDataBackupExpiryOwner",
    "CodingArchPrivateDataBackupExpiryPlanV1",
]
