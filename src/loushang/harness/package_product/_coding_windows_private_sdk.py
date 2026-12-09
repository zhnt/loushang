"""Bind the Windows Arch private-data SDK to the Package owners."""

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Self

from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupExpiryConfirmationV1,
    CodingArchPrivateDataBackupExpiryPlanV1,
    CodingArchPrivateDataBackupExpiryReceiptV1,
    CodingArchPrivateDataBackupReceiptV1,
    CodingArchPrivateDataRestoreConfirmationV1,
    CodingArchPrivateDataRestorePlanV1,
    CodingArchPrivateDataRestoreResultV1,
)

from ._application_runtime import open_workspace_product_client
from ._coding_backup_topology import _TOPOLOGY, _require_arch_backup_kind
from ._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    _workspace_scope_id,
    resolve_coding_plugin_lifecycle_state_layout,
)
from ._coding_private_installation import coding_arch_workspace_installation_key
from ._coding_windows_private_archive import CodingWindowsArchPrivateDataBackupOwner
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

    if TYPE_CHECKING:
        def __init__(
            self, workspace: Path, layout: CodingPluginLifecycleStateLayout,
            workspace_identity: tuple[int, int], runtime_version: str, runtime_protocol_epoch: int,
        ) -> None: ...

    _label = "Windows Coding Arch"
    _backup_owner = CodingWindowsArchPrivateDataBackupOwner
    _workspace_scope = staticmethod(_workspace_scope_id)
    _backup_topology = _TOPOLOGY
    _require_backup_kind = staticmethod(_require_arch_backup_kind)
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

    @staticmethod
    def _workspace_change_error() -> ValueError:
        return ValueError("Windows Coding Arch backup workspace changed")

    @classmethod
    def _bind_candidate_workspace(
        cls, workspace: str | Path, *,
        layout: CodingPluginLifecycleStateLayout | None,
        runtime_version: str | None,
        runtime_protocol_epoch: int,
        installed_version: Callable[[], str],
    ) -> Self:
        """Pin the original workspace before checking its native Product contract."""
        return open_workspace_product_client(
            workspace, layout=layout,
            resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
            make_client=lambda root, resolved, identity: cls(
                root, resolved, identity, runtime_version or installed_version(), runtime_protocol_epoch,
            ),
            unavailable=lambda: ValueError("Windows Coding Arch backup workspace is unavailable"),
        )
