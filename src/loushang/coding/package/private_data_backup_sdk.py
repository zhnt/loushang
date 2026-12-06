"""Offline Coding management client for one Arch Installation backup.

This client reopens the fenced Product and uses the same backup owner as the
operator CLI. Its methods require runtime quiescence; an active Session cannot
use it as an RPC command.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from loushang.coding.package.private_data_backup import (
    CodingArchPrivateDataBackupOwner,
    CodingArchPrivateDataBackupReadSource,
)
from loushang.coding.package.product_runtime import _open_installed_product
from loushang.harness.package_product._application_runtime import (
    open_workspace_product_client,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    coding_fenced_product_exists,
    matches_coding_workspace_layout,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product._coding_posix_private_expiry import (
    CodingArchPrivateDataBackupExpiryOwner,
)
from loushang.harness.package_product._coding_posix_private_read import (
    CodingArchPrivateDataReadOwner,
)
from loushang.harness.package_product._coding_posix_private_restore import (
    CodingArchPrivateDataRestoreOwner,
)
from loushang.harness.package_product._coding_private_installation import (
    coding_arch_workspace_installation_key,
)
from loushang.harness.package_product._private_data_custody import (
    PosixPrivateDataSdkOperations,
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

_EXPIRY_POLICY_REVISION = "coding-arch-backup-expiry-sdk:1"


class CodingArchPrivateDataBackupSdkError(RuntimeError):
    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataBackupClientV1(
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
    layout: CodingPluginLifecycleStateLayout

    _installation_label = "Coding Arch"
    _expiry_policy_revision = _EXPIRY_POLICY_REVISION
    _backup_owner = CodingArchPrivateDataBackupOwner
    _backup_read_source = CodingArchPrivateDataBackupReadSource
    _restore_plan_type = CodingArchPrivateDataRestorePlanV1
    _restore_owner = CodingArchPrivateDataRestoreOwner
    _expiry_plan_type = CodingArchPrivateDataBackupExpiryPlanV1
    _expiry_owner = CodingArchPrivateDataBackupExpiryOwner
    _installation_key_for_scope = staticmethod(coding_arch_workspace_installation_key)
    _matches_layout = staticmethod(matches_coding_workspace_layout)
    _fenced_product_exists = staticmethod(lambda layout: coding_fenced_product_exists(layout))
    _open_application = staticmethod(
        lambda layout, **options: _open_installed_product(layout, **options)
    )
    _open_reader = staticmethod(lambda **options: CodingArchPrivateDataReadOwner.open(**options))

    @staticmethod
    def _workspace_change_error() -> CodingArchPrivateDataBackupSdkError:
        return CodingArchPrivateDataBackupSdkError("Coding Arch backup workspace changed", code="coding_arch_backup_workspace_changed")


def open_coding_arch_private_data_backup_client(
    workspace: str | Path,
) -> CodingArchPrivateDataBackupClientV1:
    return open_workspace_product_client(
        workspace,
        resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
        make_client=CodingArchPrivateDataBackupClientV1,
        unavailable=lambda: ValueError("Coding Arch backup workspace is unavailable"),
    )


__all__ = [
    "CodingArchPrivateDataBackupClientV1",
    "CodingArchPrivateDataBackupSdkError",
    "open_coding_arch_private_data_backup_client",
]
