"""Shared filesystem helpers for the machine-resource maintenance control plane."""

from __future__ import annotations

import os
import stat
from collections.abc import Sequence
from pathlib import Path

from loushang.harness.maintenance._shared import (
    _SESSION_SUFFIX,
    is_reparse_point,
    owned_by_current_user,
)
from loushang.harness.maintenance.types import (
    DEFAULT_MACHINE_RESOURCE_MIGRATION_TRANSCRIPT_BYTES,
    DEFAULT_MACHINE_RESOURCE_SCAN_ENTRIES,
)


def read_stable_regular_file(path: Path, metadata: os.stat_result) -> bytes:
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
    descriptor = os.open(path, flags)
    try:
        before = os.fstat(descriptor)
        if (
            not stat.S_ISREG(before.st_mode)
            or is_reparse_point(metadata)
            or not owned_by_current_user(before)
            or not os.path.samestat(metadata, before)
        ):
            raise ValueError("migration source identity changed")
        if before.st_size > DEFAULT_MACHINE_RESOURCE_MIGRATION_TRANSCRIPT_BYTES:
            raise ValueError("migration transcript exceeds its size limit")
        chunks: list[bytes] = []
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            chunks.append(chunk)
            if (
                sum(len(item) for item in chunks)
                > DEFAULT_MACHINE_RESOURCE_MIGRATION_TRANSCRIPT_BYTES
            ):
                raise ValueError("migration transcript exceeds its size limit")
        after = os.fstat(descriptor)
        if (
            (before.st_dev, before.st_ino) != (after.st_dev, after.st_ino)
            or before.st_size != after.st_size
            or before.st_mtime_ns != after.st_mtime_ns
            or before.st_ctime_ns != after.st_ctime_ns
        ):
            raise ValueError("migration source changed while being read")
        return b"".join(chunks)
    finally:
        os.close(descriptor)


def same_file_content(path: Path, expected: bytes) -> bool:
    try:
        metadata = path.lstat()
        return read_stable_regular_file(path, metadata) == expected
    except (OSError, ValueError):
        return False


def managed_file_candidates(
    directory: Path,
    *,
    prefix: str,
    suffix: str,
) -> tuple[int, int, int, bool]:
    count = total = skipped = 0
    try:
        metadata = directory.lstat()
    except FileNotFoundError:
        return 0, 0, 0, True
    except OSError:
        return 0, 0, 1, False
    if (
        not stat.S_ISDIR(metadata.st_mode)
        or is_reparse_point(metadata)
        or not owned_by_current_user(metadata)
    ):
        return 0, 0, 1, False
    try:
        with os.scandir(directory) as entries:
            for index, entry in enumerate(entries):
                if index >= DEFAULT_MACHINE_RESOURCE_SCAN_ENTRIES:
                    return count, total, skipped, False
                try:
                    metadata = entry.stat(follow_symlinks=False)
                except OSError:
                    skipped += 1
                    continue
                if (
                    entry.name.startswith(prefix)
                    and entry.name.endswith(suffix)
                    and stat.S_ISREG(metadata.st_mode)
                    and not is_reparse_point(metadata)
                    and owned_by_current_user(metadata)
                ):
                    count += 1
                    total += metadata.st_size
                else:
                    skipped += 1
    except OSError:
        return count, total, skipped + 1, False
    return count, total, skipped, True


def compatibility_session_sources(root: Path) -> tuple[tuple[Path, ...], bool]:
    try:
        metadata = root.lstat()
    except FileNotFoundError:
        return (), False
    if (
        not stat.S_ISDIR(metadata.st_mode)
        or is_reparse_point(metadata)
        or not owned_by_current_user(metadata)
    ):
        raise ValueError("compatibility session root is not a safe owned directory")
    selected: list[Path] = []
    truncated = False
    with os.scandir(root) as entries:
        for index, entry in enumerate(entries):
            if index >= DEFAULT_MACHINE_RESOURCE_SCAN_ENTRIES:
                truncated = True
                break
            if entry.name.endswith(_SESSION_SUFFIX):
                selected.append(Path(entry.path))
    return tuple(sorted(selected)), truncated


def require_migration_blob_budget(references: Sequence[object]) -> None:
    from loushang.harness.maintenance.types import (
        DEFAULT_MACHINE_RESOURCE_MIGRATION_BLOB_BYTES,
    )

    total = 0
    for reference in references:
        size = getattr(reference, "size_bytes", None)
        if isinstance(size, bool) or not isinstance(size, int) or size < 0:
            raise ValueError("migration blob size is invalid")
        if size > DEFAULT_MACHINE_RESOURCE_MIGRATION_BLOB_BYTES:
            raise ValueError("migration blob exceeds its per-blob size limit")
        total += size
        if total > DEFAULT_MACHINE_RESOURCE_MIGRATION_BLOB_BYTES:
            raise ValueError("migration blobs exceed their aggregate size limit")


__all__ = [
    "compatibility_session_sources",
    "managed_file_candidates",
    "read_stable_regular_file",
    "require_migration_blob_budget",
    "same_file_content",
]
