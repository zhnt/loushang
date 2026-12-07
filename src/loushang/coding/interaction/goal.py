"""Thin embedded TUI commands over the original Goal and finite Work driver."""

from __future__ import annotations

import hashlib as hashlib
from collections.abc import Iterable, Mapping, Sequence
from typing import cast

from loushang.harnesswork.goal import GoalState
from loushang.harnesswork.integrations.goal_run import (
    FOREGROUND_GOAL_CONTROLS as CONTROLS,  # noqa: F401
)
from loushang.harnesswork.integrations.goal_run import (
    ForegroundGoalProgress,
    _ForegroundGoalCommands,
    execute_foreground_goal_command,
    parse_foreground_goal_task,
)
from loushang.harnesswork.integrations.goal_run import (
    is_goal_command as is_goal_command,
)
from loushang.harnesswork.integrations.goal_run import (
    is_goal_control as is_goal_control,
)

HELP = (
    "Goal: /goal <development target> creates a task in this Session (no model call).\n"
    "/goal new [--check 'command'] [--method NAME] [--calls N] -- <target>\n"
    "/goal run | step | status | pause | cancel | resume | review | accept TOKEN | reject TOKEN REASON | abandon | close\n"
    "Default: human acceptance, 8 total model calls, 4096 output tokens/call, 24 Work, 600s/run.\n"
    "Workspace file tools: read/edit/write; configured checks use original Bash approvals.\n"
    "Run/step/resume authorize model/tool execution under the existing Session permissions."
)


class _SessionCommands(_ForegroundGoalCommands):
    _help_text = HELP
    _closed_message = "Goal resources closed; parent Session remains available."
    _created_message = "Created without running. /goal run starts execution; /goal abandon declines."
    _rejected_message = "Review rejected; /goal run plans from the recorded feedback."

    def _render_goal_history(self, goals: Iterable[GoalState]) -> str:
        return "\n".join(
            f"Goal {state.id}: {state.status}; history read-only; validity=not_checked"
            for state in goals
        )

    def _render_goal_progress(self, state: GoalState, progress: ForegroundGoalProgress) -> str:
        return (
            f"Goal {state.id}: {state.status} ({state.reason or 'ready'})\n"
            f"Target: {state.requirements[0].text}\n"
            f"Model calls: {progress.model_calls}/{progress.model_call_limit}; "
            f"Work: {progress.work_count}/{state.limit}; "
            f"execution_unresolved={progress.execution_unresolved}; validity=not_checked\n"
            "Use /goal review to inspect current evidence and request acceptance."
        )

    def _render_cancellation(self, outcomes: object, control_error: str | None) -> str:
        return (
            self.status()
            + "\nCancellation observations: "
            + str(outcomes)
            + (
                "\nGoal control record unavailable: " + control_error
                if control_error
                else ""
            )
        )

    def _render_review(self, digest: str, changed: list[str], state: GoalState) -> str:
        return (
            self.status()
            + "\nCurrent candidate digest: "
            + digest
            + "\nChanged files since Goal creation:\n"
            + "\n".join(changed)
            + "\nChecks: "
            + str(list(cast(Mapping[str, Sequence[str]], state.metadata["task_contract"])["checks"]))
            + f"\nAfter reviewing the actual files, accept with /goal accept {self.review_token}. "
            "Required configured checks must pass; this token never waives them. "
            "Or /goal reject TOKEN <specific feedback> to continue planning."
        )

    def _attachment_inputs(self):
        from loushang.coding.adapters.goal import GoalConstructionError
        from loushang.coding.adapters.interactive_goal import InteractiveGoal

        return lambda: InteractiveGoal.attach(session=self.session), GoalConstructionError


def parse_task(args):
    return parse_foreground_goal_task(args, help_text=HELP)


async def execute_goal_command(session, text):
    return await execute_foreground_goal_command(session, text, create_commands=_SessionCommands)


class GoalControlSurface:
    """Use the existing surface starter task; no new background task owner."""

    def __init__(self, command, text, request_render):
        from loushang.tui.ui_parts.text_pager import TextPager

        self.command, self.text, self.request_render = command, text, request_render
        self.pager = TextPager(
            "Goal", "Reading Goal or waiting for original execution to settle…"
        )
        self.closed = False

    async def start(self):
        from loushang.tui.ui_parts.text_pager import TextPager

        result = await self.command(self.text)
        if not self.closed:
            self.pager = TextPager(
                "Goal",
                result.error_message
                or result.status_message
                or "Goal command completed.",
            )
            self.request_render()

    def render(self, constraints):
        return self.pager.render(constraints)

    def handle_input(self, event):
        return self.pager.handle_input(event)

    def close(self):
        self.closed = True
