"""Coding's read-only Product binding for current Plugin composition preview."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.coding.composition.sets import (
    resolve_coding_composition_set as resolve_coding_composition_set,
)
from loushang.coding.control.settings_store import coding_workspace_settings_paths
from loushang.harness.config.agent.manager import PreviewSettingsReader
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product._coding_package_layout import (
    coding_fenced_product_exists as coding_fenced_product_exists,
)
from loushang.harness.plugin_management.current_preview import (
    _FencedProductPreviewQuery,
)

if TYPE_CHECKING:
    from loushang.coding.package.product_preview import (
        CodingFencedProductReadOnlyPreviewOwner,
    )


def _open_fenced_preview(
    layout: CodingPluginLifecycleStateLayout,
    *,
    workspace_guard: Callable[[], None] | None,
) -> CodingFencedProductReadOnlyPreviewOwner:
    from loushang.coding.package.product_preview import (
        CodingFencedProductReadOnlyPreviewOwner,
    )

    return CodingFencedProductReadOnlyPreviewOwner.open(layout, workspace_guard=workspace_guard)


_PREVIEW_SETTINGS = PreviewSettingsReader(
    settings_paths=coding_workspace_settings_paths,
    disabled_skills_domain=b"loushang.coding.preview.disabled-skills/v1\x00",
    maximum_bytes=1024 * 1024,
)


class CodingCurrentPreviewError(RuntimeError):
    """Finite, path-free Product failure for the read-only preview adapter."""

    def __init__(self, *, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class CodingCurrentPreviewQuery(_FencedProductPreviewQuery[CodingPluginLifecycleStateLayout]):
    workspace: Path
    layout: CodingPluginLifecycleStateLayout
    workspace_guard: Callable[[], None] | None = None

    _preview_product_id = CODING_PRODUCT_ID
    _preview_settings = _PREVIEW_SETTINGS

    _preview_error = staticmethod(lambda code: CodingCurrentPreviewError(code=code))
    _preview_is_fenced = staticmethod(coding_fenced_product_exists)
    _require_preview_composition = staticmethod(resolve_coding_composition_set)
    _preview_owner = staticmethod(_open_fenced_preview)


__all__ = [
    "CodingCurrentPreviewError",
    "CodingCurrentPreviewQuery",
]
