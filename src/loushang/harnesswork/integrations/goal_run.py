"""A finite invocation of the original advance port, without another scheduler."""

from __future__ import annotations

import asyncio
import json
import shlex
import time
from collections.abc import Awaitable, Callable, Iterable, Mapping
from dataclasses import dataclass
from hmac import compare_digest
from typing import TYPE_CHECKING, Protocol, TypeVar, cast
from uuid import uuid4

from loushang.harness.host.types import HostActionResult
from loushang.harness.runtime.execution_deadline import ExecutionDeadline
from loushang.harnesswork.goal import GoalError, GoalState
from loushang.harnesswork.goal.tasks import (
    GoalTask,
    changed_review_paths,
    review_identity_digest,
)

if TYPE_CHECKING:
    from loushang.harness.session.agent_product import AgentProductSession
    from loushang.harnesswork.goal.controller import GoalController

_OwnerT = TypeVar("_OwnerT")


class GoalAttachmentCleanupPending(RuntimeError):
    """Retain the partially constructed owner for a same-owner close retry."""

    def __init__(self, owner: object, error: BaseException):
        super().__init__("Goal construction cleanup pending")
        self.owner, self.error = owner, error


async def attach_goal_owner(
    open_owner: Callable[[], Awaitable[_OwnerT]],
    retain: Callable[[_OwnerT], None],
) -> _OwnerT:
    """Keep the same owner for close after successful or partial construction."""
    try:
        owner = await open_owner()
    except GoalAttachmentCleanupPending as error:
        retain(cast(_OwnerT, error.owner))
        raise
    retain(owner)
    return owner


def control_observed_goal(
    owner,
    goal_id: str,
    state: GoalState,
    action: str,
    *,
    command_id: str,
    reason: str,
) -> None:
    """Apply the command to the revision and epoch seen by its caller."""
    owner.controller.control(
        goal_id,
        action,
        command_id=command_id,
        revision=state.revision,
        epoch=state.epoch,
        reason=reason,
    )


async def control_foreground_goal(
    owner, goal_id: str, action: str, *, command_id: Callable[[], str]
):
    """Pause, or attempt the control record and then cancel the original Work."""
    if action not in {"pause", "cancel", "abandon"}:
        raise GoalError("unknown Goal control")
    state = owner.controller.query(goal_id)
    control_error = None
    try:
        if state.status in {"active", "paused"}:
            control_observed_goal(
                owner,
                goal_id,
                state,
                "abandon" if action == "abandon" else "pause",
                command_id=command_id(),
                reason="user_" + action,
            )
    except Exception as error:
        if action == "pause":
            raise
        control_error = str(error)
    if action == "pause":
        return None, None
    return await owner.controller.request_cancel(goal_id), control_error


FOREGROUND_GOAL_CONTROLS = {"status", "pause", "cancel", "review", "abandon", "close"}


def is_goal_command(text):
    return text == "/goal" or text.startswith("/goal ")


def is_goal_control(text):
    if not is_goal_command(text):
        return False
    words = text.split()
    return len(words) == 1 or words[1] in FOREGROUND_GOAL_CONTROLS


def is_direct_goal_request(args: str) -> bool:
    """Return True when a Goal command should run as a plain conversation turn."""
    stripped = args.strip()
    if (
        not stripped
        or stripped.startswith("new ")
        or stripped == "replace"
        or stripped.startswith("replace ")
    ):
        return False
    target = (
        stripped[len("replace") :].strip()
        if stripped.startswith("replace ")
        else stripped
    )
    if not target or target.startswith("--"):
        return False
    tokens = shlex.split(target)
    return not any(
        token in {"-c", "--check", "-m", "--method"}
        for token in tokens[: tokens.index("--") if "--" in tokens else len(tokens)]
    )


def parse_foreground_goal_task(args: str, *, help_text: str) -> GoalTask:
    """Parse the explicit task contract before creating a Goal owner."""
    if not args.startswith("new "):
        return GoalTask(args)
    tokens = shlex.split(args)[1:]
    checks, method, calls = [], None, 8
    while tokens and tokens[0] != "--":
        if len(tokens) < 2:
            raise GoalError(help_text)
        option, value = tokens[:2]
        tokens = tokens[2:]
        if option in {"-c", "--check"}:
            checks.append(value)
        elif option in {"-m", "--method"}:
            method = value
        elif option == "--calls":
            calls = int(value)
        else:
            raise GoalError(help_text)
    if not tokens or tokens[0] != "--":
        raise GoalError(help_text)
    return GoalTask(" ".join(tokens[1:]), tuple(checks), method, calls)


@dataclass(frozen=True, slots=True)
class ForegroundGoalProgress:
    """A read-only observation of the current Goal's original allowance and Work."""

    model_calls: int
    model_call_limit: int | None
    work_count: int
    execution_unresolved: bool


class _ForegroundGoalOwner(Protocol):
    @property
    def controller(self) -> GoalController: ...
    def observe_goal_status(
        self, goal_id: str
    ) -> tuple[GoalState, ForegroundGoalProgress | None]: ...
    async def create_task(self, task: GoalTask) -> str: ...
    async def close(self) -> None: ...
    async def review_basis(self, goal_id: str) -> str: ...
    async def accept(self, goal_id: str, identity: str) -> object: ...
    async def review(
        self,
        goal_id: str,
        identity: str,
        *,
        approved: bool,
        reason: str,
    ) -> object: ...


class _ForegroundGoalCommands:
    """Keep the original Session's Goal, invocation and review token together."""

    _help_text: str
    _created_message: str
    _closed_message: str
    _rejected_message: str

    def __init__(self, session: AgentProductSession) -> None:
        self.session = session
        self.running = self.opening = False
        self.owner: _ForegroundGoalOwner | None = None
        self.goal_id: str | None = None
        self.review_identity: str | None = None
        self.review_token: str | None = None

    async def execute(self, args: str) -> str:
        if not args or args in {"help", "status", "new"}:
            return self.status()
        if args == "close":
            if self.owner is not None:
                await self.owner.close()
            return self._closed_message
        if args in {"pause", "cancel", "abandon"}:
            owner, goal_id = self.require_owner()
            outcomes, control_error = await control_foreground_goal(
                owner, goal_id, args, command_id=lambda: f"control-{uuid4().hex}"
            )
            if args != "pause":
                return self._render_cancellation(outcomes, control_error)
            return self.status()
        if args == "review":
            return await self._review_current_goal()
        if args.startswith(("accept ", "reject ")):
            return await self._decide_review(args)
        if args in {"run", "step", "resume"}:
            return await self._run_foreground(args, steps=1 if args == "step" else 24)
        if args.split()[0] in {
            "accept",
            "reject",
            "run",
            "step",
            "resume",
            *FOREGROUND_GOAL_CONTROLS,
        }:
            raise GoalError(self._help_text)
        status = await self._create_foreground_task(args)
        return status + "\n" + self._created_message

    async def _review_current_goal(self) -> str:
        owner, goal_id = self.require_owner()
        identity = await owner.review_basis(goal_id)
        self.review_identity = identity
        digest = review_identity_digest(identity)
        self.review_token = digest[:16]
        state = owner.controller.query(goal_id)
        snapshot = json.loads(identity)["inventory"]
        baseline = cast(Mapping[str, object], state.metadata["initial_inventory"])
        changed = changed_review_paths(
            set(snapshot) | set(baseline), snapshot, baseline
        )
        return self._render_review(digest, changed[:100], state)

    async def _decide_review(self, args: str) -> str:
        owner, goal_id = self.require_owner()
        approved = args.startswith("accept ")
        if approved:
            if (
                args.split() != ["accept", self.review_token]
                or self.review_identity is None
            ):
                raise GoalError(
                    "use /goal review first; acceptance requires its current token"
                )
            await owner.accept(goal_id, self.review_identity)
        else:
            parts = args.split(maxsplit=2)
            if (
                len(parts) != 3
                or parts[1] != self.review_token
                or self.review_identity is None
            ):
                raise GoalError("use /goal review, then /goal reject TOKEN REASON")
            await owner.review(
                goal_id, self.review_identity, approved=False, reason=parts[2]
            )
        self.review_identity = self.review_token = None
        status = self.status()
        return status if approved else status + "\n" + self._rejected_message

    def _retain_goal_owner(self, owner: _ForegroundGoalOwner) -> None:
        self.owner = owner

    def _open_goal_attachment(self) -> Awaitable[_ForegroundGoalOwner]:
        raise NotImplementedError

    async def _create_foreground_task(self, args: str) -> str:
        if self.opening or self.running:
            raise GoalError("Goal command already in progress")
        self.opening = True
        try:
            task = parse_foreground_goal_task(args, help_text=self._help_text)
            owner = self.owner
            if owner is None:
                owner = await attach_goal_owner(
                    self._open_goal_attachment, self._retain_goal_owner
                )
            self.goal_id = await owner.create_task(task)
            return self.status()
        finally:
            self.opening = False

    def require_owner(self) -> tuple[_ForegroundGoalOwner, str]:
        if self.owner is None or self.goal_id is None:
            raise GoalError("No live Goal in this Session. " + self._help_text)
        return self.owner, self.goal_id

    def status(self) -> str:
        owner, goal_id = self.owner, self.goal_id
        if owner is None:
            from loushang.harnesswork.integrations.goal_store import read_task_history

            history = read_task_history(self.session, missing_ok=True)
            return (
                self._help_text
                if history is None
                else self._render_goal_history(history.goals.values())
            )
        if goal_id is None:
            return self._help_text
        state, progress = owner.observe_goal_status(goal_id)
        if progress is None:
            return self._render_goal_history((state,))
        return self._render_goal_progress(state, progress)

    def _render_goal_history(self, goals: Iterable[GoalState]) -> str:
        raise NotImplementedError

    def _render_goal_progress(
        self, state: GoalState, progress: ForegroundGoalProgress
    ) -> str:
        raise NotImplementedError

    def _render_cancellation(self, outcomes: object, control_error: str | None) -> str:
        raise NotImplementedError

    def _render_review(self, digest: str, changed: list[str], state: GoalState) -> str:
        raise NotImplementedError

    async def _run_foreground(self, action: str, *, steps: int) -> str:
        if self.running:
            raise GoalError("Goal run already in progress")
        owner, goal_id = self.require_owner()
        self.running = True
        try:
            if action == "resume":
                state = owner.controller.query(goal_id)
                control_observed_goal(
                    owner,
                    goal_id,
                    state,
                    "resume",
                    command_id=f"resume-{uuid4().hex}",
                    reason="user_resume",
                )
            await run_goal(owner, goal_id, steps=steps)
            return self.status()
        finally:
            self.running = False


async def execute_foreground_goal_command(
    session, text, *, create_commands
) -> HostActionResult:
    """Route one embedded command through the same retained Goal binding."""
    provider = getattr(session, "list_commands", None)
    if callable(provider) and any(
        getattr(command, "name", None) == "goal" for command in provider()
    ):
        return HostActionResult(
            error_message="/goal conflicts with a selected Session command."
        )
    commands = getattr(session, "_embedded_goal_commands", None)
    if commands is None:
        commands = create_commands(session)
        session._embedded_goal_commands = commands
    return HostActionResult(
        status_message=await commands.execute(text[len("/goal") :].strip())
    )


async def cancel_foreground_goal_command(session: object) -> None:
    """Cancel through the currently running, retained foreground Goal binding."""
    commands = getattr(session, "_embedded_goal_commands", None)
    if commands is not None and commands.running:
        await commands.execute("cancel")


async def run_goal(owner, goal_id: str, *, steps: int = 24, seconds: float = 600):
    """Keep per-Goal allowances; each explicit call has its own time window."""
    deadline = ExecutionDeadline(
        clock=time.monotonic,
        cancel_requested=lambda: False,
        total_reason="goal_run_deadline",
        phase_reason="goal_run_deadline",
    )
    deadline.start_deadlines(seconds)
    try:
        async with asyncio.timeout(seconds):
            for _ in range(steps):
                deadline.checkpoint()
                state = owner.controller.query(goal_id)
                if state.status != "active":
                    break
                result = await owner.advance(
                    goal_id,
                    command_id=f"run-{uuid4().hex}",
                    revision=state.revision,
                    epoch=state.epoch,
                )
                if result.outcome != "work_finished":
                    break
    except (TimeoutError, asyncio.CancelledError):
        state = owner.controller.query(goal_id)
        if state.status == "active" and not owner.controller.fenced:
            control_observed_goal(
                owner,
                goal_id,
                state,
                "pause",
                command_id=f"stop-{uuid4().hex}",
                reason="run_interrupted",
            )
        await owner.controller.request_cancel(goal_id)
        raise
    return owner.controller.query(goal_id)


class _GoalReviewDecision(Protocol):
    @property
    def goal_id(self) -> str: ...

    @property
    def review_token(self) -> str: ...

    @property
    def decision(self) -> str: ...

    @property
    def reason(self) -> str | None: ...


async def submit_goal_review(owner, command: _GoalReviewDecision) -> None:
    """Submit a decision for the current basis and verify its Work reached completion."""
    goal_id = command.goal_id
    try:
        identity = await owner.review_basis(goal_id)
        if not compare_digest(review_identity_digest(identity), command.review_token):
            raise GoalError("review candidate changed; review again")
        if command.decision == "accept":
            receipt = await owner.accept(goal_id, identity)
        else:
            receipt = await owner.review(
                goal_id, identity, approved=False, reason=command.reason
            )
    except asyncio.CancelledError:
        await owner.controller.request_cancel(goal_id)
        raise
    facts = owner.controller.facts()
    operations = {
        batch.operation_id for batch in facts.batches if batch.command_id == receipt.id
    }
    if not any(
        run.operation_id in operations and run.status == "completed"
        for run in facts.runs
    ):
        raise GoalError("review Work did not finish")
