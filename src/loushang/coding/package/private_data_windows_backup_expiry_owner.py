"""Offline Windows candidate for receipt-backed Arch backup expiry.

The archive is renamed through its verified handle before individual members
are deleted. Durable Product receipts permit exact retry after either effect.
"""

from __future__ import annotations

from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import cast

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)

from .private_data_backup_expiry_records import (
    CodingArchPrivateDataBackupExpiryConfirmationV1,
    CodingArchPrivateDataBackupExpiryPlanV1,
    CodingArchPrivateDataBackupExpiryReceiptV1,
)
from .private_data_windows_backup_expiry_journal import (
    CodingWindowsArchBackupExpiryJournal,
    CodingWindowsArchBackupExpiryTransaction,
)


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataBackupExpiryOwner:
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner

    def __post_init__(self) -> None:
        CodingWindowsArchBackupExpiryJournal(self.layout, self.product)

    def confirm(
        self,
        plan: CodingArchPrivateDataBackupExpiryPlanV1,
        *,
        actor_id: str,
        policy_revision: str,
    ) -> CodingArchPrivateDataBackupExpiryConfirmationV1:
        return CodingWindowsArchBackupExpiryTransaction.confirm_from_plan(
            plan, actor_id=actor_id, policy_revision=policy_revision,
            transaction=self._transaction,
        )

    def expire(
        self,
        plan: CodingArchPrivateDataBackupExpiryPlanV1,
        confirmation: CodingArchPrivateDataBackupExpiryConfirmationV1,
    ) -> CodingArchPrivateDataBackupExpiryReceiptV1:
        return cast(
            CodingArchPrivateDataBackupExpiryReceiptV1,
            CodingWindowsArchBackupExpiryTransaction.expire_from_plan(
                plan, confirmation, transaction=self._transaction,
            ),
        )

    def _transaction(self) -> AbstractContextManager[CodingWindowsArchBackupExpiryTransaction]:
        return CodingWindowsArchBackupExpiryJournal(self.layout, self.product).transaction()


__all__ = ["CodingWindowsArchPrivateDataBackupExpiryOwner"]
