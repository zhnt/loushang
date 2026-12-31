"""Native, Product-bound Windows Arch private-data deletion event candidate.

One immutable private receipt records each phase. The Product's cross-process
offline gate covers the entire transaction, including future filesystem work.
An unpublished or malformed next event remains visible as recovery debt.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import ClassVar

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product.private_data.custody import (
    WindowsPrivateDataMutationJournal,
)
from loushang.harness.package_product.private_data.deletion_records import (
    _EVENT_PREFIX as _EVENT_PREFIX,
)
from loushang.harness.package_product.private_data.deletion_records import (
    _OWNER_ID as _OWNER_ID,
)
from loushang.harness.package_product.private_data.deletion_records import (
    windows_arch_deletion_receipt_id as windows_arch_deletion_receipt_id,
)
from loushang.harness.package_product.private_data.installation import (
    _windows_root_lineage as _windows_root_lineage,
)
from loushang.harness.package_product.private_data.windows.confirmation import (
    CodingWindowsArchPrivateDataConfirmationOwner as CodingWindowsArchPrivateDataConfirmationOwner,
)
from loushang.harness.package_product.private_data.windows.target import (
    _ARCH_TARGET_ACCESS,
    _absent_windows_target_snapshot,
)
from loushang.harness.package_product.private_data.windows.target import (
    _capture_windows_target_snapshot as _capture_windows_target_snapshot,
)
from loushang.harness.package_product.private_data.windows.target import (
    _native_io as _native_io,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataDeletionEventV1,
    CodingArchPrivateDataTargetSnapshotV1,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    _deletion_tombstone_name as _tombstone_name,
)
from loushang.harness.plugin_management._private_data_deletion_windows import (
    WindowsPrivateDeletionTransaction,
)
from loushang.harness.plugin_management.private_data_deletion import (
    PluginPrivateDataDeletionConfirmationV1,
    PluginPrivateDataDeletionPlanV1,
)
from loushang.harness.resources.packages._private_receipts_windows import (
    WindowsPrivateReceiptIO,
)
from loushang.harness.resources.packages._private_tree_windows import (
    PrivateWindowsTreeIO,
)
from loushang.harness.resources.packages.plugin_lifecycle._windows_product_receipt import (
    _receipt_io,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataDeletionJournal(
    WindowsPrivateDataMutationJournal[
        CodingPluginLifecycleStateLayout, "CodingWindowsArchPrivateDataDeletionTransaction"
    ]
):
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner
    _targets = _ARCH_TARGET_ACCESS
    _operation = "deletion"

    def _create_transaction(self, fd: int) -> CodingWindowsArchPrivateDataDeletionTransaction:
        return CodingWindowsArchPrivateDataDeletionTransaction(
            self.product.state_root,
            fd,
            CodingWindowsArchPrivateDataConfirmationOwner(self.layout, self.product),
        )


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataDeletionTransaction(
    WindowsPrivateDeletionTransaction[
        CodingArchPrivateDataTargetSnapshotV1, CodingArchPrivateDataDeletionEventV1
    ]
):
    state_root: Path
    state_fd: int
    confirmations: CodingWindowsArchPrivateDataConfirmationOwner | None = None
    _active: bool = field(default=True, init=False, repr=False, compare=False)
    _label: ClassVar[str] = "Windows Coding Arch"
    _owner_id: ClassVar[str] = _OWNER_ID
    _event_prefix: ClassVar[str] = _EVENT_PREFIX
    _max_event_bytes: ClassVar[int]
    _max_events: ClassVar[int]
    _receipt_io: ClassVar[WindowsPrivateReceiptIO] = _receipt_io
    _tree_io: ClassVar[PrivateWindowsTreeIO] = _native_io
    _tombstone_name = staticmethod(_tombstone_name)
    _absent_target = staticmethod(_absent_windows_target_snapshot)
    _root_lineage = _windows_root_lineage
    _event_type: ClassVar[type[CodingArchPrivateDataDeletionEventV1]] = (
        CodingArchPrivateDataDeletionEventV1
    )
    _target_type: ClassVar[type[CodingArchPrivateDataTargetSnapshotV1]] = (
        CodingArchPrivateDataTargetSnapshotV1
    )

    def _capture_tree(
        self, root: Path, *, expected_root: tuple[int, int]
    ) -> CodingArchPrivateDataTargetSnapshotV1:
        return _capture_windows_target_snapshot(root, expected_root=expected_root)

    def _receipt_id(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> str:
        return windows_arch_deletion_receipt_id(plan, confirmation)


__all__ = [
    "CodingWindowsArchPrivateDataDeletionJournal",
    "CodingWindowsArchPrivateDataDeletionTransaction",
    "windows_arch_deletion_receipt_id",
]


_seen_exports: set[int] = set()
for _export in (
    CodingWindowsArchPrivateDataDeletionJournal,
    CodingWindowsArchPrivateDataDeletionTransaction,
    windows_arch_deletion_receipt_id,
):
    _restore_identity(_export, __name__, "loushang.coding.package_private_data_windows_deletion_journal", _seen_exports)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_private_deletion_journal"
)
