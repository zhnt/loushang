"""Coding's CLI adapter for immediate, session-owned collaboration recipes."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path
from typing import Any, TextIO

from loushang.coding.composition.bootstrap import (
    BootstrapServices,
    create_agent_session_runtime,
)
from loushang.coding.session.multiagent import (
    coding_read_only_agent_types,
    coding_recipe_context_plan,
)
from loushang.harness.cli.multiagent import (
    prepare_multiagent_session_runtime,
    resolve_multiagent_cli_model_selection,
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
        resolve_default_model=resolve_multiagent_cli_model_selection,
        prepare_runtime=partial(
            prepare_multiagent_session_runtime,
            scripted_provider=True,
            build_tool_registry=build_tool_registry,
            runtime_builder=runtime_builder,
        ),
        bind_context=_bind_context,
        product_label="Coding",
    )


def _bind_context() -> RecipeContextBuilder:
    agent_types = coding_read_only_agent_types()
    return lambda role, model: coding_recipe_context_plan(
        agent_type=role.agent_type,
        model=model,
        agent_types=agent_types,
    )


__all__ = [
    "run_coding_multiagent_command",
]
