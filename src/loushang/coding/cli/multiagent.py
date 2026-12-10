"""Coding's CLI adapter for immediate, session-owned collaboration recipes."""

from __future__ import annotations

from functools import partial

from loushang.coding.composition.bootstrap import create_agent_session_runtime
from loushang.coding.session.multiagent import (
    coding_agent_type_system_prompt,
    coding_read_only_agent_types,
)
from loushang.harness.cli.multiagent import run_multiagent_command

run_coding_multiagent_command = partial(
    run_multiagent_command,
    runtime_builder=create_agent_session_runtime,
    read_agent_types=coding_read_only_agent_types,
    role_prompt=coding_agent_type_system_prompt,
    product_label="Coding",
)

__all__ = ["run_coding_multiagent_command"]
