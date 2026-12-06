"""Bind the POSIX Arch private-data SDK to the Package owners."""

from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupExpiryConfirmationV1,
    CodingArchPrivateDataBackupExpiryPlanV1,
    CodingArchPrivateDataBackupExpiryReceiptV1,
    CodingArchPrivateDataBackupReceiptV1,
    CodingArchPrivateDataRestoreConfirmationV1,
    CodingArchPrivateDataRestorePlanV1,
    CodingArchPrivateDataRestoreResultV1,
)

from ._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    matches_coding_workspace_layout,
)
from ._coding_posix_private_archive import CodingArchPrivateDataBackupReadSource
from ._coding_posix_private_expiry import CodingArchPrivateDataBackupExpiryOwner
from ._coding_posix_private_read import CodingArchPrivateDataReadOwner
from ._coding_posix_private_restore import CodingArchPrivateDataRestoreOwner
from ._coding_private_installation import coding_arch_workspace_installation_key
from ._private_data_custody import PosixPrivateDataSdkOperations


class PosixArchPrivateDataSdkOperations(
    PosixPrivateDataSdkOperations[
        CodingPluginLifecycleStateLayout,
        CodingArchPrivateDataBackupReceiptV1,
        CodingArchPrivateDataRestorePlanV1,
        CodingArchPrivateDataRestoreConfirmationV1,
        CodingArchPrivateDataRestoreResultV1,
        CodingArchPrivateDataBackupExpiryPlanV1,
        CodingArchPrivateDataBackupExpiryConfirmationV1,
        CodingArchPrivateDataBackupExpiryReceiptV1,
    ],
):
    __slots__ = ()

    _installation_label = "Coding Arch"
    _backup_read_source = CodingArchPrivateDataBackupReadSource
    _restore_plan_type = CodingArchPrivateDataRestorePlanV1
    _restore_owner = CodingArchPrivateDataRestoreOwner
    _expiry_plan_type = CodingArchPrivateDataBackupExpiryPlanV1
    _expiry_owner = CodingArchPrivateDataBackupExpiryOwner
    _installation_key_for_scope = staticmethod(coding_arch_workspace_installation_key)
    _matches_layout = staticmethod(matches_coding_workspace_layout)
    _open_reader = staticmethod(lambda **options: CodingArchPrivateDataReadOwner.open(**options))
