"""Durable Windows Worker launch intent and its shared Product reader."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product.worker.windows.attempt import (
    WindowsProductWorkerIntentRecords,
)
from loushang.harness.resources.packages.plugin_lifecycle._windows_product_receipt import (
    _MAX_RECEIPT_BYTES,
    _receipt_io,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.history._base_codec import bind_history_schema
from loushang.harness.worker.history._windows_launch_intent_base import (
    WindowsLaunchIntentMethods,
)

_MAX_BYTES = 4096


class CodingWindowsWorkerLaunchIntentError(WorkerOperationError):
    pass


@bind_history_schema
@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerLaunchIntentV1(WindowsLaunchIntentMethods):
    _wire_error_type = CodingWindowsWorkerLaunchIntentError
    _wire_error_code = "coding_worker_launch_intent_invalid"
    _fingerprint_domain = b"loushang.coding-windows-worker-launch-intent/v1\x00"

    @classmethod
    def _wire_maximum(cls) -> int:
        return _MAX_BYTES


_INTENT_RECORDS = WindowsProductWorkerIntentRecords(
    _product_id="coding",
    _io=_receipt_io,
    record_type=CodingWindowsWorkerLaunchIntentV1,
    _maximum_bytes=_MAX_BYTES,
    _maximum_attempts=1024,
    _error_type=CodingWindowsWorkerLaunchIntentError,
    _error_prefix="coding_worker_launch_intent",
    _write_maximum_bytes=_MAX_RECEIPT_BYTES,
)


_seen: set[int] = set()
for _value in (
    CodingWindowsWorkerLaunchIntentError,
    CodingWindowsWorkerLaunchIntentV1,
):
    _restore_identity(_value, __name__, "loushang.coding.package_product_worker_windows_launch_intent", _seen)

__all__ = ["CodingWindowsWorkerLaunchIntentError", "CodingWindowsWorkerLaunchIntentV1"]


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_worker_launch_intent"
)
