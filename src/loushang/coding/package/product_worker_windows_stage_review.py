"""Coding entry for the shared Windows Worker stage reviews."""

from loushang.foundation.windows_private_acl import (
    WindowsPrivateDirectoryAcl as WindowsPrivateDirectoryAcl,
)
from loushang.harness.package_product._coding_windows_worker_retirement import (
    CodingWindowsWorkerStageReviewError as CodingWindowsWorkerStageReviewError,
)
from loushang.harness.package_product._coding_windows_worker_retirement import (
    CodingWindowsWorkerStageReviewV1 as CodingWindowsWorkerStageReviewV1,
)
from loushang.harness.package_product._coding_windows_worker_retirement import (
    bind_stage_reviews,
)

from .product_worker_windows_recovery_inventory import _HISTORY_INVENTORY

_STAGE_REVIEWS = bind_stage_reviews(_HISTORY_INVENTORY)

__all__ = ["CodingWindowsWorkerStageReviewError", "CodingWindowsWorkerStageReviewV1"]
