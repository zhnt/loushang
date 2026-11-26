"""Coding's read-only Product binding for current Plugin composition preview."""

from __future__ import annotations

import json as json
import os as os
import stat as stat
from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from dataclasses import replace as replace
from hashlib import sha256 as sha256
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
from loushang.harness.config.agent._settings_codec import (
    CONTROL_CONFIG_CODEC as CONTROL_CONFIG_CODEC,
)
from loushang.harness.config.agent.types import ControlConfig as ControlConfig
from loushang.harness.config.store import read_optional_settings_leaf
from loushang.harness.plugin_management.current_preview import (
    PluginCurrentPreviewRequestV1,
    _FencedProductPreviewQuery,
)
from loushang.harness.workspace.paths import (
    WorkspaceOperationGuard,
    require_workspace_directory,
)

_MAX_SETTINGS_BYTES = 1024 * 1024


_DISABLED_SKILLS_REVISION_DOMAIN = b"loushang.coding.preview.disabled-skills/v1\x00"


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

    def _preview_error(self, code: str) -> CodingCurrentPreviewError:
        return CodingCurrentPreviewError(code=code)

    def _preview_scope_id(self) -> str:
        return self.layout.scope_id

    def _require_preview_fence(self) -> None:
        _require_fence(self)

    def _require_preview_composition(self, composition_set_id: str) -> None:
        resolve_coding_composition_set(composition_set_id)

    def _capture_disabled_skill_settings(self) -> tuple[tuple[str, ...], str]:
        return _capture_disabled_skills(self.workspace)

    def _open_preview_owner(self) -> AbstractContextManager[CodingFencedProductReadOnlyPreviewOwner]:
        return CodingFencedProductReadOnlyPreviewOwner.open(
            self.layout, workspace_guard=self.workspace_guard
        )

    def configured_capabilities(self) -> dict[str, str]:
        """Read the CLI inference input under the same bounded settings policy."""
        with WorkspaceOperationGuard(self.workspace_guard):
            _require_fence(self)
            with self._map_preview_error("plugin_preview_settings_unavailable"):
                settings = _capture_preview_settings(self.workspace)
        return dict(settings.capabilities)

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


def _capture_disabled_skills(workspace: Path) -> tuple[tuple[str, ...], str]:
    """Apply the Product codec without a lock; hash only the relevant projection."""

    settings = _capture_preview_settings(workspace)
    digest = sha256(_DISABLED_SKILLS_REVISION_DOMAIN)
    digest.update(
        json.dumps(
            settings.disabled_skills,
            ensure_ascii=True,
            separators=(",", ":"),
        ).encode("utf-8")
    )
    return settings.disabled_skills, f"sha256:{digest.hexdigest()}"


def _capture_preview_settings(workspace: Path) -> ControlConfig:
    """Read only declared settings bytes for preview and CLI choice inference."""

    settings = CONTROL_CONFIG_CODEC.default()
    for label, path in (
        ("global", default_global_settings_path()),
        ("project", default_project_settings_path(workspace)),
    ):
        body = _read_settings_bytes(path)
        if body is None:
            continue
        document = json.loads(body.decode("utf-8"))
        if not isinstance(document, dict):
            raise ValueError("Plugin preview settings must be a JSON object")
        result = CONTROL_CONFIG_CODEC.apply(settings, document, layer=label)
        if result.issues:
            raise ValueError("Plugin preview settings have invalid fields")
        settings = result.value
    return settings


def _read_settings_bytes(path: Path) -> bytes | None:
    return read_optional_settings_leaf(
        path,
        maximum_bytes=_MAX_SETTINGS_BYTES,
        unsafe_message="Plugin preview settings file is unsafe",
        oversized_message="Plugin preview settings file is too large",
    )


__all__ = [
    "CodingCurrentPreviewError",
    "CodingCurrentPreviewQuery",
    "bind_coding_current_preview_query",
]
