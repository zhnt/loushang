"""Coding's renderer and model binding for plain Work prompt commands."""

from __future__ import annotations

from typing import TextIO

from loushang.coding.adapters.harnesswork import create_coding_work_runtime
from loushang.coding.interaction.model_selection import ensure_usable_session_model
from loushang.harnesstui.conversation.agent_binding import (
    run_agent_plain_prompt,
    run_agent_plain_prompt_plan,
)
from loushang.harnesswork.integrations.session import SessionWorkPromptCommands


class _CodingPromptCommands(SessionWorkPromptCommands):
    _prepare_session = staticmethod(ensure_usable_session_model)
    _open_work = staticmethod(create_coding_work_runtime)
    _plain_prompt = staticmethod(run_agent_plain_prompt)
    _plain_prompt_plan = staticmethod(run_agent_plain_prompt_plan)

    @staticmethod
    def _build_renderer(stdout: TextIO, stderr: TextIO) -> object:
        from loushang.coding.presentation.tui.plain import PlainCodingUiRenderer

        return PlainCodingUiRenderer(stdout=stdout, stderr=stderr)


run_prompt_command = _CodingPromptCommands.run_prompt_command
run_prompt_plan_command = _CodingPromptCommands.run_prompt_plan_command

__all__ = ["run_prompt_command", "run_prompt_plan_command"]
