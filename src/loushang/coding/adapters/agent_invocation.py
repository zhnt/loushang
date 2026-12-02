"""Coding's CLI semantics for the Harness one-shot agent invocation tool."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import Path

from loushang.coding.session.multiagent import (
    coding_agent_type_system_prompt,
    coding_read_only_agent_types,
)
from loushang.harness.multiagent import AgentTypeRegistry, AgentTypeSpec
from loushang.harness.tools.agent_delegate import (
    AGENT_DELEGATE_TOOL_NAME,
    AgentDelegateToolPack,
    _CliAgentInvocationAdapter,
)
from loushang.harness.tools.multiagent import MULTIAGENT_TOOL_NAMES
from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry

DEFAULT_AGENT_INVOCATION_TIMEOUT_SECONDS = 300.0
DEFAULT_AGENT_INVOCATION_PREVIEW_BYTES = 64 * 1024
DEFAULT_AGENT_INVOCATION_PREVIEW_LINES = 1_000
DEFAULT_AGENT_INVOCATION_ROLLING_BYTES = 128 * 1024
_SUBPROCESS_FORBIDDEN_TOOL_NAMES = frozenset(
    {
        AGENT_DELEGATE_TOOL_NAME,
        *MULTIAGENT_TOOL_NAMES,
        "bash",
        "write",
        "edit",
    }
)
_ONE_SHOT_READ_ONLY_PROMPT = (
    "This one-shot subprocess exposes only the listed read/search tools. "
    "Bash and mutation tools are intentionally unavailable; do not attempt "
    "to modify the workspace or spawn another agent."
)


class CodingCliAgentInvocationAdapter(_CliAgentInvocationAdapter):
    """Supply Coding's read-only roles and one-shot command profile."""

    _product_label = "Coding"
    _executable_name = "loushang"
    _forbidden_tool_names = _SUBPROCESS_FORBIDDEN_TOOL_NAMES

    def __init__(
        self,
        *,
        workspace_root: str | Path | None = None,
        parent_allowed_tools: Iterable[str],
        executable: str | Path | None = None,
        environment: Mapping[str, str] | None = None,
        agent_types: AgentTypeRegistry | None = None,
        timeout_seconds: float = DEFAULT_AGENT_INVOCATION_TIMEOUT_SECONDS,
        preview_max_bytes: int = DEFAULT_AGENT_INVOCATION_PREVIEW_BYTES,
        preview_max_lines: int = DEFAULT_AGENT_INVOCATION_PREVIEW_LINES,
        rolling_max_bytes: int = DEFAULT_AGENT_INVOCATION_ROLLING_BYTES,
    ) -> None:
        super().__init__(
            workspace_root=workspace_root,
            parent_allowed_tools=parent_allowed_tools,
            executable=executable,
            environment=environment,
            agent_types=agent_types,
            timeout_seconds=timeout_seconds,
            preview_max_bytes=preview_max_bytes,
            preview_max_lines=preview_max_lines,
            rolling_max_bytes=rolling_max_bytes,
        )

    def _default_agent_types(self) -> AgentTypeRegistry:
        return coding_read_only_agent_types()

    def _invocation_command(
        self,
        executable: str,
        spec: AgentTypeSpec,
        cwd: Path,
        allowed_tools: tuple[str, ...],
        model_ref: str | None,
    ) -> tuple[str, ...]:
        command = [
            executable,
            "--mode",
            "print",
            "--no-session",
            "--agent-invocation-profile",
            "read-only-v1",
            "--no-context-files",
            "--system-prompt",
            (
                f"{coding_agent_type_system_prompt(spec.name)}\n\n"
                f"{_ONE_SHOT_READ_ONLY_PROMPT}"
            ),
            "--tools",
            ",".join(allowed_tools),
            "--cwd",
            str(cwd),
        ]
        if model_ref is not None:
            command.extend(("--model", model_ref))
        return tuple(command)


def register_coding_agent_delegate_tool(
    registry: WorkspaceToolRegistry,
    *,
    workspace_root: str | Path | None = None,
    parent_allowed_tools: Iterable[str],
    executable: str | Path | None = None,
    environment: Mapping[str, str] | None = None,
) -> WorkspaceToolRegistry:
    adapter = CodingCliAgentInvocationAdapter(
        workspace_root=workspace_root,
        parent_allowed_tools=parent_allowed_tools,
        executable=executable,
        environment=environment,
    )
    return AgentDelegateToolPack(adapter=adapter).register(registry)


__all__ = [
    "DEFAULT_AGENT_INVOCATION_PREVIEW_BYTES",
    "DEFAULT_AGENT_INVOCATION_PREVIEW_LINES",
    "DEFAULT_AGENT_INVOCATION_ROLLING_BYTES",
    "DEFAULT_AGENT_INVOCATION_TIMEOUT_SECONDS",
    "CodingCliAgentInvocationAdapter",
    "register_coding_agent_delegate_tool",
]
