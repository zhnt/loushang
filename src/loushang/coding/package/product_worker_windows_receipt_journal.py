"""Windows-private append-only custody for Product Worker receipts."""

from __future__ import annotations

from loushang.harness.worker.history._windows_record_journals import (
    WindowsReceiptRecords,
)

from .product_worker_receipt import (
    _CODEC,
    CodingWorkerReceiptError,
    CodingWorkerReceiptRecordV1,
    _receipt_decode_limits,
)


class CodingWindowsWorkerReceiptJournal(
    WindowsReceiptRecords[CodingWorkerReceiptRecordV1]
):
    """Keep one Product scope's issued receipts under a pinned Windows root."""

    _failure = staticmethod(
        lambda code: CodingWorkerReceiptError("coding_worker_receipt_" + code)
    )
    _decode_limits = staticmethod(_receipt_decode_limits)
    _decode_error = CodingWorkerReceiptError
    _record_codec = _CODEC
    _record_type = CodingWorkerReceiptRecordV1


__all__ = ["CodingWindowsWorkerReceiptJournal"]
