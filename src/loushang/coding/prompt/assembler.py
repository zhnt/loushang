"""Coding compatibility adapter over standard Harness prompt assembly."""

from __future__ import annotations

from typing import Any

from loushang.agent.types import AgentTool
from loushang.coding.prompt.defaults import DEFAULT_CODING_SYSTEM_PROMPT
from loushang.harness.capabilities.prompt import PromptSectionComposer
from loushang.harness.capabilities.prompt_assembly import PromptAssembly
from loushang.harness.capabilities.prompt_assembly import (
    assemble_prompt as assemble_harness_prompt,
)
from loushang.harness.capabilities.prompt_assembly import (
    assemble_system_prompt as assemble_harness_system_prompt,
)
from loushang.harness.resources.activation import ResourceActivation
from loushang.harness.resources.types import ResourceBundle
from loushang.harness.tools.core import ToolDefinition


def assemble_prompt(
    *,
    base_prompt: str | None = None,
    resource_bundle: ResourceBundle | None = None,
    tool_definitions: list[ToolDefinition] | None = None,
    tools: list[AgentTool[Any]] | None = None,
    tool_prompt: str | None = None,
    resource_activation: ResourceActivation | None = None,
    prompt_section_composer: PromptSectionComposer | None = None,
) -> PromptAssembly:
    """Assemble a prompt with Coding's historical fallback."""
    return assemble_harness_prompt(
        fallback_base_prompt=DEFAULT_CODING_SYSTEM_PROMPT, **locals(),
    )


def assemble_system_prompt(
    *,
    base_prompt: str | None = None,
    resource_bundle: ResourceBundle | None = None,
) -> str:
    return assemble_harness_system_prompt(
        base_prompt=base_prompt, resource_bundle=resource_bundle,
        fallback_base_prompt=DEFAULT_CODING_SYSTEM_PROMPT,
    )


__all__ = [
    "DEFAULT_CODING_SYSTEM_PROMPT",
    "PromptAssembly",
    "assemble_prompt",
    "assemble_system_prompt",
]
