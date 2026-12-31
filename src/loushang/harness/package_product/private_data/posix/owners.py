"""POSIX private data operations within the original Product lifetime."""

from __future__ import annotations

import os
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    Any,
    ClassVar,
    Generic,
    Protocol,
    Self,
    cast,
)

from loushang.harness.package_product._application_runtime import (
    private_product_state_identity,
)
from loushang.harness.package_product.migration.runtime import (
    matches_epoch_layout,
    open_read_only_fenced_product,
)
from loushang.harness.package_product.private_data.custody import (
    PrivateDataInstallationRoots,
    _DeletionEventT,
    _DeletionTargetT,
    _ExpiryReceiptT,
    _PosixDeletionPreview,
    _PosixPlanT,
    _require_backup_expiry_acceptance,
    _RetainedArchiveReceiptT,
    _SessionLayoutT,
    assert_private_read_workspace,
)
from loushang.harness.package_product.private_data.topology import (
    BackupRetentionProjection,
    require_private_backup_installation_history,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
    bind_read_only_product_desired_state,
)
from loushang.harness.plugin_management._private_data_expiry import (
    PrivateDataBackupExpiryEventWire,
    PrivateDataExpiryJournal,
    _ConfirmationT,
)
from loushang.harness.plugin_management.application import (
    PluginBackupRetentionSnapshotV1,
)
from loushang.harness.plugin_management.private_data_backup import (
    PosixPrivateDataRestore,
    PrivateArchiveCodec,
    PrivateTreePreparePort,
    R,
    S,
    _ExpiryPlanT,
    _RestoreConfirmationT,
    _RestoreEventT,
    _RestoreResultT,
    _RestoreSourceT,
    execute_posix_expiry,
    preview_posix_backup_expiry,
    retain_private_archive,
)
from loushang.harness.plugin_management.private_data_backup import (
    _EventT as _ExpiryEventT,
)
from loushang.harness.plugin_management.private_data_confirmation import (
    PRIVATE_DATA_CONFIRMATION_JOURNAL_NAME,
    PluginPrivateDataConfirmationJournal,
)
from loushang.harness.plugin_management.private_data_deletion import (
    PluginPrivateDataDeletionConfirmationV1,
    PluginPrivateDataDeletionPlanV1,
    PluginPrivateDataDeletionReceiptV1,
)
from loushang.harness.plugin_management.private_data_deletion_journal import (
    PRIVATE_DATA_DELETION_JOURNAL_NAME,
    PosixProductDeletionJournal,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1
from loushang.harness.resources.packages._private_tree_posix import (
    PrivatePosixTreeIO,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.sdk_surface import _restore_module_identities

if TYPE_CHECKING:
    from loushang.harness.plugin_management.ledger import (
        PluginDesiredStateLedger,
        PluginDesiredStateSnapshotV1,
    )
    from loushang.harness.plugin_management.package_gc_reservation import (
        PluginPackageGcReservationJournal,
    )


class PosixProductDeletionOwner(Generic[_SessionLayoutT, _DeletionTargetT, _DeletionEventT]):
    """Hold one POSIX Product fence through deletion, receipt lookup and recovery."""

    __slots__ = ()
    _roots: PrivateDataInstallationRoots[_SessionLayoutT]
    _journal_type: type[PosixProductDeletionJournal[_DeletionTargetT, _DeletionEventT]]
    _io: PrivatePosixTreeIO
    layout: _SessionLayoutT
    product: PosixLocalWheelProductSessionOwner
    confirmations: PluginPrivateDataConfirmationJournal
    journal: PosixProductDeletionJournal[_DeletionTargetT, _DeletionEventT]

    def __post_init__(self) -> None:
        if os.name != "posix":
            raise RuntimeError(f"{self._roots.label} POSIX deletion owner is unavailable")
        self._roots.require_posix_product(self.layout, self.product)
        if (
            not isinstance(self.confirmations, PluginPrivateDataConfirmationJournal)
            or not isinstance(self.journal, self._journal_type)
            or self.confirmations.path
            != self.product.state_root / PRIVATE_DATA_CONFIRMATION_JOURNAL_NAME
            or self.journal.path
            != self.product.state_root / PRIVATE_DATA_DELETION_JOURNAL_NAME
        ):
            raise ValueError(f"{self._roots.label} private-data owners are not bound")

    def plan_for(self, key: PluginInstallationKeyV1) -> PluginPrivateDataDeletionPlanV1:
        return self._roots.preview_posix_deletion(
            self.layout, key, offline=self._offline, journal=lambda: self.journal,
        )

    def receipt_for(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> PluginPrivateDataDeletionReceiptV1 | None:
        with self._roots.hold_posix_target(self.layout, plan.installation_key, self._offline):
            return self.journal.receipt_for(plan, confirmation)

    def delete_confirmed(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> PluginPrivateDataDeletionReceiptV1:
        return self.journal.execute_bound_posix(
            plan, confirmation, io=self._io,
            hold_target=partial(self._roots.hold_posix_target, self.layout, offline=self._offline),
            private_base=self.layout.private_data_base,
            confirmations=self.confirmations,
            desired_snapshot=lambda: self.product.desired_state.snapshot(),
        )

    def _offline(self) -> AbstractContextManager[None]:
        return self._roots.hold_posix_product(self.layout, self.product)


class _PosixProductArchiveOwner(Generic[_SessionLayoutT]):
    __slots__ = ()
    _roots: PrivateDataInstallationRoots[_SessionLayoutT]
    layout: _SessionLayoutT
    product: PosixLocalWheelProductSessionOwner

    def __post_init__(self) -> None:
        self._roots.require_posix_product(self.layout, self.product)

    def _offline(self) -> AbstractContextManager[None]:
        return self._roots.hold_posix_product(self.layout, self.product)


class PosixProductBackupOwner(_PosixProductArchiveOwner[_SessionLayoutT], Generic[_SessionLayoutT, S, R]):
    """Retain, enumerate and verify the Product's Installation archives."""

    __slots__ = ()
    _io: PrivatePosixTreeIO
    _codec: PrivateArchiveCodec[S, R]
    _capture_target: Callable[..., S]
    _prepare_tree: PrivateTreePreparePort
    _require_writer: Callable[[PosixLocalWheelProductSessionOwner], None]
    _read_source: Callable[[_SessionLayoutT, PackageProductPosixFencedRuntimeOwner], _BackupSnapshotSource]

    def __post_init__(self) -> None:
        if os.name != "posix":
            raise RuntimeError(f"{self._roots.label} POSIX backup owner is unavailable")
        self._require_writer(self.product)
        super().__post_init__()

    def retain(self, key: PluginInstallationKeyV1) -> R:
        source_root = self._roots.installation_root(self.layout, key)
        with self._offline():
            require_private_backup_installation_history(self.product, key, label=self._roots.label)
            return retain_private_archive(
                source_root, key, private_base=self.layout.private_data_base,
                parent_for=partial(self._roots.backup_parent, self.layout, key),
                io=self._io, codec=self._codec,
                capture_source=partial(self._capture_target, private_base=self.layout.private_data_base),
                prepare=self._prepare_tree,
            )

    def snapshot(self) -> PluginBackupRetentionSnapshotV1:
        with self._offline():
            return self._read_source(self.layout, self.product.epoch_runtime).snapshot()

    def verify(self, key: PluginInstallationKeyV1, backup_id: str) -> R:
        """Reopen one exact archive without requiring its source to survive."""
        return self._roots.verify_posix_backup(
            self.layout, key, backup_id, offline=self._offline, io=self._io, codec=self._codec,
        )


class _BackupSnapshotSource(Protocol):
    def snapshot(self) -> PluginBackupRetentionSnapshotV1: ...


class PosixProductBackupReadSource(Generic[_SessionLayoutT, S, _RetainedArchiveReceiptT]):
    """Read retained Installation archives only within their exact POSIX epoch."""

    __slots__ = ()
    layout: _SessionLayoutT
    epoch_runtime: PackageProductPosixFencedRuntimeOwner
    _roots: PrivateDataInstallationRoots[_SessionLayoutT]
    _retention: BackupRetentionProjection
    _archive_io: PrivatePosixTreeIO
    _archive_codec: PrivateArchiveCodec[S, _RetainedArchiveReceiptT]
    _expiry_events: Callable[[Path], tuple[PrivateDataBackupExpiryEventWire, ...]]

    @classmethod
    @contextmanager
    def hold_snapshot(
        cls, layout: _SessionLayoutT, *, assert_workspace: Callable[[], None],
    ) -> Iterator[PluginBackupRetentionSnapshotV1]:
        """Read retention under the original POSIX epoch and workspace checks."""
        epoch = cls._roots.epoch_for(layout)
        bind_source = cast(
            Callable[[_SessionLayoutT, PackageProductPosixFencedRuntimeOwner], Self], cls,
        )
        with PackageProductPosixFencedRuntimeOwner.open(
            **epoch.fenced_runtime_open_kwargs(), read_only=True,
        ) as runtime:
            assert_workspace()
            yield bind_source(layout, runtime).snapshot()
            assert_workspace()

    def __post_init__(self) -> None:
        label = self._roots.label
        if os.name != "posix":
            raise RuntimeError(f"{label} POSIX backup source is unavailable")
        epoch = self._roots.epoch_for(self.layout)
        if not isinstance(
            self.epoch_runtime, PackageProductPosixFencedRuntimeOwner
        ) or not matches_epoch_layout(self.epoch_runtime, epoch):
            raise ValueError(f"{label} backup Product authority changed")

    def snapshot(self) -> PluginBackupRetentionSnapshotV1:
        return self._retention.read_posix(
            self.epoch_runtime, self.layout,
            installation_key=self._roots.installation_key,
            parent_for=partial(self._roots.backup_parent, self.layout),
            read_expiry=self._expiry_events, io=self._archive_io,
            codec=self._archive_codec, label=self._roots.label,
        )


class _PosixProductRestoreArchive(
    _PosixProductArchiveOwner[_SessionLayoutT],
    Generic[_SessionLayoutT, _RestoreSourceT, R, _RestoreEventT, _RestoreConfirmationT],
):
    __slots__ = ()
    _archive_for: Callable[
        [_SessionLayoutT, Path, Callable[[], PluginDesiredStateSnapshotV1]],
        PosixPrivateDataRestore[_RestoreSourceT, R, _RestoreEventT, _RestoreConfirmationT],
    ]

    def _archive(self) -> PosixPrivateDataRestore[_RestoreSourceT, R, _RestoreEventT, _RestoreConfirmationT]:
        return self._archive_for(self.layout, self.product.state_root, self.product.desired_state.snapshot)


class PosixProductRestoreOwner(
    _PosixProductRestoreArchive[_SessionLayoutT, _RestoreSourceT, R, _RestoreEventT, _RestoreConfirmationT],
    Generic[_SessionLayoutT, _RestoreSourceT, R, _RestoreEventT, _RestoreConfirmationT, _PosixPlanT, _RestoreResultT],
):
    """Keep restore and confirmation under the Installation's Product fence."""

    __slots__ = ()
    _plan_type: type[_PosixPlanT]
    _prepare_tree: PrivateTreePreparePort
    _result_factory: Callable[[str, str, str], _RestoreResultT]

    def confirm(self, key: PluginInstallationKeyV1, backup_id: str) -> _RestoreConfirmationT:
        """Durably confirm exact restored bytes after completion, by request."""
        with self._offline():
            return self._archive().confirm(key, backup_id)

    def verify_confirmation(
        self, key: PluginInstallationKeyV1, backup_id: str, confirmation_id: str
    ) -> _RestoreConfirmationT:
        """Reopen one confirmation against current Product and restored bytes."""
        with self._offline():
            return self._archive().verify_confirmation(key, backup_id, confirmation_id)

    def preview(self, key: PluginInstallationKeyV1, backup_id: str) -> _PosixPlanT:
        return self._roots.preview_posix_restore(
            self.layout, key, backup_id, archive=self._archive,
            offline=self._offline, create_plan=self._plan_type,
        )

    def restore(
        self, key: PluginInstallationKeyV1, backup_id: str, *, expected_plan: _PosixPlanT | None = None,
    ) -> _RestoreResultT:
        """Publish verified backup bytes only into an absent Installation root."""
        return self._restore(key, backup_id, expected_plan=expected_plan)

    def _restore(
        self, key: PluginInstallationKeyV1, backup_id: str, *,
        expected_plan: _PosixPlanT | None, operator_submission: bool = False,
    ) -> _RestoreResultT:
        target = self._roots.posix_restore_target(self.layout, key, backup_id)
        if expected_plan is not None:
            self._plan_type._require_binding(expected_plan, key=lambda: key, backup_id=backup_id)
        with self._offline():
            return self._archive().restore(
                target, backup_id, key, expected_plan=expected_plan, prepare=self._prepare_tree,
                result_factory=self._result_factory, operator_submission=operator_submission,
            )


class PosixProductBackupExpiryOwner(
    _PosixProductRestoreArchive[_SessionLayoutT, _RestoreSourceT, R, _RestoreEventT, _RestoreConfirmationT],
    Generic[
        _SessionLayoutT, _RestoreSourceT, R, _RestoreEventT, _RestoreConfirmationT,
        _ExpiryPlanT, _ConfirmationT, _ExpiryEventT, _ExpiryReceiptT,
    ],
):
    """Hold offline Product authority through archive expiry and recovery."""

    __slots__ = ()
    _plan_type: type[_ExpiryPlanT]
    _journal: Callable[
        [Path], PrivateDataExpiryJournal[_ExpiryPlanT, _ConfirmationT, _RestoreSourceT, _ExpiryEventT],
    ]
    _confirmation_type: type[_ConfirmationT]
    _tombstone_name: Callable[[_ExpiryPlanT, _ConfirmationT], str]

    def _preview_archive(self) -> PosixPrivateDataRestore[_RestoreSourceT, R, _RestoreEventT, _RestoreConfirmationT]:
        self._roots.require_posix_product(self.layout, self.product)
        return self._archive()

    def preview(self, key: PluginInstallationKeyV1, backup_id: str, confirmation_id: str) -> _ExpiryPlanT:
        return preview_posix_backup_expiry(
            key, backup_id, confirmation_id, offline=self._offline,
            restores=self._preview_archive, create_plan=self._plan_type,
        )

    def confirm(self, plan: _ExpiryPlanT, *, actor_id: str, policy_revision: str) -> _ConfirmationT:
        """Record independent operator acceptance of one current exact plan."""
        return PrivateDataExpiryJournal.confirm_current(
            plan, plan_type=self._plan_type, preview=self.preview,
            open_journal=lambda: self._journal(self.product.state_root),
            actor_id=actor_id, policy_revision=policy_revision,
        )

    def expire(self, plan: _ExpiryPlanT, confirmation: _ConfirmationT) -> _ExpiryReceiptT:
        """Delete one reviewed archive through durable, offline checkpoints."""
        _require_backup_expiry_acceptance(
            plan, confirmation, plan_type=self._plan_type,
            confirmation_type=self._confirmation_type, label=self._roots.label,
        )
        with self._offline():
            state_root = self.product.state_root
            journal = self._journal(state_root)
            return cast(
                "_ExpiryReceiptT",
                execute_posix_expiry(
                    plan, confirmation, journal,
                    restores=self._archive_for(self.layout, state_root, self.product.desired_state.snapshot),
                    before_pre_effect=partial(self._roots.require_posix_product, self.layout, self.product),
                    tombstone_name=partial(self._tombstone_name, plan, confirmation),
                ),
            )


@dataclass(frozen=True, init=False, repr=False, eq=False)
class PosixPrivateDataReadCustody(
    Generic[_SessionLayoutT, _RestoreSourceT, R, _RestoreEventT, _RestoreConfirmationT, _PosixPlanT, _ExpiryPlanT],
):
    """Own a POSIX read lease and bind all observations to its acquired identity."""

    __slots__ = ()

    _private_data_label: ClassVar[str]
    layout: _SessionLayoutT
    workspace: Path
    workspace_identity: tuple[int, int]
    epoch_runtime: PackageProductPosixFencedRuntimeOwner
    state_root: Path
    state_identity: tuple[int, int]
    gc_gate: PluginPackageGcReservationJournal
    desired_state: PluginDesiredStateLedger

    if TYPE_CHECKING:
        _roots: ClassVar[PrivateDataInstallationRoots[Any]]
        _backup_io: PrivatePosixTreeIO
        _backup_codec: PrivateArchiveCodec[_RestoreSourceT, R]
        _deletion_history: Callable[[Path], _PosixDeletionPreview]
        _archive_for: Callable[
            [_SessionLayoutT, Path, Callable[[], PluginDesiredStateSnapshotV1]],
            PosixPrivateDataRestore[_RestoreSourceT, R, _RestoreEventT, _RestoreConfirmationT],
        ]
        _restore_plan_type: type[_PosixPlanT]
        _expiry_plan_type: type[_ExpiryPlanT]

    @classmethod
    def open(
        cls, *, layout: _SessionLayoutT, workspace: Path, workspace_identity: tuple[int, int],
    ) -> Self:
        """Transfer the original read-only epoch once the reader is current."""
        roots = cls._roots
        label = roots.label
        assert_private_read_workspace(workspace, workspace_identity, label=label)
        if layout != roots.layout_for_workspace(workspace):
            raise ValueError(f"{label} read Product scope changed")
        bind_owner = cast(Callable[..., Self], cls)
        with open_read_only_fenced_product(**roots.epoch_for(layout).fenced_runtime_open_kwargs()) as epoch:
            assert_private_read_workspace(workspace, workspace_identity, label=label)
            state_root = epoch.control_root / "product-state"
            state_identity = private_product_state_identity(
                state_root, unsafe_message=f"{label} read Product state is unsafe"
            )
            binding = bind_read_only_product_desired_state(state_root)
            epoch.assert_current()
            assert_private_read_workspace(workspace, workspace_identity, label=label)
            owner = bind_owner(
                layout=layout, workspace=workspace, workspace_identity=workspace_identity,
                epoch_runtime=epoch, state_root=state_root, state_identity=state_identity,
                gc_gate=binding.gc_reservations, desired_state=binding.desired,
            )
            owner.assert_current()
            return owner

    def verify_backup(
        self, key: PluginInstallationKeyV1, backup_id: str
    ) -> R:
        return self._roots.verify_posix_backup(
            self.layout, key, backup_id, offline=self.offline,
            io=self._backup_io, codec=self._backup_codec, validate_installation_first=True,
        )

    def deletion_preview(
        self, key: PluginInstallationKeyV1
    ) -> PluginPrivateDataDeletionPlanV1:
        return self._roots.preview_posix_deletion(
            self.layout, key, offline=self.offline,
            journal=lambda: self._deletion_history(self.state_root),
        )

    def restore_preview(
        self, key: PluginInstallationKeyV1, backup_id: str
    ) -> _PosixPlanT:
        return self._roots.preview_posix_restore(
            self.layout, key, backup_id, archive=self._restore_archive,
            offline=self.offline, create_plan=self._restore_plan_type,
        )

    def verify_restore_confirmation(
        self, key: PluginInstallationKeyV1, backup_id: str, confirmation_id: str
    ) -> _RestoreConfirmationT:
        with self.offline():
            return self._restore_archive().verify_confirmation(
                key, backup_id, confirmation_id
            )

    def expiry_preview(
        self, key: PluginInstallationKeyV1, backup_id: str, confirmation_id: str
    ) -> _ExpiryPlanT:
        return preview_posix_backup_expiry(
            key, backup_id, confirmation_id, offline=self.offline,
            restores=self._restore_archive, create_plan=self._expiry_plan_type,
        )

    def _restore_archive(self) -> PosixPrivateDataRestore[_RestoreSourceT, R, _RestoreEventT, _RestoreConfirmationT]:
        return self._archive_for(self.layout, self.state_root, self._read_desired_snapshot)

    def close(self) -> None:
        self.epoch_runtime.close()

    def assert_current(self) -> None:
        label = self._private_data_label
        assert_private_read_workspace(self.workspace, self.workspace_identity, label=label)
        self.epoch_runtime.assert_current()
        message = f"{label} read Product state changed"
        if private_product_state_identity(self.state_root, unsafe_message=message) != self.state_identity:
            raise ValueError(message)

    @contextmanager
    def offline(self) -> Iterator[None]:
        """Pin existing runtime and Desired state using observation-only locks."""
        assert_current = partial(PosixPrivateDataReadCustody.assert_current, self)
        assert_current()
        registry = self.epoch_runtime.registry
        with registry.exclusive_runtime_quiescence(
            store_id=registry.store_id, read_only=True
        ) as quiescence:
            if quiescence.active_runtime_lease_ids:
                raise ValueError(
                    f"{self._private_data_label} private-data Product runtime is active"
                )
            assert_current()
            with self.gc_gate.read_guard():
                assert_current()
                self.desired_state.capture_read_only()
                try:
                    yield
                finally:
                    assert_current()

    def _read_desired_snapshot(self) -> PluginDesiredStateSnapshotV1:
        return self.desired_state.capture_read_only()[0]


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._private_data_custody"
)
