"""Internal Worker Session reader over the real Transcript discovery owner.

The reader carries no activation authority. A Product receipt owner binds its
GC gate and Session identity, then rechecks this read for each policy witness.
"""

from __future__ import annotations

from loushang.coding.session.manager import SessionManager
from loushang.harness.package_product._worker_product_authority import (
    _CodingWorkerTranscriptDiscovery,
)


class CodingWorkerTranscriptDiscoveryReader(_CodingWorkerTranscriptDiscovery[SessionManager]):
    """Rejoin one resumed Session to current bounded Transcript discovery."""

    _attached_session_type = SessionManager


__all__ = ["CodingWorkerTranscriptDiscoveryReader"]
