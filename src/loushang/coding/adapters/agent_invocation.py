"""Coding's CLI semantics for the Harness one-shot agent invocation tool."""

from __future__ import annotations

from loushang.coding.session.multiagent import (
    coding_agent_type_system_prompt,
    coding_read_only_agent_types,
)
from loushang.harness.multiagent import AgentTypeRegistry, AgentTypeSpec
from loushang.harness.tools.agent_delegate import (
    AGENT_DELEGATE_TOOL_NAME,
    DEFAULT_AGENT_INVOCATION_PREVIEW_BYTES,
    DEFAULT_AGENT_INVOCATION_PREVIEW_LINES,
    DEFAULT_AGENT_INVOCATION_ROLLING_BYTES,
    DEFAULT_AGENT_INVOCATION_TIMEOUT_SECONDS,
    _CliAgentInvocationAdapter,
)
from loushang.harness.tools.multiagent import MULTIAGENT_TOOL_NAMES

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
    _invocation_profile = "read-only-v1"
    _forbidden_tool_names = _SUBPROCESS_FORBIDDEN_TOOL_NAMES

    def _default_agent_types(self) -> AgentTypeRegistry:
        return coding_read_only_agent_types()

    def _invocation_prompt(self, spec: AgentTypeSpec) -> str:
        return f"{coding_agent_type_system_prompt(spec.name)}\n\n{_ONE_SHOT_READ_ONLY_PROMPT}"


register_coding_agent_delegate_tool = CodingCliAgentInvocationAdapter.register


__all__ = [
    "DEFAULT_AGENT_INVOCATION_PREVIEW_BYTES",
    "DEFAULT_AGENT_INVOCATION_PREVIEW_LINES",
    "DEFAULT_AGENT_INVOCATION_ROLLING_BYTES",
    "DEFAULT_AGENT_INVOCATION_TIMEOUT_SECONDS",
    "CodingCliAgentInvocationAdapter",
    "register_coding_agent_delegate_tool",
]
