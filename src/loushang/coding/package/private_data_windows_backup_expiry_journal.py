"""Native Product expiry receipts backed by the shared Windows transaction.

Bind Arch request, archive and recovery policies to the existing owner.
The borrowed Restore transaction supplies the offline scope and state handle.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import ClassVar
from typing import Literal as Literal

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._private_data_expiry import (
    PrivateDataBackupExpiryEventWire,
)
from loushang.harness.plugin_management._private_data_expiry_windows import (
    WindowsPrivateExpiryTransaction,
)
from loushang.harness.plugin_management._private_data_restore_windows import (
    preview_windows_backup_expiry,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1
from loushang.harness.resources.packages._private_receipts_windows import (
    WindowsPrivateReceiptIO,
)
from loushang.harness.resources.packages._private_tree_windows import (
    PrivateWindowsTreeIO,
)

from .installation_private_data import coding_arch_installation_private_data_root
from .legacy_windows_receipt import _receipt_io
from .private_data_backup_expiry_records import (
    CodingArchPrivateDataBackupExpiryConfirmationV1,
    CodingArchPrivateDataBackupExpiryPlanV1,
    CodingArchPrivateDataBackupExpiryReceiptV1,
    _tombstone_name,
)
from .private_data_backup_records import (
    CodingArchPrivateDataBackupReceiptV1,
    _digest,
    backup_parent,
)
from .private_data_deletion_preview import CodingArchPrivateDataTargetSnapshotV1
from .private_data_windows_archive_snapshot import (
    CodingWindowsArchBackupArchiveSnapshotV1,
)
from .private_data_windows_archive_snapshot import (
    capture_windows_arch_backup_archive as capture_windows_arch_backup_archive,
)
from .private_data_windows_backup import _archive_io
from .private_data_windows_backup_expiry_recovery import (
    require_windows_arch_backup_expiry_recovery_authority,
)
from .private_data_windows_preview import (
    CodingWindowsArchPrivateDataReadPreview,
    _native_io,
)
from .private_data_windows_restore_journal import (
    CodingWindowsArchPrivateDataRestoreJournal,
    CodingWindowsArchPrivateDataRestoreTransaction,
)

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
        CodingWindowsArchPrivateDataReadPreview(self.layout, self.product)

    @contextmanager
    def transaction(self) -> Iterator[CodingWindowsArchBackupExpiryTransaction]:
        with CodingWindowsArchPrivateDataRestoreJournal(
            self.layout, self.product
        ).transaction() as restore:
            yield CodingWindowsArchBackupExpiryTransaction(
                self.layout, self.product, restore
            )


@dataclass(frozen=True, slots=True)
class CodingWindowsArchBackupExpiryTransaction(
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

    _label: ClassVar[str] = "Windows Coding Arch"
    _tree_io: ClassVar[PrivateWindowsTreeIO] = _native_io
    _archive_io = _archive_io
    _tombstone_name = staticmethod(_tombstone_name)

    def _backup_parent(self, key: PluginInstallationKeyV1) -> Path:
        return backup_parent(self.layout, key)

    def _capture_archive(
        self,
        key: PluginInstallationKeyV1,
        backup_id: str,
        source: CodingArchPrivateDataTargetSnapshotV1,
        receipt: CodingArchPrivateDataBackupReceiptV1,
    ) -> CodingWindowsArchBackupArchiveSnapshotV1:
        return capture_windows_arch_backup_archive(
            self.layout, key, backup_id, source, receipt
        )

    def _require_recovery_authority(
        self, plan: CodingArchPrivateDataBackupExpiryPlanV1
    ) -> None:
        require_windows_arch_backup_expiry_recovery_authority(
            self.layout, self.product, self.restore, plan
        )

    _plan_type = CodingArchPrivateDataBackupExpiryPlanV1
    _confirmation_type = CodingArchPrivateDataBackupExpiryConfirmationV1
    _archive_type = CodingWindowsArchBackupArchiveSnapshotV1
    _event_factory = CodingWindowsArchBackupExpiryEventV1
    _confirmation_factory = staticmethod(
        CodingArchPrivateDataBackupExpiryConfirmationV1.create
    )
    _receipt_factory = staticmethod(CodingArchPrivateDataBackupExpiryReceiptV1.create)
    _event_prefix: ClassVar[str] = _EVENT_PREFIX
    _max_events: ClassVar[int] = _MAX_EVENTS
    _max_event_bytes: ClassVar[int] = _MAX_EVENT_BYTES
    _receipt_io: ClassVar[WindowsPrivateReceiptIO] = _receipt_io

    @property
    def _state_root(self) -> Path:
        return self.product.state_root

    def _require_preview_binding(self) -> None:
        CodingWindowsArchPrivateDataReadPreview(self.layout, self.product)

    def _preview_plan(
        self, key: PluginInstallationKeyV1, backup_id: str, confirmation_id: str
    ) -> CodingArchPrivateDataBackupExpiryPlanV1:
        coding_arch_installation_private_data_root(self.layout, key)
        if (
            not _digest(backup_id)
            or not isinstance(confirmation_id, str)
            or not confirmation_id.startswith("arch-restore-confirm:")
        ):
            raise ValueError("Windows Coding Arch backup expiry request is invalid")
        return preview_windows_backup_expiry(
            self.restore,
            key,
            backup_id,
            confirmation_id,
            archive_io=self._archive_io,
            capture_archive=partial(self._capture_archive, key, backup_id),
            create_plan=self._plan_type,
        )


__all__ = [
    "CodingWindowsArchBackupExpiryEventV1",
    "CodingWindowsArchBackupExpiryJournal",
    "CodingWindowsArchBackupExpiryTransaction",
]
