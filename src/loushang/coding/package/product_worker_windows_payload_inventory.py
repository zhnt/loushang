"""Read-only Product inventory of Windows Worker payload attempt directories.

An inventory entry is debt, not evidence that its contents may be launched or
deleted. The future materializer and recovery owner must join its attempt ID
to the Supervisor, native provisioning, Job, and Package lease histories.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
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


def inspect_coding_windows_product_worker_payload_attempts(
    product: WindowsLocalWheelProductSessionOwner,
) -> tuple[CodingWindowsWorkerPayloadAttemptV1, ...]:
    """List every retained payload attempt through the current Product root."""
    from .product_worker_windows_recovery_inventory import _HISTORY_INVENTORY

    return cast(
        tuple[CodingWindowsWorkerPayloadAttemptV1, ...],
        _HISTORY_INVENTORY.inspect_payloads(product),
    )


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
    "inspect_coding_windows_product_worker_payload_attempts",
]
