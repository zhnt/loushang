"""Backup topology custody and read-only retention evidence for Package Product.

The two stateless operations reuse existing epoch, Journal, native and codec
owners. Topology reads retain their original wire/fence contract; retention
borrows the Product's read/GC authority without adding a store or manager.
"""

from __future__ import annotations

import os
import re
import stat
from collections.abc import Callable
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING, Protocol, TypeVar

if TYPE_CHECKING:
    from loushang.harness.plugin_management._private_data_expiry import ExpiryPlan
    from loushang.harness.plugin_management.application import (
        PluginBackupRetentionSnapshotV1,
        PluginBackupRetentionStatus,
    )
    from loushang.harness.plugin_management.private_data_backup import (
        PrivateDataBackupReceiptWire,
    )
    from loushang.harness.plugin_management.records import PluginInstallationKeyV1
    from loushang.harness.resources.packages._private_tree_windows import (
        PrivateWindowsTreeIO,
    )

from loushang.harness.journal._rooted_io import RootedFileIO
from loushang.harness.plugin_management._private_data_records import (
    private_data_identity_digest,
)
from loushang.harness.plugin_management.package_gc_reservation import (
    PluginPackageGcReservationJournal,
)
from loushang.harness.resources.packages._file_consumption import closing_descriptor
from loushang.harness.resources.packages._private_receipts_windows import (
    WindowsPrivateReceiptIO,
)
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    canonical_json_bytes,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.resources.packages.product_windows_epoch_guard import (
    PackageProductWindowsFencedRuntimeOwner,
    inspect_windows_product_private_directory_identity,
)

from ._application_runtime import (
    _ProductSessionOwner,
    require_current_product_admission,
)
from ._legacy_runtime import _FencedRuntime
from .product_local_wheel_runtime import WindowsLocalWheelProductSessionOwner

_ATTEMPT_ID = re.compile(r"[0-9a-f]{32}\Z")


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
    ) -> str:
        """Bind revision evidence to the exact native topology bytes."""
        expected = self.wire_bytes(scope_id)
        label = f"{self.product_label} backup topology"
        epoch_runtime.assert_current()
        path = state_root / self.file_name
        if isinstance(epoch_runtime, PackageProductWindowsFencedRuntimeOwner):
            from loushang.harness.resources.packages.plugin_lifecycle.windows_quarantine import (
                windows_listdir_at,
            )

            with epoch_runtime.borrow_product_state_root_descriptor() as root:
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
        with gc_gate.guard(before_load=before_load, require_write=True):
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
    ) -> None:
        self._require_product(product)
        with product.gc_gate.read_guard():
            self._read_product(product)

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


class _RestoreReadScope(Protocol):
    def _close(self) -> None: ...


class _ExpiryRetentionReceipt(Protocol):
    @property
    def receipt_id(self) -> str: ...


class _ExpiryRetentionEvent(Protocol):
    @property
    def phase(self) -> str: ...
    @property
    def plan(self) -> ExpiryPlan: ...
    @property
    def receipt(self) -> _ExpiryRetentionReceipt | None: ...


_RestoreT = TypeVar("_RestoreT", bound=_RestoreReadScope)
_EventT = TypeVar("_EventT", bound=_ExpiryRetentionEvent)


def _retention_status(
    key: PluginInstallationKeyV1,
    latest: _ExpiryRetentionEvent | None,
    pending: bool,
    receipts: tuple[PrivateDataBackupReceiptWire, ...],
    *,
    closed_archive_phases: tuple[str, ...],
    reappeared_error: str,
    receipt_error: str,
) -> tuple[PluginBackupRetentionStatus, str | None]:
    if (
        latest is not None
        and latest.phase in closed_archive_phases
        and any(item.backup_id == latest.plan.backup_id for item in receipts)
    ):
        raise ValueError(reappeared_error)
    if pending:
        return "expiry_pending", None
    if receipts:
        return "retained", None
    if latest is not None and latest.phase == "completed":
        if latest.receipt is None or latest.plan.installation_key != key:
            raise ValueError(receipt_error)
        return "expired", latest.receipt.receipt_id
    return "unknown", None


def read_posix_private_backup_retention(
    epoch: PackageProductPosixFencedRuntimeOwner,
    key: PluginInstallationKeyV1,
    *,
    read_expiry: Callable[[], tuple[_EventT, ...]],
    tombstone_name: Callable[[_EventT], str],
    retained_receipts: Callable[[str | None], tuple[PrivateDataBackupReceiptWire, ...]],
    revision_domain: bytes,
    revision_prefix: str,
    label: str,
) -> PluginBackupRetentionSnapshotV1:
    """Project expiry and archive evidence under an already checked Product epoch."""
    try:
        events = read_expiry()
        latest = events[-1] if events else None
        pending = latest is not None and latest.phase in {"started", "renamed"}
        receipts = retained_receipts(
            tombstone_name(latest) if pending and latest is not None else None
        )
        status, receipt_id = _retention_status(
            key,
            latest,
            pending,
            receipts,
            closed_archive_phases=("completed",),
            reappeared_error=f"{label} expired backup reappeared",
            receipt_error=f"{label} backup expiry receipt changed",
        )
        trust = "verified"
    except (OSError, ValueError):
        status, receipt_id, receipts, trust = "unknown", None, (), "untrusted"
    epoch.assert_current()
    return _retention_snapshot(
        key, status, receipt_id, revision_prefix + _retention_revision(
            status, receipt_id, receipts, trust, domain=revision_domain
        )
    )


def read_windows_private_backup_retention(
    product: WindowsLocalWheelProductSessionOwner,
    key: PluginInstallationKeyV1,
    *,
    tree_io: PrivateWindowsTreeIO,
    restore_factory: Callable[[int], _RestoreT],
    scan_expiry: Callable[[_RestoreT], tuple[tuple[_EventT, ...], int | None]],
    tombstone_name: Callable[[_EventT], str],
    retained_receipts: Callable[
        [PluginInstallationKeyV1, str | None, str | None], tuple[PrivateDataBackupReceiptWire, ...]
    ],
    revision_domain: bytes,
    revision_prefix: str,
    label: str,
) -> PluginBackupRetentionSnapshotV1:
    """Read one Product's complete receipt-backed retention under its GC scope."""
    from loushang.foundation.windows_private_acl import WindowsPrivateDirectoryAcl
    from loushang.harness.resources.packages._private_tree_windows import (
        private_windows_directory,
    )

    status: PluginBackupRetentionStatus = "unknown"
    expiry_receipt_id: str | None = None
    trust = "verified"
    receipts: tuple[PrivateDataBackupReceiptWire, ...] = ()
    product.assert_private_data_read_authority_current()
    with product.gc_gate.read_guard():
        try:
            state = product.desired_state.snapshot().installation(key)
            state_identity = inspect_windows_product_private_directory_identity(
                product.state_root
            )
            with WindowsPrivateDirectoryAcl() as state_acl:
                with private_windows_directory(
                    product.state_root, acl=state_acl
                ) as fd:
                    if tree_io.directory_identity(fd) != state_identity:
                        raise ValueError(f"{label} expiry state changed")
                    restore = restore_factory(fd)
                    try:
                        events, staged = scan_expiry(restore)
                    finally:
                        restore._close()
            if (
                inspect_windows_product_private_directory_identity(
                    product.state_root
                )
                != state_identity
            ):
                raise ValueError(f"{label} expiry state changed")
            if staged is not None:
                raise ValueError(f"{label} expiry event needs recovery")
            latest = events[-1] if events else None
            if latest is not None and latest.plan.installation_key != key:
                raise ValueError(f"{label} expiry Installation changed")
            if latest is not None and state.latest_instance_revision_ref is None:
                raise ValueError(f"{label} expiry Product history changed")
            pending = latest is not None and latest.phase in {"started", "renamed"}
            allowed_tombstone = (
                tombstone_name(latest) if pending and latest is not None else None
            )
            if state.latest_instance_revision_ref is not None:
                receipts = retained_receipts(
                    key,
                    allowed_tombstone,
                    latest.plan.backup_id if pending and latest is not None else None,
                )
            status, expiry_receipt_id = _retention_status(
                key,
                latest,
                pending,
                receipts,
                closed_archive_phases=("renamed", "completed"),
                reappeared_error=f"{label} expired archive reappeared",
                receipt_error=f"{label} expiry receipt changed",
            )
        except (OSError, ValueError):
            trust = "untrusted"
            receipts = ()
            status = "unknown"
            expiry_receipt_id = None
        revision = _retention_revision(
            status, expiry_receipt_id, receipts, trust, domain=revision_domain
        )
    product.assert_private_data_read_authority_current()
    return _retention_snapshot(key, status, expiry_receipt_id, revision_prefix + revision)


def _retention_revision(
    status: PluginBackupRetentionStatus,
    expiry_receipt_id: str | None,
    receipts: tuple[PrivateDataBackupReceiptWire, ...],
    trust: str,
    *,
    domain: bytes,
) -> str:
    return private_data_identity_digest(
        domain,
        {
            "expiryPhase": status,
            "expiryReceiptId": expiry_receipt_id,
            "receipts": [item.to_dict() for item in receipts],
            "trust": trust,
        },
    )


def _retention_snapshot(
    key: PluginInstallationKeyV1,
    status: PluginBackupRetentionStatus,
    expiry_receipt_id: str | None,
    owner_revision: str,
) -> PluginBackupRetentionSnapshotV1:
    from loushang.harness.plugin_management.application import (
        PluginBackupRetentionRecordV1,
        PluginBackupRetentionSnapshotV1,
    )

    return PluginBackupRetentionSnapshotV1(
        owner_revision=owner_revision,
        records=(PluginBackupRetentionRecordV1(key, status, expiry_receipt_id=expiry_receipt_id),),
    )
