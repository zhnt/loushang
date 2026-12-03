"""Local Coding Plugin management command SDK over the fenced Product owner.

This is separate from the public Plugin author namespace and does not open a
Product Session. The caller supplies an exact Desired State revision and a
replayable operation id for each command.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import Literal

from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.coding.package.epoch_layout import coding_fenced_product_exists
from loushang.coding.package.management_binding import (
    build_coding_fenced_product_management_cli_ports as build_coding_fenced_product_management_cli_ports,
)
from loushang.coding.plugin_manager.lifecycle import (
    CodingPluginLifecycleStateLayout,
    matches_coding_workspace_layout,
)
from loushang.coding.plugin_manager.lifecycle import (
    resolve_coding_plugin_lifecycle_state_layout as resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.cli.plugin_management import (
    WorkspacePluginManagementCommandClient,
    open_workspace_plugin_management_command_client,
)
from loushang.harness.plugin_management.application import (
    PluginManagementApplicationPorts,
)


class CodingPluginManagementCommandSdkError(RuntimeError):
    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class CodingPluginManagementCommandClientV1(
    WorkspacePluginManagementCommandClient[CodingPluginLifecycleStateLayout],
):
    workspace: Path
    layout: CodingPluginLifecycleStateLayout
    workspace_identity: tuple[int, int]
    owner_profile: Literal["sdk", "tui"] = "sdk"

    _product_id = CODING_PRODUCT_ID
    _product_label = "Coding"
    _actor_profiles = {
        "sdk": ("coding:sdk", "coding-plugin-management-sdk-v1"),
        "tui": ("coding:tui", "coding-plugin-management-tui-v1"),
    }

    def _workspace_matches_layout(self) -> bool:
        return matches_coding_workspace_layout(self.workspace, self.layout)

    @staticmethod
    def _fence_exists(layout: CodingPluginLifecycleStateLayout) -> bool:
        return coding_fenced_product_exists(layout)

    def _open_fenced_command_ports(
        self, require_current: Callable[[], None],
    ) -> PluginManagementApplicationPorts:
        return build_coding_fenced_product_management_cli_ports(
            self.layout, workspace_guard=require_current,
        )

    @staticmethod
    def _workspace_change_error() -> CodingPluginManagementCommandSdkError:
        return CodingPluginManagementCommandSdkError("Coding management workspace changed", code="coding_management_workspace_changed")

    @classmethod
    def _unfenced_error(cls) -> CodingPluginManagementCommandSdkError:
        return CodingPluginManagementCommandSdkError(
            "Coding Plugin Product is not fenced",
            code="coding_product_not_fenced",
        )


def open_coding_plugin_management_command_client(
    workspace: str | Path,
) -> CodingPluginManagementCommandClientV1:
    return _open_command_client(workspace, owner_profile="sdk")


def open_coding_plugin_management_tui_command_client(
    workspace: str | Path,
) -> CodingPluginManagementCommandClientV1:
    """Bind the local TUI actor to the same fenced Product command owner."""

    return _open_command_client(workspace, owner_profile="tui")


def _open_command_client(
    workspace: str | Path,
    *,
    owner_profile: Literal["sdk", "tui"],
) -> CodingPluginManagementCommandClientV1:
    return open_workspace_plugin_management_command_client(
        workspace, resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
        require_fenced=CodingPluginManagementCommandClientV1._require_fenced,
        make_client=partial(CodingPluginManagementCommandClientV1, owner_profile=owner_profile),
    )


__all__ = [
    "CodingPluginManagementCommandClientV1",
    "CodingPluginManagementCommandSdkError",
    "open_coding_plugin_management_command_client",
    "open_coding_plugin_management_tui_command_client",
]
