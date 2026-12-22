"""Shared helpers for the machine-resource maintenance control plane."""

from __future__ import annotations

import os
import stat
from pathlib import Path

_SESSION_SUFFIX = ".jsonl"
_DIAGNOSTIC_PREFIX = "loushang-diag"
_DIAGNOSTIC_SUFFIX = ".zip"


def authority_path(path: Path) -> Path:
    """Resolve an authority's parent without hiding a link at the authority."""

    expanded = path.expanduser()
    return expanded.parent.resolve(strict=False) / expanded.name


def is_reparse_point(metadata: os.stat_result) -> bool:
    return stat.S_ISLNK(metadata.st_mode) or bool(
        getattr(metadata, "st_file_attributes", 0)
        & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    )


def owned_by_current_user(metadata: os.stat_result) -> bool:
    getuid = getattr(os, "getuid", None)
    return not callable(getuid) or metadata.st_uid == getuid()


__all__ = [
    "_DIAGNOSTIC_PREFIX",
    "_DIAGNOSTIC_SUFFIX",
    "_SESSION_SUFFIX",
    "authority_path",
    "is_reparse_point",
    "owned_by_current_user",
]
