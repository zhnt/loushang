"""Bind the Windows Arch private-data SDK to the Package owners."""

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
    resolve_coding_plugin_lifecycle_state_layout,
)
from ._coding_private_installation import coding_arch_workspace_installation_key
from ._coding_windows_private_confirmation import (
    _OWNER_ID,
    CodingWindowsArchPrivateDataConfirmationOwner,
)
from ._coding_windows_private_deletion import CodingWindowsArchPrivateDataDeletionOwner
from ._coding_windows_private_expiry import (
    CodingWindowsArchPrivateDataBackupExpiryOwner,
)
from ._coding_windows_private_expiry_preview import (
    CodingWindowsArchPrivateDataBackupExpiryPreview,
)
from ._coding_windows_private_restore import CodingWindowsArchPrivateDataRestoreOwner
from ._coding_windows_private_restore_preview import (
    CodingWindowsArchPrivateDataRestorePreview,
)
from ._private_data_custody import WindowsPrivateDataSdkOperations


class WindowsArchPrivateDataSdkOperations(
    WindowsPrivateDataSdkOperations[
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

    _label = "Windows Coding Arch"
    _deletion_owner_id = _OWNER_ID
    _deletion_confirmation_owner = CodingWindowsArchPrivateDataConfirmationOwner
    _deletion_owner = CodingWindowsArchPrivateDataDeletionOwner
    _restore_plan_type = CodingArchPrivateDataRestorePlanV1
    _restore_owner = CodingWindowsArchPrivateDataRestoreOwner
    _restore_preview_owner = CodingWindowsArchPrivateDataRestorePreview
    _expiry_plan_type = CodingArchPrivateDataBackupExpiryPlanV1
    _expiry_owner = CodingWindowsArchPrivateDataBackupExpiryOwner
    _expiry_preview_owner = CodingWindowsArchPrivateDataBackupExpiryPreview
    _layout_type = CodingPluginLifecycleStateLayout
    _resolve_layout = staticmethod(resolve_coding_plugin_lifecycle_state_layout)
    _installation_key_for_scope = staticmethod(coding_arch_workspace_installation_key)
