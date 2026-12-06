"""Closed Product backup kinds for the current Coding Plugin release.

Coding's retained backup owner archives only Arch Installation private data.
No Product route can retain a Worker attempt in this release. A later Worker
backup kind must change this authority before its writer can be admitted; a
checkpoint can then refuse an earlier topology revision on reopen.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import Literal as Literal

from loushang.harness.package_product._backup_topology import (
    ProductBackupTopology,
    WorkerBackupAbsenceFields,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management.package_gc_reservation import (
    PluginPackageGcReservationJournal,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)
from loushang.harness.resources.packages.plugin_lifecycle._windows_product_receipt import (
    _receipt_io as _windows_receipt_io,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.resources.packages.product_windows_epoch_guard import (
    PackageProductWindowsFencedRuntimeOwner,
)

_ARCH_BACKUP_KIND = "arch_private_data"
_ARCH_BACKUP_KIND_ERROR = "Coding Arch backup kind is not admitted"
_WORKER_BACKUP_KIND = "worker_attempt"
_SUPPORTED_BACKUP_KINDS = (_ARCH_BACKUP_KIND,)
_FILE_NAME = "coding-backup-types.json"
_MAX_BYTES = 4096
_MAX_INVENTORY = 131072


_TOPOLOGY = ProductBackupTopology(
    product_id="coding",
    product_label="Coding",
    supported_kinds=lambda: _SUPPORTED_BACKUP_KINDS,
    file_name=_FILE_NAME,
    maximum_bytes=_MAX_BYTES,
    maximum_inventory=_MAX_INVENTORY,
    revision_prefix="coding-product-backup-types:",
    revision_domain=b"loushang.coding-product-backup-types/v1\0",
    windows_receipts=_windows_receipt_io,
)
_topology_bytes = _TOPOLOGY.wire_bytes
_read_topology = _TOPOLOGY.read


def ensure_coding_product_backup_types(
    *,
    state_root: Path,
    scope_id: str,
    epoch_runtime: (
        PackageProductPosixFencedRuntimeOwner | PackageProductWindowsFencedRuntimeOwner
    ),
    gc_gate: PluginPackageGcReservationJournal,
    before_load: Callable[[], None] | None = None,
    require_current_admission: Callable[[], None] | None = None,
) -> None:
    """Publish the closed backup owner set before any Worker history exists."""

    _TOPOLOGY.ensure(
        state_root=state_root,
        scope_id=scope_id,
        epoch_runtime=epoch_runtime,
        gc_gate=gc_gate,
        before_load=before_load,
        require_current_admission=require_current_admission,
    )


@compatibility_record
class CodingWorkerBackupReferenceObservationV1(WorkerBackupAbsenceFields):
    """Product backup topology observation, with no pruning authority."""

    def __post_init__(self) -> None:
        _TOPOLOGY.validate_worker_backup_absence(self)


def require_coding_arch_backup_writer(
    product: PosixLocalWheelProductSessionOwner | WindowsLocalWheelProductSessionOwner,
) -> None:
    """Bind every current Coding backup writer to the closed Arch kind."""

    _TOPOLOGY.require_writer(
        product, kind=_ARCH_BACKUP_KIND, kind_error=_ARCH_BACKUP_KIND_ERROR,
    )


_require_arch_backup_kind = partial(
    _TOPOLOGY.require_kind, _ARCH_BACKUP_KIND, error=_ARCH_BACKUP_KIND_ERROR,
)


def observe_coding_worker_backup_references_under_gc_guard(
    product: PosixLocalWheelProductSessionOwner | WindowsLocalWheelProductSessionOwner,
    *,
    attempt_id: str,
) -> CodingWorkerBackupReferenceObservationV1:
    """Attest that the current Product has no Worker-attempt backup writer.

    The caller holds Product quiescence and the GC/Desired State gate. This
    attests only the current versioned Product backup topology, not external
    workspace copies or any future Worker backup kind.
    """

    return _TOPOLOGY.observe_worker_backup_absence(
        product, attempt_id=attempt_id, worker_kind=_WORKER_BACKUP_KIND,
        observation=CodingWorkerBackupReferenceObservationV1,
    )


__all__ = [
    "CodingWorkerBackupReferenceObservationV1",
    "ensure_coding_product_backup_types",
    "observe_coding_worker_backup_references_under_gc_guard",
    "require_coding_arch_backup_writer",
]
