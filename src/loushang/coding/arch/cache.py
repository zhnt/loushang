"""Coding CLI cache defaults and compatibility imports."""

from __future__ import annotations

from pathlib import Path

from loushang.harness.resources.layout import resolve_platform_home
from loushang.harness.tools.workspace.import_graph.cache import (
    IMPORT_FACT_CACHE_SCHEMA_VERSION,
    CachedImportFile,
    ImportFactCache,
    ImportFactCacheNamespace,
    ImportFactCacheSnapshot,
    ImportFileFingerprint,
    fingerprint_source,
    import_cache_root_id,
)


def default_import_fact_cache_path(
    root: str | Path,
    *,
    language: str,
    provider_version: int,
    cache_root: str | Path | None = None,
) -> Path:
    normalized_language = _cache_path_segment(language, "language")
    if provider_version < 1:
        raise ValueError("provider_version must be at least 1")
    base = (
        resolve_platform_home() / "cache" / "coding" / "arch"
        if cache_root is None
        else Path(cache_root).expanduser()
    )
    root_id = import_cache_root_id(root)
    filename = f"{normalized_language}-facts-v{provider_version}.json"
    return base.resolve(strict=False) / root_id / filename


def _cache_path_segment(value: str, field_name: str) -> str:
    normalized = value.strip()
    if (
        not normalized
        or normalized in {".", ".."}
        or "/" in normalized
        or "\\" in normalized
    ):
        raise ValueError(f"{field_name} must be a non-empty path segment")
    return normalized

__all__ = [
    "IMPORT_FACT_CACHE_SCHEMA_VERSION",
    "CachedImportFile",
    "ImportFactCache",
    "ImportFactCacheNamespace",
    "ImportFactCacheSnapshot",
    "ImportFileFingerprint",
    "default_import_fact_cache_path",
    "fingerprint_source",
    "import_cache_root_id",
]
