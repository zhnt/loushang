"""Backup topology custody and read-only retention evidence for Package Product.

The two stateless operations reuse existing epoch, Journal, native and codec
owners. Topology reads retain their original wire/fence contract; retention
borrows the Product's read/GC authority without adding a store or manager.
"""

from __future__ import annotations

import os
import re
import stat
import sys
from collections.abc import Callable
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING, Literal, Protocol, TypeVar

from loushang.harness.sdk_surface import _restore_module_identities

if TYPE_CHECKING:
    from loushang.harness.plugin_management._private_data_backup_windows import (
        WindowsPrivateArchiveIO,
    )
    from loushang.harness.plugin_management._private_data_expiry import (
        ExpiryPlan,
        PrivateDataBackupExpiryConfirmationWire,
        PrivateDataBackupExpiryEventWire,
    )
    from loushang.harness.plugin_management.application import (
        PluginBackupRetentionSnapshotV1,
        PluginBackupRetentionStatus,
    )
    from loushang.harness.plugin_management.private_data_backup import (
        PrivateArchiveCodec,
        PrivateDataBackupReceiptWire,
        S,
    )
    from loushang.harness.plugin_management.records import PluginInstallationKeyV1
    from loushang.harness.resources.packages._private_tree_posix import (
        PrivatePosixTreeIO,
    )

from loushang.harness.journal._lookup import interactive_session_start
from loushang.harness.journal._rooted_io import RootedFileIO
from loushang.harness.package_product.application.admission import (
    require_current_product_admission,
)
from loushang.harness.package_product.application.runtime import _ProductSessionOwner
from loushang.harness.package_product.execution.local_wheel import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.migration.runtime import _FencedRuntime
from loushang.harness.plugin_management._private_data_records import (
    private_data_identity_digest,
)
from loushang.harness.plugin_management.gc_fence import gc_session_guard
from loushang.harness.plugin_management.package_gc_reservation import (
    PluginPackageGcReservationJournal,
)
from loushang.harness.resources.packages._file_consumption import closing_descriptor
from loushang.harness.resources.packages._private_receipts_windows import (
    WindowsPrivateReceiptIO,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    canonical_json_bytes,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.resources.packages.product_windows_epoch_guard import (
    PackageProductWindowsFencedRuntimeOwner,
)
from loushang.harness.resources.packages.product_windows_epoch_guard import (
    inspect_windows_product_private_directory_identity as inspect_windows_product_private_directory_identity,
)
from loushang.harness.sdk_surface import _restore_identity

_ATTEMPT_ID = re.compile(r"[0-9a-f]{32}\Z")


@dataclass(frozen=True, init=False, repr=False, eq=False)
class WorkerBackupAbsenceFields:
    """Read-only evidence from a topology that admits no Worker backup writer."""

    __slots__ = ()
    attempt_id: str
    owner_revision: str
    worker_backup_supported: Literal[False]
    references: tuple[()]


def _validate_worker_backup_absence(
    evidence: WorkerBackupAbsenceFields, *, revision_prefix: str, product_label: str,
) -> None:
    if (
        type(evidence.attempt_id) is not str or _ATTEMPT_ID.fullmatch(evidence.attempt_id) is None
        or type(evidence.owner_revision) is not str
        or re.fullmatch(re.escape(revision_prefix) + r"[0-9a-f]{64}", evidence.owner_revision) is None
        or evidence.worker_backup_supported is not False or evidence.references != ()
    ):
        raise ValueError(f"{product_label} Worker backup observation is invalid")


_CODING_BACKUP_REVISION_PREFIX = "coding-product-backup-types:"
_CODING_BACKUP_TOPOLOGY_FILE = "coding-backup-types.json"
_CODING_BACKUP_TOPOLOGY_MAX_BYTES = 4096
_CODING_BACKUP_TOPOLOGY_MAX_INVENTORY = 131072


def bind_coding_backup_topology(
    supported_kinds: Callable[[], tuple[str, ...]],
) -> ProductBackupTopology:
    """Bind the deployed topology format to the current Product backup kinds."""
    from loushang.harness.resources.packages.plugin_lifecycle._windows_product_receipt import (
        _receipt_io,
    )

    return ProductBackupTopology(
        product_id="coding",
        product_label="Coding",
        supported_kinds=supported_kinds,
        file_name=_CODING_BACKUP_TOPOLOGY_FILE,
        maximum_bytes=_CODING_BACKUP_TOPOLOGY_MAX_BYTES,
        maximum_inventory=_CODING_BACKUP_TOPOLOGY_MAX_INVENTORY,
        revision_prefix=_CODING_BACKUP_REVISION_PREFIX,
        revision_domain=b"loushang.coding-product-backup-types/v1\0",
        windows_receipts=_receipt_io,
    )


@compatibility_record
class CodingWorkerBackupReferenceObservationV1(WorkerBackupAbsenceFields):
    """Product backup topology observation, with no pruning authority."""

    def __post_init__(self) -> None:
        _validate_worker_backup_absence(
            self, revision_prefix=_CODING_BACKUP_REVISION_PREFIX, product_label="Coding",
        )


_restore_identity(
    CodingWorkerBackupReferenceObservationV1, __name__, "loushang.coding.package_product_backup_types", set()
)


_ObservationT = TypeVar("_ObservationT", bound=WorkerBackupAbsenceFields)
_RetentionReceiptT = TypeVar("_RetentionReceiptT", bound="PrivateDataBackupReceiptWire")


class _BackupRetentionLayout(Protocol):
    @property
    def scope_id(self) -> str: ...
    @property
    def private_data_base(self) -> Path: ...
    @property
    def package_root(self) -> Path: ...


@dataclass(frozen=True, slots=True, kw_only=True)
class ProductBackupTopology:
    """Publish and observe the Product's closed set of retained backup kinds."""

    product_id: str
    product_label: str
    supported_kinds: Callable[[], tuple[str, ...]]
    file_name: str
    maximum_bytes: int
    maximum_inventory: int
    revision_prefix: str
    revision_domain: bytes
    windows_receipts: WindowsPrivateReceiptIO

    def wire_bytes(self, scope_id: str) -> bytes:
        if type(scope_id) is not str or not scope_id or len(scope_id) > 128:
            raise ValueError(f"{self.product_label} backup topology scope is invalid")
        return canonical_json_bytes(
            {
                "productId": self.product_id,
                "scopeId": scope_id,
                "supportedKinds": list(self.supported_kinds()),
                "version": 1,
            }
        )

    def read(
        self,
        *,
        state_root: Path,
        scope_id: str,
        epoch_runtime: _FencedRuntime,
        create_if_new: bool,
        read_only: bool = False,
    ) -> str:
        """Bind revision evidence to the exact native topology bytes."""
        expected = self.wire_bytes(scope_id)
        label = f"{self.product_label} backup topology"
        if read_only and create_if_new:
            raise ValueError(f"{label} read cannot create an owner")
        epoch_runtime.assert_current()
        path = state_root / self.file_name
        if isinstance(epoch_runtime, PackageProductWindowsFencedRuntimeOwner):
            from loushang.harness.resources.packages.plugin_lifecycle.windows_quarantine import (
                windows_listdir_at,
            )

            borrow_state = (
                epoch_runtime.borrow_existing_product_state_root_descriptor
                if read_only else epoch_runtime.borrow_product_state_root_descriptor
            )
            with borrow_state() as root:
                raw = self.windows_receipts.read_private_receipt(
                    path,
                    maximum_bytes=self.maximum_bytes,
                    allow_unpublished_stage=create_if_new,
                )
                if raw is None:
                    if not create_if_new or any(
                        name.casefold().startswith("worker-")
                        for name in windows_listdir_at(root)
                    ):
                        raise ValueError(f"{label} is absent after Worker history")
                    self.windows_receipts.write_private_receipt(
                        path, expected, maximum_bytes=self.maximum_bytes
                    )
                    raw = self.windows_receipts.read_private_receipt(
                        path, maximum_bytes=self.maximum_bytes
                    )
        elif isinstance(epoch_runtime, PackageProductPosixFencedRuntimeOwner):
            metadata = state_root.lstat()
            flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
            with closing_descriptor(os.open(state_root, flags)) as root_fd:
                opened = os.fstat(root_fd)
                if (
                    not stat.S_ISDIR(opened.st_mode)
                    or (opened.st_dev, opened.st_ino)
                    != (metadata.st_dev, metadata.st_ino)
                    or opened.st_uid != os.geteuid()
                    or stat.S_IMODE(opened.st_mode) & 0o077
                ):
                    raise ValueError(f"{label} state root changed")
                with RootedFileIO(state_root, root_fd) as io:
                    with io.bind(path, durable=True) as rooted:
                        try:
                            raw = rooted.read_bytes(max_bytes=self.maximum_bytes)
                        except FileNotFoundError:
                            names, complete = rooted.scan_sibling_names(
                                limit=self.maximum_inventory
                            )
                            if (
                                not create_if_new
                                or not complete
                                or any(name.startswith("worker-") for name in names)
                            ):
                                raise ValueError(
                                    f"{label} is absent after Worker history"
                                ) from None
                            rooted.create_new(expected)
                            raw = rooted.read_bytes(max_bytes=self.maximum_bytes)
        else:
            raise TypeError(f"{label} requires a Product epoch")
        epoch_runtime.assert_current()
        if raw != expected:
            raise ValueError(f"{label} changed")
        return self.revision_prefix + sha256(self.revision_domain + raw).hexdigest()

    def ensure(
        self,
        *,
        state_root: Path,
        scope_id: str,
        epoch_runtime: _FencedRuntime,
        gc_gate: PluginPackageGcReservationJournal,
        before_load: Callable[[], None] | None = None,
        require_current_admission: Callable[[], None] | None = None,
    ) -> None:
        if not isinstance(gc_gate, PluginPackageGcReservationJournal):
            raise TypeError(
                f"{self.product_label} backup topology requires the Product GC gate"
            )
        label = f"{self.product_label} Product"
        require_current_product_admission(require_current_admission, label=label)
        guard = (
            gc_session_guard(gc_gate)
            if sys.platform == "linux"
            and interactive_session_start()
            and before_load is None
            and require_current_admission is None
            else gc_gate.guard(before_load=before_load, require_write=True)
        )
        with guard:
            require_current_product_admission(require_current_admission, label=label)
            self.read(
                state_root=state_root,
                scope_id=scope_id,
                epoch_runtime=epoch_runtime,
                create_if_new=before_load is None,
            )

    def require_writer(
        self,
        product: _ProductSessionOwner,
        *,
        kind: str,
        kind_error: str,
    ) -> None:
        """Admit a writer against the observed Product topology and its kind."""
        self._require_product(product)
        with product.gc_gate.read_guard():
            self._read_product(product)
        self.require_kind(kind, error=kind_error)

    def require_kind(self, kind: str, *, error: str) -> None:
        if kind not in self.supported_kinds():
            raise ValueError(error)

    def read_for_worker(
        self,
        product: _ProductSessionOwner,
        *,
        attempt_id: str,
    ) -> str:
        """Observe under the caller's existing Worker history guard."""
        self._require_product(product)
        if type(attempt_id) is not str or _ATTEMPT_ID.fullmatch(attempt_id) is None:
            raise ValueError(f"{self.product_label} Worker backup attempt is invalid")
        product.assert_root_gc_authority_current()
        return self._read_product(product)

    def observe_worker_backup_absence(
        self, product: _ProductSessionOwner, *, attempt_id: str, worker_kind: str,
        observation: Callable[[str, str, Literal[False], tuple[()]], _ObservationT],
    ) -> _ObservationT:
        """Attest absence only after reading the topology under the caller's GC guard."""
        revision = self.read_for_worker(product, attempt_id=attempt_id)
        if worker_kind in self.supported_kinds():
            raise ValueError(f"{self.product_label} Worker backup references need an owner inventory")
        return observation(attempt_id, revision, False, ())

    def validate_worker_backup_absence(self, evidence: WorkerBackupAbsenceFields) -> None:
        _validate_worker_backup_absence(
            evidence, revision_prefix=self.revision_prefix, product_label=self.product_label,
        )

    def _read_product(
        self,
        product: _ProductSessionOwner,
    ) -> str:
        return self.read(
            state_root=product.state_root,
            scope_id=product.policy.project_scope_id,
            epoch_runtime=product.epoch_runtime,
            create_if_new=False,
        )

    def _require_product(
        self,
        product: _ProductSessionOwner,
    ) -> None:
        if (
            not isinstance(product, _ProductSessionOwner)
            or product.policy.product_id != self.product_id
        ):
            raise ValueError(f"{self.product_label} backup requires a Product owner")


def require_private_backup_installation_history(
    product: _ProductSessionOwner, key: PluginInstallationKeyV1, *, label: str
) -> None:
    if product.desired_state.snapshot().installation(key).latest_instance_revision_ref is None:
        raise ValueError(f"{label} backup Installation has no Product history")


def _observe_retention(
    key: PluginInstallationKeyV1,
    *,
    read_latest: Callable[[], tuple[PrivateDataBackupExpiryEventWire | None, bool]],
    retained_receipts: Callable[
        [str | None, PrivateDataBackupExpiryEventWire | None],
        tuple[PrivateDataBackupReceiptWire, ...],
    ],
    tombstone_name: Callable[[ExpiryPlan, PrivateDataBackupExpiryConfirmationWire], str],
    closed_archive_phases: tuple[str, ...],
    reappeared_error: str,
    receipt_error: str,
) -> tuple[
    PluginBackupRetentionStatus, str | None, tuple[PrivateDataBackupReceiptWire, ...], str
]:
    try:
        latest, inspect_archives = read_latest()
        pending = (
            latest
            if latest is not None and latest.phase in {"started", "renamed"}
            else None
        )
        tombstone = (
            tombstone_name(pending.plan, pending.confirmation)
            if pending is not None else None
        )
        receipts = retained_receipts(tombstone, pending) if inspect_archives else ()
        if (
            latest is not None
            and latest.phase in closed_archive_phases
            and any(item.backup_id == latest.plan.backup_id for item in receipts)
        ):
            raise ValueError(reappeared_error)
        if pending is not None:
            return "expiry_pending", None, receipts, "verified"
        if receipts:
            return "retained", None, receipts, "verified"
        if latest is not None and latest.phase == "completed":
            if latest.receipt is None or latest.plan.installation_key != key:
                raise ValueError(receipt_error)
            return "expired", latest.receipt.receipt_id, receipts, "verified"
    except (OSError, ValueError):
        return "unknown", None, (), "untrusted"
    return "unknown", None, (), "verified"


@dataclass(frozen=True, slots=True, kw_only=True)
class BackupRetentionProjection:
    """Project one backup family's retention under its native read authority."""

    revision_domain: bytes
    revision_prefix: str
    tombstone_name: Callable[[ExpiryPlan, PrivateDataBackupExpiryConfirmationWire], str]

    def read_posix(
        self,
        epoch: PackageProductPosixFencedRuntimeOwner,
        layout: _BackupRetentionLayout,
        *,
        installation_key: Callable[[str], PluginInstallationKeyV1],
        parent_for: Callable[[PluginInstallationKeyV1], Path],
        read_expiry: Callable[[Path], tuple[PrivateDataBackupExpiryEventWire, ...]],
        io: PrivatePosixTreeIO,
        codec: PrivateArchiveCodec[S, _RetentionReceiptT],
        label: str,
    ) -> PluginBackupRetentionSnapshotV1:
        """Reopen expiry and archive evidence under the current Product epoch."""
        from loushang.harness.plugin_management.private_data_backup import (
            enumerate_private_archives,
        )

        epoch.assert_current()
        key = installation_key(layout.scope_id)

        def read_latest() -> tuple[PrivateDataBackupExpiryEventWire | None, bool]:
            events = read_expiry(epoch.control_root / "product-state")
            return (events[-1] if events else None), True

        def retained_receipts(
            tombstone: str | None, _: PrivateDataBackupExpiryEventWire | None
        ) -> tuple[_RetentionReceiptT, ...]:
            parent = parent_for(key)
            return enumerate_private_archives(
                layout.private_data_base, parent, key, io=io, codec=codec,
                allowed_tombstone=tombstone,
            )

        status, receipt_id, receipts, trust = _observe_retention(
            key,
            read_latest=read_latest,
            retained_receipts=retained_receipts,
            tombstone_name=self.tombstone_name,
            closed_archive_phases=("completed",),
            reappeared_error=f"{label} expired backup reappeared",
            receipt_error=f"{label} backup expiry receipt changed",
        )
        epoch.assert_current()
        return self._snapshot(
            key, status, receipt_id, self._revision(status, receipt_id, receipts, trust)
        )

    def read_windows(
        self,
        product: WindowsLocalWheelProductSessionOwner,
        layout: _BackupRetentionLayout,
        *,
        installation_key: Callable[[str], PluginInstallationKeyV1],
        parent_for: Callable[[PluginInstallationKeyV1], Path],
        archive: WindowsPrivateArchiveIO[S, _RetentionReceiptT],
        read_expiry: Callable[[Path, int], tuple[tuple[PrivateDataBackupExpiryEventWire, ...], int | None]],
        label: str,
    ) -> PluginBackupRetentionSnapshotV1:
        """Read one Product's complete receipt-backed retention under its GC scope."""
        from loushang.foundation.windows_private_acl import WindowsPrivateDirectoryAcl
        from loushang.harness.resources.packages._private_tree_windows import (
            private_windows_directory,
        )

        key = installation_key(layout.scope_id)

        def read_latest() -> tuple[PrivateDataBackupExpiryEventWire | None, bool]:
            state = product.desired_state.snapshot().installation(key)
            state_identity = inspect_windows_product_private_directory_identity(product.state_root)
            with (
                WindowsPrivateDirectoryAcl() as acl,
                private_windows_directory(product.state_root, acl=acl) as fd,
            ):
                if archive.io.directory_identity(fd) != state_identity:
                    raise ValueError(f"{label} expiry state changed")
                events, staged = read_expiry(product.state_root, fd)
            current_identity = inspect_windows_product_private_directory_identity(product.state_root)
            if current_identity != state_identity:
                raise ValueError(f"{label} expiry state changed")
            if staged is not None:
                raise ValueError(f"{label} expiry event needs recovery")
            latest = events[-1] if events else None
            if latest is not None and latest.plan.installation_key != key:
                raise ValueError(f"{label} expiry Installation changed")
            if latest is not None and state.latest_instance_revision_ref is None:
                raise ValueError(f"{label} expiry Product history changed")
            return latest, state.latest_instance_revision_ref is not None

        product.assert_private_data_read_authority_current()
        with product.gc_gate.read_guard():
            status, expiry_receipt_id, receipts, trust = _observe_retention(
                key,
                read_latest=read_latest,
                retained_receipts=lambda tombstone, pending: archive.retained_receipts(
                    parent_for(key), key, package_root=lambda: layout.package_root,
                    allowed_tombstone=tombstone,
                    pending_backup_id=pending.plan.backup_id if pending is not None else None,
                ),
                tombstone_name=self.tombstone_name,
                closed_archive_phases=("renamed", "completed"),
                reappeared_error=f"{label} expired archive reappeared",
                receipt_error=f"{label} expiry receipt changed",
            )
            revision = self._revision(status, expiry_receipt_id, receipts, trust)
        product.assert_private_data_read_authority_current()
        return self._snapshot(key, status, expiry_receipt_id, revision)

    def _revision(
        self,
        status: PluginBackupRetentionStatus,
        expiry_receipt_id: str | None,
        receipts: tuple[PrivateDataBackupReceiptWire, ...],
        trust: str,
    ) -> str:
        return private_data_identity_digest(
            self.revision_domain,
            {
                "expiryPhase": status,
                "expiryReceiptId": expiry_receipt_id,
                "receipts": [item.to_dict() for item in receipts],
                "trust": trust,
            },
        )

    def _snapshot(
        self,
        key: PluginInstallationKeyV1,
        status: PluginBackupRetentionStatus,
        expiry_receipt_id: str | None,
        revision: str,
    ) -> PluginBackupRetentionSnapshotV1:
        from loushang.harness.plugin_management.application import (
            PluginBackupRetentionRecordV1,
            PluginBackupRetentionSnapshotV1,
        )

        return PluginBackupRetentionSnapshotV1(
            owner_revision=self.revision_prefix + revision,
            records=(PluginBackupRetentionRecordV1(key, status, expiry_receipt_id=expiry_receipt_id),),
        )


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._backup_topology"
)
