"""Exact POSIX Coding Arch Installation private-data deletion owner.

Only a separately confirmed, removed Installation may enter this owner. The
Product runtime lease fence remains held through physical deletion and the
durable receipt; Package removal and root GC never call this module.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import partial

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management.private_data_confirmation import (
    PRIVATE_DATA_CONFIRMATION_JOURNAL_NAME,
    PluginPrivateDataConfirmationJournal,
)
from loushang.harness.plugin_management.private_data_deletion import (
    PluginPrivateDataDeletionConfirmationV1,
    PluginPrivateDataDeletionPlanV1,
    PluginPrivateDataDeletionReceiptV1,
    require_confirmed_deletion_command,
)
from loushang.harness.plugin_management.private_data_deletion_journal import (
    PRIVATE_DATA_DELETION_JOURNAL_NAME,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1

from .installation_private_data import (
    _bind_posix_arch_private_data,
    _hold_posix_arch_private_data,
    coding_arch_installation_private_data_root,
)
from .private_data_backup import _private_io
from .private_data_deletion_journal import (
    CodingArchPrivateDataDeletionJournal,
    _receipt_id,
)
from .private_data_deletion_journal import _tombstone_name as _tombstone_name
from .private_data_deletion_preview import _OWNER_ID, _capture_target_snapshot


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataDeletionOwner:
    layout: CodingPluginLifecycleStateLayout
    product: PosixLocalWheelProductSessionOwner
    confirmations: PluginPrivateDataConfirmationJournal
    journal: CodingArchPrivateDataDeletionJournal

    def __post_init__(self) -> None:
        if os.name != "posix":
            raise RuntimeError("Coding Arch POSIX deletion owner is unavailable")
        _bind_posix_arch_private_data(self.layout, self.product)
        if (
            not isinstance(self.confirmations, PluginPrivateDataConfirmationJournal)
            or not isinstance(self.journal, CodingArchPrivateDataDeletionJournal)
            or self.confirmations.path
            != self.product.state_root / PRIVATE_DATA_CONFIRMATION_JOURNAL_NAME
            or self.journal.path
            != self.product.state_root / PRIVATE_DATA_DELETION_JOURNAL_NAME
        ):
            raise ValueError("Coding Arch private-data owners are not bound")

    def plan_for(self, key: PluginInstallationKeyV1) -> PluginPrivateDataDeletionPlanV1:
        root = coding_arch_installation_private_data_root(self.layout, key)
        with _hold_posix_arch_private_data(self.layout, self.product):
            return self.journal.preview_target(
                key, root, private_base=self.layout.private_data_base,
            )

    def receipt_for(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> PluginPrivateDataDeletionReceiptV1 | None:
        coding_arch_installation_private_data_root(self.layout, plan.installation_key)
        with _hold_posix_arch_private_data(self.layout, self.product):
            return self.journal.receipt_for(plan, confirmation)

    def delete_confirmed(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> PluginPrivateDataDeletionReceiptV1:
        require_confirmed_deletion_command(
            plan, confirmation, owner_id=_OWNER_ID,
            invalid="Coding Arch private-data deletion command is invalid",
        )
        root = coding_arch_installation_private_data_root(self.layout, plan.installation_key)
        with _hold_posix_arch_private_data(self.layout, self.product):
            return self.journal.execute_confirmed_posix(
                plan,
                confirmation,
                root=root,
                io=_private_io,
                capture=partial(
                    _capture_target_snapshot, private_base=self.layout.private_data_base
                ),
                confirmations=self.confirmations,
                desired_snapshot=lambda: self.product.desired_state.snapshot(),
                tombstone_name=_tombstone_name,
                receipt_id=partial(_receipt_id, plan, confirmation),
            )


__all__ = ["CodingArchPrivateDataDeletionOwner"]
