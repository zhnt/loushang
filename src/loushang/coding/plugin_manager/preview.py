"""Read-only Coding Plugin preview entry points."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from loushang.harness.config.store import read_plugin_preview_settings_leaf

if TYPE_CHECKING:
    from ._preview_query import (
        CodingCurrentPreviewError as CodingCurrentPreviewError,
    )
    from ._preview_query import (
        CodingCurrentPreviewQuery as CodingCurrentPreviewQuery,
    )
    from ._preview_query import (
        bind_coding_current_preview_query as bind_coding_current_preview_query,
    )

_PREVIEW_MAXIMUM_BYTES = 1024 * 1024


def _read_settings_bytes(path: Path) -> bytes | None:
    return read_plugin_preview_settings_leaf(path, maximum_bytes=_PREVIEW_MAXIMUM_BYTES)


__all__ = [
    "CodingCurrentPreviewError",
    "CodingCurrentPreviewQuery",
    "bind_coding_current_preview_query",
]

_QUERY_EXPORTS = frozenset({
    *__all__, "_PREVIEW_SETTINGS", "_capture_disabled_skills",
    "CODING_PRODUCT_ID", "CodingPluginLifecycleStateLayout", "PreviewSettingsReader",
    "coding_fenced_product_exists", "resolve_coding_plugin_lifecycle_state_layout",
    "resolve_coding_composition_set", "default_global_settings_path", "default_project_settings_path",
})


def __getattr__(name: str) -> object:
    if name == "CodingFencedProductReadOnlyPreviewOwner":
        from loushang.coding.package.product_preview import (
            CodingFencedProductReadOnlyPreviewOwner,
        )

        return CodingFencedProductReadOnlyPreviewOwner
    if name in _QUERY_EXPORTS:
        from . import _preview_query

        return getattr(_preview_query, name)
    raise AttributeError(name)
