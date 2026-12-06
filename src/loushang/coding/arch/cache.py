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
    import_fact_cache_path,
)


def default_import_fact_cache_path(
    root: str | Path,
    *,
    language: str,
    provider_version: int,
    cache_root: str | Path | None = None,
) -> Path:
    return import_fact_cache_path(
        root,
        language=language,
        provider_version=provider_version,
        cache_root=cache_root,
        default_cache_root=lambda: resolve_platform_home() / "cache" / "coding" / "arch",
    )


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
