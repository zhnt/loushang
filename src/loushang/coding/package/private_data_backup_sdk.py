"""Offline Coding management client for one Arch Installation backup.

This client reopens the fenced Product and uses the same backup owner as the
operator CLI. Its methods require runtime quiescence; an active Session cannot
use it as an RPC command.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from functools import partial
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
from loushang.coding.package.private_data_backup_expiry_records import (
    require_expiry_plan_installation,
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
from loushang.harness.package_product._private_data_custody import (
    PosixPrivateDataSdkAccess,
    require_private_data_sdk_route,
)
from loushang.harness.plugin_management.application import (
    PluginBackupRetentionRecordV1,
)
from loushang.harness.plugin_management.private_data_deletion import (
    PluginPrivateDataDeletionPlanV1,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1
from loushang.harness.workspace.paths import (
    _BoundWorkspaceDirectory,
    is_workspace_directory_identity,
    resolve_workspace_directory_identity,
)

_EXPIRY_POLICY_REVISION = "coding-arch-backup-expiry-sdk:1"


class CodingArchPrivateDataBackupSdkError(RuntimeError):
    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataBackupClientV1(_BoundWorkspaceDirectory):
    workspace: Path
    layout: CodingPluginLifecycleStateLayout
    workspace_identity: tuple[int, int]

    def __post_init__(self) -> None:
        if not matches_coding_workspace_layout(
            self.workspace, self.layout
        ) or not is_workspace_directory_identity(self.workspace_identity):
            raise ValueError("Coding Arch backup workspace is invalid")

    @property
    def installation_key(self) -> PluginInstallationKeyV1:
        return coding_arch_workspace_installation_key(self.layout.scope_id)

    def retain(self) -> CodingArchPrivateDataBackupReceiptV1:
        """Retain or replay the archive for the current exact source snapshot."""

        return self._access().write(
            lambda product: CodingArchPrivateDataBackupOwner(self.layout, product).retain(
                self.installation_key,
            ),
        )

    def verify(self, backup_id: str) -> CodingArchPrivateDataBackupReceiptV1:
        """Reopen and verify one retained archive by its exact digest."""

        return self._access().read(lambda reader: reader.verify_backup(self.installation_key, backup_id))

    def deletion_preview(self) -> PluginPrivateDataDeletionPlanV1:
        return self._access().read(lambda reader: reader.deletion_preview(self.installation_key))

    def restore_preview(self, backup_id: str) -> CodingArchPrivateDataRestorePlanV1:
        """Read a removed Installation's exact restore plan."""

        return self._access().read(lambda reader: reader.restore_preview(self.installation_key, backup_id))

    def restore(
        self, plan: CodingArchPrivateDataRestorePlanV1
    ) -> CodingArchPrivateDataRestoreResultV1:
        """Apply one explicitly supplied plan under the offline Product fence."""

        CodingArchPrivateDataRestorePlanV1._require_binding(
            plan, key=lambda: self.installation_key,
        )
        return self._access().write(
            lambda product: CodingArchPrivateDataRestoreOwner(self.layout, product).restore(
                self.installation_key, plan.backup_id, expected_plan=plan,
            ),
        )

    def confirm_restore(
        self, backup_id: str
    ) -> CodingArchPrivateDataRestoreConfirmationV1:
        """Verify a completed restore and record its exact confirmation."""

        return self._access().write(
            lambda product: CodingArchPrivateDataRestoreOwner(self.layout, product).confirm(
                self.installation_key, backup_id,
            ),
        )

    def verify_restore_confirmation(
        self, backup_id: str, confirmation_id: str
    ) -> CodingArchPrivateDataRestoreConfirmationV1:
        """Reopen a confirmation against current restored and archive bytes."""

        return self._access().read(
            lambda reader: reader.verify_restore_confirmation(
                self.installation_key, backup_id, confirmation_id,
            ),
        )

    def expiry_preview(
        self, backup_id: str, restore_confirmation_id: str
    ) -> CodingArchPrivateDataBackupExpiryPlanV1:
        """Read the exact archive-expiry plan after a confirmed restore."""

        return self._access().read(
            lambda reader: reader.expiry_preview(self.installation_key, backup_id, restore_confirmation_id),
        )

    backup_expiry_preview = expiry_preview

    def confirm_expiry(
        self, plan: CodingArchPrivateDataBackupExpiryPlanV1
    ) -> CodingArchPrivateDataBackupExpiryConfirmationV1:
        """Record a separate local-operator acceptance of one current plan."""

        require_expiry_plan_installation(plan, self.installation_key)
        return self._access().write(
            lambda product: CodingArchPrivateDataBackupExpiryOwner(self.layout, product).confirm(
                plan,
                actor_id=f"local-uid:{os.geteuid()}",
                policy_revision=_EXPIRY_POLICY_REVISION,
            ),
        )

    def expire(
        self,
        plan: CodingArchPrivateDataBackupExpiryPlanV1,
        confirmation: CodingArchPrivateDataBackupExpiryConfirmationV1,
    ) -> CodingArchPrivateDataBackupExpiryReceiptV1:
        """Expire only one independently confirmed archive with durable replay."""

        require_expiry_plan_installation(plan, self.installation_key)
        return self._access().write(
            lambda product: CodingArchPrivateDataBackupExpiryOwner(self.layout, product).expire(plan, confirmation),
        )

    def status(self) -> PluginBackupRetentionRecordV1:
        """Read the backup owner's typed status without changing retention."""

        return self._access().backup_status(
            lambda: _ProductCliOwner(self.layout, self._assert_workspace_identity).read_backup_retention(),
            installation_key=lambda: self.installation_key,
            foreign="Coding Arch backup status changed Installation",
        )

    @staticmethod
    def _workspace_change_error() -> CodingArchPrivateDataBackupSdkError:
        return CodingArchPrivateDataBackupSdkError("Coding Arch backup workspace changed", code="coding_arch_backup_workspace_changed")

    def _access(self) -> PosixPrivateDataSdkAccess[CodingArchPrivateDataReadOwner]:
        return PosixPrivateDataSdkAccess(
            admit=self._require_current_backup_route,
            open_reader=partial(
                CodingArchPrivateDataReadOwner.open,
                layout=self.layout, workspace=self.workspace, workspace_identity=self.workspace_identity,
            ),
            open_application=partial(_open_installed_product, self.layout, workspace=self.workspace),
            assert_workspace=self._assert_workspace_identity,
            label="Coding Arch backup",
        )

    def _require_current_backup_route(self) -> None:
        require_private_data_sdk_route(
            assert_workspace=self._assert_workspace_identity,
            available=lambda: os.name == "posix" and sys.platform.startswith("linux")
            and coding_fenced_product_exists(self.layout),
            unavailable="Coding Arch backup Product route is unavailable",
        )


def open_coding_arch_private_data_backup_client(
    workspace: str | Path,
) -> CodingArchPrivateDataBackupClientV1:
    root, identity = resolve_workspace_directory_identity(
        workspace, unavailable=lambda: ValueError("Coding Arch backup workspace is unavailable")
    )
    return CodingArchPrivateDataBackupClientV1(
        workspace=root,
        layout=resolve_coding_plugin_lifecycle_state_layout(root),
        workspace_identity=identity,
    )


__all__ = [
    "CodingArchPrivateDataBackupClientV1",
    "CodingArchPrivateDataBackupSdkError",
    "open_coding_arch_private_data_backup_client",
]
