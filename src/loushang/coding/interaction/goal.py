"""Thin embedded TUI commands over the original Goal and finite Work driver."""

from __future__ import annotations

import hashlib as hashlib
from collections.abc import Iterable, Mapping, Sequence
from functools import partial
from typing import cast

from loushang.harnesstui.surface.factory import CommandResultSurface
from loushang.harnesswork.goal import GoalError, GoalState
from loushang.harnesswork.integrations.goal_run import (
    FOREGROUND_GOAL_CONTROLS as CONTROLS,  # noqa: F401
)
from loushang.harnesswork.integrations.goal_run import (
    ForegroundGoalProgress,
    _ForegroundGoalCommands,
    execute_foreground_goal_command,
    is_direct_goal_request,
    parse_foreground_goal_task,
)
from loushang.harnesswork.integrations.goal_run import (
    is_goal_command as is_goal_command,
)
from loushang.harnesswork.integrations.goal_run import (
    is_goal_control as is_goal_control,
)

HELP = (
    "Goal: /goal <development target> creates and runs a task in this Session.\n"
    "/goal replace <development target> abandons the current task and runs the new one.\n"
    "/goal new [--check 'command'] [--method NAME] [--calls N] -- <target>  (create only)\n"
    "/goal run | step | status | pause | cancel | resume | review | accept TOKEN | reject TOKEN REASON | abandon | close\n"
    "Default: human acceptance, 8 total model calls, 4096 output tokens/call, 24 Work, 600s/run.\n"
    "Workspace file tools: read/edit/write; configured checks use original Bash approvals.\n"
    "Run/step/resume authorize model/tool execution under the existing Session permissions."
)


class _SessionCommands(_ForegroundGoalCommands):
    _help_text = HELP
    _closed_message = "Goal resources closed; parent Session remains available."
    _created_message = (
        "Created without running. /goal run starts execution; /goal abandon declines."
    )
    _rejected_message = "Review rejected; /goal run plans from the recorded feedback."

    def _render_goal_history(self, goals: Iterable[GoalState]) -> str:
        return "\n".join(
            f"Goal {state.id}: {state.status}; history read-only; validity=not_checked"
            for state in goals
        )

    def _render_goal_progress(
        self, state: GoalState, progress: ForegroundGoalProgress
    ) -> str:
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
            + str(
                list(
                    cast(Mapping[str, Sequence[str]], state.metadata["task_contract"])[
                        "checks"
                    ]
                )
            )
            + f"\nAfter reviewing the actual files, accept with /goal accept {self.review_token}. "
            "Required configured checks must pass; this token never waives them. "
            "Or /goal reject TOKEN <specific feedback> to continue planning."
        )

    async def execute(self, args: str) -> str:
        stripped = args.strip()
        if stripped == "replace" or stripped.startswith("replace "):
            target = stripped[len("replace") :].strip()
            if not target or target.startswith("--"):
                raise GoalError(self._help_text)
            return await self._create_and_run_foreground_task(
                target, replace_existing=True
            )
        if (
            stripped
            and stripped
            not in {"help", "status", "close", "review", "pause", "cancel", "abandon"}
            and not stripped.startswith(("accept ", "reject "))
            and stripped.split()[0] not in {"run", "step", "resume", "new"}
        ):
            if is_direct_goal_request(stripped):
                return await self._run_direct_conversation(stripped)
            return await self._create_and_run_foreground_task(
                stripped, replace_existing=self._current_goal_unstarted()
            )
        return await super().execute(args)

    async def _run_direct_conversation(self, args: str) -> str:
        target = args.strip()
        if target.startswith("replace "):
            target = target[len("replace") :].strip()
            if self.owner is not None and self.goal_id is not None:
                state = self.owner.controller.query(self.goal_id)
                if state.status in {"active", "paused"}:
                    await self.execute("abandon")
        if not target or target.startswith("--"):
            raise GoalError(self._help_text)
        prompt = (
            "Complete the following goal directly in this conversation. "
            "If the goal asks you to run, execute, or compare programs, you must "
            "actually invoke the command tool and use its exit code and output as evidence; "
            "never infer execution results by reading code alone. For pure calculation "
            "or Q&A, reply directly without creating unnecessary workspace files.\n\n"
            f"Goal: {target}"
        )
        await self.session.prompt(prompt, source="goal-direct")
        return ""

    def _current_goal_unstarted(self) -> bool:
        if self.owner is None or self.goal_id is None:
            return False
        state = self.owner.controller.query(self.goal_id)
        return (
            state.status in {"active", "paused"}
            and not self.owner.controller.facts().batches
        )

    async def _create_and_run_foreground_task(
        self, args: str, *, replace_existing: bool
    ) -> str:
        if self.opening or self.running:
            raise GoalError("Goal command already in progress")
        from loushang.coding.adapters.interactive_goal import InteractiveGoal

        self.opening = True
        try:
            task = parse_foreground_goal_task(args, help_text=self._help_text)
            if self.owner is None:
                owner = await InteractiveGoal.attach(session=self.session)
                self.owner = owner
            self.goal_id = await self.owner.create_task(
                task, replace_existing=replace_existing
            )
        finally:
            self.opening = False
        return await self.execute("run")

    def _open_goal_attachment(self):
        from loushang.coding.adapters.interactive_goal import InteractiveGoal

        return InteractiveGoal.attach(session=self.session)


parse_task = partial(parse_foreground_goal_task, help_text=HELP)
execute_goal_command = partial(
    execute_foreground_goal_command, create_commands=_SessionCommands
)


class GoalControlSurface(CommandResultSurface):
    """Coding's copy for the shared command result surface."""

    title = "Goal"
    pending = "Reading Goal or waiting for original execution to settle…"
    completed = "Goal command completed."
