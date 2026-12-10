"""Product-owned Windows Worker receipt issuance for one selected Session."""

from __future__ import annotations

from .product_worker_session_composition import _WORKER_RECEIPTS

CodingWindowsWorkerProductReceiptOwner = _WORKER_RECEIPTS.windows_owner
CodingWindowsWorkerCleanupEvidenceAuthority = _WORKER_RECEIPTS.windows_evidence
_WINDOWS_PREPARATION = _WORKER_RECEIPTS.windows_preparation


__all__ = [
    "CodingWindowsWorkerProductReceiptOwner",
]
