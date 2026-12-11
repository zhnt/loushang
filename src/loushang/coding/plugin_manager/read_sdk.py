"""Local read-only Coding Plugin management SDK over scoped Harness queries.

This module is separate from the public Plugin *author* SDK. Opening a client
does not activate Product state, create a Session, or grant command authority.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial, partialmethod

from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.coding.plugin_manager.explanation import (
    CodingPluginOperationExplanationQuery,
)
from loushang.coding.plugin_manager.operation_guidance import (
    coding_desired_repair_command,
)
from loushang.coding.plugin_manager.preview import (
    CodingCurrentPreviewQuery,
)
from loushang.harness.cli._coding_plugin_management import (
    CODING_WORKSPACE_PLUGIN_MANAGEMENT,
)
from loushang.harness.cli.plugin_management import (
    WorkspacePluginManagementReadClient,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_plugin_lifecycle_state_layout as resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.plugin_management.support_evidence import (
    project_plugin_support_evidence,
)

project_coding_plugin_support_status = partial(
    project_plugin_support_evidence,
    product_id=CODING_PRODUCT_ID,
    product_label="Coding",
    repair_command=coding_desired_repair_command,
)


class CodingPluginManagementReadSdkError(RuntimeError):
    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class CodingPluginManagementReadClientV1(WorkspacePluginManagementReadClient[CodingPluginLifecycleStateLayout]):
    layout: CodingPluginLifecycleStateLayout

    _product_id = CODING_PRODUCT_ID
    _product_label = "Coding"

    _management_cli = CODING_WORKSPACE_PLUGIN_MANAGEMENT
    _make_preview_query = staticmethod(CodingCurrentPreviewQuery)
    _make_explanation_query = staticmethod(CodingPluginOperationExplanationQuery)

    _project_support_status = staticmethod(project_coding_plugin_support_status)
    preview_current = partialmethod(
        WorkspacePluginManagementReadClient.preview_current, composition_set_id="coding-standard",
    )
    support_status = partialmethod(
        WorkspacePluginManagementReadClient.support_status, composition_set_id="coding-standard",
    )

    @staticmethod
    def _workspace_change_error() -> CodingPluginManagementReadSdkError:
        return CodingPluginManagementReadSdkError(
            "Coding management workspace changed", code="coding_management_workspace_changed"
        )


open_coding_plugin_management_read_client = CodingPluginManagementReadClientV1.open_workspace


def _bind_plugin_rpc_routes():
    from loushang.coding.package.product_runtime import (
        CodingProductWorkspaceWitnessV1,
        open_coding_package_repair_client,
    )
    from loushang.harness.cli._coding_plugin_management import (
        open_coding_plugin_management_command_client,
    )
    from loushang.harness.host.rpc.routing import bind_workspace_plugin_rpc_routes

    return bind_workspace_plugin_rpc_routes(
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


__all__ = [
    "CodingPluginManagementReadClientV1",
    "CodingPluginManagementReadSdkError",
    "open_coding_plugin_management_read_client",
]
