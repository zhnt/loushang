"""Select Session workspace tools from an existing profile and native host facts."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Set
from dataclasses import replace
from typing import Literal, TypeVar

from loushang.harness.environment import HostEnvironment
from loushang.harness.tools.contribution import ToolPackDefinition
from loushang.harness.tools.core import ToolDefinition
from loushang.harness.tools.workspace.factory import (
    ToolsOptions,
    WorkspaceToolProfile,
    create_profiled_workspace_tool_definitions,
)
from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry

_Name = TypeVar("_Name", bound=str)


def windows_workspace_tool_name(name: _Name) -> _Name | Literal["shell"]:
    """Resolve one workspace tool identity for a Windows target."""
    return "shell" if name == "bash" else name


def platform_tool_names(
    names: Iterable[str], environment: HostEnvironment
) -> tuple[str, ...]:
    """Resolve workspace tool intents in order and collapse aliases to one name."""
    resolved: list[str] = []
    seen: set[str] = set()
    for name in names:
        platform_name = (
            windows_workspace_tool_name(name) if environment.os_family == "windows" else name
        )
        if platform_name not in seen:
            resolved.append(platform_name)
            seen.add(platform_name)
    return tuple(resolved)


def platform_tool_profile(
    profile: WorkspaceToolProfile, environment: HostEnvironment
) -> WorkspaceToolProfile:
    """Resolve both name lists through the existing workspace profile type."""
    if environment.os_family != "windows":
        return profile
    return replace(
        profile,
        tool_names=tuple(windows_workspace_tool_name(name) for name in profile.tool_names),
        builtin_tool_names=tuple(
            windows_workspace_tool_name(name) for name in profile.builtin_tool_names
        ),
    )


def workspace_profile_from_options(
    profile: WorkspaceToolProfile, options: ToolsOptions | None,
) -> WorkspaceToolProfile:
    """Use explicit host facts when available and retain the original profile otherwise."""
    environment = options.host_environment if options is not None else None
    return platform_tool_profile(profile, environment) if environment is not None else profile


def create_builtin_workspace_tool_definitions(
    profile: WorkspaceToolProfile, *, options: ToolsOptions | None = None,
) -> list[ToolDefinition]:
    """Materialize the built-in pack selected for this execution host."""
    selected = workspace_profile_from_options(profile, options)
    return create_profiled_workspace_tool_definitions(
        selected, options=options, tool_names=selected.builtin_tool_names,
    )


def workspace_tool_pack_identities(
    pack: ToolPackDefinition, *, windows_pack_id: str,
) -> dict[str, tuple[str, ...]]:
    """Use the workspace name mapping for expected pack identities on either host."""
    return {
        pack.name: tuple(sorted(pack.tools)),
        windows_pack_id: tuple(sorted(windows_workspace_tool_name(name) for name in pack.tools)),
    }


def default_tool_names(
    names: tuple[str, ...], selected: Set[str] | None
) -> tuple[str, ...]:
    """Keep the declared default order within the selected base."""
    return (
        names if selected is None else tuple(name for name in names if name in selected)
    )


def initial_tool_names(
    defaults: tuple[str, ...], base: Set[str], registry: WorkspaceToolRegistry | None
) -> list[str]:
    """Add enabled peers to the selected base defaults in registry order."""
    selected = default_tool_names(defaults, base)
    peers = registry.list_enabled_definitions() if registry is not None else ()
    return [
        *selected,
        *(tool.name for tool in peers if tool.name not in base),
    ]


def registered_tool_names(registry: WorkspaceToolRegistry | None) -> Iterator[str]:
    """Read peer identities, including disabled definitions, in registry order."""
    if registry is not None:
        for definition in registry.list_definitions():
            yield definition.name


def peer_tool_names(
    names: tuple[str, ...], exact_owner_names: Iterable[str]
) -> tuple[str, ...]:
    """Leave exact-owner identities with their original published generation."""
    exact = frozenset(exact_owner_names)
    return tuple(name for name in names if name not in exact)
