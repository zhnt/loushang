"""Coding Product command binding for the optional JSONL management RPC route."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.coding.plugin_manager.command_sdk import (
    CodingPluginManagementCommandClientV1,
    open_coding_plugin_management_command_client,
)
from loushang.harness.plugin_management.application import (
    PluginManagementApplicationPorts,
    PluginManagementApplicationResultV1,
)
from loushang.harness.plugin_management.desired_command import (
    PluginDesiredCommandAuthorityV1,
    PluginDesiredCommandRequestV1,
    _PluginDesiredCommandRoute,
)


@dataclass(frozen=True, slots=True)
class CodingPluginDesiredRpcClientV1(_PluginDesiredCommandRoute):
    """Share the Product owner route while recording RPC as the caller."""

    local: CodingPluginManagementCommandClientV1

    @property
    def product_id(self) -> str:
        return CODING_PRODUCT_ID

    @property
    def installation_scope(self) -> Literal["workspace"]:
        return "workspace"

    @property
    def scope_id(self) -> str:
        return self.local.layout.scope_id

    def submit_desired(
        self, request: PluginDesiredCommandRequestV1
    ) -> PluginManagementApplicationResultV1:
        return self._submit_desired_result(lambda: request)

    repair = _PluginDesiredCommandRoute._repair_desired_result
    operation = _PluginDesiredCommandRoute._desired_operation_result

    def _ports(self) -> PluginManagementApplicationPorts:
        return self.local._ports()

    def _authority(self) -> PluginDesiredCommandAuthorityV1:
        return PluginDesiredCommandAuthorityV1(
            product_id=CODING_PRODUCT_ID,
            installation_scope="workspace",
            scope_id=self.scope_id,
            actor_id="coding:rpc",
            policy_revision="coding-plugin-management-rpc-v1",
        )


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
