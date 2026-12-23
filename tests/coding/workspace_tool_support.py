"""Standalone workspace-tool registry setup for Coding test scenarios."""

from __future__ import annotations

from loushang.coding.resources.tool_pack import coding_workspace_tool_profile
from loushang.foundation.host_environment import (
    HostEnvironment,
    LocalHostEnvironmentProbe,
)
from loushang.harness.diagnostics.service import DiagnosticsService
from loushang.harness.tools.workspace.external_tools import (
    ExternalToolDownloader,
    ExternalToolPolicy,
    ExternalToolResolver,
)
from loushang.harness.tools.workspace.factory import ToolsOptions
from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry
from loushang.harness.workspace.exec import ExecService
from loushang.harness.workspace.operations import ToolOperations


def register_coding_fixture_tools(
    registry: WorkspaceToolRegistry,
    *,
    exec_service: ExecService | None = None,
    diagnostics_service: DiagnosticsService | None = None,
    operations: ToolOperations | None = None,
    external_tool_resolver: ExternalToolResolver | None = None,
    external_tool_downloader: ExternalToolDownloader | None = None,
    external_tool_policy: ExternalToolPolicy | None = None,
    allow_external_tool_downloads: bool = False,
    require_external_tools: bool = False,
    host_environment: HostEnvironment | None = None,
    shell_path: str | None = None,
    command_prefix: str | None = None,
) -> WorkspaceToolRegistry:
    """Populate a standalone registry for test scenarios that supply peer tools."""
    resolved_environment = host_environment or LocalHostEnvironmentProbe().detect()
    profile = coding_workspace_tool_profile(resolved_environment)
    options = ToolsOptions(
        exec_service=exec_service or ExecService(),
        diagnostics_service=diagnostics_service,
        operations=operations,
        external_tool_resolver=external_tool_resolver,
        external_tool_downloader=external_tool_downloader,
        external_tool_policy=external_tool_policy,
        allow_external_tool_downloads=allow_external_tool_downloads,
        require_external_tools=require_external_tools,
        host_environment=resolved_environment,
        shell_path=shell_path,
        command_prefix=command_prefix,
    )
    return registry.register_profile(
        profile,
        options=options,
    )
