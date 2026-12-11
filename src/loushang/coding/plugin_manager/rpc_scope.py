"""Session-bound Coding Product clients for optional Plugin JSONL RPC routes."""

from __future__ import annotations

from functools import partial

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
    open_coding_plugin_management_command_client,
)
from loushang.harness.host.rpc.routing import bind_workspace_plugin_rpc_routes

open_coding_plugin_rpc_session_scope, _open_desired_rpc_client, _open_repair_rpc_client = (
    bind_workspace_plugin_rpc_routes(
        product_id=CODING_PRODUCT_ID,
        actor_id="coding:rpc",
        policy_revision="coding-plugin-management-rpc-v1",
        witness_attribute="coding_product_workspace_witness",
        witness_type=CodingProductWorkspaceWitnessV1,
        unavailable=partial(
            CodingPluginManagementReadSdkError, "Coding RPC Session workspace changed",
            code="coding_management_workspace_changed",
        ),
        open_management=open_coding_plugin_management_read_client,
        open_desired=open_coding_plugin_management_command_client,
        open_package_repair=open_coding_package_repair_client,
        open_preview=CodingPluginManagementReadClientV1.bind_preview,
        open_explanation=CodingPluginManagementReadClientV1.bind_explanation,
    )
)

__all__ = ["open_coding_plugin_rpc_session_scope"]
