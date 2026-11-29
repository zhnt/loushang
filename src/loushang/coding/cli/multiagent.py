"""Coding's CLI adapter for immediate, session-owned collaboration recipes."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path
from typing import Any, TextIO

from loushang.ai.model import ModelSelection
from loushang.ai.model.registry import ModelRegistry
from loushang.coding.composition.bootstrap import (
    BootstrapServices,
    create_agent_session_runtime,
)
from loushang.coding.session.multiagent import (
    coding_read_only_agent_types,
    coding_recipe_context_plan,
)
from loushang.harness.cli.agent_args import resolve_agent_cli_model_selection
from loushang.harness.cli.multiagent import (
    MultiAgentRunCommand,
    prepare_multiagent_session_runtime,
    run_multiagent_command,
)
from loushang.harness.multiagent.executor import RecipeContextBuilder
from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry

RuntimeBuilder = Callable[..., Any]
ServicesBuilder = Callable[[Path], BootstrapServices]
ToolRegistryBuilder = Callable[..., WorkspaceToolRegistry]


async def run_coding_multiagent_command(
    argv: Sequence[str],
    *,
    stdin: TextIO | None = None,
    stdout: TextIO,
    stderr: TextIO,
    cwd: str | Path | None = None,
    services: BootstrapServices | Any | None = None,
    build_services: ServicesBuilder,
    build_tool_registry: ToolRegistryBuilder,
    runtime_builder: RuntimeBuilder = create_agent_session_runtime,
) -> int:
    """Parse and run one Coding collaboration command."""

    del stdin
    return await run_multiagent_command(
        argv,
        stdout=stdout,
        stderr=stderr,
        cwd=cwd,
        services=services,
        build_services=build_services,
        resolve_default_model=_resolve_default_model,
        prepare_runtime=partial(
            _prepare_runtime,
            build_tool_registry=build_tool_registry,
            runtime_builder=runtime_builder,
        ),
        bind_context=_bind_context,
        product_label="Coding",
    )


def _prepare_runtime(
    command: MultiAgentRunCommand,
    services: BootstrapServices,
    model: ModelSelection | None,
    *,
    build_tool_registry: ToolRegistryBuilder,
    runtime_builder: RuntimeBuilder,
) -> Callable[[], Any]:
    if command.provider == "scripted":
        from loushang.coding.cli.multiagent_scripted import (
            scripted_multiagent_services,
            scripted_multiagent_stream,
        )

        services = scripted_multiagent_services(services)
        runtime_builder = partial(runtime_builder, stream_fn=scripted_multiagent_stream)
    return prepare_multiagent_session_runtime(
        command, services, model,
        build_tool_registry=build_tool_registry, runtime_builder=runtime_builder,
    )


def _bind_context() -> RecipeContextBuilder:
    agent_types = coding_read_only_agent_types()
    return lambda role, model: coding_recipe_context_plan(
        agent_type=role.agent_type,
        model=model,
        agent_types=agent_types,
    )


def _resolve_default_model(
    command: MultiAgentRunCommand,
    registry: ModelRegistry | None = None,
) -> ModelSelection | None:
    if command.provider == "scripted":
        from loushang.coding.cli.multiagent_scripted import SCRIPTED_MODEL

        if command.model not in {None, SCRIPTED_MODEL.model_id}:
            raise ValueError(
                "--provider scripted uses the fixed multiagent-check model"
            )
        return SCRIPTED_MODEL
    return resolve_agent_cli_model_selection(command, registry)


__all__ = [
    "run_coding_multiagent_command",
]
