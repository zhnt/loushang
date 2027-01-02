"""Read-only Desired State reference join for Windows Worker history cutover.

The Product must supply the Desired capture behind its GC guard. This review
binds historical receipts to selected Package revisions but cannot commit a
checkpoint, switch readers, or retire source bytes.
"""

from __future__ import annotations

from loushang.harness.package_product.worker.windows.history_preparation import (
    CodingWindowsWorkerHistoryPreparationV1,
)
from loushang.harness.package_product.worker.windows.receipt_base import (
    CodingWindowsWorkerReceiptSemanticBaseV1,
)
from loushang.harness.package_product.worker.windows.references import (
    _WindowsDesiredReferenceMethods,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities


@compatibility_record
class CodingWindowsWorkerDesiredReferenceReviewV1(_WindowsDesiredReferenceMethods):
    _preparation_type = CodingWindowsWorkerHistoryPreparationV1
    _receipt_base_type = CodingWindowsWorkerReceiptSemanticBaseV1
    """Exact selected-revision references from one retained Desired history."""

    _product_id = "coding"
    _installation_scope = "workspace"


__all__ = ["CodingWindowsWorkerDesiredReferenceReviewV1"]


_restore_identity(
    CodingWindowsWorkerDesiredReferenceReviewV1, __name__, "loushang.coding.package_product_worker_windows_desired_references", set()
)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_worker_desired_references"
)
