"""Retain hosted Goal command receipts and tasks with the original Goal owner."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING, Generic, Protocol, Self, TypeVar, cast
from uuid import uuid4

from loushang.ai.model.selection import (
    is_usable_model_selection,
    normalize_model_selection,
)
from loushang.appserver.execution.goal_model import (
    ExecutionGoalStatusV1,
    InteractiveGoalCommandStatusV1,
    InteractiveGoalCommandV1,
    InteractiveGoalCommandViewV1,
    InteractiveGoalReviewSubmissionV1,
    InteractiveGoalReviewV1,
    InteractiveGoalViewV1,
    is_review_path,
)
from loushang.appserver.protocol import SessionIdentityV1
from loushang.harnesswork.goal import GoalError
from loushang.harnesswork.goal.tasks import (
    GoalTask,
    changed_review_paths,
    review_identity_digest,
)

if TYPE_CHECKING:
    from loushang.harness.session.agent_product import AgentProductSession
    from loushang.harnesswork.goal.controller import GoalController
    from loushang.harnesswork.goal.records import GoalHistory


_COMMAND_LIMIT = 256
_Command = InteractiveGoalCommandV1 | InteractiveGoalReviewSubmissionV1


class _GoalOwner(Protocol):
    @property
    def controller(self) -> GoalController: ...


OwnerT = TypeVar("OwnerT", bound=_GoalOwner, contravariant=True)


class HostedGoalCommands(Generic[OwnerT]):
    def __init__(
        self, *,
        review_owner_type: Callable[[], type[_GoalOwner]],
        error: type[Exception],
        task_name: str,
    ) -> None:
        self._review_owner_type = review_owner_type
        self._error = error
        self._task_name = task_name
        self._commands: dict[str, InteractiveGoalCommandViewV1] = {}
        self._requests: dict[str, _Command] = {}
        self._latest: str | None = None
        self._task: asyncio.Task[None] | None = None
        self._started = False
        self._cancel_requested = False
        self._unknown = False

    @property
    def running(self) -> bool:
        return self._task is not None and not self._task.done()

    @property
    def settled(self) -> bool:
        return not self.running and not self._unknown

    @property
    def latest(self) -> InteractiveGoalCommandViewV1 | None:
        return self._commands[self._latest] if self._latest is not None else None

    def submit(
        self,
        owner: OwnerT,
        command: _Command,
        *,
        check_current: Callable[[], None],
        require_idle: Callable[[], None],
    ) -> InteractiveGoalCommandViewV1:
        prior = self._commands.get(command.command_id)
        if prior is not None:
            check_current()
            if self._requests[command.command_id] != command:
                raise self._error("Goal command identity conflict")
            return prior

        controls = command.action in {"pause", "cancel"}
        # Keep space for both controls after accepting the final runnable command.
        if len(self._commands) >= _COMMAND_LIMIT - (0 if controls else 2):
            raise self._error("Hosted Goal command capacity reached")
        if controls:
            return self._control(owner, command, check_current)
        return self._start(owner, command, check_current, require_idle)

    def _record(
        self, command: _Command, status: InteractiveGoalCommandStatusV1,
    ) -> InteractiveGoalCommandViewV1:
        view = InteractiveGoalCommandViewV1(command.command_id, command.action, status)
        self._commands[command.command_id] = view
        self._requests[command.command_id] = command
        self._latest = command.command_id
        return view

    def _control(
        self, owner: OwnerT, command: _Command, check_current: Callable[[], None],
    ) -> InteractiveGoalCommandViewV1:
        if command.action == "cancel":
            if not self.running or self._cancel_requested:
                raise self._error("No cancellable Hosted Goal command")
            check_current()
            # A coroutine cancelled before its first instruction cannot run
            # run_goal's cancellation handler. There is no Work to cancel yet.
            if not self._started and owner.controller.query(command.goal_id).status == "active":
                self._change_state(owner, command.goal_id, "pause", "user_cancel")
            result = self._record(command, "settling")
            self._request_stop()
            return result

        if owner.controller.query(command.goal_id).status != "active" or (
            self.running and (self._cancel_requested or self.latest is not None and self.latest.action in {"accept", "reject"})
        ):
            raise self._error("Goal cannot pause")
        check_current()
        self._change_state(owner, command.goal_id, "pause", "user_pause")
        return self._record(command, "settling" if self.running else "finished")

    def _start(
        self, owner: OwnerT, command: _Command,
        check_current: Callable[[], None], require_idle: Callable[[], None],
    ) -> InteractiveGoalCommandViewV1:
        if self.running or self._unknown or owner.controller.fenced:
            raise self._error("Hosted Goal command unavailable")
        required = "paused" if command.action in {"resume", "accept", "reject"} else "active"
        if owner.controller.query(command.goal_id).status != required:
            raise self._error("Hosted Goal has the wrong state")
        facts = owner.controller.facts()
        if facts.busy or facts.unresolved:
            raise self._error("Original Goal Work is still unsettled")
        require_idle()
        check_current()
        if command.action == "resume":
            self._change_state(owner, command.goal_id, "resume", "user_resume")
        # The journal mutation, task publication and receipt share this no-await cut.
        self._started = self._cancel_requested = False
        published: asyncio.Future[None] = asyncio.get_running_loop().create_future()
        runner = self._run(owner, command, published)
        try:
            self._task = asyncio.create_task(runner, name=self._task_name)
        except Exception:
            runner.close()
            return self._record(command, "failed")
        result = self._record(command, "running")
        published.set_result(None)
        return result

    @staticmethod
    def _change_state(owner: OwnerT, goal_id: str, action: str, reason: str) -> None:
        from loushang.harnesswork.integrations.goal_run import control_observed_goal

        state = owner.controller.query(goal_id)
        control_observed_goal(
            owner, goal_id, state, action, command_id=f"hosted-{uuid4().hex}", reason=reason,
        )

    async def _execute(self, owner: OwnerT, command: _Command) -> None:
        from loushang.harnesswork.integrations.goal_run import (
            run_goal,
            submit_goal_review,
        )

        if isinstance(command, InteractiveGoalReviewSubmissionV1):
            if not isinstance(owner, self._review_owner_type()):
                raise self._error("current Goal cannot be reviewed")
            await submit_goal_review(owner, command)
        else:
            await run_goal(
                owner, command.goal_id, steps=1 if command.action == "step" else 24,
            )

    async def _run(
        self, owner: OwnerT, command: _Command, published: asyncio.Future[None],
    ) -> None:
        await published
        self._started = True
        status: InteractiveGoalCommandStatusV1 = "finished"
        try:
            if not self._cancel_requested:
                await self._execute(owner, command)
        except asyncio.CancelledError:
            if not self._cancel_requested:
                status = "unknown"
        except Exception:
            status = "failed"
        try:
            facts = owner.controller.facts()
            if owner.controller.fenced or facts.busy or facts.unresolved:
                status = "unknown"
        except Exception:
            status = "unknown"
        self._unknown = status == "unknown"
        for key, view in self._commands.items():
            if view.status in {"running", "settling"}:
                self._commands[key] = replace(view, status=status)

    def _request_stop(self) -> None:
        if self._cancel_requested:
            return
        self._cancel_requested = True
        if self._started and self._task is not None:
            self._task.cancel()

    async def stop(self) -> None:
        task = self._task
        if task is not None and not task.done():
            self._request_stop()
            await asyncio.shield(task)


class _ReviewGoalOwner(_GoalOwner, Protocol):
    async def review_basis(self, goal_id: str) -> str: ...

    def review_check_status(self, goal_id: str, snapshot) -> tuple[int, bool]: ...


class _AttachedGoalOwner(_ReviewGoalOwner, Protocol):
    @property
    def _closing(self) -> bool: ...

    @classmethod
    async def attach(cls, *, session: AgentProductSession) -> Self: ...

    @staticmethod
    def require_session_tools(session: AgentProductSession, workspace: Path) -> None: ...

    async def create_task(
        self, task: GoalTask, *, check_current: Callable[[], None],
    ) -> str: ...

    async def close(self) -> None: ...


async def summarize_review(owner: _ReviewGoalOwner, goal_id: str) -> InteractiveGoalReviewV1:
    """Project the recorded review basis without exposing source content."""
    identity = await owner.review_basis(goal_id)
    snapshot = json.loads(identity)["inventory"]
    state = owner.controller.query(goal_id)
    initial = state.metadata["initial_inventory"]
    if not isinstance(initial, Mapping):
        raise GoalError("Goal creation inventory unavailable")
    changed = changed_review_paths(snapshot.keys() | initial.keys(), snapshot, initial)
    names = tuple(path for path in changed if is_review_path(path))[:100]
    count, satisfied = owner.review_check_status(goal_id, snapshot)
    return InteractiveGoalReviewV1(
        goal_id, state.revision, state.epoch, review_identity_digest(identity), names,
        len(changed) != len(names), count, satisfied,
    )


AttachedOwnerT = TypeVar("AttachedOwnerT", bound=_AttachedGoalOwner)


@dataclass(frozen=True, slots=True)
class _InteractiveGoalStatus:
    goal_id: str
    status: str
    revision: int
    epoch: int
    execution_unresolved: bool


_HostedGoalSessionT = TypeVar("_HostedGoalSessionT", bound="AgentProductSession")


class _HostedGoalAttachment(Generic[AttachedOwnerT, _HostedGoalSessionT]):
    """Own a Goal attachment from construction through same-owner close retry."""

    def __init__(
        self,
        session: _HostedGoalSessionT,
        identity: SessionIdentityV1,
        workspace: Path,
        *,
        closing: Callable[[], bool],
        execution_idle: Callable[[], bool],
        title_pending: Callable[[], bool],
        goal_type: Callable[[], type[AttachedOwnerT]],
        construction_error: Callable[[], Callable[[AttachedOwnerT, BaseException], RuntimeError]],
        command_task_name: str,
        tools_pending: Callable[[_HostedGoalSessionT], bool] | None = None,
    ) -> None:
        self._tools_pending = tools_pending
        self._preparation_cleanup_pending = False
        self._goal_type = goal_type
        self._goal_construction_error = construction_error
        self._goal_commands: HostedGoalCommands[AttachedOwnerT] = HostedGoalCommands(
            review_owner_type=goal_type, error=GoalError, task_name=command_task_name,
        )
        self._session = session
        self.identity = identity
        self._workspace = workspace
        self._closing = closing
        self._execution_idle = execution_idle
        self._title_pending = title_pending
        self._interactive_goal_owner: AttachedOwnerT | None = None
        self._interactive_goal_id: str | None = None
        self._interactive_goal_lock = asyncio.Lock()

    def _read_goal_history(self) -> GoalHistory | None:
        from loushang.harnesswork.integrations.goal_store import read_task_history

        return read_task_history(self._session, missing_ok=True)

    def _matches_goal_session(self) -> bool:
        return (
            self._session.session_id == self.identity.session_id
            and Path(self._session.session_manager.get_cwd()).resolve() == self._workspace
        )

    def _require_interactive_goal_admission(self) -> None:
        session = self._session
        if self._closing() or not session.execution_available:
            raise GoalError("Hosted Session is unavailable for an interactive Goal")
        if not self._execution_idle():
            raise GoalError("Hosted execution is busy, closing, or reserved for a fixed profile")
        if self._title_pending():
            raise GoalError("Hosted Session is finishing title generation")
        if not is_usable_model_selection(normalize_model_selection(session.agent.model)):
            raise GoalError("Interactive Goal requires the current Hosted model")
        if not session.session_manager.is_persisted():
            raise GoalError("Interactive Goal requires a persistent Transcript")
        if not self._matches_goal_session():
            raise GoalError("Interactive Goal requires the original Hosted Session and Workspace")

    def _awaiting_tools(self) -> bool:
        return self._tools_pending is not None and self._tools_pending(self._session)

    async def _settle_failed_preparation(self) -> None:
        self._preparation_cleanup_pending = True
        await self._session.settle_execution(interrupted=True)
        self._preparation_cleanup_pending = False

    async def _prepare_goal_session(self, check_current: Callable[[], None]) -> None:
        """Hold the original Session across first publication, without submitting a turn."""
        self._require_goal_idle()
        check_current()
        admission = self._session.runtime.execution_admission
        reservation = admission.reserve_candidate()
        try:
            try:
                await self._session.prepare_execution()
            except BaseException:
                await self._settle_failed_preparation()
                raise
            check_current()
            self._require_goal_idle()
            admission.validate_reservation(reservation, require_operation=False)
        finally:
            reservation.release()
        self._goal_type().require_session_tools(self._session, self._workspace)

    async def create_interactive_goal(
        self, target: str, *, check_current: Callable[[], None] | None = None,
    ) -> _InteractiveGoalStatus:
        """Bind the current Session and record one user target."""
        goal_type = self._goal_type()
        task = GoalTask(target)
        if self._interactive_goal_lock.locked():
            raise self._goal_commands._error("Interactive Goal ownership is already changing")
        async with self._interactive_goal_lock:
            self._require_interactive_goal_admission()
            if check_current is not None:
                check_current()
            if self._interactive_goal_owner is not None:
                raise self._goal_commands._error("Hosted Session already owns an interactive Goal")
            if check_current is not None and self._awaiting_tools():
                await self._prepare_goal_session(check_current)
            from loushang.harnesswork.integrations.goal_run import attach_goal_owner

            owner = await attach_goal_owner(
                lambda: goal_type.attach(session=self._session),
                self._retain_interactive_goal_owner,
            )

            def check_publication() -> None:
                self._require_interactive_goal_admission()
                if check_current is not None:
                    check_current()

            try:
                goal_id = await owner.create_task(task, check_current=check_publication)
            except BaseException as error:
                try:
                    await self._close_interactive_goal_locked()
                except BaseException as cleanup:
                    raise self._goal_construction_error()(owner, error) from cleanup
                raise
            self._interactive_goal_id = goal_id
            return self._interactive_goal_status(owner, goal_id)

    def _retain_interactive_goal_owner(self, owner: AttachedOwnerT) -> None:
        self._interactive_goal_owner = owner

    def _review_available(self, owner: _GoalOwner, goal_id: str) -> bool:
        state = owner.controller.query(goal_id)
        if (
            state.status != "paused"
            or state.reason != "review_required"
            or not self._goal_commands.settled
            or owner.controller.fenced
        ):
            return False
        facts = owner.controller.facts()
        return not facts.busy and not facts.unresolved

    def _attached_interactive_goal_view(self) -> InteractiveGoalViewV1 | None:
        owner, goal_id = self._interactive_goal_owner, self._interactive_goal_id
        if self._preparation_cleanup_pending or (owner is not None and owner._closing):
            return InteractiveGoalViewV1("cleanup_pending")
        if self._interactive_goal_lock.locked() and goal_id is None:
            return InteractiveGoalViewV1("creating")
        if owner is None:
            return None
        if goal_id is None:
            return InteractiveGoalViewV1("cleanup_pending")
        view = self._interactive_goal_status(owner, goal_id)
        return InteractiveGoalViewV1(
            "present", view.goal_id, cast(ExecutionGoalStatusV1, view.status),
            view.revision, view.epoch, view.execution_unresolved, self._goal_commands.latest,
            review_available=self._review_available(owner, goal_id),
        )

    async def interactive_goal_view(self, *, for_creation: bool = False) -> InteractiveGoalViewV1:
        """Only an explicit create may proceed to preparation under the attachment lock."""
        goal_type = self._goal_type()
        from loushang.harness.journal.owned import settled_io
        from loushang.harness.session.execution_admission import (
            SessionExecutionUnavailable,
        )
        from loushang.harnesswork.goal import GoalError

        attached = self._attached_interactive_goal_view()
        if attached is not None:
            return attached
        if not self._matches_goal_session() or not self._session.session_manager.is_persisted():
            return InteractiveGoalViewV1("not_ready")
        try:
            history = await settled_io(self._read_goal_history)
        except (GoalError, OSError):
            # A creator may have acquired the original journal while this read was in flight.
            attached = self._attached_interactive_goal_view()
            if attached is not None:
                return attached
            raise
        attached = self._attached_interactive_goal_view()
        if attached is not None:
            return attached
        if history is not None and history.goals:
            return InteractiveGoalViewV1("historical")
        try:
            self._require_interactive_goal_admission()
            self._session.runtime.execution_admission.require_current()
            if not (for_creation and self._awaiting_tools()):
                goal_type.require_session_tools(self._session, self._workspace)
        except (GoalError, SessionExecutionUnavailable):
            return InteractiveGoalViewV1("not_ready")
        return InteractiveGoalViewV1("ready")

    def _require_goal_idle(self) -> None:
        self._require_interactive_goal_admission()
        admission = self._session.runtime.execution_admission
        admission.require_current()
        if admission.execution_reserved:
            raise GoalError("Session already reserved")

    async def interactive_goal_review(
        self, goal_id: str, *, check_current: Callable[[], None],
    ) -> InteractiveGoalReviewV1:
        review_owner = self._goal_type()
        if self._interactive_goal_lock.locked():
            raise self._goal_commands._error("current hosted Goal busy")
        async with self._interactive_goal_lock:
            owner = self._current_goal_owner(goal_id)
            self._require_goal_idle()
            if not isinstance(owner, review_owner) or not self._review_available(owner, goal_id):
                raise self._goal_commands._error("current hosted Goal is not ready for review")
            check_current()
            result = await summarize_review(owner, goal_id)
            self._current_goal_owner(goal_id)
            check_current()
            return result

    def control_interactive_goal(
        self, command: _Command,
        *, check_current: Callable[[], None],
    ) -> InteractiveGoalViewV1:
        if self._interactive_goal_lock.locked():
            raise self._goal_commands._error("current hosted Goal busy")
        owner = self._current_goal_owner(command.goal_id)

        def require_idle() -> None:
            self._require_goal_idle()
            if isinstance(command, InteractiveGoalReviewSubmissionV1) and not self._review_available(
                owner, command.goal_id
            ):
                raise self._goal_commands._error("current hosted Goal is not ready for review")

        outcome = self._goal_commands.submit(
            owner, command, check_current=check_current, require_idle=require_idle,
        )
        view = self._attached_interactive_goal_view()
        assert view is not None
        return replace(view, command=outcome)

    def _current_goal_owner(self, goal_id: str) -> AttachedOwnerT:
        owner = self._interactive_goal_owner
        if (
            self._closing()
            or owner is None
            or owner._closing
            or goal_id != self._interactive_goal_id
        ):
            raise self._goal_commands._error("current hosted Goal unavailable")
        return owner

    def interactive_goal_status(self) -> _InteractiveGoalStatus | None:
        if self._closing() or self._interactive_goal_lock.locked():
            raise self._goal_commands._error("Hosted interactive Goal is changing ownership or closing")
        owner, goal_id = self._interactive_goal_owner, self._interactive_goal_id
        if owner is None:
            return None
        if goal_id is None:
            raise self._goal_commands._error("Interactive Goal construction cleanup is pending")
        return self._interactive_goal_status(owner, goal_id)

    @staticmethod
    def _interactive_goal_status(owner: AttachedOwnerT, goal_id: str) -> _InteractiveGoalStatus:
        core = owner.controller
        state = core.query(goal_id)
        return _InteractiveGoalStatus(
            state.id, state.status, state.revision, state.epoch,
            core.fenced or core.facts().unresolved,
        )

    async def close_interactive_goal(self) -> None:
        """Retire the borrowed Goal scope before releasing the original Session."""
        async with self._interactive_goal_lock:
            await self._close_interactive_goal_locked()

    async def _close_interactive_goal_locked(self) -> None:
        if self._preparation_cleanup_pending:
            await self._settle_failed_preparation()
        owner = self._interactive_goal_owner
        if owner is not None:
            await self._goal_commands.stop()
            await owner.close()
            self._interactive_goal_owner = None
            self._interactive_goal_id = None

    @property
    def goal_command_running(self) -> bool:
        return self._goal_commands.running

    @property
    def goal_busy(self) -> bool:
        return self.goal_command_running or self._interactive_goal_lock.locked() or self._preparation_cleanup_pending

    @property
    def execution_available(self) -> bool:
        return (
            not self.goal_busy
            and self._session.execution_available
            and (
                self._interactive_goal_owner is None
                or not self._session.runtime.execution_admission.execution_reserved
            )
        )
