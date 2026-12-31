"""Narrow, non-repairing Product owner for offline Arch private-data reads."""

from __future__ import annotations

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product.private_data.installation import _ROOTS
from loushang.harness.package_product.private_data.posix.archive import (
    _archive_codec,
    _private_io,
)
from loushang.harness.package_product.private_data.posix.deletion_journal import (
    CodingArchPrivateDataDeletionJournal,
)
from loushang.harness.package_product.private_data.posix.owners import (
    PosixPrivateDataReadCustody,
)
from loushang.harness.package_product.private_data.posix.restore import (
    _archive_restore,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupExpiryPlanV1,
    CodingArchPrivateDataBackupReceiptV1,
    CodingArchPrivateDataRestoreConfirmationV1,
    CodingArchPrivateDataRestoreEventV1,
    CodingArchPrivateDataRestorePlanV1,
    CodingArchPrivateDataTargetSnapshotV1,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)
from loushang.harness.sdk_surface import _restore_module_identities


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


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_posix_private_read"
)
