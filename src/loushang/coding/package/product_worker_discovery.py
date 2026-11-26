"""Internal Worker Session reader over the real Transcript discovery owner.

The reader carries no activation authority. A Product receipt owner binds its
GC gate and Session identity, then rechecks this read for each policy witness.
"""

from __future__ import annotations

from loushang.coding.session.manager import SessionManager
from loushang.harness.plugin_management.package_gc_reservation import (
    PluginPackageGcReservationJournal,
)
from loushang.harness.transcript._attached_discovery import _AttachedDiscoveryMethods

from .product_worker_policy import CodingWorkerPolicySelectionError

_MAX_ATTACHED_TRANSCRIPT_BYTES = 64 * 1024 * 1024


class CodingWorkerTranscriptDiscoveryReader(
    _AttachedDiscoveryMethods[PluginPackageGcReservationJournal, SessionManager]
):
    """Rejoin one resumed Session to current bounded Transcript discovery."""

    _gc_gate_type = PluginPackageGcReservationJournal
    _attached_session_type = SessionManager
    _attached_max_bytes = _MAX_ATTACHED_TRANSCRIPT_BYTES

    def _discovery_error(self, suffix: str) -> CodingWorkerPolicySelectionError:
        return CodingWorkerPolicySelectionError(f"coding_worker_{suffix}")


__all__ = ["CodingWorkerTranscriptDiscoveryReader"]
