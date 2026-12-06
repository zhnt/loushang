"""Coding policy and record bindings for offline POSIX private-data deletion."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product._coding_private_installation import _ROOTS
from loushang.harness.package_product._private_data_custody import (
    PosixProductDeletionOwner,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataDeletionEventV1,
    CodingArchPrivateDataTargetSnapshotV1,
)
from loushang.harness.plugin_management.private_data_confirmation import (
    PluginPrivateDataConfirmationJournal,
)

from .private_data_backup import _private_io
from .private_data_deletion_journal import (
    CodingArchPrivateDataDeletionJournal,
)
from .private_data_deletion_journal import _tombstone_name as _tombstone_name


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataDeletionOwner(
    PosixProductDeletionOwner[
        CodingPluginLifecycleStateLayout,
        CodingArchPrivateDataTargetSnapshotV1,
        CodingArchPrivateDataDeletionEventV1,
    ]
):
    layout: CodingPluginLifecycleStateLayout
    product: PosixLocalWheelProductSessionOwner
    confirmations: PluginPrivateDataConfirmationJournal
    journal: CodingArchPrivateDataDeletionJournal

    _roots = _ROOTS
    _journal_type = CodingArchPrivateDataDeletionJournal
    _io = _private_io


__all__ = ["CodingArchPrivateDataDeletionOwner"]
