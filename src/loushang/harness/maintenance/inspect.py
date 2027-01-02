"""Bounded read-only inspection for the machine-resource maintenance control plane."""

from __future__ import annotations

import os
import stat
from pathlib import Path

from loushang.harness.maintenance._shared import is_reparse_point
from loushang.harness.maintenance.types import (
    DEFAULT_MACHINE_RESOURCE_SCAN_DEPTH,
    DEFAULT_MACHINE_RESOURCE_SCAN_ENTRIES,
    MachineResourceLayout,
    MachineResourcePath,
    MachineResourceStatus,
    MachineResourceStatusSnapshot,
)


def inspect_machine_resources(
    layout: MachineResourceLayout,
    *,
    max_entries: int = DEFAULT_MACHINE_RESOURCE_SCAN_ENTRIES,
    max_depth: int = DEFAULT_MACHINE_RESOURCE_SCAN_DEPTH,
) -> MachineResourceStatusSnapshot:
    """Return a bounded read-only inventory without following links."""

    if max_entries < 1 or max_depth < 0:
        raise ValueError("machine resource scan bounds are invalid")
    return MachineResourceStatusSnapshot(
        tuple(
            _inspect_resource_path(
                resource,
                max_entries=max_entries,
                max_depth=max_depth,
            )
            for resource in layout.resources
        )
    )


def status_for(
    layout: MachineResourceLayout, resource_id: str
) -> MachineResourceStatus:
    resource = next(
        resource for resource in layout.resources if resource.resource_id == resource_id
    )
    return _inspect_resource_path(
        resource,
        max_entries=DEFAULT_MACHINE_RESOURCE_SCAN_ENTRIES,
        max_depth=2,
    )


def _inspect_resource_path(
    resource: MachineResourcePath,
    *,
    max_entries: int,
    max_depth: int,
) -> MachineResourceStatus:
    try:
        root_metadata = resource.path.lstat()
    except FileNotFoundError:
        return MachineResourceStatus(resource, "missing")
    except OSError as error:
        return MachineResourceStatus(resource, "partial", errors=(str(error),))
    if is_reparse_point(root_metadata):
        return MachineResourceStatus(
            resource,
            "unsafe",
            errors=("resource root is a symbolic link or reparse point",),
        )
    if stat.S_ISREG(root_metadata.st_mode):
        return MachineResourceStatus(
            resource, "available", files=1, bytes=root_metadata.st_size
        )
    if not stat.S_ISDIR(root_metadata.st_mode):
        return MachineResourceStatus(
            resource,
            "unsafe",
            errors=("resource root is not a regular file or directory",),
        )
    files = 0
    directories = 1
    total_bytes = 0
    inspected = 0
    errors: list[str] = []
    truncated = False
    pending: list[tuple[Path, int]] = [(resource.path, 0)]
    while pending:
        directory, depth = pending.pop()
        if depth >= max_depth:
            truncated = True
            continue
        try:
            with os.scandir(directory) as entries:
                for entry in entries:
                    if inspected >= max_entries:
                        truncated = True
                        pending.clear()
                        break
                    inspected += 1
                    try:
                        metadata = entry.stat(follow_symlinks=False)
                    except OSError as error:
                        errors.append(f"{entry.path}: {error}")
                        continue
                    if is_reparse_point(metadata):
                        continue
                    if stat.S_ISDIR(metadata.st_mode):
                        directories += 1
                        pending.append((Path(entry.path), depth + 1))
                    elif stat.S_ISREG(metadata.st_mode):
                        files += 1
                        total_bytes += metadata.st_size
        except OSError as error:
            errors.append(f"{directory}: {error}")
            continue
    return MachineResourceStatus(
        resource,
        "partial" if errors or truncated else "available",
        files=files,
        directories=directories,
        bytes=total_bytes,
        truncated=truncated,
        errors=tuple(errors[:20]),
    )


__all__ = ["inspect_machine_resources", "status_for"]
