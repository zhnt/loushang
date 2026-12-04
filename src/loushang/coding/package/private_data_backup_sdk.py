"""Offline Coding management client for one Arch Installation backup.

This client reopens the fenced Product and uses the same backup owner as the
operator CLI. Its methods require runtime quiescence; an active Session cannot
use it as an RPC command.
"""

from __future__ import annotations

from contextlib import AbstractContextManager
from dataclasses import dataclass
from pathlib import Path

from loushang.coding.package.epoch_layout import coding_fenced_product_exists
from loushang.coding.package.installation_private_data import (
    coding_arch_workspace_installation_key,
)
from loushang.coding.package.management_binding import _ProductCliOwner
from loushang.coding.package.private_data_backup import (
    CodingArchPrivateDataBackupOwner,
    CodingArchPrivateDataBackupReceiptV1,
)
from loushang.coding.package.private_data_backup_expiry import (
    CodingArchPrivateDataBackupExpiryOwner,
    CodingArchPrivateDataBackupExpiryPlanV1,
)
from loushang.coding.package.private_data_backup_expiry_journal import (
    CodingArchPrivateDataBackupExpiryConfirmationV1,
    CodingArchPrivateDataBackupExpiryReceiptV1,
)
from loushang.coding.package.private_data_read_owner import (
    CodingArchPrivateDataReadOwner,
)
from loushang.coding.package.private_data_restore import (
    CodingArchPrivateDataRestoreOwner,
    CodingArchPrivateDataRestorePlanV1,
    CodingArchPrivateDataRestoreResultV1,
)
from loushang.coding.package.private_data_restore_confirmation import (
    CodingArchPrivateDataRestoreConfirmationV1,
)
from loushang.coding.package.product_runtime import _open_installed_product
from loushang.coding.plugin_manager.lifecycle import (
    CodingPluginLifecycleStateLayout,
    matches_coding_workspace_layout,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product._application_runtime import (
    open_workspace_product_client,
)
from loushang.harness.package_product._private_data_custody import (
    PosixPrivateDataSdkOperations,
)
from loushang.harness.plugin_management.application import (
    PluginBackupRetentionSnapshotV1,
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
    workspace: Path
    layout: CodingPluginLifecycleStateLayout
    workspace_identity: tuple[int, int]

    _installation_label = "Coding Arch"
    _expiry_policy_revision = _EXPIRY_POLICY_REVISION
    _backup_owner = CodingArchPrivateDataBackupOwner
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

    def _open_backup_retention(self) -> AbstractContextManager[PluginBackupRetentionSnapshotV1]:
        return _ProductCliOwner(self.layout, self._assert_workspace_identity).read_backup_retention()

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
