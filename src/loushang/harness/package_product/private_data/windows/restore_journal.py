"""Native Product-private start/completion receipts for Windows Arch restore.

The journal records recovery state under one offline Product gate. It never
publishes archive bytes or creates a private-data root by itself.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product.private_data.archive import _archive_io
from loushang.harness.package_product.private_data.custody import (
    WindowsPrivateDataMutationJournal,
    _WindowsPrivateDataProduct,
)
from loushang.harness.package_product.private_data.installation import (
    _windows_root_lineage,
)
from loushang.harness.package_product.private_data.windows.deletion_journal import (
    CodingWindowsArchPrivateDataDeletionTransaction,
)
from loushang.harness.package_product.private_data.windows.owners import (
    WindowsProductRestoreEvidence,
    WindowsProductRestoreHistoryPreview,
)
from loushang.harness.package_product.private_data.windows.target import (
    _ARCH_TARGET_ACCESS,
    _native_io,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataRestoreConfirmationV1,
    CodingArchPrivateDataRestoreEventV1,
    CodingArchPrivateDataRestorePlanV1,
    CodingArchPrivateDataTargetSnapshotV1,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingWindowsArchRestorePublicationV1 as CodingWindowsArchRestorePublicationV1,
)
from loushang.harness.plugin_management._private_data_restore_windows import (
    WindowsPrivateRestoreHistory,
    WindowsPrivateRestoreTransaction,
)
from loushang.harness.resources.packages._private_receipts_windows import (
    WindowsPrivateReceiptIO,
)
from loushang.harness.resources.packages.plugin_lifecycle._windows_product_receipt import (
    _MAX_RECEIPT_BYTES,
    _receipt_io,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities

_EVENT_PREFIX = "arch-private-restore-"
_PUBLICATION_PREFIX = "arch-restore-publication-"
_CONFIRM_PREFIX = "arch-restore-confirmation-"
_RESTORE_STAGE_PREFIX = ".arch-restore-"


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataRestoreJournal(
    WindowsPrivateDataMutationJournal[
        CodingPluginLifecycleStateLayout, "CodingWindowsArchPrivateDataRestoreTransaction"
    ]
):
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner
    _targets = _ARCH_TARGET_ACCESS
    _operation = "restore"

    def _create_transaction(self, fd: int) -> CodingWindowsArchPrivateDataRestoreTransaction:
        return CodingWindowsArchPrivateDataRestoreTransaction(self.layout, self.product, fd)


class _CodingWindowsRestoreEvidence(
    WindowsProductRestoreEvidence[
        CodingPluginLifecycleStateLayout,
        CodingArchPrivateDataRestorePlanV1,
        CodingArchPrivateDataTargetSnapshotV1,
    ]
):
    __slots__ = ()
    _label = "Windows Coding Arch"
    _plan_type = CodingArchPrivateDataRestorePlanV1
    _restore_stage_prefix = _RESTORE_STAGE_PREFIX
    _tree_io = _native_io
    _targets = _ARCH_TARGET_ACCESS
    _restore_archive_io = _archive_io
    _deletion_journal = staticmethod(CodingWindowsArchPrivateDataDeletionTransaction)


class _CodingWindowsRestoreHistory(
    _CodingWindowsRestoreEvidence,
    WindowsPrivateRestoreHistory[
        CodingArchPrivateDataRestorePlanV1,
        CodingArchPrivateDataRestoreEventV1,
        CodingArchPrivateDataRestoreConfirmationV1,
        CodingArchPrivateDataTargetSnapshotV1,
        CodingWindowsArchRestorePublicationV1,
    ],
):
    __slots__ = ()
    _event_prefix: ClassVar[str] = _EVENT_PREFIX
    _publication_prefix: ClassVar[str] = _PUBLICATION_PREFIX
    _confirmation_prefix: ClassVar[str] = _CONFIRM_PREFIX
    _receipt_io: ClassVar[WindowsPrivateReceiptIO] = _receipt_io

    _event_type = CodingArchPrivateDataRestoreEventV1
    _confirmation_type = CodingArchPrivateDataRestoreConfirmationV1
    _publication_type = CodingWindowsArchRestorePublicationV1


@dataclass(frozen=True, slots=True)
class _CodingWindowsRestoreReader(_CodingWindowsRestoreHistory):
    layout: CodingPluginLifecycleStateLayout
    product: _WindowsPrivateDataProduct
    state_fd: int
    _active: bool = field(default=True, init=False, repr=False, compare=False)

    _state_root = WindowsProductRestoreEvidence._read_state_root


class _CodingRestoreHistoryPreview(
    WindowsProductRestoreHistoryPreview[
        CodingPluginLifecycleStateLayout, CodingArchPrivateDataTargetSnapshotV1, _CodingWindowsRestoreReader
    ]
):
    __slots__ = ()
    _targets = _ARCH_TARGET_ACCESS
    _restore_history_reader = staticmethod(_CodingWindowsRestoreReader)


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataRestoreTransaction(
    _CodingWindowsRestoreHistory,
    WindowsPrivateRestoreTransaction[
        CodingArchPrivateDataRestorePlanV1,
        CodingArchPrivateDataRestoreEventV1,
        CodingArchPrivateDataRestoreConfirmationV1,
        CodingArchPrivateDataTargetSnapshotV1,
        CodingWindowsArchRestorePublicationV1,
    ],
):
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner
    state_fd: int
    _active: bool = field(default=True, init=False, repr=False, compare=False)

    _event_prefix: ClassVar[str]
    _publication_prefix: ClassVar[str]
    _confirmation_prefix: ClassVar[str]
    _restore_stage_suffix: ClassVar[str] = ".staging"
    _max_events: ClassVar[int]
    _max_event_bytes: ClassVar[int]
    _publication_max_bytes: ClassVar[int]
    _confirmation_max_bytes: ClassVar[int]
    _writer_max_bytes: ClassVar[int] = _MAX_RECEIPT_BYTES
    _receipt_io: ClassVar[WindowsPrivateReceiptIO]
    _root_lineage = _windows_root_lineage
    _source_type = CodingArchPrivateDataTargetSnapshotV1


__all__ = [
    "CodingWindowsArchPrivateDataRestoreJournal",
    "CodingWindowsArchPrivateDataRestoreTransaction",
]


_seen_exports: set[int] = set()
for _export in (
    CodingWindowsArchPrivateDataRestoreJournal,
    _CodingWindowsRestoreEvidence,
    _CodingWindowsRestoreHistory,
    _CodingWindowsRestoreReader,
    _CodingRestoreHistoryPreview,
    CodingWindowsArchPrivateDataRestoreTransaction,
):
    _restore_identity(_export, __name__, "loushang.coding.package_private_data_windows_restore_journal", _seen_exports)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_private_restore_journal"
)
