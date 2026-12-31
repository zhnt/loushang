"""Compatibility exports for worker.windows.payload_inventory."""

from .worker.windows.payload_inventory import _MAX_ATTEMPTS as _MAX_ATTEMPTS
from .worker.windows.payload_inventory import (
    CodingWindowsWorkerPayloadAttemptV1 as CodingWindowsWorkerPayloadAttemptV1,
)
from .worker.windows.payload_inventory import (
    CodingWindowsWorkerPayloadInventoryError as CodingWindowsWorkerPayloadInventoryError,
)
from .worker.windows.payload_inventory import _legacy_seen as _legacy_seen
from .worker.windows.payload_inventory import (
    inspect_windows_worker_payload_stages as inspect_windows_worker_payload_stages,
)
from .worker.windows.payload_inventory import os as os

__all__ = [
    "CodingWindowsWorkerPayloadAttemptV1",
    "CodingWindowsWorkerPayloadInventoryError",
]
