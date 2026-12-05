"""Read-only, exact stage review after a Windows Worker crash lease is repaired."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.worker.history._base_codec import bind_history_schema
from loushang.harness.worker.history._windows_stage_review_wire import (
    _WindowsCrashStageReviewMethods,
)

from .product_worker_windows_stage_review import FileIdentity as FileIdentity


@bind_history_schema
@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerCrashStageReviewV1(_WindowsCrashStageReviewMethods):
    _fingerprint_domain = b"loushang.coding-windows-worker-crash-stage-review/v1\x00"


__all__ = [
    "CodingWindowsWorkerCrashStageReviewV1",
]
