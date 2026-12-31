"""Bind the Windows Arch private-data SDK to the Package owners."""

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Self

from loushang.harness.package_product._application_runtime import (
    FencedOrdinaryProductApplication,
    FencedProductSourceCatalogs,
    open_workspace_product_client,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product._coding_package_layout import (
    _workspace_scope_id as _workspace_scope_id,
)
from loushang.harness.package_product._coding_package_layout import (
    coding_fenced_product_exists as coding_fenced_product_exists,
)
from loushang.harness.package_product.private_data.coding_topology import (
    _TOPOLOGY as _TOPOLOGY,
)
from loushang.harness.package_product.private_data.coding_topology import (
    _require_arch_backup_kind,
)
from loushang.harness.package_product.private_data.installation import (
    coding_arch_workspace_installation_key,
)
from loushang.harness.package_product.private_data.sdk import (
    WindowsPrivateDataSdkOperations,
)
from loushang.harness.package_product.private_data.windows.archive import (
    CodingWindowsArchPrivateDataBackupOwner,
)
from loushang.harness.package_product.private_data.windows.confirmation import (
    _OWNER_ID,
    CodingWindowsArchPrivateDataConfirmationOwner,
)
from loushang.harness.package_product.private_data.windows.deletion import (
    CodingWindowsArchPrivateDataDeletionOwner,
)
from loushang.harness.package_product.private_data.windows.expiry import (
    CodingWindowsArchPrivateDataBackupExpiryOwner,
)
from loushang.harness.package_product.private_data.windows.expiry_preview import (
    CodingWindowsArchPrivateDataBackupExpiryPreview,
)
from loushang.harness.package_product.private_data.windows.restore import (
    CodingWindowsArchPrivateDataRestoreOwner,
)
from loushang.harness.package_product.private_data.windows.restore_preview import (
    CodingWindowsArchPrivateDataRestorePreview,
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
from loushang.harness.sdk_surface import _restore_module_identities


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
    _source_catalogs: FencedProductSourceCatalogs[CodingPluginLifecycleStateLayout, Any, Any] = field(kw_only=True, repr=False, compare=False)
    _open_application: Callable[..., FencedOrdinaryProductApplication] = field(kw_only=True, repr=False, compare=False)

    _fenced_product_exists = staticmethod(lambda layout: coding_fenced_product_exists(layout))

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
    def open_workspace(
        cls, workspace: str | Path, *,
        layout: CodingPluginLifecycleStateLayout | None,
        runtime_version: str | None,
        runtime_protocol_epoch: int,
        installed_version: Callable[[], str],
        resolve_layout: Callable[[Path], CodingPluginLifecycleStateLayout],
        source_catalogs: FencedProductSourceCatalogs[CodingPluginLifecycleStateLayout, Any, Any],
        open_application: Callable[..., FencedOrdinaryProductApplication],
    ) -> Self:
        """Pin the original workspace before checking its native Product contract."""
        return open_workspace_product_client(
            workspace, layout=layout,
            resolve_layout=resolve_layout,
            make_client=lambda root, resolved, identity: cls(
                root, resolved, identity, runtime_version or installed_version(), runtime_protocol_epoch,
                _source_catalogs=source_catalogs, _open_application=open_application,
            ),
            unavailable=lambda: ValueError("Windows Coding Arch backup workspace is unavailable"),
        )


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_private_sdk"
)
