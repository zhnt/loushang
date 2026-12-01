"""Closed Product backup kinds for the current Coding Plugin release.

Coding's retained backup owner archives only Arch Installation private data.
No Product route can retain a Worker attempt in this release. A later Worker
backup kind must change this authority before its writer can be admitted; a
checkpoint can then refuse an earlier topology revision on reopen.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from loushang.harness.package_product._backup_topology import ProductBackupTopology
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management.package_gc_reservation import (
    PluginPackageGcReservationJournal,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.resources.packages.product_windows_epoch_guard import (
    PackageProductWindowsFencedRuntimeOwner,
)

from .legacy_windows_receipt import _receipt_io as _windows_receipt_io

_ATTEMPT = re.compile(r"[0-9a-f]{32}\Z")
_ARCH_BACKUP_KIND = "arch_private_data"
_WORKER_BACKUP_KIND = "worker_attempt"
_SUPPORTED_BACKUP_KINDS = (_ARCH_BACKUP_KIND,)
_FILE_NAME = "coding-backup-types.json"
_MAX_BYTES = 4096
_MAX_INVENTORY = 131072
_OWNER_REVISION = re.compile(r"coding-product-backup-types:[0-9a-f]{64}\Z")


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


@dataclass(frozen=True, slots=True)
class CodingWorkerBackupReferenceObservationV1:
    """Product backup topology observation, with no pruning authority."""

    attempt_id: str
    owner_revision: str
    worker_backup_supported: Literal[False]
    references: tuple[()]

    def __post_init__(self) -> None:
        if (
            type(self.attempt_id) is not str
            or _ATTEMPT.fullmatch(self.attempt_id) is None
            or type(self.owner_revision) is not str
            or _OWNER_REVISION.fullmatch(self.owner_revision) is None
            or self.worker_backup_supported is not False
            or self.references != ()
        ):
            raise ValueError("Coding Worker backup observation is invalid")


def require_coding_arch_backup_writer(
    product: PosixLocalWheelProductSessionOwner | WindowsLocalWheelProductSessionOwner,
) -> None:
    """Bind every current Coding backup writer to the closed Arch kind."""

    _TOPOLOGY.require_writer(product)
    _require_arch_backup_kind()


def _require_arch_backup_kind() -> None:
    if _ARCH_BACKUP_KIND not in _SUPPORTED_BACKUP_KINDS:
        raise ValueError("Coding Arch backup kind is not admitted")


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

    owner_revision = _TOPOLOGY.read_for_worker(product, attempt_id=attempt_id)
    if _WORKER_BACKUP_KIND in _SUPPORTED_BACKUP_KINDS:
        raise ValueError("Coding Worker backup references need an owner inventory")
    return CodingWorkerBackupReferenceObservationV1(
        attempt_id=attempt_id,
        owner_revision=owner_revision,
        worker_backup_supported=False,
        references=(),
    )


__all__ = [
    "CodingWorkerBackupReferenceObservationV1",
    "ensure_coding_product_backup_types",
    "observe_coding_worker_backup_references_under_gc_guard",
    "require_coding_arch_backup_writer",
]
