"""Coding model preparation bound to the shared scenario CLI."""

from __future__ import annotations

from pathlib import Path
from typing import Any, TextIO

from loushang.coding.interaction.model_selection import ensure_usable_session_model
from loushang.harness.scenario.cli import bind_workflow_command_runner, run_workflow_cli


async def run_prompt_steps_workflow(
    *,
    runtime: Any,
    session: Any,
    workflow_path: str | Path,
    cwd: str | Path,
    stdout: TextIO,
    stderr: TextIO,
    verbose: bool = False,
    default_step_timeout_s: float | None = 300.0,
    output_mode: str = "text",
) -> int:
    return await run_workflow_cli(
        runtime=runtime,
        session=session,
        workflow_path=workflow_path,
        cwd=cwd,
        stdout=stdout,
        stderr=stderr,
        verbose=verbose,
        default_step_timeout_s=default_step_timeout_s,
        output_mode=output_mode,
        prepare_agent_session=ensure_usable_session_model,
        command_runner=bind_workflow_command_runner(session, command_prefix=("/bin/sh", "-c")),
    )


__all__ = ["run_prompt_steps_workflow"]
