"""Session-bound Coding Product clients for optional Plugin JSONL RPC routes."""

from __future__ import annotations

from functools import partial
from pathlib import Path

from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.coding.package.product_runtime import (
    CodingProductWorkspaceWitnessV1,
    open_coding_package_repair_client,
)
from loushang.coding.plugin_manager.read_sdk import (
    CodingPluginManagementReadClientV1,
    CodingPluginManagementReadSdkError,
)
from loushang.coding.plugin_manager.read_sdk import (
    open_coding_plugin_management_read_client as open_coding_plugin_management_read_client,
)
from loushang.harness.cli._coding_plugin_management import (
    CodingPluginManagementCommandClientV1,
    open_coding_plugin_management_command_client,
)
from loushang.harness.host.rpc.commands.package_repair import (
    PackageRepairRpcClientBinding,
)
from loushang.harness.host.rpc.routing import RpcWorkspaceManagementScope
from loushang.harness.package_product._application_runtime import (
    CodingPackageRepairResultV1,
)
from loushang.harness.plugin_management.current_preview import (
    PluginCurrentPreviewQueryPort,
)
from loushang.harness.plugin_management.desired_command import (
    WorkspacePluginDesiredRpcClient,
)
from loushang.harness.plugin_management.operation_explanation import (
    PluginOperationExplanationQueryPort,
)


def _open_desired_rpc_client(
    workspace: Path,
) -> WorkspacePluginDesiredRpcClient[CodingPluginManagementCommandClientV1]:
    return WorkspacePluginDesiredRpcClient(
        local=open_coding_plugin_management_command_client(workspace),
        product_id=CODING_PRODUCT_ID,
        actor_id="coding:rpc",
        policy_revision="coding-plugin-management-rpc-v1",
    )


def _open_repair_rpc_client(
    workspace: Path,
) -> PackageRepairRpcClientBinding[CodingPackageRepairResultV1]:
    return PackageRepairRpcClientBinding(
        local=open_coding_package_repair_client(workspace), product_id=CODING_PRODUCT_ID,
    )


class CodingPluginRpcSessionScope(
    RpcWorkspaceManagementScope[
        CodingPluginManagementReadClientV1,
        WorkspacePluginDesiredRpcClient[CodingPluginManagementCommandClientV1],
        PackageRepairRpcClientBinding[CodingPackageRepairResultV1],
        PluginCurrentPreviewQueryPort,
        PluginOperationExplanationQueryPort,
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
            open_desired=_open_desired_rpc_client,
            open_package_repair=_open_repair_rpc_client,
            open_preview=CodingPluginManagementReadClientV1.bind_preview,
            open_explanation=CodingPluginManagementReadClientV1.bind_explanation,
        )

__all__ = ["CodingPluginRpcSessionScope"]
