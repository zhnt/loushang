"""Coding model preparation bound to the shared scenario CLI."""

from functools import partial

from loushang.coding.interaction.model_selection import ensure_usable_session_model
from loushang.harness.scenario.cli import run_workflow_cli

run_prompt_steps_workflow = partial(
    run_workflow_cli,
    prepare_agent_session=ensure_usable_session_model,
    command_prefix=("/bin/sh", "-c"),
)

__all__ = ["run_prompt_steps_workflow"]
