"""Native Product-private start/completion receipts for Windows Arch restore.

The journal records recovery state under one offline Product gate. It never
publishes archive bytes or creates a private-data root by itself.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import ClassVar

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product._private_data_custody import (
    WindowsProductRestoreEvidence,
    _WindowsPrivateDataProduct,
    windows_private_data_mutation_transaction,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._private_data_restore_windows import (
    WindowsPrivateRestoreHistory,
    WindowsPrivateRestoreTransaction,
    WindowsRestorePublication,
)
from loushang.harness.resources.packages._private_receipts_windows import (
    WindowsPrivateReceiptIO,
)

from .installation_private_data import _windows_root_lineage
from .legacy_windows_receipt import _MAX_RECEIPT_BYTES, _receipt_io
from .private_data_backup_records import backup_parent
from .private_data_deletion_preview import CodingArchPrivateDataTargetSnapshotV1
from .private_data_restore_confirmation import (
    CodingArchPrivateDataRestoreConfirmationV1,
)
from .private_data_restore_journal import CodingArchPrivateDataRestoreEventV1
from .private_data_restore_records import CodingArchPrivateDataRestorePlanV1
from .private_data_windows_backup import _archive_io
from .private_data_windows_deletion_journal import (
    CodingWindowsArchPrivateDataDeletionTransaction,
)
from .private_data_windows_preview import (
    _ARCH_TARGET_ACCESS,
    _bind_arch_private_data_product,
    _native_io,
)

_EVENT_PREFIX = "arch-private-restore-"
_MAX_EVENTS = 4096
_MAX_EVENT_BYTES = 16 * 1024
_PUBLICATION_PREFIX = "arch-restore-publication-"
_PUBLICATION_MAX_BYTES = 4096
_CONFIRM_PREFIX = "arch-restore-confirmation-"
_CONFIRM_MAX_BYTES = 16 * 1024
_RESTORE_STAGE_PREFIX = ".arch-restore-"


@dataclass(frozen=True, slots=True)
class CodingWindowsArchRestorePublicationV1(WindowsRestorePublication):
    _label = "Windows Coding Arch"
    _restore_id_pattern = re.compile(r"arch-restore:[0-9a-f]{64}")
    _stage_prefix = _RESTORE_STAGE_PREFIX
    _stage_suffix = ".staging"
    _invalid_fields = "Windows Coding Arch restore publication fields changed"


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataRestoreJournal:
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner

    def __post_init__(self) -> None:
        _bind_arch_private_data_product(self.layout, self.product, require_state_for="restore")

    def transaction(self) -> AbstractContextManager[CodingWindowsArchPrivateDataRestoreTransaction]:
        return windows_private_data_mutation_transaction(
            self.product,
            lambda fd: CodingWindowsArchPrivateDataRestoreTransaction(
                self.layout, self.product, fd
            ),
            active_message="Windows Coding Arch restore runtime is active",
        )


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
    _archive_parent_for = staticmethod(backup_parent)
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
    _max_events: ClassVar[int] = _MAX_EVENTS
    _max_event_bytes: ClassVar[int] = _MAX_EVENT_BYTES
    _publication_max_bytes: ClassVar[int] = _PUBLICATION_MAX_BYTES
    _confirmation_max_bytes: ClassVar[int] = _CONFIRM_MAX_BYTES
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

    @property
    def _state_root(self) -> Path:
        return self.product.epoch_runtime.control_root / "product-state"


@contextmanager
def _hold_restore_history(
    layout: CodingPluginLifecycleStateLayout, product: _WindowsPrivateDataProduct,
) -> Iterator[_CodingWindowsRestoreReader]:
    with (
        _ARCH_TARGET_ACCESS.hold_read(layout, product, read_only=True),
        product.epoch_runtime.borrow_existing_product_state_root_descriptor() as fd,
    ):
        history = _CodingWindowsRestoreReader(layout, product, fd)
        try:
            yield history
        finally:
            history._close()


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
