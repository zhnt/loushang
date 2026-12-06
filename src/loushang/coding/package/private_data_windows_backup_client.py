"""Explicit, offline Windows candidate client for Coding Arch private data.

This entry point does not select the ordinary Windows management route. It
reopens the fenced Product for each operation. Deletion requires a separately
recorded confirmation; restore requires the exact preview plan. All writes
remain candidates until native Windows proof is accepted.
"""

from __future__ import annotations

from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path

from loushang.harness.package_product._application_runtime import (
    open_workspace_product_client,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    _workspace_scope_id,
    coding_fenced_product_exists,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product._coding_private_installation import (
    coding_arch_workspace_installation_key,
)
from loushang.harness.package_product._coding_windows_private_confirmation import (
    _OWNER_ID,
    CodingWindowsArchPrivateDataConfirmationOwner,
)
from loushang.harness.package_product._coding_windows_private_deletion import (
    CodingWindowsArchPrivateDataDeletionOwner,
)
from loushang.harness.package_product._coding_windows_private_expiry import (
    CodingWindowsArchPrivateDataBackupExpiryOwner,
)
from loushang.harness.package_product._coding_windows_private_expiry_preview import (
    CodingWindowsArchPrivateDataBackupExpiryPreview,
)
from loushang.harness.package_product._coding_windows_private_restore import (
    CodingWindowsArchPrivateDataRestoreOwner,
)
from loushang.harness.package_product._coding_windows_private_restore_preview import (
    CodingWindowsArchPrivateDataRestorePreview,
)
from loushang.harness.package_product._private_data_custody import (
    WindowsPrivateDataSdkOperations,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupExpiryConfirmationV1,
    CodingArchPrivateDataBackupExpiryPlanV1,
    CodingArchPrivateDataBackupExpiryReceiptV1,
    CodingArchPrivateDataBackupReceiptV1,
    CodingArchPrivateDataRestoreConfirmationV1,
    CodingArchPrivateDataRestorePlanV1,
    CodingArchPrivateDataRestoreResultV1,
)

from .private_data_windows_backup import CodingWindowsArchPrivateDataBackupOwner
from .product_backup_types import _TOPOLOGY, _require_arch_backup_kind
from .product_runtime import (
    _SOURCE_CATALOGS,
    CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
    open_coding_fenced_product_application_owner,
)


@dataclass(frozen=True, slots=True)
class CodingWindowsArchBackupCandidateClientV1(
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
    layout: CodingPluginLifecycleStateLayout
    runtime_version: str
    runtime_protocol_epoch: int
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
    _layout_type = CodingPluginLifecycleStateLayout
    _resolve_layout = staticmethod(resolve_coding_plugin_lifecycle_state_layout)
    _installation_key_for_scope = staticmethod(coding_arch_workspace_installation_key)
    _workspace_scope = staticmethod(_workspace_scope_id)
    _source_catalogs = _SOURCE_CATALOGS
    _backup_topology = _TOPOLOGY
    _require_backup_kind = staticmethod(_require_arch_backup_kind)
    _fenced_product_exists = staticmethod(lambda layout: coding_fenced_product_exists(layout))
    _open_application = staticmethod(
        lambda layout, **options: open_coding_fenced_product_application_owner(layout, **options)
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
