"""Compatibility names for the shared Worker journal.

Windows-private append-only custody for Product Worker receipts.
"""

from loushang.harness.worker.history._receipts import (
    _CODING_RECEIPT_CODEC as _CODEC,  # noqa: F401 (legacy import)
)
from loushang.harness.worker.history._windows_record_journals import (
    CodingWindowsWorkerReceiptJournal,
)

__all__ = ["CodingWindowsWorkerReceiptJournal"]
