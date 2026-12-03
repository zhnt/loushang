"""Offline Windows candidate that restores one deleted Coding Arch private root.

The owner needs an exact preview plan. It leaves every incomplete stage in
place for review or exact retry and never replaces an existing root.
"""

from __future__ import annotations

from contextlib import AbstractContextManager
from dataclasses import dataclass
from functools import partial

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)

from .installation_private_data import coding_arch_installation_private_data_root
from .private_data_restore_confirmation import (
    CodingArchPrivateDataRestoreConfirmationV1,
)
from .private_data_restore_records import (
    CodingArchPrivateDataRestorePlanV1,
    CodingArchPrivateDataRestoreResultV1,
)
from .private_data_windows_preview import _bind_arch_private_data_product
from .private_data_windows_restore_journal import (
    CodingWindowsArchPrivateDataRestoreJournal,
    CodingWindowsArchPrivateDataRestoreTransaction,
)
from .private_data_windows_restore_preview import (
    CodingWindowsArchPrivateDataRestorePreview,
)


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataRestoreOwner:
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner

    def __post_init__(self) -> None:
        _bind_arch_private_data_product(self.layout, self.product)

    def restore(
        self, plan: CodingArchPrivateDataRestorePlanV1
    ) -> CodingArchPrivateDataRestoreResultV1:
        """Copy a verified archive and atomically publish an absent root."""

        return CodingWindowsArchPrivateDataRestoreTransaction.restore_from_plan(
            plan, plan_type=CodingArchPrivateDataRestorePlanV1,
            root_for=partial(coding_arch_installation_private_data_root, self.layout),
            transaction=self._transaction, result=CodingArchPrivateDataRestoreResultV1,
        )

    def confirm(
        self, plan: CodingArchPrivateDataRestorePlanV1
    ) -> CodingArchPrivateDataRestoreConfirmationV1:
        """Explicitly attest to current restored bytes after completion."""

        return CodingWindowsArchPrivateDataRestoreTransaction.confirm_from_plan(plan, transaction=self._transaction)

    def _transaction(self) -> AbstractContextManager[CodingWindowsArchPrivateDataRestoreTransaction]:
        return CodingWindowsArchPrivateDataRestoreJournal(self.layout, self.product).transaction()

    def verify_confirmation(
        self, plan: CodingArchPrivateDataRestorePlanV1, confirmation_id: str
    ) -> CodingArchPrivateDataRestoreConfirmationV1:
        return CodingWindowsArchPrivateDataRestorePreview(
            self.layout, self.product
        ).verify_confirmation(plan, confirmation_id)


__all__ = ["CodingWindowsArchPrivateDataRestoreOwner"]
