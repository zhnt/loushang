"""Borrow installation roots and native descriptors under Product guards."""

from __future__ import annotations

import os
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, closing, contextmanager
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    Any,
    Generic,
    Protocol,
    TypeVar,
)

from loushang.harness.package_product.application.admission import (
    _SourceLayoutT,
)
from loushang.harness.package_product.application.runtime import (
    FencedProductSourceCatalogs,
    bind_read_only_product_management,
)
from loushang.harness.package_product.application.runtime import (
    hold_fenced_application_product as hold_private_data_product,
)
from loushang.harness.package_product.execution.local_wheel import (
    PackageProductSelectedPluginManifestV1,
    PosixLocalWheelProductSessionOwner,
    WindowsLocalWheelProductSessionOwner,
    _windows_workspace_identities,
    assert_windows_private_data_read_authority,
    bind_read_only_product_desired_state,
)
from loushang.harness.package_product.execution.runtime import (
    PackageProductRuntimeBindingV1,
)
from loushang.harness.package_product.gc.custody import hold_offline_product_gc_guard
from loushang.harness.package_product.migration.layout import LegacyProductEpochLayout
from loushang.harness.package_product.migration.runtime import (
    matches_epoch_layout,
    windows_fenced_runtime_quiescence,
)
from loushang.harness.package_product.private_data.topology import (
    ProductBackupTopology,
)
from loushang.harness.plugin_management._installation_root_windows import (
    _RootDeletionTarget,
    _WindowsInstallationRootLineage,
    read_windows_private_target,
)
from loushang.harness.plugin_management._private_data_expiry import (
    _ConfirmationT,
    expiry_acceptance_matches,
)
from loushang.harness.plugin_management._private_data_records import (
    PrivateDataMemberV1,
    PrivateDataRestorePlanWire,
    _valid_digest,
)
from loushang.harness.plugin_management.private_data_backup import (
    PosixPrivateDataRestore,
    PrivateArchiveCodec,
    PrivateDataBackupReceiptWire,
    R,
    S,
    _ExpiryPlanT,
    _RestoreConfirmationT,
    _RestoreDeletionHistory,
    _RestoreEventT,
    _RestoreSourceT,
    verify_retained_private_archive,
)
from loushang.harness.plugin_management.private_data_deletion import (
    PluginPrivateDataDeletionEventV1,
    PluginPrivateDataDeletionPlanV1,
    PrivateDataDeletionTarget,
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
from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.workspace.paths import (
    assert_workspace_directory_identity,
)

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
        offline = self.hold_read(layout, product)
        root = self.roots.installation_root(layout, key)
        state_root = self.roots.windows_state_root(layout)
        with offline:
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


_RetainedArchiveReceiptT = TypeVar("_RetainedArchiveReceiptT", bound=PrivateDataBackupReceiptWire)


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


_SdkResultT = TypeVar("_SdkResultT")


def assert_private_read_workspace(
    workspace: Path, identity: tuple[int, int], *, label: str
) -> None:
    assert_workspace_directory_identity(
        workspace, identity, changed=lambda: ValueError(f"{label} read workspace changed")
    )


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._private_data_custody"
)
