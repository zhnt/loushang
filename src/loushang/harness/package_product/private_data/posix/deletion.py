"""Coding policy and record bindings for offline POSIX private-data deletion."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product.private_data.installation import _ROOTS
from loushang.harness.package_product.private_data.posix.archive import _private_io
from loushang.harness.package_product.private_data.posix.deletion_journal import (
    CodingArchPrivateDataDeletionJournal,
)
from loushang.harness.package_product.private_data.posix.deletion_journal import (
    _tombstone_name as _tombstone_name,
)
from loushang.harness.package_product.private_data.posix.owners import (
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
from loushang.harness.sdk_surface import _restore_module_identities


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


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_posix_private_deletion"
)
