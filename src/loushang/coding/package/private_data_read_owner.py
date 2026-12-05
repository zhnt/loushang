"""Narrow, non-repairing Product owner for offline Arch private-data reads."""

from __future__ import annotations

from loushang.coding.package.epoch_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product._private_data_custody import (
    PosixPrivateDataReadCustody,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)

from .installation_private_data import _ROOTS
from .private_data_backup import (
    CodingArchPrivateDataBackupReceiptV1,
    _archive_codec,
    _private_io,
)
from .private_data_backup_expiry_records import CodingArchPrivateDataBackupExpiryPlanV1
from .private_data_deletion_journal import CodingArchPrivateDataDeletionJournal
from .private_data_deletion_preview import CodingArchPrivateDataTargetSnapshotV1
from .private_data_restore import (
    _archive_restore,
)
from .private_data_restore_confirmation import (
    CodingArchPrivateDataRestoreConfirmationV1,
)
from .private_data_restore_journal import CodingArchPrivateDataRestoreEventV1
from .private_data_restore_records import CodingArchPrivateDataRestorePlanV1


@compatibility_record
class CodingArchPrivateDataReadOwner(
    PosixPrivateDataReadCustody[
        CodingPluginLifecycleStateLayout,
        CodingArchPrivateDataTargetSnapshotV1,
        CodingArchPrivateDataBackupReceiptV1,
        CodingArchPrivateDataRestoreEventV1,
        CodingArchPrivateDataRestoreConfirmationV1,
        CodingArchPrivateDataRestorePlanV1,
        CodingArchPrivateDataBackupExpiryPlanV1,
    ],
):
    """Bind Coding's archive and Installation policies to the read lease."""

    _private_data_label = "Coding Arch"

    layout: CodingPluginLifecycleStateLayout

    _roots = _ROOTS
    _backup_io = _private_io
    _backup_codec = _archive_codec
    _deletion_history = CodingArchPrivateDataDeletionJournal
    _archive_for = staticmethod(_archive_restore)
    _restore_plan_type = CodingArchPrivateDataRestorePlanV1
    _expiry_plan_type = CodingArchPrivateDataBackupExpiryPlanV1

__all__ = ["CodingArchPrivateDataReadOwner"]
