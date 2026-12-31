"""Windows private data operations with explicit confirmation and archive custody."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from functools import partial
from hashlib import sha256
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    Any,
    ClassVar,
    Generic,
    Protocol,
    TypeVar,
    cast,
)

from loushang.foundation.windows_private_acl import WindowsPrivateDirectoryAcl
from loushang.harness.package_product.private_data.custody import (
    PrivateDataInstallationRoots,
    WindowsPrivateDataTargetAccess,
    _DeletionEventT,
    _ExpiryReceiptT,
    _NativePrivateDataTransaction,
    _require_backup_expiry_acceptance,
    _RetainedArchiveReceiptT,
    _SdkResultT,
    _SessionLayoutT,
    _TargetT,
    _WindowsPrivateDataProduct,
)
from loushang.harness.package_product.private_data.topology import (
    BackupRetentionProjection,
    require_private_backup_installation_history,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._private_data_backup_windows import (
    WindowsPrivateArchiveIO,
)
from loushang.harness.plugin_management._private_data_deletion_windows import (
    WindowsPrivateDeletionTransaction,
    require_windows_private_data_removal,
)
from loushang.harness.plugin_management._private_data_expiry import (
    PrivateDataBackupExpiryEventWire,
    _ConfirmationT,
)
from loushang.harness.plugin_management._private_data_expiry_windows import (
    WindowsPrivateExpiryTransaction,
)
from loushang.harness.plugin_management._private_data_restore_windows import (
    WindowsPrivateRestoreEvidence,
    WindowsPrivateRestoreTransaction,
    _RestorePlan,
)
from loushang.harness.plugin_management.application import (
    PluginBackupRetentionSnapshotV1,
)
from loushang.harness.plugin_management.private_data_backup import (
    _ExpiryPlanT,
    _RestoreConfirmationT,
    _RestoreResultT,
)
from loushang.harness.plugin_management.private_data_confirmation import (
    WindowsPrivateDataConfirmationCustody,
)
from loushang.harness.plugin_management.private_data_deletion import (
    PluginPrivateDataDeletionConfirmationV1,
    PluginPrivateDataDeletionEventV1,
    PluginPrivateDataDeletionPlanV1,
    PluginPrivateDataDeletionReceiptV1,
    _DeletionHistoryView,
    read_windows_deletion_history,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1
from loushang.harness.sdk_surface import _restore_module_identities

if TYPE_CHECKING:
    from loushang.harness.plugin_management.ledger import (
        PluginDesiredStateLedger,
    )


class _WindowsProductPrivateData(Generic[_SessionLayoutT, _TargetT]):
    __slots__ = ()
    layout: _SessionLayoutT
    product: _WindowsPrivateDataProduct
    _targets: WindowsPrivateDataTargetAccess[_SessionLayoutT, _TargetT]

    @property
    def _desired_state(self) -> PluginDesiredStateLedger:
        return self.product.desired_state

    @property
    def _state_root(self) -> Path:
        return self.product.state_root

    def _root_for(self, key: PluginInstallationKeyV1) -> Path:
        return self._targets.roots.installation_root(self.layout, key)

    def _inspect_bound_root(
        self, key: PluginInstallationKeyV1, *, state_root: Path | None = None
    ) -> tuple[int, int] | None:
        return self._targets.inspect_root(
            self.layout, key, state_root=self._state_root if state_root is None else state_root
        )


class WindowsProductDeletionConfirmation(
    _WindowsProductPrivateData[_SessionLayoutT, _TargetT],
    WindowsPrivateDataConfirmationCustody,
):
    """Bind deletion planning, confirmation receipts and execution to one Product."""

    __slots__ = ()
    product: WindowsLocalWheelProductSessionOwner
    _confirmation_domain: ClassVar[bytes]

    state_root = _WindowsProductPrivateData._state_root
    root_for = _WindowsProductPrivateData._root_for
    inspect_bound_root = _WindowsProductPrivateData._inspect_bound_root

    def __post_init__(self) -> None:
        self._targets.require_bound(self.layout, self.product, require_state_for="confirmation")

    @property
    def package_root(self) -> Path:
        return self.layout.package_root

    def require_removed(self, key: PluginInstallationKeyV1) -> None:
        require_windows_private_data_removal(
            self._desired_state.snapshot(), key,
            error=f"{self._confirmation_label} deletion requires Product removal",
        )

    def plan_for(self, key: PluginInstallationKeyV1) -> PluginPrivateDataDeletionPlanV1:
        """Observe the exact current target without creating acceptance."""
        return self._plan_for(key)

    def _plan_for(self, key: PluginInstallationKeyV1) -> PluginPrivateDataDeletionPlanV1:
        self._require_key(key)
        target = self._targets.preview(self.layout, self.product, key)
        return PluginPrivateDataDeletionPlanV1(key, self._confirmation_owner_id, target.target_id)

    def _require_key(self, key: PluginInstallationKeyV1) -> None:
        self._targets.roots.require_key(
            self.layout, key, changed=f"{self._confirmation_label} confirmation Installation is foreign"
        )

    def _hold_current_target(self, plan: PluginPrivateDataDeletionPlanV1) -> AbstractContextManager[None]:
        return self._targets.hold_confirmation_target(self.layout, self.product, plan)

    def _confirmation_descriptor(self, *, read_only: bool) -> AbstractContextManager[object]:
        if read_only:
            return windows_private_data_read_descriptor(self.product)
        return self.product.epoch_runtime.borrow_product_state_root_descriptor()

    def _record_path(self, confirmation: PluginPrivateDataDeletionConfirmationV1) -> Path:
        digest = sha256(self._confirmation_domain + confirmation.confirmation_id.encode("utf-8")).hexdigest()
        return self._state_root / f"private-data-confirmation-{digest}.json"


_RestorePlanT = TypeVar("_RestorePlanT", bound=_RestorePlan)


_ArchiveTransactionT = TypeVar("_ArchiveTransactionT", covariant=True)


class _WindowsMutationJournal(Protocol[_ArchiveTransactionT]):
    def transaction(self) -> AbstractContextManager[_ArchiveTransactionT]: ...


class _WindowsProductMutation(Generic[_SessionLayoutT, _ArchiveTransactionT]):
    __slots__ = ()
    layout: _SessionLayoutT
    product: WindowsLocalWheelProductSessionOwner
    _journal_type: Callable[
        [_SessionLayoutT, WindowsLocalWheelProductSessionOwner],
        _WindowsMutationJournal[_ArchiveTransactionT],
    ]

    def __post_init__(self) -> None:
        self._journal_type(self.layout, self.product)

    @property
    def _journal(self) -> _WindowsMutationJournal[_ArchiveTransactionT]:
        return self._journal_type(self.layout, self.product)

    def _transaction(self) -> AbstractContextManager[_ArchiveTransactionT]:
        return self._journal.transaction()


class WindowsProductDeletionOwner(
    _WindowsProductMutation[_SessionLayoutT, WindowsPrivateDeletionTransaction[_TargetT, _DeletionEventT]],
    Generic[_SessionLayoutT, _TargetT, _DeletionEventT],
):
    """Use the bound native journal for deletion and exact receipt replay."""

    __slots__ = ()
    _roots: PrivateDataInstallationRoots[_SessionLayoutT]
    _transaction_type: type[WindowsPrivateDeletionTransaction[_TargetT, _DeletionEventT]]
    _confirmation_type: Callable[
        [_SessionLayoutT, WindowsLocalWheelProductSessionOwner],
        WindowsProductDeletionConfirmation[_SessionLayoutT, _TargetT],
    ]

    def plan_for(self, key: PluginInstallationKeyV1) -> PluginPrivateDataDeletionPlanV1:
        return self._confirmations().plan_for(key)

    def receipt_for(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> PluginPrivateDataDeletionReceiptV1 | None:
        return self._transaction_type.read_confirmed_receipt(
            plan, confirmation, root_for=partial(self._roots.installation_root, self.layout),
            transaction=self._transaction,
        )

    def delete_confirmed(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> PluginPrivateDataDeletionReceiptV1:
        return self._transaction_type.delete_confirmed(
            plan, confirmation, root_for=partial(self._roots.installation_root, self.layout),
            require_confirmation_owner=self._confirmations,
            transaction=self._transaction,
        )

    def _confirmations(self) -> WindowsProductDeletionConfirmation[_SessionLayoutT, _TargetT]:
        return self._confirmation_type(self.layout, self.product)


class WindowsProductArchive(_WindowsProductPrivateData[_SessionLayoutT, _TargetT]):
    """Resolve a retained archive against the original Product layout."""

    __slots__ = ()

    def _archive_parent_for(self, layout: _SessionLayoutT, key: PluginInstallationKeyV1) -> Path:
        return self._targets.roots.backup_parent(layout, key)

    def _backup_parent(self, key: PluginInstallationKeyV1) -> Path:
        return self._archive_parent_for(self.layout, key)


class WindowsProductBackup(
    WindowsProductArchive[_SessionLayoutT, _TargetT],
    Generic[_SessionLayoutT, _TargetT, _RetainedArchiveReceiptT],
):
    """Retain and verify an archive under the bound Installation's offline scope."""

    __slots__ = ()
    product: WindowsLocalWheelProductSessionOwner
    _archive_io: WindowsPrivateArchiveIO[_TargetT, _RetainedArchiveReceiptT]
    _require_writer: Callable[[WindowsLocalWheelProductSessionOwner], None]
    _retention: BackupRetentionProjection
    _expiry_history: Callable[
        [Path, int], tuple[tuple[PrivateDataBackupExpiryEventWire, ...], int | None],
    ]

    def __post_init__(self) -> None:
        self._require_writer(self.product)
        self._targets.require_bound(self.layout, self.product)

    def snapshot(self) -> PluginBackupRetentionSnapshotV1:
        """Project archive bytes and receipt-backed expiry under the Product gate."""
        return self._retention.read_windows(
            self.product, self.layout, installation_key=self._targets.roots.installation_key,
            parent_for=self._backup_parent, archive=self._archive_io,
            read_expiry=self._expiry_history, label=self._targets.label,
        )

    def retain(self, key: PluginInstallationKeyV1) -> _RetainedArchiveReceiptT:
        targets = self._targets
        offline = targets.hold_read(self.layout, self.product)
        source_root = self._root_for(key)
        state_root = targets.roots.windows_state_root(self.layout)
        with offline:
            require_private_backup_installation_history(self.product, key, label=targets.roots.label)
            return self._archive_io.retain(
                source_root,
                key,
                observe_source=partial(targets.inspect_root, self.layout, key, state_root=state_root),
                parent_for=partial(self._backup_parent, key),
                package_root=self.layout.package_root,
            )

    def verify(self, key: PluginInstallationKeyV1, backup_id_value: str) -> _RetainedArchiveReceiptT:
        targets = self._targets
        offline = targets.hold_read(self.layout, self.product)
        self._root_for(key)
        label = targets.roots.label
        if not _is_backup_id(backup_id_value):
            raise ValueError(f"{label} backup ID is invalid")
        with offline, WindowsPrivateDirectoryAcl() as acl:
            require_private_backup_installation_history(self.product, key, label=label)
            return self._archive_io.verify_retained(self._backup_parent(key), backup_id_value, key, acl)


_BorrowedRestoreT = TypeVar("_BorrowedRestoreT")
_RestorePlanContra = TypeVar("_RestorePlanContra", bound=_RestorePlan, contravariant=True)
_RestoreConfirmationCo = TypeVar("_RestoreConfirmationCo", covariant=True)


class _WindowsRestoreConfirmationReader(Protocol[_RestorePlanContra, _RestoreConfirmationCo]):
    def verify_confirmation(
        self, plan: _RestorePlanContra, confirmation_id: str
    ) -> _RestoreConfirmationCo: ...


class WindowsProductRestoreOwner(
    _WindowsProductMutation[
        _SessionLayoutT, WindowsPrivateRestoreTransaction[_RestorePlanT, Any, _RestoreConfirmationT, Any, Any]
    ],
    Generic[_SessionLayoutT, _RestorePlanT, _RestoreConfirmationT, _RestoreResultT],
):
    """Use one Installation binding for native restore and confirmation."""

    __slots__ = ()
    _bind_product: Callable[[_SessionLayoutT, WindowsLocalWheelProductSessionOwner], None]
    _root_for: Callable[[_SessionLayoutT, PluginInstallationKeyV1], Path]
    _plan_type: type[_RestorePlanT]
    _transaction_type: type[WindowsPrivateRestoreTransaction[_RestorePlanT, Any, _RestoreConfirmationT, Any, Any]]
    _result_factory: Callable[[str, str, str], _RestoreResultT]
    _preview_type: Callable[
        [_SessionLayoutT, WindowsLocalWheelProductSessionOwner],
        _WindowsRestoreConfirmationReader[_RestorePlanT, _RestoreConfirmationT],
    ]

    def __post_init__(self) -> None:
        self._bind_product(self.layout, self.product)

    def restore(self, plan: _RestorePlanT) -> _RestoreResultT:
        """Copy a verified archive and atomically publish an absent root."""
        if not isinstance(plan, self._plan_type):
            raise ValueError(f"{self._transaction_type._label} restore plan is invalid")
        self._root_for(self.layout, plan.installation_key)
        with self._transaction() as active:
            disposition, restore_id = active.execute_restore(plan)
            return self._result_factory(plan.backup_id, disposition, restore_id)

    def confirm(self, plan: _RestorePlanT) -> _RestoreConfirmationT:
        """Explicitly attest to current restored bytes after completion."""
        with self._transaction() as active:
            return active.confirm_restore(plan)

    def verify_confirmation(self, plan: _RestorePlanT, confirmation_id: str) -> _RestoreConfirmationT:
        return self._preview_type(self.layout, self.product).verify_confirmation(plan, confirmation_id)


class WindowsBorrowedArchiveExpiryJournal(Generic[_SessionLayoutT, _BorrowedRestoreT, _ArchiveTransactionT]):
    """Retain the original restore fence and state descriptor through expiry."""

    __slots__ = ()
    layout: _SessionLayoutT
    product: WindowsLocalWheelProductSessionOwner
    _bind_product: Callable[[_SessionLayoutT, WindowsLocalWheelProductSessionOwner], None]
    _restore_journal: Callable[
        [_SessionLayoutT, WindowsLocalWheelProductSessionOwner],
        _WindowsMutationJournal[_BorrowedRestoreT],
    ]
    _create_expiry: Callable[
        [_SessionLayoutT, WindowsLocalWheelProductSessionOwner, _BorrowedRestoreT],
        _ArchiveTransactionT,
    ]

    def __post_init__(self) -> None:
        self._bind_product(self.layout, self.product)

    @contextmanager
    def transaction(self) -> Iterator[_ArchiveTransactionT]:
        journal = self._restore_journal(self.layout, self.product)
        with journal.transaction() as restore:
            yield self._create_expiry(self.layout, self.product, restore)


class WindowsProductBackupExpiryOwner(
    _WindowsProductMutation[
        _SessionLayoutT, WindowsPrivateExpiryTransaction[_ExpiryPlanT, _ConfirmationT, Any, Any, Any, Any]
    ],
    Generic[_SessionLayoutT, _ExpiryPlanT, _ConfirmationT, _ExpiryReceiptT],
):
    """Open a borrowed native transaction for exact expiry and recovery."""

    __slots__ = ()
    _transaction_type: type[WindowsPrivateExpiryTransaction[_ExpiryPlanT, _ConfirmationT, Any, Any, Any, Any]]

    def confirm(self, plan: _ExpiryPlanT, *, actor_id: str, policy_revision: str) -> _ConfirmationT:
        with self._transaction() as active:
            return active.confirm(plan, actor_id=actor_id, policy_revision=policy_revision)

    def expire(self, plan: _ExpiryPlanT, confirmation: _ConfirmationT) -> _ExpiryReceiptT:
        transaction_type = self._transaction_type
        _require_backup_expiry_acceptance(
            plan, confirmation, plan_type=transaction_type._plan_type,
            confirmation_type=transaction_type._confirmation_type, label=transaction_type._label,
        )
        with self._transaction() as active:
            return cast("_ExpiryReceiptT", active.execute_expiry(plan, confirmation))


def _is_backup_id(value: str) -> bool:
    return len(value) == 64 and all(character in "0123456789abcdef" for character in value)


class WindowsProductRestoreEvidence(
    WindowsProductArchive[_SessionLayoutT, _TargetT],
    WindowsPrivateRestoreEvidence[_RestorePlanT, _TargetT],
    Generic[_SessionLayoutT, _RestorePlanT, _TargetT],
):
    """Use one bound Product for archive, deletion and Installation evidence."""

    __slots__ = ()
    _restore_archive_io: WindowsPrivateArchiveIO[_TargetT, Any]
    _deletion_journal: Callable[
        [Path, int], _DeletionHistoryView[PluginPrivateDataDeletionEventV1[_TargetT]]
    ]

    def _read_deletions(
        self, fd: int, *, state_root: Path | None = None
    ) -> tuple[PluginPrivateDataDeletionEventV1[_TargetT], ...]:
        return read_windows_deletion_history(
            self._deletion_journal, self._state_root if state_root is None else state_root, fd
        )

    def _capture_root(self, root: Path, *, expected_root: tuple[int, int]) -> _TargetT:
        return self._targets.capture(root, expected_root=expected_root)

    def _root_generation_paths(
        self, key: PluginInstallationKeyV1, *, state_root: Path
    ) -> tuple[Path, Path]:
        roots = self._targets.roots
        root = roots.require_windows_state_root(
            self.layout, key, state_root, changed=f"{roots.label} restore Product state root changed"
        )
        return root, self.layout.package_root

    @property
    def _read_state_root(self) -> Path:
        return self.product.epoch_runtime.control_root / "product-state"

    def _preview_installation(self, key: PluginInstallationKeyV1, backup_id: str) -> _RestorePlanT:
        root = self._root_for(key)
        if not _is_backup_id(backup_id):
            raise ValueError(f"{self._label} restore backup ID is invalid")
        with self._targets.hold_read(self.layout, self.product, read_only=True):
            return self._preview_restore(
                root,
                key,
                backup_id,
                borrow_state=self.product.epoch_runtime.borrow_existing_product_state_root_descriptor,
                state_root=self._read_state_root,
            )


_RestoreHistoryT = TypeVar("_RestoreHistoryT", bound=_NativePrivateDataTransaction)


class WindowsProductRestoreHistoryPreview(Generic[_SessionLayoutT, _TargetT, _RestoreHistoryT]):
    """Validate a read Product and borrow its existing restore history for queries."""

    __slots__ = ()
    layout: _SessionLayoutT
    product: _WindowsPrivateDataProduct
    _targets: WindowsPrivateDataTargetAccess[_SessionLayoutT, _TargetT]
    _restore_history_reader: Callable[[_SessionLayoutT, _WindowsPrivateDataProduct, int], _RestoreHistoryT]

    def __post_init__(self) -> None:
        self._targets.require_bound(self.layout, self.product, read_only=True)

    def _read_restore_history(self, read: Callable[[_RestoreHistoryT], _SdkResultT]) -> _SdkResultT:
        return self._targets.read_history(
            self.layout, self.product, create=self._restore_history_reader, read=read,
        )


@contextmanager
def windows_private_data_read_descriptor(
    product: WindowsLocalWheelProductSessionOwner,
) -> Iterator[None]:
    """Pin existing state for one exact read and recheck Product authority."""
    product.assert_private_data_read_authority_current()
    with product.epoch_runtime.borrow_existing_product_state_root_descriptor():
        yield
    product.assert_private_data_read_authority_current()


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._private_data_custody"
)
