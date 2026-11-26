"""Native Product-private start/completion receipts for Windows Arch restore.

The journal records recovery state under one offline Product gate. It never
publishes archive bytes or creates a private-data root by itself.
"""

from __future__ import annotations

import re
from contextlib import AbstractContextManager
from dataclasses import dataclass, field
from pathlib import Path
from typing import ClassVar

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product._private_data_custody import (
    windows_private_data_mutation_transaction,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._private_data_deletion_windows import (
    read_windows_deletion_history,
)
from loushang.harness.plugin_management._private_data_restore_windows import (
    WindowsPrivateRestoreTransaction,
    WindowsRestorePublication,
)
from loushang.harness.plugin_management.ledger import PluginDesiredStateLedger
from loushang.harness.plugin_management.records import PluginInstallationKeyV1
from loushang.harness.resources.packages._private_receipts_windows import (
    WindowsPrivateReceiptIO,
)
from loushang.harness.resources.packages._private_tree_windows import (
    PrivateWindowsTreeIO,
)

from .installation_private_data import (
    _prepare_windows_arch_restore_generation_intent,
    _publish_windows_arch_restored_root_receipt,
    coding_arch_installation_private_data_root,
    inspect_coding_windows_arch_installation_root,
)
from .legacy_windows_receipt import _MAX_RECEIPT_BYTES, _receipt_io
from .private_data_backup_records import backup_parent
from .private_data_deletion_journal import CodingArchPrivateDataDeletionEventV1
from .private_data_deletion_preview import CodingArchPrivateDataTargetSnapshotV1
from .private_data_restore_confirmation import (
    CodingArchPrivateDataRestoreConfirmationV1,
)
from .private_data_restore_journal import CodingArchPrivateDataRestoreEventV1
from .private_data_restore_records import CodingArchPrivateDataRestorePlanV1
from .private_data_windows_backup import _archive_io
from .private_data_windows_deletion_journal import (
    CodingWindowsArchPrivateDataDeletionTransaction as CodingWindowsArchPrivateDataDeletionTransaction,
)
from .private_data_windows_preview import (
    CodingWindowsArchPrivateDataReadPreview,
    _capture_windows_target_snapshot,
    _native_io,
)

_EVENT_PREFIX = "arch-private-restore-"
_EVENT_NAME = re.compile(r"arch-private-restore-([0-9]{8})\.json(\.stage)?\Z")
_MAX_EVENTS = 4096
_MAX_EVENT_BYTES = 16 * 1024
_PUBLICATION_PREFIX = "arch-restore-publication-"
_PUBLICATION_MAX_BYTES = 4096
_CONFIRM_PREFIX = "arch-restore-confirmation-"
_CONFIRM_NAME = re.compile(r"arch-restore-confirmation-([0-9]{8})\.json(\.stage)?\Z")
_CONFIRM_MAX_BYTES = 16 * 1024


@dataclass(frozen=True, slots=True)
class CodingWindowsArchRestorePublicationV1(WindowsRestorePublication):
    _label = "Windows Coding Arch"
    _restore_id_pattern = re.compile(r"arch-restore:[0-9a-f]{64}")
    _stage_prefix = ".arch-restore-"
    _stage_suffix = ".staging"
    _invalid_fields = "Windows Coding Arch restore publication fields changed"


_PUBLICATION_SCHEMA = CodingWindowsArchRestorePublicationV1._bind_publication_schema()


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataRestoreJournal:
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner

    def __post_init__(self) -> None:
        preview = CodingWindowsArchPrivateDataReadPreview(self.layout, self.product)
        preview._require_product_state_root("restore")

    def transaction(self) -> AbstractContextManager[CodingWindowsArchPrivateDataRestoreTransaction]:
        return windows_private_data_mutation_transaction(
            self.product,
            lambda fd: CodingWindowsArchPrivateDataRestoreTransaction(
                self.layout, self.product, fd
            ),
            active_message="Windows Coding Arch restore runtime is active",
        )


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataRestoreTransaction(
    WindowsPrivateRestoreTransaction[
        CodingArchPrivateDataRestorePlanV1,
        CodingArchPrivateDataRestoreEventV1,
        CodingArchPrivateDataRestoreConfirmationV1,
        CodingArchPrivateDataTargetSnapshotV1,
        CodingWindowsArchRestorePublicationV1,
    ]
):
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner
    state_fd: int
    _active: bool = field(default=True, init=False, repr=False, compare=False)

    _label: ClassVar[str] = "Windows Coding Arch"
    _event_prefix: ClassVar[str] = _EVENT_PREFIX
    _event_name: ClassVar[re.Pattern[str]] = _EVENT_NAME
    _publication_prefix: ClassVar[str] = _PUBLICATION_PREFIX
    _confirmation_prefix: ClassVar[str] = _CONFIRM_PREFIX
    _confirmation_name: ClassVar[re.Pattern[str]] = _CONFIRM_NAME
    _restore_stage_prefix: ClassVar[str] = ".arch-restore-"
    _restore_stage_suffix: ClassVar[str] = ".staging"
    _max_events: ClassVar[int] = _MAX_EVENTS
    _max_event_bytes: ClassVar[int] = _MAX_EVENT_BYTES
    _publication_max_bytes: ClassVar[int] = _PUBLICATION_MAX_BYTES
    _confirmation_max_bytes: ClassVar[int] = _CONFIRM_MAX_BYTES
    _writer_max_bytes: ClassVar[int] = _MAX_RECEIPT_BYTES
    _receipt_io: ClassVar[WindowsPrivateReceiptIO] = _receipt_io
    _tree_io: ClassVar[PrivateWindowsTreeIO] = _native_io

    @property
    def _state_root(self) -> Path:
        return self.product.state_root

    @property
    def _plan_type(self) -> type[CodingArchPrivateDataRestorePlanV1]:
        return CodingArchPrivateDataRestorePlanV1

    @property
    def _event_type(self) -> type[CodingArchPrivateDataRestoreEventV1]:
        return CodingArchPrivateDataRestoreEventV1

    @property
    def _confirmation_type(self) -> type[CodingArchPrivateDataRestoreConfirmationV1]:
        return CodingArchPrivateDataRestoreConfirmationV1

    @property
    def _source_type(self) -> type[CodingArchPrivateDataTargetSnapshotV1]:
        return CodingArchPrivateDataTargetSnapshotV1

    @property
    def _publication_type(self) -> type[CodingWindowsArchRestorePublicationV1]:
        return CodingWindowsArchRestorePublicationV1

    def _root_for(self, key: PluginInstallationKeyV1) -> Path:
        return coding_arch_installation_private_data_root(self.layout, key)

    def _inspect_bound_root(
        self, key: PluginInstallationKeyV1
    ) -> tuple[int, int] | None:
        return inspect_coding_windows_arch_installation_root(
            self.layout, key, state_root=self.product.state_root
        )

    def _capture_root(
        self, root: Path, *, expected_root: tuple[int, int]
    ) -> CodingArchPrivateDataTargetSnapshotV1:
        return _capture_windows_target_snapshot(root, expected_root=expected_root)

    @property
    def _desired_state(self) -> PluginDesiredStateLedger:
        return self.product.desired_state

    def _deletion_history(self) -> tuple[CodingArchPrivateDataDeletionEventV1, ...]:
        return read_windows_deletion_history(
            CodingWindowsArchPrivateDataDeletionTransaction(
                self.product.state_root, self.state_fd
            )
        )

    def _backup_parent(self, key: PluginInstallationKeyV1) -> Path:
        return backup_parent(self.layout, key)

    def _verify_plan_archive(
        self, plan: CodingArchPrivateDataRestorePlanV1
    ) -> CodingArchPrivateDataTargetSnapshotV1:
        return _archive_io.read_restore_source(
            self._backup_parent(plan.installation_key),
            plan.backup_id,
            plan.installation_key,
            label=self._label,
            source_matches=lambda source: source.target_id == plan.source_target_id,
        )

    def _prepare_root_generation(self, plan: CodingArchPrivateDataRestorePlanV1) -> int:
        return _prepare_windows_arch_restore_generation_intent(
            self.layout,
            plan.installation_key,
            state_root=self.product.state_root,
            deletion_receipt_id=plan.deletion_receipt_id,
        )

    def _publish_root_generation(
        self,
        plan: CodingArchPrivateDataRestorePlanV1,
        publication: CodingWindowsArchRestorePublicationV1,
    ) -> None:
        _publish_windows_arch_restored_root_receipt(
            self.layout,
            plan.installation_key,
            state_root=self.product.state_root,
            generation_number=publication.generation_number,
            deletion_receipt_id=plan.deletion_receipt_id,
            expected_identity=publication.stage_identity[:2],
        )

    def _copy_archive_to_stage(
        self,
        plan: CodingArchPrivateDataRestorePlanV1,
        source: CodingArchPrivateDataTargetSnapshotV1,
        stage_fd: int,
    ) -> None:
        _archive_io.copy_restore_source(
            self._backup_parent(plan.installation_key),
            plan.backup_id,
            source,
            stage_fd,
            label=self._label,
        )


__all__ = [
    "CodingWindowsArchPrivateDataRestoreJournal",
    "CodingWindowsArchPrivateDataRestoreTransaction",
]
