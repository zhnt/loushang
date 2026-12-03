"""Coding Product command binding for the optional JSONL management RPC route."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.coding.plugin_manager.command_sdk import (
    CodingPluginManagementCommandClientV1,
    open_coding_plugin_management_command_client,
)
from loushang.harness.plugin_management.desired_command import (
    WorkspacePluginDesiredRpcClient,
)


@dataclass(frozen=True, slots=True)
class CodingPluginDesiredRpcClientV1(
    WorkspacePluginDesiredRpcClient[CodingPluginManagementCommandClientV1],
):
    """Bind Coding's RPC actor and policy to its workspace owner."""

    local: CodingPluginManagementCommandClientV1
    _product_id = CODING_PRODUCT_ID
    _actor_id = "coding:rpc"
    _policy_revision = "coding-plugin-management-rpc-v1"


def bind_coding_plugin_desired_rpc_client(
    cwd: str | Path,
) -> CodingPluginDesiredRpcClientV1:
    return CodingPluginDesiredRpcClientV1(
        local=open_coding_plugin_management_command_client(cwd)
    )


__all__ = [
    "CodingPluginDesiredRpcClientV1",
    "bind_coding_plugin_desired_rpc_client",
]
