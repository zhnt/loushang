"""Session-bound Coding Product clients for optional Plugin JSONL RPC routes."""

from __future__ import annotations

from functools import partial

from loushang.coding.package.product_repair_rpc import (
    CodingPackageRepairRpcClientV1,
    bind_coding_package_repair_rpc_client,
)
from loushang.coding.package.product_runtime import CodingProductWorkspaceWitnessV1
from loushang.coding.plugin_manager.command_rpc import (
    CodingPluginDesiredRpcClientV1,
    bind_coding_plugin_desired_rpc_client,
)
from loushang.coding.plugin_manager.explanation import (
    CodingPluginOperationExplanationQuery,
    bind_coding_plugin_operation_explanation_query,
)
from loushang.coding.plugin_manager.preview import (
    CodingCurrentPreviewQuery,
    bind_coding_current_preview_query,
)
from loushang.coding.plugin_manager.read_sdk import (
    CodingPluginManagementReadClientV1,
    CodingPluginManagementReadSdkError,
)
from loushang.coding.plugin_manager.read_sdk import (
    open_coding_plugin_management_read_client as open_coding_plugin_management_read_client,
)
from loushang.harness.host.rpc.routing import RpcWorkspaceManagementScope


class CodingPluginRpcSessionScope(
    RpcWorkspaceManagementScope[
        CodingPluginManagementReadClientV1, CodingPluginDesiredRpcClientV1,
        CodingPackageRepairRpcClientV1, CodingCurrentPreviewQuery,
        CodingPluginOperationExplanationQuery,
    ],
):
    """Supply Coding's witness and scoped factories to the Harness RPC owner."""

    def __init__(self) -> None:
        super().__init__(
            witness_attribute="coding_product_workspace_witness",
            witness_type=CodingProductWorkspaceWitnessV1,
            unavailable=partial(
                CodingPluginManagementReadSdkError, "Coding RPC Session workspace changed",
                code="coding_management_workspace_changed",
            ),
            open_management=open_coding_plugin_management_read_client,
            open_desired=bind_coding_plugin_desired_rpc_client,
            open_package_repair=bind_coding_package_repair_rpc_client,
            open_preview=bind_coding_current_preview_query,
            open_explanation=bind_coding_plugin_operation_explanation_query,
        )

    def bind_management(self, cwd: str) -> CodingPluginManagementReadClientV1:
        return super().bind_management(cwd)

    def bind_desired(self, cwd: str) -> CodingPluginDesiredRpcClientV1:
        return super().bind_desired(cwd)

    def bind_package_repair(self, cwd: str) -> CodingPackageRepairRpcClientV1:
        return super().bind_package_repair(cwd)

    def bind_preview(self, cwd: str) -> CodingCurrentPreviewQuery:
        return super().bind_preview(cwd)

    def bind_explanation(self, cwd: str) -> CodingPluginOperationExplanationQuery:
        return super().bind_explanation(cwd)


__all__ = ["CodingPluginRpcSessionScope"]
