"""Coding's scoped, inert Product binding for Plugin operation explanation."""

from __future__ import annotations

import os as os
from collections.abc import Callable
from dataclasses import dataclass
from dataclasses import replace as replace
from pathlib import Path

from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.coding.plugin_manager.operation_guidance import (
    _coding_operation_repair_command,
)
from loushang.coding.plugin_manager.operation_guidance import (
    project_coding_plugin_operation_guidance as project_coding_plugin_operation_guidance,
)
from loushang.harness.package_product._application_runtime import (
    _FencedProductOperationExplanationQuery,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product._coding_package_layout import (
    coding_fenced_product_exists as coding_fenced_product_exists,
)
from loushang.harness.package_product._coding_product_state import (
    CodingFencedProductManagementApplication,
)
from loushang.harness.workspace.paths import WorkspaceOperationGuard


class CodingPluginOperationExplanationError(RuntimeError):
    def __init__(self, *, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class CodingPluginOperationExplanationQuery(
    _FencedProductOperationExplanationQuery[CodingPluginLifecycleStateLayout],
):
    layout: CodingPluginLifecycleStateLayout
    workspace_guard: Callable[[], None] | None = None

    _product_id = CODING_PRODUCT_ID
    _fence_exists = staticmethod(lambda layout: coding_fenced_product_exists(layout))
    _bind_owner = staticmethod(CodingFencedProductManagementApplication)
    _error = staticmethod(lambda code: CodingPluginOperationExplanationError(code=code))
    _repair_command = staticmethod(_coding_operation_repair_command)


def bind_coding_plugin_operation_explanation_query(
    cwd: str | Path,
    *,
    workspace_guard: Callable[[], None] | None = None,
) -> CodingPluginOperationExplanationQuery:
    return WorkspaceOperationGuard(workspace_guard).bind_layout(
        cwd, unavailable="Plugin operation explanation workspace is unavailable",
        resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
        bind=lambda _workspace, layout, guard: CodingPluginOperationExplanationQuery(layout, guard),
    )


__all__ = [
    "CodingPluginOperationExplanationError",
    "CodingPluginOperationExplanationQuery",
    "bind_coding_plugin_operation_explanation_query",
]
