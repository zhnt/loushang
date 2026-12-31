"""Read-only Product inventory of Windows Worker payload attempt directories.

An inventory entry is debt, not evidence that its contents may be launched or
deleted. The future materializer and recovery owner must join its attempt ID
to the Supervisor, native provisioning, Job, and Package lease histories.
"""

from __future__ import annotations

import os as os
from dataclasses import dataclass
from pathlib import Path

from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.payload._windows_stage_io import (
    inventory_windows_payload_stages,
)

_MAX_ATTEMPTS = 1024


class CodingWindowsWorkerPayloadInventoryError(WorkerOperationError):
    pass


@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerPayloadAttemptV1:
    attempt_id: str
    directory_identity: tuple[int, int]


def inspect_windows_worker_payload_stages(
    state_root: Path, *, directory_fd: int
) -> tuple[CodingWindowsWorkerPayloadAttemptV1, ...]:
    """Inventory names and direct directory identities without trusting content."""
    return inventory_windows_payload_stages(
        state_root,
        platform=os.name,
        directory_fd=directory_fd,
        record_type=CodingWindowsWorkerPayloadAttemptV1,
        maximum_attempts=lambda: _MAX_ATTEMPTS,
        error_type=CodingWindowsWorkerPayloadInventoryError,
        error_prefix="coding_worker_payload",
    )


__all__ = [
    "CodingWindowsWorkerPayloadAttemptV1",
    "CodingWindowsWorkerPayloadInventoryError",
]


_legacy_seen: set[int] = set()
for _value in (
    CodingWindowsWorkerPayloadInventoryError,
    CodingWindowsWorkerPayloadAttemptV1,
    inspect_windows_worker_payload_stages,
):
    _restore_identity(
        _value,
        __name__,
        "loushang.coding.package_product_worker_windows_payload_inventory",
        _legacy_seen,
    )


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_worker_payload_inventory"
)
