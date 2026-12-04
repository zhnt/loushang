"""Explicit, offline Windows candidate client for Coding Arch private data.

This entry point does not select the ordinary Windows management route. It
reopens the fenced Product for each operation. Deletion requires a separately
recorded confirmation; restore requires the exact preview plan. All writes
remain candidates until native Windows proof is accepted.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path

from loushang.coding.package.epoch_layout import (
    coding_fenced_product_exists,
)
from loushang.coding.plugin_manager.lifecycle import (
    CodingPluginLifecycleStateLayout,
    _workspace_scope_id,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product._application_runtime import (
    open_workspace_product_client,
)
from loushang.harness.package_product._private_data_custody import (
    WindowsPrivateDataSdkAccess,
    WindowsPrivateDataSdkOperations,
    require_windows_private_data_sdk_binding,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1
from loushang.harness.workspace.paths import _BoundWorkspaceDirectory

from .installation_private_data import coding_arch_workspace_installation_key
from .private_data_backup_expiry_records import (
    CodingArchPrivateDataBackupExpiryConfirmationV1,
    CodingArchPrivateDataBackupExpiryPlanV1,
    CodingArchPrivateDataBackupExpiryReceiptV1,
)
from .private_data_backup_records import CodingArchPrivateDataBackupReceiptV1
from .private_data_restore_confirmation import (
    CodingArchPrivateDataRestoreConfirmationV1,
)
from .private_data_restore_records import (
    CodingArchPrivateDataRestorePlanV1,
    CodingArchPrivateDataRestoreResultV1,
)
from .private_data_windows_backup import CodingWindowsArchPrivateDataBackupOwner
from .private_data_windows_backup_expiry_owner import (
    CodingWindowsArchPrivateDataBackupExpiryOwner,
)
from .private_data_windows_backup_expiry_preview import (
    CodingWindowsArchPrivateDataBackupExpiryPreview,
)
from .private_data_windows_confirmation import (
    _OWNER_ID,
    CodingWindowsArchPrivateDataConfirmationOwner,
)
from .private_data_windows_deletion_owner import (
    CodingWindowsArchPrivateDataDeletionOwner,
)
from .private_data_windows_restore_owner import CodingWindowsArchPrivateDataRestoreOwner
from .private_data_windows_restore_preview import (
    CodingWindowsArchPrivateDataRestorePreview,
)
from .product_backup_types import _TOPOLOGY, _require_arch_backup_kind
from .product_runtime import (
    _SOURCE_CATALOGS,
    CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
    open_coding_fenced_product_application_owner,
)


@dataclass(frozen=True, slots=True)
class CodingWindowsArchBackupCandidateClientV1(
    _BoundWorkspaceDirectory,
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
    workspace: Path
    layout: CodingPluginLifecycleStateLayout
    workspace_identity: tuple[int, int]
    runtime_version: str
    runtime_protocol_epoch: int
    _translate_workspace_os_errors = False
    _label = "Windows Coding Arch"
    _deletion_owner_id = _OWNER_ID
    _backup_owner = CodingWindowsArchPrivateDataBackupOwner
    _deletion_confirmation_owner = CodingWindowsArchPrivateDataConfirmationOwner
    _deletion_owner = CodingWindowsArchPrivateDataDeletionOwner
    _restore_plan_type = CodingArchPrivateDataRestorePlanV1
    _restore_owner = CodingWindowsArchPrivateDataRestoreOwner
    _restore_preview_owner = CodingWindowsArchPrivateDataRestorePreview
    _expiry_plan_type = CodingArchPrivateDataBackupExpiryPlanV1
    _expiry_owner = CodingWindowsArchPrivateDataBackupExpiryOwner
    _expiry_preview_owner = CodingWindowsArchPrivateDataBackupExpiryPreview

    def __post_init__(self) -> None:
        require_windows_private_data_sdk_binding(
            self.workspace, self.layout, layout_type=CodingPluginLifecycleStateLayout,
            resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
            platform_name=os.name, runtime_version=self.runtime_version,
            runtime_protocol_epoch=self.runtime_protocol_epoch,
            assert_workspace=self._assert_workspace_identity,
            unavailable="Windows Coding Arch backup candidate is unavailable",
        )

    @property
    def installation_key(self) -> PluginInstallationKeyV1:
        return coding_arch_workspace_installation_key(self.layout.scope_id)

    def _access(self) -> WindowsPrivateDataSdkAccess[CodingPluginLifecycleStateLayout]:
        return WindowsPrivateDataSdkAccess(
            layout=self.layout, workspace=self.workspace, workspace_scope=_workspace_scope_id,
            source_catalogs=_SOURCE_CATALOGS, topology=_TOPOLOGY,
            fenced_product_exists=lambda: coding_fenced_product_exists(self.layout),
            assert_workspace=self._assert_workspace_identity,
            open_application=lambda: open_coding_fenced_product_application_owner(
                self.layout, workspace=self.workspace, runtime_version=self.runtime_version,
                runtime_protocol_epoch=self.runtime_protocol_epoch, windows_candidate=True,
            ),
            backup_owner=self._backup_owner,
            require_kind=_require_arch_backup_kind,
            label=f"{self._label} backup",
        )

    @staticmethod
    def _workspace_change_error() -> ValueError:
        return ValueError("Windows Coding Arch backup workspace changed")


def open_coding_windows_arch_backup_candidate_client(
    workspace: str | Path,
    *,
    layout: CodingPluginLifecycleStateLayout | None = None,
    runtime_version: str | None = None,
    runtime_protocol_epoch: int = CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
) -> CodingWindowsArchBackupCandidateClientV1:
    return open_workspace_product_client(
        workspace, layout=layout,
        resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
        make_client=lambda root, resolved_layout, identity: CodingWindowsArchBackupCandidateClientV1(
            root, resolved_layout, identity, runtime_version or version("loushang"), runtime_protocol_epoch,
        ),
        unavailable=lambda: ValueError("Windows Coding Arch backup workspace is unavailable"),
    )


__all__ = [
    "CodingWindowsArchBackupCandidateClientV1",
    "open_coding_windows_arch_backup_candidate_client",
]
