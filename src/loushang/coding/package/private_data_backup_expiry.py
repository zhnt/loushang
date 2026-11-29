"""Exact offline preview and independently journaled Arch backup expiry."""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial
from typing import TYPE_CHECKING, cast

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._private_data_expiry import (
    require_current_expiry_plan,
)
from loushang.harness.plugin_management.private_data_backup import (
    preview_posix_backup_expiry,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1

from .installation_private_data import (
    _ROOTS,
    _bind_posix_arch_private_data,
    _hold_posix_arch_private_data,
)
from .private_data_backup_expiry_records import (
    CodingArchPrivateDataBackupExpiryPlanV1,
    require_expiry_acceptance,
)
from .private_data_backup_expiry_records import (
    _tombstone_name as _tombstone_name,
)
from .private_data_restore import (
    _archive_restore,
    _CodingArchiveRestore,
)

if TYPE_CHECKING:
    from .private_data_backup_expiry_journal import (
        CodingArchPrivateDataBackupExpiryConfirmationV1,
        CodingArchPrivateDataBackupExpiryReceiptV1,
    )


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataBackupExpiryOwner:
    layout: CodingPluginLifecycleStateLayout
    product: PosixLocalWheelProductSessionOwner

    def __post_init__(self) -> None:
        _bind_posix_arch_private_data(self.layout, self.product)

    def preview(
        self,
        key: PluginInstallationKeyV1,
        backup_id: str,
        confirmation_id: str,
    ) -> CodingArchPrivateDataBackupExpiryPlanV1:
        """Read the exact restore and archive evidence under offline quiescence."""

        return preview_posix_backup_expiry(
            key, backup_id, confirmation_id,
            offline=lambda: _hold_posix_arch_private_data(self.layout, self.product),
            restores=self._preview_archive, create_plan=CodingArchPrivateDataBackupExpiryPlanV1,
        )

    def _preview_archive(self) -> _CodingArchiveRestore:
        _bind_posix_arch_private_data(self.layout, self.product)
        return _archive_restore(self.layout, self.product.state_root, self.product.desired_state.snapshot)

    def confirm(
        self,
        plan: CodingArchPrivateDataBackupExpiryPlanV1,
        *,
        actor_id: str,
        policy_revision: str,
    ) -> CodingArchPrivateDataBackupExpiryConfirmationV1:
        """Record independent operator acceptance of one current exact plan."""

        from loushang.coding.package.private_data_backup_expiry_journal import (
            CodingArchPrivateDataBackupExpiryJournal,
        )

        if not isinstance(plan, CodingArchPrivateDataBackupExpiryPlanV1):
            raise TypeError("Coding Arch backup expiry plan is required")
        require_current_expiry_plan(plan, self.preview, label="Coding Arch")
        return CodingArchPrivateDataBackupExpiryJournal(
            self.product.state_root
        ).confirm(plan, actor_id=actor_id, policy_revision=policy_revision)

    def expire(
        self,
        plan: CodingArchPrivateDataBackupExpiryPlanV1,
        confirmation: CodingArchPrivateDataBackupExpiryConfirmationV1,
    ) -> CodingArchPrivateDataBackupExpiryReceiptV1:
        """Delete one reviewed archive through durable, offline checkpoints."""

        from loushang.coding.package.private_data_backup_expiry_journal import (
            CodingArchPrivateDataBackupExpiryJournal,
        )

        return cast(
            "CodingArchPrivateDataBackupExpiryReceiptV1",
            _ROOTS.expire_posix_backup(
                self.layout, self.product, plan, confirmation,
                require_acceptance=partial(require_expiry_acceptance, label="Coding Arch"),
                journal=CodingArchPrivateDataBackupExpiryJournal,
                archive=partial(_archive_restore, self.layout),
                tombstone_name=_tombstone_name,
            ),
        )


__all__ = [
    "CodingArchPrivateDataBackupExpiryOwner",
    "CodingArchPrivateDataBackupExpiryPlanV1",
]
