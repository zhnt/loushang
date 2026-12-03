"""Local read-only Coding Plugin management SDK over scoped Harness queries.

This module is separate from the public Plugin *author* SDK. Opening a client
does not activate Product state, create a Session, or grant command authority.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.coding.package.management_binding import (
    build_coding_fenced_product_management_cli_ports as build_coding_fenced_product_management_cli_ports,
)
from loushang.coding.plugin_manager.binding import (
    build_coding_plugin_management_cli_read_binding,
)
from loushang.coding.plugin_manager.explanation import (
    bind_coding_plugin_operation_explanation_query,
)
from loushang.coding.plugin_manager.lifecycle import (
    CodingPluginLifecycleStateLayout,
    matches_coding_workspace_layout,
)
from loushang.coding.plugin_manager.lifecycle import (
    resolve_coding_plugin_lifecycle_state_layout as resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.coding.plugin_manager.preview import (
    bind_coding_current_preview_query,
)
from loushang.harness.cli.plugin_management import (
    PluginManagementCliBinding,
    WorkspacePluginManagementReadClient,
    open_workspace_plugin_management_read_client,
)
from loushang.harness.plugin_management.application import (
    PluginManagementApplicationPorts,
)
from loushang.harness.plugin_management.support_evidence import (
    read_workspace_plugin_support_status,
)


class CodingPluginManagementReadSdkError(RuntimeError):
    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code


def _workspace_changed() -> CodingPluginManagementReadSdkError:
    return CodingPluginManagementReadSdkError(
        "Coding management workspace changed", code="coding_management_workspace_changed"
    )


@dataclass(frozen=True, slots=True)
class CodingPluginManagementReadClientV1(WorkspacePluginManagementReadClient):
    workspace: Path
    layout: CodingPluginLifecycleStateLayout
    workspace_identity: tuple[int, int]

    _product_id = CODING_PRODUCT_ID
    _product_label = "Coding"

    def _workspace_matches_layout(self) -> bool:
        return matches_coding_workspace_layout(self.workspace, self.layout)

    def _open_fenced_read_ports(
        self, require_current: Callable[[], None],
    ) -> PluginManagementApplicationPorts:
        return build_coding_fenced_product_management_cli_ports(
            self.layout, workspace_guard=require_current,
        )

    def _bind_cli_read(self, settings_manager: object | None) -> PluginManagementCliBinding:
        return build_coding_plugin_management_cli_read_binding(
            self.workspace, settings_manager, workspace_identity=self.workspace_identity,
        )

    def preview_current(
        self,
        *,
        correlation_id: str,
        composition_set_id: str = "coding-standard",
    ) -> dict[str, object]:
        return self._read_current_preview(
            correlation_id=correlation_id, composition_set_id=composition_set_id,
            bind=bind_coding_current_preview_query,
        )

    def support_status(
        self,
        *,
        correlation_id: str,
        composition_set_id: str = "coding-standard",
    ) -> dict[str, object]:
        """Join management and Product preview without asserting Session use."""

        from loushang.coding.plugin_manager.support_status import (
            project_coding_plugin_support_status,
        )

        return read_workspace_plugin_support_status(
            self,
            correlation_id=correlation_id,
            composition_set_id=composition_set_id,
            bind_preview=bind_coding_current_preview_query,
            project=project_coding_plugin_support_status,
        )

    def explain_operation(
        self,
        operation_id: str,
        *,
        correlation_id: str,
    ) -> dict[str, object]:
        return self._read_operation_explanation(
            operation_id, correlation_id=correlation_id,
            bind=bind_coding_plugin_operation_explanation_query,
        )

    _workspace_change_error = staticmethod(_workspace_changed)


def open_coding_plugin_management_read_client(
    workspace: str | Path,
    *,
    expected_workspace_identity: tuple[int, int] | None = None,
) -> CodingPluginManagementReadClientV1:
    return open_workspace_plugin_management_read_client(
        workspace, expected_workspace_identity=expected_workspace_identity,
        resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
        make_client=CodingPluginManagementReadClientV1, changed=_workspace_changed,
    )


def bind_coding_plugin_management_rpc_query(
    workspace: str | Path,
) -> CodingPluginManagementReadClientV1:
    return open_coding_plugin_management_read_client(workspace)


__all__ = [
    "CodingPluginManagementReadClientV1",
    "CodingPluginManagementReadSdkError",
    "bind_coding_plugin_management_rpc_query",
    "open_coding_plugin_management_read_client",
]
