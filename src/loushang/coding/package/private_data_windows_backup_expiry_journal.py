"""Native Product expiry receipts backed by the shared Windows transaction.

Bind Arch request, archive and recovery policies to the existing owner.
The borrowed Restore transaction supplies the offline scope and state handle.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._private_data_expiry import (
    PrivateDataBackupExpiryEventWire,
)
from loushang.harness.plugin_management._private_data_expiry_windows import (
    WindowsPrivateExpiryEvidence,
    WindowsPrivateExpiryTransaction,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1
from loushang.harness.resources.packages._private_receipts_windows import (
    WindowsPrivateReceiptIO,
)
from loushang.harness.resources.packages._private_tree_windows import (
    PrivateWindowsTreeIO,
)

from .legacy_windows_receipt import _receipt_io
from .private_data_backup_expiry_records import (
    CodingArchPrivateDataBackupExpiryConfirmationV1,
    CodingArchPrivateDataBackupExpiryPlanV1,
    CodingArchPrivateDataBackupExpiryReceiptV1,
    _tombstone_name,
)
from .private_data_backup_records import (
    CodingArchPrivateDataBackupReceiptV1,
    backup_parent,
)
from .private_data_deletion_preview import CodingArchPrivateDataTargetSnapshotV1
from .private_data_windows_archive_snapshot import (
    CodingWindowsArchBackupArchiveSnapshotV1,
)
from .private_data_windows_backup import _archive_io
from .private_data_windows_backup_expiry_recovery import (
    require_windows_arch_backup_expiry_recovery_authority,
)
from .private_data_windows_preview import (
    _bind_arch_private_data_product,
    _native_io,
)
from .private_data_windows_restore_journal import (
    CodingWindowsArchPrivateDataRestoreJournal,
    CodingWindowsArchPrivateDataRestoreTransaction,
)

_LABEL = "Windows Coding Arch"
_EVENT_PREFIX = "arch-backup-expiry-"
_MAX_EVENTS = 4096
_MAX_EVENT_BYTES = 16 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class CodingWindowsArchBackupExpiryEventV1(PrivateDataBackupExpiryEventWire):
    plan: CodingArchPrivateDataBackupExpiryPlanV1
    confirmation: CodingArchPrivateDataBackupExpiryConfirmationV1
    archive: CodingWindowsArchBackupArchiveSnapshotV1 | None = None
    receipt: CodingArchPrivateDataBackupExpiryReceiptV1 | None = None

    _label = "Windows Coding Arch"
    _plan_type = CodingArchPrivateDataBackupExpiryPlanV1
    _confirmation_type = CodingArchPrivateDataBackupExpiryConfirmationV1
    _archive_type = CodingWindowsArchBackupArchiveSnapshotV1
    _receipt_type = CodingArchPrivateDataBackupExpiryReceiptV1
    _unstarted_effects_error = "Unstarted Windows Coding Arch backup expiry has effects"
    _unfinished_receipt_error = "Unfinished Windows Coding Arch backup expiry has receipt"
    _invalid_fields = "Windows Coding Arch backup expiry event fields changed"


_SCHEMA_BACKUP_EXPIRY_EVENT_V1 = CodingWindowsArchBackupExpiryEventV1._bind_expiry_event_schema()


@dataclass(frozen=True, slots=True)
class CodingWindowsArchBackupExpiryJournal:
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner

    def __post_init__(self) -> None:
        _bind_arch_private_data_product(self.layout, self.product)

    @contextmanager
    def transaction(self) -> Iterator[CodingWindowsArchBackupExpiryTransaction]:
        with _windows_arch_expiry_transaction(self.layout, self.product) as transaction:
            yield transaction


@contextmanager
def _windows_arch_expiry_transaction(
    layout: CodingPluginLifecycleStateLayout,
    product: WindowsLocalWheelProductSessionOwner,
) -> Iterator[CodingWindowsArchBackupExpiryTransaction]:
    with CodingWindowsArchPrivateDataRestoreJournal(layout, product).transaction() as restore:
        yield CodingWindowsArchBackupExpiryTransaction(layout, product, restore)


class _CodingWindowsExpiryEvidence(
    WindowsPrivateExpiryEvidence[
        CodingArchPrivateDataBackupExpiryPlanV1,
        CodingWindowsArchBackupArchiveSnapshotV1,
        CodingArchPrivateDataTargetSnapshotV1,
        CodingArchPrivateDataBackupReceiptV1,
    ],
):
    __slots__ = ()
    layout: CodingPluginLifecycleStateLayout
    _label: ClassVar[str] = _LABEL
    _archive_io = _archive_io
    _plan_type = CodingArchPrivateDataBackupExpiryPlanV1
    _archive_type = CodingWindowsArchBackupArchiveSnapshotV1

    def _backup_parent(self, key: PluginInstallationKeyV1) -> Path:
        return backup_parent(self.layout, key)


@dataclass(frozen=True, slots=True)
class CodingWindowsArchBackupExpiryTransaction(
    _CodingWindowsExpiryEvidence,
    WindowsPrivateExpiryTransaction[
        CodingArchPrivateDataBackupExpiryPlanV1,
        CodingArchPrivateDataBackupExpiryConfirmationV1,
        CodingWindowsArchBackupArchiveSnapshotV1,
        CodingWindowsArchBackupExpiryEventV1,
        CodingArchPrivateDataTargetSnapshotV1,
        CodingArchPrivateDataBackupReceiptV1,
    ]
):
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner
    restore: CodingWindowsArchPrivateDataRestoreTransaction

    # Retain the original ClassVar entry on the public dataclass.
    _label: ClassVar[str] = _LABEL  # type: ignore[misc]
    _tree_io: ClassVar[PrivateWindowsTreeIO] = _native_io
    _tombstone_name = staticmethod(_tombstone_name)

    def _require_recovery_authority(
        self, plan: CodingArchPrivateDataBackupExpiryPlanV1
    ) -> None:
        require_windows_arch_backup_expiry_recovery_authority(
            self.layout, self.product, self.restore, plan
        )

    _confirmation_type = CodingArchPrivateDataBackupExpiryConfirmationV1
    _event_factory = CodingWindowsArchBackupExpiryEventV1
    _event_prefix: ClassVar[str] = _EVENT_PREFIX
    _max_events: ClassVar[int] = _MAX_EVENTS
    _max_event_bytes: ClassVar[int] = _MAX_EVENT_BYTES
    _receipt_io: ClassVar[WindowsPrivateReceiptIO] = _receipt_io

    @property
    def _state_root(self) -> Path:
        return self.product.state_root

    def _require_preview_binding(self) -> None:
        _bind_arch_private_data_product(self.layout, self.product)

__all__ = [
    "CodingWindowsArchBackupExpiryEventV1",
    "CodingWindowsArchBackupExpiryJournal",
    "CodingWindowsArchBackupExpiryTransaction",
]
