"""Keep private-data operations inside their existing Product fences."""

from __future__ import annotations

import os
import sys
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, closing, contextmanager
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    Any,
    ClassVar,
    Concatenate,
    Generic,
    ParamSpec,
    Protocol,
    Self,
    TypeVar,
    cast,
)

from loushang.foundation.windows_private_acl import WindowsPrivateDirectoryAcl
from loushang.harness.plugin_management._installation_root_windows import (
    _RootDeletionTarget,
    _WindowsInstallationRootLineage,
    read_windows_private_target,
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
    PrivateDataExpiryJournal,
    _ConfirmationT,
    expiry_acceptance_matches,
)
from loushang.harness.plugin_management._private_data_expiry_windows import (
    WindowsPrivateExpiryTransaction,
)
from loushang.harness.plugin_management._private_data_records import (
    PrivateDataMemberV1,
    PrivateDataRestorePlanWire,
    _valid_digest,
)
from loushang.harness.plugin_management._private_data_restore_windows import (
    WindowsPrivateRestoreEvidence,
    WindowsPrivateRestoreTransaction,
    _RestorePlan,
)
from loushang.harness.plugin_management.application import (
    PluginBackupRetentionRecordV1,
    PluginBackupRetentionSnapshotV1,
)
from loushang.harness.plugin_management.private_data_backup import (
    PosixPrivateDataRestore,
    PrivateArchiveCodec,
    PrivateDataBackupReceiptWire,
    PrivateTreePreparePort,
    R,
    S,
    _ExpiryPlanT,
    _RestoreConfirmationT,
    _RestoreDeletionHistory,
    _RestoreEventT,
    _RestoreResultT,
    _RestoreSourceT,
    execute_posix_expiry,
    preview_posix_backup_expiry,
    retain_private_archive,
    verify_retained_private_archive,
)
from loushang.harness.plugin_management.private_data_backup import (
    _EventT as _ExpiryEventT,
)
from loushang.harness.plugin_management.private_data_confirmation import (
    PRIVATE_DATA_CONFIRMATION_JOURNAL_NAME,
    PluginPrivateDataConfirmationJournal,
    PluginPrivateDataConfirmationRecordV1,
    WindowsPrivateDataConfirmationCustody,
)
from loushang.harness.plugin_management.private_data_deletion import (
    PluginPrivateDataDeletionConfirmationV1,
    PluginPrivateDataDeletionEventV1,
    PluginPrivateDataDeletionPlanV1,
    PluginPrivateDataDeletionReceiptV1,
    PrivateDataDeletionTarget,
    _DeletionHistoryView,
    read_windows_deletion_history,
    require_confirmed_deletion_command,
)
from loushang.harness.plugin_management.private_data_deletion_journal import (
    PRIVATE_DATA_DELETION_JOURNAL_NAME,
    PosixProductDeletionJournal,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1
from loushang.harness.resources.packages._private_tree_posix import (
    MetadataIdentity,
    PrivatePosixTreeIO,
    capture_private_tree,
)
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    canonical_json_bytes,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    PackageProductLocalWheelPolicy,
)
from loushang.harness.resources.packages.product_windows_epoch_guard import (
    PackageProductWindowsFencedRuntimeOwner,
    inspect_windows_product_private_directory_identity,
)
from loushang.harness.workspace.paths import (
    _BoundWorkspaceProductDirectory,
    assert_workspace_directory_identity,
    is_workspace_directory_identity,
)

from ._application_runtime import (
    FencedOrdinaryProductApplication,
    FencedProductSourceCatalogs,
    _SourceLayoutT,
    bind_read_only_product_management,
    private_product_state_identity,
)
from ._application_runtime import (
    hold_fenced_application_product as hold_private_data_product,
)
from ._backup_topology import (
    BackupRetentionProjection,
    ProductBackupTopology,
    require_private_backup_installation_history,
)
from ._legacy_runtime import (
    LegacyProductEpochLayout,
    matches_epoch_layout,
    open_read_only_fenced_product,
    windows_fenced_runtime_quiescence,
)
from .product_local_wheel_runtime import (
    PackageProductSelectedPluginManifestV1,
    PosixLocalWheelProductSessionOwner,
    WindowsLocalWheelProductSessionOwner,
    _windows_workspace_identities,
    assert_windows_private_data_read_authority,
    bind_read_only_product_desired_state,
    hold_offline_product_gc_guard,
)
from .product_runtime import PackageProductRuntimeBindingV1

if TYPE_CHECKING:
    from loushang.harness.plugin_management.ledger import (
        PluginDesiredStateLedger,
        PluginDesiredStateSnapshotV1,
    )
    from loushang.harness.plugin_management.package_gc_reservation import (
        PluginPackageGcReservationJournal,
    )
    from loushang.harness.plugin_management.private_data_restore_journal import (
        PrivateDataRestoreConfirmationJournal,
        PrivateDataRestoreJournal,
    )


hold_posix_private_data_product = partial(
    hold_private_data_product,
    product_type=PosixLocalWheelProductSessionOwner,
    epoch_type=PackageProductPosixFencedRuntimeOwner,
)
hold_windows_private_data_product = partial(
    hold_private_data_product,
    product_type=WindowsLocalWheelProductSessionOwner,
    epoch_type=PackageProductWindowsFencedRuntimeOwner,
)


class _NativePrivateDataTransaction(Protocol):
    def _close(self) -> None: ...


TransactionT = TypeVar("TransactionT", bound=_NativePrivateDataTransaction, covariant=True)


@contextmanager
def windows_private_data_read_fence(
    product: _WindowsPrivateDataProduct, *, label: str, read_only: bool = False
) -> Iterator[None]:
    """Observe the native Product through its existing non-repairing GC gate."""
    with windows_fenced_runtime_quiescence(
        product.epoch_runtime,
        active_message=f"{label} private-data Product runtime is active",
        read_only=read_only,
    ):
        product.assert_private_data_read_authority_current()
        with product.gc_gate.read_guard():
            if isinstance(product, WindowsPrivateDataReadProduct):
                product.require_management_settled()
            yield
        product.assert_private_data_read_authority_current()


class _PrivateSessionLayout(Protocol):
    @property
    def scope_id(self) -> str: ...

    @property
    def package_root(self) -> Path: ...

    @property
    def private_data_base(self) -> Path: ...


_SessionLayoutT = TypeVar("_SessionLayoutT", bound=_PrivateSessionLayout)
_PosixPlanT = TypeVar("_PosixPlanT", bound=PrivateDataRestorePlanWire)
_PrivateMemberT = TypeVar("_PrivateMemberT", bound=PrivateDataMemberV1)
_TargetSnapshotT = TypeVar("_TargetSnapshotT")


def capture_posix_private_target(
    root: Path, *, private_base: Path, label: str, max_entries: int,
    max_file_bytes: int, max_total_bytes: int, member_type: type[_PrivateMemberT],
    project: Callable[[Path, MetadataIdentity | None, tuple[_PrivateMemberT, ...]], _TargetSnapshotT],
) -> _TargetSnapshotT:
    """Project a bounded native observation into the Product's record types."""
    identity, members = capture_private_tree(
        root, private_base=private_base, label=label, max_entries=max_entries,
        max_file_bytes=max_file_bytes, max_total_bytes=max_total_bytes,
    )
    return project(root, identity, tuple(
        member_type(item.relative_path, item.kind, item.identity, item.content_sha256)
        for item in members
    ))



class _PosixDeletionPreview(Protocol):
    def preview_target(
        self, key: PluginInstallationKeyV1, root: Path, *, private_base: Path
    ) -> PluginPrivateDataDeletionPlanV1: ...


@dataclass(frozen=True, slots=True)
class PrivateDataInstallationRoots(Generic[_SessionLayoutT]):
    """Bind private paths, Session storage and archive access to an Installation."""

    layout_type: type[_SessionLayoutT]
    product_id: str
    plugin_id: str
    label: str
    epoch_for: Callable[[_SessionLayoutT], LegacyProductEpochLayout]
    layout_for_workspace: Callable[[Path], _SessionLayoutT]
    windows_lineage: Callable[[], _WindowsInstallationRootLineage]
    installation_domain: bytes
    session_domain: bytes

    def installation_key(self, scope_id: str) -> PluginInstallationKeyV1:
        return PluginInstallationKeyV1.workspace(self.product_id, scope_id, self.plugin_id)

    def require_key(
        self, layout: _SessionLayoutT, key: PluginInstallationKeyV1, *, changed: str
    ) -> None:
        if (
            not isinstance(key, PluginInstallationKeyV1)
            or key.product_id != self.product_id
            or key.installation_scope != "workspace"
            or key.scope_id != layout.scope_id
            or key.plugin_id != self.plugin_id
        ):
            raise ValueError(changed)

    def installation_root(self, layout: _SessionLayoutT, key: PluginInstallationKeyV1) -> Path:
        changed = f"{self.label} private-data Installation key changed"
        if not isinstance(layout, self.layout_type):
            raise ValueError(changed)
        self.require_key(layout, key, changed=changed)
        installation_id = sha256(
            self.installation_domain + canonical_json_bytes(key.to_dict())
        ).hexdigest()
        return layout.package_root / "installation-private-data" / installation_id

    def session_root(
        self, layout: _SessionLayoutT, key: PluginInstallationKeyV1, *, session_id: str
    ) -> Path:
        if not isinstance(session_id, str) or not session_id:
            raise ValueError(f"{self.label} private-data Session identity is invalid")
        digest = sha256(self.session_domain + session_id.encode("utf-8")).hexdigest()
        return self.installation_root(layout, key) / "sessions" / digest

    def require_posix_product(
        self, layout: _SessionLayoutT, product: PosixLocalWheelProductSessionOwner
    ) -> None:
        if (
            not isinstance(layout, self.layout_type)
            or not isinstance(product, PosixLocalWheelProductSessionOwner)
            or product.policy.product_id != self.product_id
            or layout != self.layout_for_workspace(product.workspace)
            or product.policy.project_scope_id != layout.scope_id
            or product.epoch_runtime.registry.store_id != self.epoch_for(layout).store_id
        ):
            raise ValueError(f"{self.label} private-data Product owner is not bound")

    def hold_posix_product(
        self, layout: _SessionLayoutT, product: PosixLocalWheelProductSessionOwner
    ) -> AbstractContextManager[None]:
        self.require_posix_product(layout, product)
        return self.hold_bound_posix_product(product)

    def hold_bound_posix_product(
        self, product: PosixLocalWheelProductSessionOwner
    ) -> AbstractContextManager[None]:
        return hold_offline_product_gc_guard(
            product,
            active_error=partial(
                ValueError, f"{self.label} private-data Product runtime is active"
            ),
            require_write=False,
        )

    def backup_parent(self, layout: _SessionLayoutT, key: PluginInstallationKeyV1) -> Path:
        installation_id = self.installation_root(layout, key).name
        return layout.package_root / "installation-backups" / installation_id

    def open_posix_restore_archive(
        self,
        layout: _SessionLayoutT,
        state_root: Path,
        desired_snapshot: Callable[[], PluginDesiredStateSnapshotV1],
        *,
        io: PrivatePosixTreeIO,
        codec: PrivateArchiveCodec[_RestoreSourceT, R],
        capture_target: Callable[..., _RestoreSourceT],
        stage_prefix: str,
        stage_suffix: str,
        deletion_journal: Callable[[Path], _RestoreDeletionHistory],
        restore_journal: Callable[[Path], PrivateDataRestoreJournal[_RestoreEventT]],
        confirmation_journal: Callable[[Path], PrivateDataRestoreConfirmationJournal[_RestoreConfirmationT]],
        create_confirmation: Callable[..., _RestoreConfirmationT],
        identity_for: Callable[[PluginInstallationKeyV1, str, str], str],
    ) -> PosixPrivateDataRestore[_RestoreSourceT, R, _RestoreEventT, _RestoreConfirmationT]:
        """Bind restore, read-only preview and expiry to the same Installation state."""
        private_base = layout.private_data_base
        return PosixPrivateDataRestore(
            private_base=private_base, io=io, codec=codec,
            backup_parent=partial(self.backup_parent, layout),
            capture_target=partial(capture_target, private_base=private_base),
            stage_prefix=stage_prefix, stage_suffix=stage_suffix,
            desired_snapshot=desired_snapshot,
            deletion_journal=partial(deletion_journal, state_root),
            restore_journal=partial(restore_journal, state_root),
            confirmation_journal=partial(confirmation_journal, state_root),
            create_confirmation=create_confirmation, identity_for=identity_for,
            resolve_target=partial(self.installation_root, layout),
        )

    @contextmanager
    def hold_posix_target(
        self, layout: _SessionLayoutT, key: PluginInstallationKeyV1,
        offline: Callable[[], AbstractContextManager[None]],
    ) -> Iterator[Path]:
        """Resolve the Installation before acquiring its existing Product fence."""
        root = self.installation_root(layout, key)
        with offline():
            yield root

    def preview_posix_deletion(
        self, layout: _SessionLayoutT, key: PluginInstallationKeyV1, *,
        offline: Callable[[], AbstractContextManager[None]],
        journal: Callable[[], _PosixDeletionPreview],
    ) -> PluginPrivateDataDeletionPlanV1:
        with self.hold_posix_target(layout, key, offline) as root:
            return journal().preview_target(key, root, private_base=layout.private_data_base)

    def posix_restore_target(
        self, layout: _SessionLayoutT, key: PluginInstallationKeyV1, backup_id: str,
    ) -> Path:
        """Resolve the Installation and admit the requested archive in order."""
        target = self.installation_root(layout, key)
        if not _valid_digest(backup_id):
            raise ValueError(f"{self.label} restore backup ID is invalid")
        return target

    def preview_posix_restore(
        self, layout: _SessionLayoutT, key: PluginInstallationKeyV1, backup_id: str,
        *, offline: Callable[[], AbstractContextManager[None]],
        archive: Callable[[], PosixPrivateDataRestore[_RestoreSourceT, R, _RestoreEventT, _RestoreConfirmationT]],
        create_plan: type[_PosixPlanT],
    ) -> _PosixPlanT:
        target = self.posix_restore_target(layout, key, backup_id)
        with offline():
            return archive().preview(target, backup_id, key, create_plan=create_plan)

    def verify_posix_backup(
        self, layout: _SessionLayoutT, key: PluginInstallationKeyV1, backup_id: str,
        *, offline: Callable[[], AbstractContextManager[None]], io: PrivatePosixTreeIO,
        codec: PrivateArchiveCodec[S, R], validate_installation_first: bool = False,
    ) -> R:
        # Read-only inspection checks the Installation before the backup ID.
        parent = self.backup_parent(layout, key) if validate_installation_first else None
        if not _valid_digest(backup_id):
            raise ValueError(f"{self.label} backup ID is invalid")
        if parent is None:
            parent = self.backup_parent(layout, key)
        with offline():
            return verify_retained_private_archive(
                layout.private_data_base, parent, backup_id, key, io=io, codec=codec,
                installation_error=f"{self.label} backup Installation changed",
            )

    def windows_state_root(self, layout: _SessionLayoutT) -> Path:
        return self.epoch_for(layout).control_root / "product-state"

    def require_windows_state_root(
        self, layout: _SessionLayoutT, key: PluginInstallationKeyV1, state_root: Path,
        *, changed: str,
    ) -> Path:
        root = self.installation_root(layout, key)
        if state_root != self.windows_state_root(layout):
            raise ValueError(changed)
        return root

    def inspect_windows_installation_root(
        self, layout: _SessionLayoutT, key: PluginInstallationKeyV1, *, state_root: Path
    ) -> tuple[int, int] | None:
        root = self.require_windows_state_root(
            layout, key, state_root,
            changed=f"{self.label} private-data Product state root changed",
        )
        return self.windows_lineage().inspect(
            key, root, state_root=state_root, package_root=layout.package_root
        )

    def prepare_session(
        self,
        layout: _SessionLayoutT,
        runtime: PackageProductRuntimeBindingV1,
        *,
        session_id: str,
        prepare_posix_tree: Callable[..., None],
    ) -> Path:
        if (
            not isinstance(layout, self.layout_type)
            or not isinstance(runtime, PackageProductRuntimeBindingV1)
            or runtime.product_id != self.product_id
            or runtime.session_id != session_id
            or not isinstance(session_id, str)
            or not session_id
        ):
            raise ValueError(f"{self.label} private-data Product session changed")
        key = self.installation_key(layout.scope_id)
        selected = runtime.capture_plugin_desired_selection_for(self.plugin_id)
        if selected.installation_key != key or selected.desired_state != "installed_enabled":
            raise ValueError(f"{self.label} private-data Installation is not selected")

        def capture() -> PackageProductSelectedPluginManifestV1:
            return runtime.capture_selected_plugin_manifest_for(
                self.plugin_id, max_files=64, max_total_bytes=1024 * 1024
            )

        manifest = capture().snapshot
        source = Path(manifest.package_revision.package_source_identity)
        epoch = self.epoch_for(layout)
        if manifest.installation_key != key or source.parent != epoch.control_root / "product-sources":
            raise ValueError(f"{self.label} private-data Product authority changed")
        root = self.session_root(layout, key, session_id=session_id)
        if os.name == "nt":
            self.windows_lineage().prepare_child(
                key, self.installation_root(layout, key), root,
                state_root=epoch.control_root / "product-state", package_root=layout.package_root,
            )
            capture()
        else:
            prepare_posix_tree(root, private_base=layout.private_data_base, label="data")
        return root


_TargetT = TypeVar("_TargetT", bound=_RootDeletionTarget)


@dataclass(frozen=True, slots=True)
class WindowsPrivateDataReadProduct:
    """An existing Windows Product's private-data evidence without Session authority."""

    epoch_runtime: PackageProductWindowsFencedRuntimeOwner
    policy: PackageProductLocalWheelPolicy
    state_root: Path
    state_identity: tuple[int, int]
    gc_gate: PluginPackageGcReservationJournal
    desired_state: PluginDesiredStateLedger
    workspace: Path
    workspace_identities: tuple[tuple[int, int], ...]

    def require_management_settled(self) -> None:
        management = bind_read_only_product_management(self.state_root, self.desired_state)
        if any(event.status != "terminal" for event in management.operations()):
            raise ValueError("Windows Package Product management needs recovery")

    def assert_private_data_read_authority_current(self) -> None:
        assert_windows_private_data_read_authority(
            self.epoch_runtime, self.workspace, self.workspace_identities,
            state_root=self.state_root, state_identity=self.state_identity,
        )


_WindowsPrivateDataProduct = WindowsLocalWheelProductSessionOwner | WindowsPrivateDataReadProduct


@contextmanager
def hold_windows_private_data_read_product(
    layout: _SourceLayoutT,
    *,
    workspace: Path,
    workspace_scope: Callable[[Path], str],
    source_catalogs: FencedProductSourceCatalogs[_SourceLayoutT, Any, Any],
    topology: ProductBackupTopology,
    check_completed: Callable[[], None] | None = None,
) -> Iterator[WindowsPrivateDataReadProduct]:
    """Reopen the same Product and source policy using existing, non-repairing authorities."""
    if workspace_scope(layout.historical_origin or workspace) != layout.scope_id:
        raise ValueError(f"{topology.product_label} Product workspace scope changed")
    epoch = source_catalogs.resolve_epoch(layout)
    with (
        closing(PackageProductWindowsFencedRuntimeOwner.open(
            **epoch.fenced_runtime_open_kwargs(), read_only=True,
        )) as runtime,
        runtime.borrow_existing_product_state_root_descriptor(),
    ):
        workspace_identities = _windows_workspace_identities(workspace)
        state_root = runtime.control_root / "product-state"
        state_identity = inspect_windows_product_private_directory_identity(state_root)
        binding = bind_read_only_product_desired_state(state_root)
        with binding.gc_reservations.read_guard():
            topology.read(
                state_root=state_root, scope_id=layout.scope_id, epoch_runtime=runtime,
                create_if_new=False, read_only=True,
            )
        _, policy, _ = source_catalogs.compose_policy(
            runtime, layout, scope_id=layout.scope_id, include_capabilities=True,
            include_worker_candidates=False, state_root=state_root, read_only=True,
        )
        product = WindowsPrivateDataReadProduct(
            runtime, policy, state_root, state_identity,
            binding.gc_reservations, binding.desired, workspace, workspace_identities,
        )
        product.assert_private_data_read_authority_current()
        yield product
        if check_completed is not None:
            check_completed()
        product.assert_private_data_read_authority_current()


def require_private_data_sdk_route(
    *, assert_workspace: Callable[[], None], available: Callable[[], bool], unavailable: str,
) -> None:
    assert_workspace()
    if not available():
        raise ValueError(unavailable)


@dataclass(frozen=True, slots=True)
class WindowsPrivateDataTargetAccess(Generic[_SessionLayoutT, _TargetT]):
    """Admit one native Product and observe only its bound Installation data."""

    roots: PrivateDataInstallationRoots[_SessionLayoutT]
    label: str
    inspect_root: Callable[..., tuple[int, int] | None]
    capture: Callable[..., _TargetT]
    absent: Callable[[Path], _TargetT]

    def require_bound(
        self,
        layout: _SessionLayoutT,
        product: _WindowsPrivateDataProduct,
        *,
        require_state_for: str | None = None,
        read_only: bool = False,
    ) -> None:
        unbound = f"{self.label} private-data Product owner is not bound"
        if not isinstance(layout, self.roots.layout_type) or not isinstance(
            product, (WindowsLocalWheelProductSessionOwner, WindowsPrivateDataReadProduct)
            if read_only else WindowsLocalWheelProductSessionOwner
        ):
            raise ValueError(unbound)
        epoch = self.roots.epoch_for(layout)
        if (
            product.policy.product_id != self.roots.product_id
            or product.policy.project_scope_id != layout.scope_id
            or not matches_epoch_layout(product.epoch_runtime, epoch)
            or product.epoch_runtime.selected_store_root(read_only=read_only).parent != epoch.epochs_root
        ):
            raise ValueError(unbound)
        if require_state_for is not None and product.state_root != epoch.control_root / "product-state":
            raise ValueError(f"{self.label} {require_state_for} Product state changed")

    def hold_read(
        self, layout: _SessionLayoutT, product: _WindowsPrivateDataProduct,
        *, read_only: bool = False,
    ) -> AbstractContextManager[None]:
        """Require the bound Product before entering its native read fence."""
        self.require_bound(layout, product, read_only=read_only)
        return windows_private_data_read_fence(product, label=self.label, read_only=read_only)

    def read_history(
        self,
        layout: _SessionLayoutT,
        product: _WindowsPrivateDataProduct,
        *,
        create: Callable[[_SessionLayoutT, _WindowsPrivateDataProduct, int], TransactionT],
        read: Callable[[TransactionT], _SdkResultT],
    ) -> _SdkResultT:
        """Complete a read before releasing the original descriptor and fence."""
        with (
            self.hold_read(layout, product, read_only=True),
            product.epoch_runtime.borrow_existing_product_state_root_descriptor() as fd,
        ):
            history = create(layout, product, fd)
            try:
                return read(history)
            finally:
                history._close()

    @contextmanager
    def hold_confirmation_target(
        self,
        layout: _SessionLayoutT,
        product: WindowsLocalWheelProductSessionOwner,
        plan: PluginPrivateDataDeletionPlanV1,
    ) -> Iterator[None]:
        """Keep exact Installation evidence current while recording acceptance."""
        with self.hold_read(layout, product):
            key = plan.installation_key
            state = product.desired_state.snapshot().installation(key)
            if state.latest_instance_revision_ref is None:
                raise ValueError(f"{self.label} Installation has no Product history")
            self.read_target(
                layout, key, self.roots.installation_root(layout, key),
                state_root=lambda: product.state_root,
                expected_target_id=plan.target_id,
                changed=f"{self.label} confirmation plan is stale",
            )
            yield

    def read_target(
        self,
        layout: _SessionLayoutT,
        key: PluginInstallationKeyV1,
        root: Path,
        *,
        state_root: Callable[[], Path],
        changed: str,
        expected_target_id: str | None = None,
    ) -> _TargetT:
        return read_windows_private_target(
            root,
            observe_root=lambda: self.inspect_root(layout, key, state_root=state_root()),
            capture=self.capture,
            absent=self.absent,
            changed=changed,
            expected_target_id=expected_target_id,
        )

    def preview(
        self,
        layout: _SessionLayoutT,
        product: WindowsLocalWheelProductSessionOwner,
        key: PluginInstallationKeyV1,
    ) -> _TargetT:
        root = self.roots.installation_root(layout, key)
        state_root = self.roots.windows_state_root(layout)
        with windows_private_data_read_fence(product, label=self.label):
            return self.read_target(
                layout, key, root, state_root=lambda: state_root,
                changed=f"{self.label} private-data root changed",
            )


class WindowsPrivateDataMutationJournal(Generic[_SessionLayoutT, TransactionT]):
    """Bind one numbered private-data journal to its native write fence."""

    __slots__ = ()
    layout: _SessionLayoutT
    product: WindowsLocalWheelProductSessionOwner
    _targets: WindowsPrivateDataTargetAccess[_SessionLayoutT, Any]
    _operation: str

    def __post_init__(self) -> None:
        self._targets.require_bound(self.layout, self.product, require_state_for=self._operation)

    @contextmanager
    def transaction(self) -> Iterator[TransactionT]:
        """Keep Product quiescence through effects and transaction closure."""
        product = self.product
        active = f"{self._targets.label} {self._operation} runtime is active"
        with (
            hold_offline_product_gc_guard(
                product, active_error=partial(ValueError, active), require_write=True
            ),
            product.epoch_runtime.borrow_product_state_root_descriptor() as fd,
        ):
            transaction = self._create_transaction(fd)
            try:
                yield transaction
            finally:
                transaction._close()

    def _create_transaction(self, fd: int) -> TransactionT:
        raise NotImplementedError


_DeletionTargetT = TypeVar("_DeletionTargetT", bound=PrivateDataDeletionTarget)
_DeletionEventT = TypeVar(
    "_DeletionEventT", bound=PluginPrivateDataDeletionEventV1[PrivateDataDeletionTarget]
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


_RetainedArchiveReceiptT = TypeVar("_RetainedArchiveReceiptT", bound=PrivateDataBackupReceiptWire)


class PosixProductBackupReadSource(Generic[_SessionLayoutT, S, _RetainedArchiveReceiptT]):
    """Read retained Installation archives only within their exact POSIX epoch."""

    __slots__ = ()
    layout: _SessionLayoutT
    epoch_runtime: PackageProductPosixFencedRuntimeOwner
    _roots: PrivateDataInstallationRoots[_SessionLayoutT]
    _retention: BackupRetentionProjection
    _archive_io: PrivatePosixTreeIO
    _archive_codec: PrivateArchiveCodec[S, _RetainedArchiveReceiptT]
    _archive_parent_for: Callable[[_SessionLayoutT, PluginInstallationKeyV1], Path]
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
            parent_for=partial(self._archive_parent_for, self.layout),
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


_ExpiryReceiptT = TypeVar("_ExpiryReceiptT")


def _require_backup_expiry_acceptance(
    plan: object, confirmation: object, *,
    plan_type: type[_ExpiryPlanT],
    confirmation_type: type[_ConfirmationT],
    label: str,
) -> None:
    if not expiry_acceptance_matches(
        plan, confirmation, plan_type=plan_type, confirmation_type=confirmation_type,
    ):
        raise ValueError(f"{label} backup expiry acceptance is invalid")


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
        self._targets.require_bound(self.layout, self.product)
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

    def _retain_backup(self, key: PluginInstallationKeyV1) -> _RetainedArchiveReceiptT:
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

    def _verify_backup(self, key: PluginInstallationKeyV1, backup_id: str) -> _RetainedArchiveReceiptT:
        targets = self._targets
        offline = targets.hold_read(self.layout, self.product)
        self._root_for(key)
        label = targets.roots.label
        if not _is_backup_id(backup_id):
            raise ValueError(f"{label} backup ID is invalid")
        with offline, WindowsPrivateDirectoryAcl() as acl:
            require_private_backup_installation_history(self.product, key, label=label)
            return self._archive_io.verify_retained(self._backup_parent(key), backup_id, key, acl)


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
        _roots: PrivateDataInstallationRoots[_SessionLayoutT]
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
    def _acquire_read_authority(
        cls, layout: _SessionLayoutT, workspace: Path, workspace_identity: tuple[int, int],
        *, roots: PrivateDataInstallationRoots[_SessionLayoutT],
    ) -> Self:
        """Transfer the original read-only epoch once the reader is current."""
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


_PosixReaderT = TypeVar(
    "_PosixReaderT",
    bound=PosixPrivateDataReadCustody[Any, Any, Any, Any, Any, Any, Any],
    covariant=True,
)
_SdkResultT = TypeVar("_SdkResultT")
_WriteOwnerT = TypeVar("_WriteOwnerT")
_ReadOwnerT = TypeVar("_ReadOwnerT")
_SdkArgs = ParamSpec("_SdkArgs")


@dataclass(frozen=True, slots=True)
class WindowsPrivateDataSdkAccess(Generic[_SourceLayoutT]):
    """Execute offline commands within the appropriate fenced Product authority."""

    layout: _SourceLayoutT
    workspace: Path
    workspace_scope: Callable[[Path], str]
    source_catalogs: FencedProductSourceCatalogs[_SourceLayoutT, Any, Any]
    topology: ProductBackupTopology
    fenced_product_exists: Callable[[], bool]
    assert_workspace: Callable[[], None]
    open_application: Callable[[], FencedOrdinaryProductApplication]
    backup_owner: Callable[[_SourceLayoutT, WindowsLocalWheelProductSessionOwner], object]
    require_kind: Callable[[], None]
    label: str

    def _admit(self) -> None:
        require_private_data_sdk_route(
            assert_workspace=self.assert_workspace,
            available=self.fenced_product_exists,
            unavailable=f"{self.label} Product fence is absent",
        )

    def write(
        self,
        construct: Callable[[_SourceLayoutT, WindowsLocalWheelProductSessionOwner], _WriteOwnerT],
        operation: Callable[[_WriteOwnerT], _SdkResultT],
    ) -> _SdkResultT:
        self._admit()
        with hold_windows_private_data_product(
            self.open_application(),
            error=f"{self.label} Product owner changed",
            check_completed=self.assert_workspace,
        ) as product:
            if construct is not self.backup_owner:
                self.backup_owner(self.layout, product)
            return operation(construct(self.layout, product))

    def read(
        self,
        construct: Callable[[_SourceLayoutT, WindowsPrivateDataReadProduct], _ReadOwnerT],
        operation: Callable[[_ReadOwnerT], _SdkResultT],
    ) -> _SdkResultT:
        self._admit()
        with hold_windows_private_data_read_product(
            self.layout, workspace=self.workspace, workspace_scope=self.workspace_scope,
            source_catalogs=self.source_catalogs, topology=self.topology,
            check_completed=self.assert_workspace,
        ) as product:
            self.require_kind()
            return operation(construct(self.layout, product))


_BackupReceiptCo = TypeVar("_BackupReceiptCo", covariant=True)
_SdkRestorePlanT = TypeVar("_SdkRestorePlanT", bound=PrivateDataRestorePlanWire)
_RestorePreviewPlanT = TypeVar("_RestorePreviewPlanT", bound=_RestorePlan)
_ExpiryPreviewPlanCo = TypeVar("_ExpiryPreviewPlanCo", covariant=True)
_SdkExpiryReceiptT = TypeVar("_SdkExpiryReceiptT")


class _WindowsBackupSdkOwner(Protocol[_BackupReceiptCo]):
    def retain(self, key: PluginInstallationKeyV1) -> _BackupReceiptCo: ...

    def verify(self, key: PluginInstallationKeyV1, backup_id: str) -> _BackupReceiptCo: ...

    def snapshot(self) -> PluginBackupRetentionSnapshotV1: ...


class _WindowsRestoreSdkPreview(
    _WindowsRestoreConfirmationReader[_RestorePreviewPlanT, _RestoreConfirmationCo],
    Protocol[_RestorePreviewPlanT, _RestoreConfirmationCo],
):
    def preview(self, key: PluginInstallationKeyV1, backup_id: str) -> _RestorePreviewPlanT: ...


class _WindowsExpirySdkPreview(Protocol[_ExpiryPreviewPlanCo]):
    def preview(
        self, key: PluginInstallationKeyV1, backup_id: str, confirmation_id: str,
    ) -> _ExpiryPreviewPlanCo: ...


class WindowsPrivateDataSdkOperations(
    _BoundWorkspaceProductDirectory[_SourceLayoutT],
    Generic[
        _SourceLayoutT, _BackupReceiptCo, _SdkRestorePlanT, _RestoreConfirmationT,
        _RestoreResultT, _ExpiryPlanT, _ConfirmationT, _SdkExpiryReceiptT,
    ],
):
    """Run one Installation's offline SDK commands through the fenced Product owners."""

    __slots__ = ()

    runtime_version: str
    runtime_protocol_epoch: int
    _translate_workspace_os_errors = False
    _label: ClassVar[str]
    _deletion_owner_id: ClassVar[str]
    _layout_type: type[_SourceLayoutT]
    _resolve_layout: Callable[[Path], _SourceLayoutT]
    _installation_key_for_scope: Callable[[str], PluginInstallationKeyV1]
    _workspace_scope: Callable[[Path], str]
    _source_catalogs: FencedProductSourceCatalogs[_SourceLayoutT, Any, Any]
    _backup_topology: ClassVar[ProductBackupTopology]
    _fenced_product_exists: Callable[[_SourceLayoutT], bool]
    _open_application: Callable[..., FencedOrdinaryProductApplication]
    _require_backup_kind: Callable[[], None]
    _backup_owner: Callable[
        [_SourceLayoutT, WindowsLocalWheelProductSessionOwner], _WindowsBackupSdkOwner[_BackupReceiptCo],
    ]
    _deletion_confirmation_owner: type[WindowsProductDeletionConfirmation[_SourceLayoutT, Any]]
    _deletion_owner: type[WindowsProductDeletionOwner[_SourceLayoutT, Any, Any]]
    _restore_plan_type: type[_SdkRestorePlanT]
    _restore_owner: type[
        WindowsProductRestoreOwner[_SourceLayoutT, _SdkRestorePlanT, _RestoreConfirmationT, _RestoreResultT]
    ]
    _restore_preview_owner: Callable[
        [_SourceLayoutT, WindowsPrivateDataReadProduct], _WindowsRestoreSdkPreview[_SdkRestorePlanT, _RestoreConfirmationT],
    ]
    _expiry_plan_type: type[_ExpiryPlanT]
    _expiry_owner: type[
        WindowsProductBackupExpiryOwner[_SourceLayoutT, _ExpiryPlanT, _ConfirmationT, _SdkExpiryReceiptT]
    ]
    _expiry_preview_owner: Callable[
        [_SourceLayoutT, WindowsPrivateDataReadProduct], _WindowsExpirySdkPreview[_ExpiryPlanT],
    ]

    def __post_init__(self) -> None:
        workspace, layout = self.workspace, self.layout
        if (
            os.name != "nt"
            or not isinstance(layout, self._layout_type)
            or layout.scope_id != self._resolve_layout(workspace).scope_id
            or not workspace.is_absolute()
            or workspace != workspace.resolve(strict=True)
            or type(self.runtime_version) is not str
            or not self.runtime_version
            or type(self.runtime_protocol_epoch) is not int
            or self.runtime_protocol_epoch < 1
        ):
            raise ValueError(f"{self._label} backup candidate is unavailable")
        self._assert_workspace_identity()

    @property
    def installation_key(self) -> PluginInstallationKeyV1:
        return self._installation_key_for_scope(self.layout.scope_id)

    def _access(self) -> WindowsPrivateDataSdkAccess[_SourceLayoutT]:
        return WindowsPrivateDataSdkAccess(
            layout=self.layout, workspace=self.workspace, workspace_scope=self._workspace_scope,
            source_catalogs=self._source_catalogs, topology=self._backup_topology,
            fenced_product_exists=lambda: self._fenced_product_exists(self.layout),
            assert_workspace=self._assert_workspace_identity,
            open_application=lambda: self._open_application(
                self.layout, workspace=self.workspace, runtime_version=self.runtime_version,
                runtime_protocol_epoch=self.runtime_protocol_epoch, windows_candidate=True,
            ),
            backup_owner=self._backup_owner,
            require_kind=self._require_backup_kind,
            label=f"{self._label} backup",
        )

    def retain(self) -> _BackupReceiptCo:
        """Retain the current exact source under the Product offline gate."""

        return self._access().write(
            self._backup_owner,
            lambda owner: owner.retain(self.installation_key),
        )

    def verify(self, backup_id: str) -> _BackupReceiptCo:
        """Reopen and verify one exact archive, even if source bytes are absent."""

        return self._access().write(
            self._backup_owner,
            lambda owner: owner.verify(self.installation_key, backup_id),
        )

    def status(self) -> PluginBackupRetentionRecordV1:
        """Read the conservative Product backup projection."""

        return self._access().write(
            self._backup_owner,
            lambda owner: owner.snapshot().require_only_installation(
                self.installation_key, foreign=f"{self._label} backup status changed",
            ),
        )

    def deletion_preview(self) -> PluginPrivateDataDeletionPlanV1:
        """Read one exact Installation deletion target through the fenced Product."""

        return self._access().write(
            self._deletion_confirmation_owner,
            lambda owner: owner.plan_for(self.installation_key),
        )

    def deletion_confirm(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
        *,
        actor_id: str,
        policy_revision: str,
    ) -> PluginPrivateDataConfirmationRecordV1:
        """Record separate operator acceptance of an unchanged target."""

        self._require_deletion_command(plan, confirmation)
        return self._access().write(
            self._deletion_confirmation_owner,
            lambda owner: owner.record_confirmation(
                plan, confirmation, actor_id=actor_id, policy_revision=policy_revision,
            ),
        )

    def delete_confirmed(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> PluginPrivateDataDeletionReceiptV1:
        """Resume or finish only the separately confirmed removed Installation."""

        self._require_deletion_command(plan, confirmation)
        return self._access().write(
            self._deletion_owner,
            lambda owner: owner.delete_confirmed(plan, confirmation),
        )

    def restore_preview(self, backup_id: str) -> _SdkRestorePlanT:
        """Reopen Product and verify deletion, archive, and absent target."""

        return self._access().read(
            self._restore_preview_owner,
            lambda owner: owner.preview(self.installation_key, backup_id),
        )

    def restore(self, plan: _SdkRestorePlanT) -> _RestoreResultT:
        """Write only the exact offline backup selected by a prior preview."""

        self._require_restore_plan(plan)
        return self._access().write(
            self._restore_owner,
            lambda owner: owner.restore(plan),
        )

    def restore_confirm(self, plan: _SdkRestorePlanT) -> _RestoreConfirmationT:
        """Independently confirm completed restore and current exact bytes."""

        self._require_restore_plan(plan)
        return self._access().write(
            self._restore_owner,
            lambda owner: owner.confirm(plan),
        )

    def restore_confirm_verify(
        self, plan: _SdkRestorePlanT, confirmation_id: str
    ) -> _RestoreConfirmationT:
        self._require_restore_plan(plan)
        return self._access().read(
            self._restore_preview_owner,
            lambda owner: owner.verify_confirmation(plan, confirmation_id),
        )

    def backup_expiry_preview(
        self, backup_id: str, confirmation_id: str
    ) -> _ExpiryPlanT:
        """Read the exact archive and independent restore confirmation."""

        return self._access().read(
            self._expiry_preview_owner,
            lambda owner: owner.preview(self.installation_key, backup_id, confirmation_id),
        )

    def backup_expiry_confirm(
        self,
        plan: _ExpiryPlanT,
        *,
        actor_id: str,
        policy_revision: str,
    ) -> _ConfirmationT:
        """Record separate operator acceptance of the exact current archive."""

        self._expiry_plan_type.require_installation(plan, self.installation_key, label=self._label)
        return self._access().write(
            self._expiry_owner,
            lambda owner: owner.confirm(plan, actor_id=actor_id, policy_revision=policy_revision),
        )

    def backup_expire(
        self,
        plan: _ExpiryPlanT,
        confirmation: _ConfirmationT,
    ) -> _SdkExpiryReceiptT:
        """Resume or complete one independently confirmed archive expiry."""

        self._expiry_plan_type.require_installation(plan, self.installation_key, label=self._label)
        return self._access().write(
            self._expiry_owner,
            lambda owner: owner.expire(plan, confirmation),
        )

    def _require_deletion_command(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> None:
        require_confirmed_deletion_command(
            plan,
            confirmation,
            owner_id=self._deletion_owner_id,
            invalid=f"{self._label} deletion command is foreign",
            expected_installation=lambda: self.installation_key,
        )

    def _require_restore_plan(self, plan: _SdkRestorePlanT) -> None:
        self._restore_plan_type._require_binding(
            plan, key=lambda: self.installation_key, require_absent=True,
            invalid=f"{self._label} restore plan is foreign",
        )


@dataclass(frozen=True, slots=True)
class PosixPrivateDataSdkAccess(Generic[_PosixReaderT]):
    """Run an offline SDK operation inside its admitted Product scope."""

    fenced_product_exists: Callable[[], bool]
    open_reader: Callable[[], _PosixReaderT]
    open_application: Callable[[], FencedOrdinaryProductApplication]
    assert_workspace: Callable[[], None]
    label: str
    installation_key: Callable[[], PluginInstallationKeyV1]

    def _admit(self) -> None:
        require_private_data_sdk_route(
            assert_workspace=self.assert_workspace,
            available=lambda: (
                os.name == "posix" and sys.platform.startswith("linux")
                and self.fenced_product_exists()
            ),
            unavailable=f"{self.label} Product route is unavailable",
        )

    def write(
        self, operation: Callable[[PosixLocalWheelProductSessionOwner], _SdkResultT]
    ) -> _SdkResultT:
        self._admit()
        with hold_posix_private_data_product(
            self.open_application(),
            error=f"{self.label} Product owner is unsupported",
            check_opened=self.assert_workspace,
            cleanup_note=f"{self.label} Product cleanup also failed",
        ) as product:
            return operation(product)

    def read_installation(
        self,
        bind_operation: Callable[
            [_PosixReaderT], Callable[Concatenate[PluginInstallationKeyV1, _SdkArgs], _SdkResultT]
        ],
        /,
        *args: _SdkArgs.args,
        **kwargs: _SdkArgs.kwargs,
    ) -> _SdkResultT:
        """Resolve the Installation inside the original offline reader scope."""
        self._admit()
        with closing(self.open_reader()) as reader:
            try:
                return bind_operation(reader)(self.installation_key(), *args, **kwargs)
            finally:
                self.assert_workspace()

    def write_installation(
        self,
        open_owner: Callable[[PosixLocalWheelProductSessionOwner], _WriteOwnerT],
        bind_operation: Callable[
            [_WriteOwnerT], Callable[Concatenate[PluginInstallationKeyV1, _SdkArgs], _SdkResultT]
        ],
        /,
        *args: _SdkArgs.args,
        **kwargs: _SdkArgs.kwargs,
    ) -> _SdkResultT:
        """Open the operation owner and bind the Installation under Product custody."""
        return self.write(
            lambda product: bind_operation(open_owner(product))(self.installation_key(), *args, **kwargs)
        )

    def backup_status(
        self, open_retention: Callable[[], AbstractContextManager[PluginBackupRetentionSnapshotV1]],
        *, foreign: str,
    ) -> PluginBackupRetentionRecordV1:
        self._admit()
        with open_retention() as snapshot:
            return snapshot.require_only_installation(self.installation_key(), foreign=foreign)


class PosixPrivateDataSdkOperations(
    _BoundWorkspaceProductDirectory[_SessionLayoutT],
    Generic[_SessionLayoutT, R, _PosixPlanT, _RestoreConfirmationT, _RestoreResultT, _ExpiryPlanT, _ConfirmationT, _ExpiryReceiptT],
):
    """Execute one Installation's SDK commands through the existing POSIX owners."""

    __slots__ = ()

    _installation_label: ClassVar[str]
    _expiry_policy_revision: ClassVar[str]
    _installation_key_for_scope: Callable[[str], PluginInstallationKeyV1]
    _matches_layout: Callable[[Path, _SessionLayoutT], bool]
    _fenced_product_exists: Callable[[_SessionLayoutT], bool]
    _open_application: Callable[..., FencedOrdinaryProductApplication]
    _open_reader: Callable[
        ..., PosixPrivateDataReadCustody[_SessionLayoutT, Any, R, Any, _RestoreConfirmationT, _PosixPlanT, _ExpiryPlanT]
    ]
    _backup_read_source: type[PosixProductBackupReadSource[_SessionLayoutT, Any, Any]]
    _backup_owner: Callable[
        [_SessionLayoutT, PosixLocalWheelProductSessionOwner],
        PosixProductBackupOwner[_SessionLayoutT, Any, R],
    ]
    _restore_plan_type: type[_PosixPlanT]
    _restore_owner: Callable[
        [_SessionLayoutT, PosixLocalWheelProductSessionOwner],
        PosixProductRestoreOwner[_SessionLayoutT, Any, R, Any, _RestoreConfirmationT, _PosixPlanT, _RestoreResultT],
    ]
    _expiry_plan_type: type[_ExpiryPlanT]
    _expiry_owner: Callable[
        [_SessionLayoutT, PosixLocalWheelProductSessionOwner],
        PosixProductBackupExpiryOwner[
            _SessionLayoutT, Any, R, Any, _RestoreConfirmationT,
            _ExpiryPlanT, _ConfirmationT, Any, _ExpiryReceiptT,
        ],
    ]

    def __post_init__(self) -> None:
        if (
            not self._matches_layout(self.workspace, self.layout)
            or not is_workspace_directory_identity(self.workspace_identity)
        ):
            raise ValueError(f"{self._installation_label} backup workspace is invalid")

    @property
    def installation_key(self) -> PluginInstallationKeyV1:
        return self._installation_key_for_scope(self.layout.scope_id)

    def _access(self) -> PosixPrivateDataSdkAccess[
        PosixPrivateDataReadCustody[_SessionLayoutT, Any, R, Any, _RestoreConfirmationT, _PosixPlanT, _ExpiryPlanT]
    ]:
        return PosixPrivateDataSdkAccess(
            fenced_product_exists=partial(self._fenced_product_exists, self.layout),
            open_reader=partial(
                self._open_reader, layout=self.layout, workspace=self.workspace,
                workspace_identity=self.workspace_identity,
            ),
            open_application=partial(self._open_application, self.layout, workspace=self.workspace),
            assert_workspace=self._assert_workspace_identity,
            label=f"{self._installation_label} backup",
            installation_key=lambda: self.installation_key,
        )

    @staticmethod
    def _expiry_actor() -> str:
        return f"local-uid:{os.geteuid()}"

    def retain(self) -> R:
        """Retain or replay the archive for the current exact source snapshot."""

        return self._access().write_installation(
            partial(self._backup_owner, self.layout),
            lambda owner: owner.retain,
        )

    def verify(self, backup_id: str) -> R:
        """Reopen and verify one retained archive by its exact digest."""

        return self._access().read_installation(lambda reader: reader.verify_backup, backup_id)

    def deletion_preview(self) -> PluginPrivateDataDeletionPlanV1:
        return self._access().read_installation(lambda reader: reader.deletion_preview)

    def restore_preview(self, backup_id: str) -> _PosixPlanT:
        """Read a removed Installation's exact restore plan."""

        return self._access().read_installation(
            lambda reader: reader.restore_preview, backup_id,
        )

    def restore(self, plan: _PosixPlanT) -> _RestoreResultT:
        """Apply one explicitly supplied plan under the offline Product fence."""

        self._restore_plan_type._require_binding(
            plan, key=lambda: self.installation_key,
        )
        return self._access().write_installation(
            partial(self._restore_owner, self.layout),
            lambda owner: lambda key: owner.restore(key, plan.backup_id, expected_plan=plan),
        )

    def confirm_restore(self, backup_id: str) -> _RestoreConfirmationT:
        """Verify a completed restore and record its exact confirmation."""

        return self._access().write_installation(
            partial(self._restore_owner, self.layout),
            lambda owner: owner.confirm, backup_id,
        )

    def verify_restore_confirmation(
        self, backup_id: str, confirmation_id: str
    ) -> _RestoreConfirmationT:
        """Reopen a confirmation against current restored and archive bytes."""

        return self._access().read_installation(
            lambda reader: reader.verify_restore_confirmation, backup_id, confirmation_id,
        )

    def expiry_preview(
        self, backup_id: str, restore_confirmation_id: str
    ) -> _ExpiryPlanT:
        """Read the exact archive-expiry plan after a confirmed restore."""

        return self._access().read_installation(
            lambda reader: reader.expiry_preview, backup_id, restore_confirmation_id,
        )

    backup_expiry_preview = expiry_preview

    def confirm_expiry(self, plan: _ExpiryPlanT) -> _ConfirmationT:
        """Record a separate local-operator acceptance of one current plan."""

        self._expiry_plan_type.require_installation(plan, self.installation_key, label=self._installation_label)
        return self._access().write(
            lambda product: self._expiry_owner(self.layout, product).confirm(
                plan,
                actor_id=self._expiry_actor(),
                policy_revision=self._expiry_policy_revision,
            ),
        )

    def expire(
        self,
        plan: _ExpiryPlanT,
        confirmation: _ConfirmationT,
    ) -> _ExpiryReceiptT:
        """Expire only one independently confirmed archive with durable replay."""

        self._expiry_plan_type.require_installation(plan, self.installation_key, label=self._installation_label)
        return self._access().write(
            lambda product: self._expiry_owner(self.layout, product).expire(plan, confirmation),
        )

    def status(self) -> PluginBackupRetentionRecordV1:
        """Read the backup owner's typed status without changing retention."""

        return self._access().backup_status(
            partial(
                self._backup_read_source.hold_snapshot, self.layout,
                assert_workspace=self._assert_workspace_identity,
            ),
            foreign=f"{self._installation_label} backup status changed Installation",
        )


def assert_private_read_workspace(
    workspace: Path, identity: tuple[int, int], *, label: str
) -> None:
    assert_workspace_directory_identity(
        workspace, identity, changed=lambda: ValueError(f"{label} read workspace changed")
    )
