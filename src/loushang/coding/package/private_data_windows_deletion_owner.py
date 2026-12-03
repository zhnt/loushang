"""Product-bound Windows deletion of one confirmed Coding Arch private root.

The owner holds the Product's offline gate across every filesystem effect and
durable phase. It accepts only the currently observed Arch cache shape.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product._private_data_custody import (
    WindowsProductDeletionOwner,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.resources.packages._tree_observation import require_tree_subset

from .installation_private_data import _ROOTS
from .private_data_deletion_journal import CodingArchPrivateDataDeletionEventV1
from .private_data_deletion_preview import CodingArchPrivateDataTargetSnapshotV1
from .private_data_windows_confirmation import (
    CodingWindowsArchPrivateDataConfirmationOwner,
)
from .private_data_windows_deletion_journal import (
    CodingWindowsArchPrivateDataDeletionJournal,
    CodingWindowsArchPrivateDataDeletionTransaction,
)
from .private_data_windows_preview import _native_io


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataDeletionOwner(
    WindowsProductDeletionOwner[
        CodingPluginLifecycleStateLayout,
        CodingArchPrivateDataTargetSnapshotV1,
        CodingArchPrivateDataDeletionEventV1,
    ]
):
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner

    _roots = _ROOTS
    _journal_type = CodingWindowsArchPrivateDataDeletionJournal
    _transaction_type = CodingWindowsArchPrivateDataDeletionTransaction
    _confirmation_type = CodingWindowsArchPrivateDataConfirmationOwner


def _require_remaining_subset(
    remaining: CodingArchPrivateDataTargetSnapshotV1,
    original: CodingArchPrivateDataTargetSnapshotV1,
) -> None:
    require_tree_subset(remaining, original, label="Windows Coding Arch")


_remove_members = _native_io.remove_members


_require_directory = _native_io.require_directory


__all__ = ["CodingWindowsArchPrivateDataDeletionOwner"]
