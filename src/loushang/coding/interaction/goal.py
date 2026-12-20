"""Thin embedded TUI commands over the original Goal and finite Work driver."""

from __future__ import annotations

import hashlib as hashlib
import sys
from collections.abc import Iterable, Mapping, Sequence
from functools import partial
from typing import cast

from loushang.harnesstui.surface.factory import CommandResultSurface
from loushang.harnesswork.goal import GoalError, GoalState
from loushang.harnesswork.goal.tasks import GoalTask
from loushang.harnesswork.integrations.goal_run import (
    FOREGROUND_GOAL_CONTROLS as CONTROLS,  # noqa: F401
)
from loushang.harnesswork.integrations.goal_run import (
    ForegroundGoalProgress,
    _ForegroundGoalCommands,
    execute_foreground_goal_command,
    parse_foreground_goal_task,
    run_goal,
)
from loushang.harnesswork.integrations.goal_run import (
    is_goal_command as is_goal_command,
)
from loushang.harnesswork.integrations.goal_run import (
    is_goal_control as is_goal_control,
)

HELP = (
    "Goal: /goal <development target> creates a task in this Session (no model call).\n"
    "/goal new [--isolated] [--check 'command'] [--method NAME] [--calls N] -- <target>\n"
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

    def _parse_task(self, args: str) -> GoalTask:
        task, isolated = parse_foreground_goal_task(
            args, help_text=self._help_text, allow_isolated=True
        )
        if isolated and self.owner is not None:
            raise GoalError(
                "--isolated requires a fresh Goal; close the current Goal first"
            )
        if isolated and not sys.platform.startswith("linux"):
            raise GoalError(
                "--isolated Goal execution currently requires Linux directory-writer leases"
            )
        return task

    async def _create_foreground_task(self, args: str) -> str:
        _, isolated = parse_foreground_goal_task(
            args, help_text=self._help_text, allow_isolated=True
        )
        if isolated:
            return await self._create_isolated_foreground_task(args)
        return await super()._create_foreground_task(args)

    async def _create_isolated_foreground_task(self, args: str) -> str:
        if self.opening or self.running:
            raise GoalError("Goal command already in progress")
        from loushang.coding.composition.bootstrap import create_agent_session_runtime
        from loushang.coding.workspace.worktree import (
            create_coding_git_workspace_manager,
        )

        self.opening = True
        sdk = None
        isolated_session = None
        manager = None
        workspace_ref = None
        try:
            task = self._parse_task(args)
            source_cwd = self.session.session_manager.get_cwd()
            manager = create_coding_git_workspace_manager(cwd=source_cwd)
            record = await manager.acquire(
                owner_ref=f"interactive-goal:{self.session.session_id}",
                name_hint="goal",
            )
            workspace_ref = record.workspace_ref
            sdk = create_agent_session_runtime(
                session_dir=manager.state_root / "goal-sessions",
                model=self.session.agent.model,
                enable_multiagent=False,
            )
            isolated_session = await sdk.create_session(cwd=record.path)
            from loushang.coding.adapters.interactive_goal import InteractiveGoal

            owner = await InteractiveGoal.attach(session=isolated_session)
            self.owner = owner
            self.goal_id = await owner.create_task(task)
            await run_goal(owner, self.goal_id, steps=24)
            state = owner.controller.query(self.goal_id)
            await owner.close()
            self.owner = None
            self.goal_id = None
            await sdk.dispose_bound_session(isolated_session)
            isolated_session = None
            await manager.release(workspace_ref)
            released = True
        except BaseException as original_error:
            if (
                manager is not None
                and workspace_ref is not None
                and not locals().get("released")
            ):
                try:
                    record = manager.get(workspace_ref)
                    if record.runtime_owned:
                        await manager.release(workspace_ref)
                    if manager.get(workspace_ref).status != "discarded":
                        await manager.discard(workspace_ref)
                except BaseException as cleanup_error:
                    original_error.add_note(
                        f"isolated workspace cleanup also failed: {cleanup_error!r}"
                    )
            raise
        finally:
            if isolated_session is not None and sdk is not None:
                await sdk.dispose_bound_session(isolated_session)
            if sdk is not None:
                await sdk.dispose_session_runtime()
            self.opening = False
        return (
            f"Isolated Goal {self.goal_id} stopped ({state.status}: {state.reason}) "
            f"in a retained worktree ({workspace_ref}).\n"
            f"Review with: loushang workspace diff {workspace_ref}\n"
            "Apply after review: loushang workspace apply " + workspace_ref
        )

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
