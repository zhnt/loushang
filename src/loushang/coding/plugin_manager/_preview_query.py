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
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.workspace.paths import WorkspaceOperationGuard

from .preview import _PREVIEW_MAXIMUM_BYTES

if TYPE_CHECKING:
    from loushang.coding.package.product_preview import (
        CodingFencedProductReadOnlyPreviewOwner,
    )

_PREVIEW_SETTINGS = PreviewSettingsReader(
    global_path=default_global_settings_path,
    project_path=default_project_settings_path,
    disabled_skills_domain=b"loushang.coding.preview.disabled-skills/v1\x00",
    maximum_bytes=_PREVIEW_MAXIMUM_BYTES,
)
_capture_disabled_skills = _PREVIEW_SETTINGS.disabled_skills


class CodingCurrentPreviewError(RuntimeError):
    """Finite, path-free Product failure for the read-only preview adapter."""

    def __init__(self, *, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class CodingCurrentPreviewQuery(_FencedProductPreviewQuery):
    workspace: Path
    layout: CodingPluginLifecycleStateLayout
    workspace_guard: Callable[[], None] | None = None

    _preview_product_id = CODING_PRODUCT_ID
    _preview_settings = _PREVIEW_SETTINGS

    def _preview_error(self, code: str) -> CodingCurrentPreviewError:
        return CodingCurrentPreviewError(code=code)

    def _preview_scope_id(self) -> str:
        return self.layout.scope_id

    def _require_preview_fence(self) -> None:
        if not coding_fenced_product_exists(self.layout):
            raise CodingCurrentPreviewError(code="plugin_preview_product_not_fenced")

    def _require_preview_composition(self, composition_set_id: str) -> None:
        resolve_coding_composition_set(composition_set_id)

    def _open_preview_owner(self) -> AbstractContextManager[CodingFencedProductReadOnlyPreviewOwner]:
        from loushang.coding.package.product_preview import (
            CodingFencedProductReadOnlyPreviewOwner,
        )

        return CodingFencedProductReadOnlyPreviewOwner.open(
            self.layout, workspace_guard=self.workspace_guard
        )


def bind_coding_current_preview_query(
    cwd: str | Path, *, workspace_guard: Callable[[], None] | None = None
) -> CodingCurrentPreviewQuery:
    return WorkspaceOperationGuard(workspace_guard).bind_directory(
        cwd, unavailable="Plugin current preview workspace is unavailable",
        bind=lambda workspace: CodingCurrentPreviewQuery(
            workspace, resolve_coding_plugin_lifecycle_state_layout(workspace), workspace_guard
        ),
    )


_seen_preview_exports: set[int] = set()
for _export in (CodingCurrentPreviewError, CodingCurrentPreviewQuery, bind_coding_current_preview_query):
    _restore_identity(_export, __name__, "loushang.coding.plugin_management_preview", _seen_preview_exports)


__all__ = [
    "CodingCurrentPreviewError",
    "CodingCurrentPreviewQuery",
    "bind_coding_current_preview_query",
]
