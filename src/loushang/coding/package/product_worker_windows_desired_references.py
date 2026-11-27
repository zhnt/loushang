"""Read-only Desired State reference join for Windows Worker history cutover.

The Product must supply the Desired capture behind its GC guard. This review
binds historical receipts to selected Package revisions but cannot commit a
checkpoint, switch readers, or retire source bytes.
"""

from __future__ import annotations

from loushang.harness.package_product._windows_worker_references import (
    _WindowsDesiredReferenceMethods,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)

from .product_worker_windows_history_preparation import (
    CodingWindowsWorkerHistoryPreparationV1,
)
from .product_worker_windows_history_sources import (
    CodingWindowsWorkerHistorySemanticReadV1 as CodingWindowsWorkerHistorySemanticReadV1,
)
from .product_worker_windows_receipt_base import (
    CodingWindowsWorkerReceiptSemanticBaseV1,
)


@compatibility_record
class CodingWindowsWorkerDesiredReferenceReviewV1(_WindowsDesiredReferenceMethods):
    _preparation_type = CodingWindowsWorkerHistoryPreparationV1
    _receipt_base_type = CodingWindowsWorkerReceiptSemanticBaseV1
    """Exact selected-revision references from one retained Desired history."""

    _product_id = "coding"
    _installation_scope = "workspace"



__all__ = ["CodingWindowsWorkerDesiredReferenceReviewV1"]
