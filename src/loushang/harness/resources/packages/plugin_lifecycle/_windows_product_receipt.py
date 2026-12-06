"""Shared native receipt binding for persisted Windows Package Product state."""

from __future__ import annotations

from pathlib import Path

from loushang.harness.resources.packages._private_receipts_windows import (
    WindowsPrivateReceiptIO,
)
from loushang.harness.resources.packages._private_tree_windows import (
    SIMPLE_WINDOWS_DIRECTORY_ATTRIBUTES,
    SIMPLE_WINDOWS_FILE_ATTRIBUTES,
)
from loushang.harness.resources.packages.plugin_lifecycle.windows_quarantine import (
    windows_rename_at,
)
from loushang.harness.sdk_surface import _restore_identity

_MAX_RECEIPT_BYTES = 4 * 1024 * 1024
_MAX_EXTENDED_RECEIPT_BYTES = 64 * 1024 * 1024
_MAX_DESIRED_BYTES = 32 * 1024 * 1024
_RECEIPT_STAGE_SUFFIX = ".stage"


class CodingWindowsPrivateReceiptError(RuntimeError):
    """A Windows Product receipt or its unpublished stage is unsafe."""


_receipt_io = WindowsPrivateReceiptIO(
    maximum_allowed_bytes=_MAX_EXTENDED_RECEIPT_BYTES,
    simple_file_attributes=SIMPLE_WINDOWS_FILE_ATTRIBUTES,
    simple_directory_attributes=SIMPLE_WINDOWS_DIRECTORY_ATTRIBUTES,
    error_type=CodingWindowsPrivateReceiptError,
    stage_suffix=_RECEIPT_STAGE_SUFFIX,
    rename=lambda directory_fd, old, new: windows_rename_at(directory_fd, old, new),
)


def read_windows_private_receipt(
    path: Path, *, maximum_bytes: int, allow_unpublished_stage: bool = False
) -> bytes | None:
    """Read one ACL-verified regular child without following a reparse point."""
    return _receipt_io.read_private_receipt(
        path,
        maximum_bytes=maximum_bytes,
        allow_unpublished_stage=allow_unpublished_stage,
    )


def read_windows_product_desired_bytes(path: Path) -> bytes | None:
    """Read the Product ledger through its private, pinned Windows parent."""
    return _receipt_io.read_ledger_bytes(path, maximum_bytes=_MAX_DESIRED_BYTES)


def write_windows_private_receipt(
    path: Path, payload: bytes, *, maximum_bytes: int = _MAX_RECEIPT_BYTES
) -> None:
    """Publish complete bytes once; exact staged retries may finish a crash."""
    _receipt_io.write_private_receipt(path, payload, maximum_bytes=maximum_bytes)


__all__ = [
    "CodingWindowsPrivateReceiptError",
    "read_windows_private_receipt",
    "read_windows_product_desired_bytes",
    "write_windows_private_receipt",
]

# Product receipt callers and persisted Python references share this owner.
_legacy_seen: set[int] = set()
for _receipt_value in (
    CodingWindowsPrivateReceiptError,
    read_windows_private_receipt,
    read_windows_product_desired_bytes,
    write_windows_private_receipt,
):
    _restore_identity(
        _receipt_value,
        __name__,
        "loushang.coding.package_legacy_windows_receipt",
        _legacy_seen,
    )
