"""Prepare a single root tool registry and collaboration prompt."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, TypeVar

from loushang.harness.capabilities.tools import ToolSelection
from loushang.harness.session.bootstrap_utils import NoToolsMode
from loushang.harness.tools.core import ToolDefinition
from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry
from loushang.harness.workspace.exec import ExecService

if TYPE_CHECKING:
    from loushang.harness.multiagent import AgentTypeRegistry


RegistryT = TypeVar("RegistryT")


def select_startup_tool_exec_service(
    exec_service: ExecService | None,
    *,
    has_bound_base_session: bool,
    sandbox_active: Callable[[], bool],
) -> ExecService | None:
    """Use ambient Tool execution only until the selected base pack owns it."""
    if has_bound_base_session:
        return None
    if sandbox_active() or getattr(exec_service, "execution_profile", None) is not None:
        return exec_service
    return None


def prepare_startup_tool_registry(
    registry: RegistryT | None,
    tools: Sequence[ToolDefinition] | None,
    registry_factory: Callable[[], RegistryT],
    register_tool: Callable[[RegistryT, ToolDefinition], object],
    *,
    create: bool,
    clone: Callable[[RegistryT], RegistryT] | None = None,
) -> RegistryT | None:
    """Isolate a supplied registry or stage the initial Tools in order."""
    if registry is not None:
        return clone(registry) if clone is not None else registry
    if create:
        registry = registry_factory()
        for tool in tools or ():
            register_tool(registry, tool)
    return registry


@dataclass(frozen=True, slots=True)
class RootSessionStartupTools:
    registry: WorkspaceToolRegistry | None
    construction_tools: list[ToolDefinition] | None
    agent_types: AgentTypeRegistry | None
    register_subagent_tools: bool
    append_system_prompt: tuple[str, ...]


def prepare_root_session_startup_tools(
    *,
    registry: WorkspaceToolRegistry | None,
    tools: list[ToolDefinition] | None,
    allowed_tools: Sequence[str] | ToolSelection | None,
    no_tools: NoToolsMode | None,
    capability_plugins_enabled: bool,
    append_system_prompt: Sequence[str] | None,
    load_subagents: Callable[
        [], tuple[AgentTypeRegistry, Callable[[AgentTypeRegistry], str]]
    ] | None = None,
) -> RootSessionStartupTools:
    """Stage one matching Tool registry, collaboration prompt and root registration."""
    prompts = tuple(append_system_prompt or ())
    agent_types = None
    register_subagent_tools = False
    if load_subagents is not None:
        agent_types, describe_tools = load_subagents()
        register_subagent_tools = allowed_tools is ToolSelection.ALL and no_tools is None
        if register_subagent_tools:
            prompts = (*prompts, describe_tools(agent_types))
    isolate = capability_plugins_enabled or register_subagent_tools
    session_registry = prepare_startup_tool_registry(
        registry, tools, WorkspaceToolRegistry, WorkspaceToolRegistry.register_tool,
        create=capability_plugins_enabled,
        clone=(lambda current: current.copy()) if isolate else None,
    )
    return RootSessionStartupTools(
        registry=session_registry,
        construction_tools=None if registry is None and session_registry is not None else tools,
        agent_types=agent_types,
        register_subagent_tools=register_subagent_tools,
        append_system_prompt=prompts,
    )
