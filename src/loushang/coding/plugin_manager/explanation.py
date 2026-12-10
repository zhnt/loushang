"""Coding's scoped, inert Product binding for Plugin operation explanation."""

from __future__ import annotations

import os as os
from collections.abc import Callable
from dataclasses import dataclass
from dataclasses import replace as replace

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
)
from loushang.harness.package_product._coding_package_layout import (
    coding_fenced_product_exists as coding_fenced_product_exists,
)
from loushang.harness.package_product._coding_product_state import (
    CodingFencedProductManagementApplication,
)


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


__all__ = [
    "CodingPluginOperationExplanationError",
    "CodingPluginOperationExplanationQuery",
]
