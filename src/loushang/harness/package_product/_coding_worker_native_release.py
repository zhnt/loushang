"""Read one generated Linux H6 release as inert Worker closure evidence.

The release directory is a build input, not an installed native distribution.
This reader cannot issue a Product receipt or authorize a Worker launch.
"""

from __future__ import annotations

from pathlib import Path

from loushang.harness.package_product._linux_worker_native_release import (
    _LinuxReleaseRootReadBinding,
)
from loushang.harness.plugin_management.package_gc_reservation import (
    PluginPackageGcReservationJournal,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.worker._linux_native_release import _LinuxNativeReleaseVerifier
from loushang.harness.worker.product_facts import (
    CodingWorkerNativeClosureV1,
)

_SOURCE = (
    Path(__file__).resolve().parents[2]
    / "hosting/native/contained_launcher_linux_x86_64.c"
)


class CodingWorkerNativeClosureReadError(RuntimeError):
    """The Product-bound native closure is unavailable or changed."""


class CodingWorkerNativeReleaseError(CodingWorkerNativeClosureReadError):
    """The generated release cannot supply exact native closure facts."""


class CodingLinuxWorkerReleaseCatalogReader(_LinuxReleaseRootReadBinding):
    """Reopen generated build bytes under the Product GC gate identity.

    This candidate accepts a caller-selected private release directory. A
    production reader must instead bind an installed platform distribution.
    """

    def __init__(
        self,
        *,
        release_root: Path,
        gc_gate: PluginPackageGcReservationJournal,
    ) -> None:
        super().__init__(release_root, gc_gate, label="Worker release")

    def current_closure(self) -> CodingWorkerNativeClosureV1:
        return _release_verifier().generated_closure(self._root)


def _release_verifier() -> _LinuxNativeReleaseVerifier[CodingWorkerNativeClosureV1]:
    return _LinuxNativeReleaseVerifier(
        source_path=_SOURCE,
        error_type=CodingWorkerNativeReleaseError,
        closure_type=CodingWorkerNativeClosureV1,
    )


_restore_identity(
    CodingWorkerNativeClosureReadError, __name__,
    "loushang.coding.package_product_worker_policy", set(),
)


_seen_exports: set[int] = set()
for _export in (
    CodingWorkerNativeReleaseError,
    CodingLinuxWorkerReleaseCatalogReader,
    _release_verifier,
):
    _restore_identity(_export, __name__, "loushang.coding.package_product_worker_native_release", _seen_exports)
