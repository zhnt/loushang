"""Coding's read-only Product binding for current Plugin composition preview."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.coding.composition.sets import (
    resolve_coding_composition_set as resolve_coding_composition_set,
)
from loushang.coding.control.settings_store import (
    default_global_settings_path as default_global_settings_path,
)
from loushang.coding.control.settings_store import (
    default_project_settings_path as default_project_settings_path,
)
from loushang.harness.config.agent.manager import PreviewSettingsReader
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product._coding_package_layout import (
    coding_fenced_product_exists as coding_fenced_product_exists,
)
from loushang.harness.plugin_management.current_preview import (
    _FencedProductPreviewQuery,
)
from loushang.harness.workspace.paths import WorkspaceOperationGuard

if TYPE_CHECKING:
    from loushang.coding.package.product_preview import (
        CodingFencedProductReadOnlyPreviewOwner,
    )


def _open_product_preview(
    layout: CodingPluginLifecycleStateLayout, *, workspace_guard: Callable[[], None] | None,
) -> AbstractContextManager[CodingFencedProductReadOnlyPreviewOwner]:
    from loushang.coding.package.product_preview import (
        CodingFencedProductReadOnlyPreviewOwner,
    )

    return CodingFencedProductReadOnlyPreviewOwner.open(layout, workspace_guard=workspace_guard)


_PREVIEW_SETTINGS = PreviewSettingsReader(
    global_path=default_global_settings_path,
    project_path=default_project_settings_path,
    disabled_skills_domain=b"loushang.coding.preview.disabled-skills/v1\x00",
    maximum_bytes=1024 * 1024,
)
_capture_disabled_skills = _PREVIEW_SETTINGS.disabled_skills
_read_settings_bytes = _PREVIEW_SETTINGS.read_leaf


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
    _preview_is_fenced = staticmethod(lambda layout: coding_fenced_product_exists(layout))
    _require_preview_composition = staticmethod(lambda set_id: resolve_coding_composition_set(set_id))
    _preview_owner = staticmethod(_open_product_preview)


def bind_coding_current_preview_query(
    cwd: str | Path, *, workspace_guard: Callable[[], None] | None = None
) -> CodingCurrentPreviewQuery:
    return WorkspaceOperationGuard(workspace_guard).bind_layout(
        cwd, unavailable="Plugin current preview workspace is unavailable",
        resolve_layout=resolve_coding_plugin_lifecycle_state_layout, bind=CodingCurrentPreviewQuery,
    )


__all__ = [
    "CodingCurrentPreviewError",
    "CodingCurrentPreviewQuery",
    "bind_coding_current_preview_query",
]
