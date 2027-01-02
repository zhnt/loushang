"""Compatibility exports for worker.windows.payload_inventory."""

from .worker.windows import payload_inventory as _impl
from .worker.windows.payload_inventory import __all__ as __all__

CodingWindowsWorkerPayloadAttemptV1 = _impl.CodingWindowsWorkerPayloadAttemptV1
CodingWindowsWorkerPayloadInventoryError = _impl.CodingWindowsWorkerPayloadInventoryError
_MAX_ATTEMPTS = _impl._MAX_ATTEMPTS
_legacy_seen = _impl._legacy_seen
inspect_windows_worker_payload_stages = _impl.inspect_windows_worker_payload_stages
os = _impl.os
