"""Coding's selected workspace-tool pack.

Concrete workspace tools, their protocols, and their render/runtime helpers are
owned by :mod:`loushang.harness.tools.workspace`.  This module only describes
how the Coding product selects and configures that reusable capability.
"""

from __future__ import annotations

from loushang.harness.capabilities.tool_profiles import DefaultToolProfileSnapshot
from loushang.harness.environment import HostEnvironment
from loushang.harness.tools.contribution import ToolPackDefinition
from loushang.harness.tools.workspace.factory import (
    CORE_WORKSPACE_TOOL_NAMES,
    ToolName,
    WorkspaceToolProfile,
    workspace_tool_copy,
)
from loushang.harness.tools.workspace.selection import (
    WorkspaceToolFactory,
    platform_tool_names,
    platform_tool_profile,
)

CODING_TOOL_NAMES: tuple[ToolName, ...] = CORE_WORKSPACE_TOOL_NAMES
CODING_BUILTIN_TOOL_NAMES: tuple[ToolName, ...] = (
    "bash",
    "read",
    "ls",
    "find",
    "grep",
    "write",
    "edit",
)
CODING_RESERVED_BASE_TOOL_NAMES: tuple[str, ...] = (
    *CODING_BUILTIN_TOOL_NAMES,
    "shell",
)
CODING_DEFAULT_ACTIVE_TOOL_NAMES: tuple[str, ...] = (
    "read",
    "ls",
    "find",
    "grep",
    "bash",
    "edit",
    "write",
)

CODING_SESSION_TOOL_DEFAULTS = DefaultToolProfileSnapshot(
    profile_id="coding.tools.default",
    profile_revision=0,
    static_default_names=CODING_DEFAULT_ACTIVE_TOOL_NAMES,
    automatic_selection_policy_fingerprint="coding.tools.legacy-auto.v1",
    automatic_selection_enabled=True,
    automatic_selection_excluded_names=CODING_BUILTIN_TOOL_NAMES,
)

# File tools keep their Harness-owned argument descriptions and prompt snippets.
_CODING_TOOL_TEXT: dict[str, tuple[str, str]] = {
    "bash": (
        "Execute a shell command through the coding exec service.",
        "- bash: Execute shell commands. Prefer a single command string; use cwd for the working directory.",
    ),
    "shell": (
        "Execute a PowerShell script through the coding exec service. Use Windows PowerShell 5.1-compatible syntax unless PowerShell 7 availability is known.",
        "- shell: Execute PowerShell scripts on Windows using PowerShell syntax.",
    ),
}


CODING_WORKSPACE_TOOL_PROFILE = WorkspaceToolProfile(
    profile_id="coding.workspace",
    tool_names=CODING_TOOL_NAMES,
    builtin_tool_names=CODING_BUILTIN_TOOL_NAMES,
    pack_id="coding.builtin",
    decorate_definition=workspace_tool_copy(_CODING_TOOL_TEXT),
)
CODING_BUILTIN_TOOL_PACK = ToolPackDefinition(
    name=CODING_WORKSPACE_TOOL_PROFILE.pack_id,
    tools=CODING_WORKSPACE_TOOL_PROFILE.builtin_tool_names,
)
_TOOL_FACTORY = WorkspaceToolFactory(CODING_WORKSPACE_TOOL_PROFILE)
_WINDOWS_BUILTIN_TOOL_PACK_ID = "coding.builtin.windows"


def coding_workspace_tool_profile(
    environment: HostEnvironment,
) -> WorkspaceToolProfile:
    """Select the command tool from execution-target facts."""

    return platform_tool_profile(CODING_WORKSPACE_TOOL_PROFILE, environment)


def coding_default_active_tool_names(
    environment: HostEnvironment,
) -> tuple[str, ...]:
    """Return Coding's Product-selected default Tool intent for one host."""

    return platform_tool_names(CODING_DEFAULT_ACTIVE_TOOL_NAMES, environment)


create_coding_tool_definition = _TOOL_FACTORY.definition
create_coding_tool_definitions = _TOOL_FACTORY.definitions
create_coding_tools = _TOOL_FACTORY.tools


__all__ = [
    "CODING_BUILTIN_TOOL_NAMES",
    "CODING_BUILTIN_TOOL_PACK",
    "CODING_DEFAULT_ACTIVE_TOOL_NAMES",
    "CODING_RESERVED_BASE_TOOL_NAMES",
    "CODING_TOOL_NAMES",
    "CODING_WORKSPACE_TOOL_PROFILE",
    "coding_default_active_tool_names",
    "coding_workspace_tool_profile",
    "create_coding_tool_definition",
    "create_coding_tool_definitions",
    "create_coding_tools",
]
