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

from loushang.harness.package_product.private_data.topology import (
    _CODING_BACKUP_TOPOLOGY_FILE as _FILE_NAME,  # noqa: F401 (legacy topology probe)
)
from loushang.harness.package_product.private_data.topology import (
    CodingWorkerBackupReferenceObservationV1 as CodingWorkerBackupReferenceObservationV1,
)
from loushang.harness.package_product.private_data.topology import (
    bind_coding_backup_topology,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner as PosixLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management.package_gc_reservation import (
    PluginPackageGcReservationJournal as PluginPackageGcReservationJournal,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner as PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.resources.packages.product_windows_epoch_guard import (
    PackageProductWindowsFencedRuntimeOwner as PackageProductWindowsFencedRuntimeOwner,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities

_ARCH_BACKUP_KIND = "arch_private_data"
_ARCH_BACKUP_KIND_ERROR = "Coding Arch backup kind is not admitted"
_WORKER_BACKUP_KIND = "worker_attempt"
_SUPPORTED_BACKUP_KINDS = (_ARCH_BACKUP_KIND,)
_TOPOLOGY = bind_coding_backup_topology(lambda: _SUPPORTED_BACKUP_KINDS)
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

for _operation in (
    ensure_coding_product_backup_types,
    require_coding_arch_backup_writer,
    observe_coding_worker_backup_references_under_gc_guard,
):
    _restore_identity(_operation, __name__, "loushang.coding.package_product_backup_types", set())


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_backup_topology"
)
