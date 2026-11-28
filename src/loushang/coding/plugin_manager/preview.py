"""Coding's read-only Product binding for current Plugin composition preview."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from pathlib import Path

from loushang.coding.composition.plan import CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.coding.composition.sets import (
    resolve_coding_composition_set as resolve_coding_composition_set,
)
from loushang.coding.control.settings_store import (
    default_global_settings_path as default_global_settings_path,
)
from loushang.coding.control.settings_store import (
    default_project_settings_path as default_project_settings_path,
)
from loushang.coding.package.epoch_layout import (
    coding_fenced_product_exists as coding_fenced_product_exists,
)
from loushang.coding.package.product_preview import (
    CodingCurrentDataResourcePreviewV1,
)
from loushang.coding.package.product_preview import (
    CodingFencedProductReadOnlyPreviewOwner as CodingFencedProductReadOnlyPreviewOwner,
)
from loushang.coding.plugin_manager.lifecycle import (
    CodingPluginLifecycleStateLayout,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.config.agent.manager import PreviewSettingsReader
from loushang.harness.plugin_management.current_preview import (
    PluginCurrentPreviewRequestV1,
    _FencedProductPreviewQuery,
)
from loushang.harness.workspace.paths import (
    WorkspaceOperationGuard,
    require_workspace_directory,
)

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
        _require_fence(self)

    def _require_preview_composition(self, composition_set_id: str) -> None:
        resolve_coding_composition_set(composition_set_id)

    def _open_preview_owner(self) -> AbstractContextManager[CodingFencedProductReadOnlyPreviewOwner]:
        return CodingFencedProductReadOnlyPreviewOwner.open(
            self.layout, workspace_guard=self.workspace_guard
        )

    def preview_current(
        self, request: PluginCurrentPreviewRequestV1
    ) -> CodingCurrentDataResourcePreviewV1:
        return self._read_current_preview(request)


def _require_fence(query: CodingCurrentPreviewQuery) -> None:
    if not coding_fenced_product_exists(query.layout):
        raise CodingCurrentPreviewError(
            code="plugin_preview_product_not_fenced"
        )


def bind_coding_current_preview_query(
    cwd: str | Path, *, workspace_guard: Callable[[], None] | None = None
) -> CodingCurrentPreviewQuery:
    with WorkspaceOperationGuard(workspace_guard):
        workspace = require_workspace_directory(
            cwd, unavailable="Plugin current preview workspace is unavailable"
        )
        return CodingCurrentPreviewQuery(
            workspace=workspace,
            layout=resolve_coding_plugin_lifecycle_state_layout(workspace),
            workspace_guard=workspace_guard,
        )


__all__ = [
    "CodingCurrentPreviewError",
    "CodingCurrentPreviewQuery",
    "bind_coding_current_preview_query",
]
