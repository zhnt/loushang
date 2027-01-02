"""Borrowed remote execution API; requests never regenerate submission IDs."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import replace
from typing import TypeVar

from ..protocol import AppErrorCodeV1, AppServiceError, InvalidAppMessageError
from ..protocol import SessionSnapshotRequestV1 as Scope
from ..resume_model import ResumeInputLookupQueryV1, ResumeInputLookupResultV1
from . import model as m
from .model import ExecutionCallV1 as Call
from .operation import ExecutionOperationV1 as Op
from .resources import SessionResourceQueryV1, SessionResourceResultV1
from .session_commands import (
    SessionCommandCatalogV1,
    SessionCommandInvocationV1,
    SessionCommandResultV1,
)

_T = TypeVar("_T")
_Send = Callable[[Callable[[str], Call], type[object], bool, bool], Awaitable[object]]


class RemoteExecutionClientV1:
    def __init__(
        self, service_instance_id: str, send: _Send, *, resume_input_lookup: bool = False,
        goals_negotiated: bool = False,
    ) -> None:
        self.service_instance_id, self._send = service_instance_id, send
        if type(resume_input_lookup) is not bool:
            raise TypeError("invalid Resume lookup capability")
        self.resume_input_lookup_available = resume_input_lookup
        self.goals_negotiated = goals_negotiated is True

    async def _exchange(self, call: Call, kind: type[_T], *, control: bool = False,
                        optional: bool = False) -> _T | None:
        if not self.goals_negotiated and (
            call.operation in {Op.GOAL_START, Op.GOAL_PROGRESS}
            or call.operation.value.startswith("session/interactive_goal_")
        ):
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        # Construct and validate before allocating a slot. Only the wire ID changes.
        result = await self._send(lambda rid: replace(call, request_id=rid), kind, control, optional)
        if optional and result is None:
            return None
        if not isinstance(result, kind):
            raise InvalidAppMessageError()
        record = result.record if isinstance(result, m.ExecutionInterruptResultV1) else result
        if isinstance(record, (m.ExecutionRecordV1, m.ExecutionSessionSnapshotV1)) and (
            record.service_instance_id != call.expected_instance_id
        ):
            raise InvalidAppMessageError()
        if isinstance(record, m.ExecutionRecordV1) and (
            (call.execution_id is not None and record.state.execution_id != call.execution_id)
            or (call.submission_id is not None and record.submission_id != call.submission_id)
        ):
            raise InvalidAppMessageError()
        return result

    async def _required(self, call: Call, kind: type[_T], *, control: bool = False) -> _T:
        result = await self._exchange(call, kind, control=control)
        if result is None:
            raise InvalidAppMessageError()
        return result

    async def lookup_resume_input(self, control: Scope, expected_instance_id: str,
            query: ResumeInputLookupQueryV1) -> ResumeInputLookupResultV1:
        if not self.resume_input_lookup_available:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        call = Call("validation", Op.RESUME_INPUT_LOOKUP, control, expected_instance_id, resume_query=query)
        result = await self._required(call, ResumeInputLookupResultV1, control=True)
        if type(result) is not ResumeInputLookupResultV1 or result.input_id != query.input_id:
            raise InvalidAppMessageError()
        return result

    async def session_resource(self, control: Scope, expected_instance_id: str,
            query: SessionResourceQueryV1) -> SessionResourceResultV1:
        call = Call("validation", Op.RESOURCE, control, expected_instance_id, resource_query=query)
        return await self._required(call, SessionResourceResultV1, control=query.action != "upload")

    async def session_command_catalog(
        self, control: Scope, expected_instance_id: str, prefix: str = "",
    ) -> SessionCommandCatalogV1:
        call = Call("validation", Op.COMMAND_CATALOG, control, expected_instance_id, command_prefix=prefix)
        return await self._required(call, SessionCommandCatalogV1, control=True)

    async def control_command(self, control: Scope, expected_instance_id: str,
            command: SessionCommandInvocationV1) -> SessionCommandResultV1:
        # Probe through the original catalog before sending an unknown wire operation.
        if command.name not in {"jobs", "permissions", "queue", "archive", "aside"}:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        catalog = await self.session_command_catalog(control, expected_instance_id, "/" + command.name)
        if not any(
            entry.name == command.name and entry.source == "command-control-v1"
            for entry in catalog.commands
        ):
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        call = Call("validation", Op.COMMAND_CONTROL, control, expected_instance_id, command=command)
        return await self._required(call, SessionCommandResultV1, control=True)

    async def read_session_command(self, control: Scope, expected_instance_id: str,
            command: SessionCommandInvocationV1) -> SessionCommandResultV1:
        call = Call("validation", Op.COMMAND_READ, control, expected_instance_id, command=command)
        return await self._required(call, SessionCommandResultV1, control=True)

    async def submit_session_command(self, control: Scope, expected_instance_id: str,
            submission_id: str, command: SessionCommandInvocationV1) -> m.ExecutionRecordV1:
        call = Call("validation", Op.COMMAND_SUBMIT, control, expected_instance_id,
                    submission_id=submission_id, command=command)
        return await self._required(call, m.ExecutionRecordV1)

    async def session_command_result(
        self, control: Scope, expected_instance_id: str, execution_id: str,
    ) -> SessionCommandResultV1 | None:
        call = Call("validation", Op.COMMAND_RESULT, control, expected_instance_id, execution_id=execution_id)
        return await self._exchange(call, SessionCommandResultV1, control=True, optional=True)

    async def submit_execution(self, control: Scope, expected_instance_id: str,
            submission_id: str, text: str, resource_refs: tuple[m.ResourceRefV1, ...] = ()) -> m.ExecutionRecordV1:
        call = Call("validation", Op.SUBMIT, control, expected_instance_id,
                    submission_id=submission_id, text=text, resource_refs=resource_refs)
        return await self._required(call, m.ExecutionRecordV1)

    async def get_execution(
        self, control: Scope, expected_instance_id: str, execution_id: str,
    ) -> m.ExecutionRecordV1:
        call = Call("validation", Op.GET, control, expected_instance_id, execution_id=execution_id)
        return await self._required(call, m.ExecutionRecordV1, control=True)

    async def find_execution_by_submission(
        self, control: Scope, expected_instance_id: str, submission_id: str,
    ) -> m.ExecutionRecordV1 | None:
        call = Call("validation", Op.FIND, control, expected_instance_id, submission_id=submission_id)
        return await self._exchange(call, m.ExecutionRecordV1, control=True, optional=True)

    async def interrupt_execution(
        self, control: Scope, expected_instance_id: str, execution_id: str,
    ) -> m.ExecutionInterruptResultV1:
        call = Call("validation", Op.INTERRUPT, control, expected_instance_id, execution_id=execution_id)
        return await self._required(call, m.ExecutionInterruptResultV1, control=True)

    async def snapshot_execution_session(
        self, control: Scope, expected_instance_id: str,
    ) -> m.ExecutionSessionSnapshotV1:
        call = Call("validation", Op.SNAPSHOT, control, expected_instance_id)
        return await self._required(call, m.ExecutionSessionSnapshotV1)

    async def read_execution_events(
        self, control: Scope, expected_instance_id: str,
    ) -> tuple[m.ExecutionContentEventV1 | m.ExecutionUpdateV1, ...]:
        call = Call("validation", Op.EVENTS, control, expected_instance_id)
        result = await self._required(call, m.ExecutionEventsV1)
        return result.events

    goal_find = find_execution_by_submission
    goal_interrupt = interrupt_execution

    async def goal_start(self, control: Scope, expected_instance_id: str,
            submission_id: str) -> m.ExecutionRecordV1:
        call = Call("validation", Op.GOAL_START, control, expected_instance_id, submission_id=submission_id)
        return await self._required(call, m.ExecutionRecordV1)

    async def goal_progress(
        self, control: Scope, expected_instance_id: str, execution_id: str,
    ) -> m.ExecutionGoalProgressV1:
        call = Call("validation", Op.GOAL_PROGRESS, control, expected_instance_id,
                    execution_id=execution_id, include_goal_batches=True)
        result = await self._required(call, m.ExecutionGoalProgressV1)
        if result.execution_id != execution_id:
            raise InvalidAppMessageError()
        return result

    async def interactive_goal_status(self, control: Scope, expected_instance_id: str) -> m.InteractiveGoalViewV1:
        call = Call("validation", Op.INTERACTIVE_GOAL_STATUS, control, expected_instance_id)
        return await self._required(call, m.InteractiveGoalViewV1, control=True)

    async def create_interactive_goal(
        self, control: Scope, expected_instance_id: str, target: str,
    ) -> m.InteractiveGoalViewV1:
        call = Call("validation", Op.INTERACTIVE_GOAL_CREATE, control, expected_instance_id, goal_target=target)
        return await self._required(call, m.InteractiveGoalViewV1)

    async def interactive_goal_recovery(self, control: Scope, expected_instance_id: str) -> m.InteractiveGoalRecoveryV1:
        call = Call("validation", Op.INTERACTIVE_GOAL_RECOVERY, control, expected_instance_id)
        return await self._required(call, m.InteractiveGoalRecoveryV1, control=True)

    async def interactive_goal_review(
        self, control: Scope, expected_instance_id: str, goal_id: str,
    ) -> m.InteractiveGoalReviewV1:
        call = Call("validation", Op.INTERACTIVE_GOAL_REVIEW, control, expected_instance_id, review_goal_id=goal_id)
        result = await self._required(call, m.InteractiveGoalReviewV1, control=True)
        if result.goal_id != goal_id:
            raise InvalidAppMessageError()
        return result

    async def control_interactive_goal(self, control: Scope, expected_instance_id: str,
            command: m.InteractiveGoalCommandV1) -> m.InteractiveGoalViewV1:
        call = Call("validation", Op.INTERACTIVE_GOAL_COMMAND, control, expected_instance_id, goal_command=command)
        return await self._receipt(call, command)

    async def submit_interactive_goal_review(
        self, control: Scope, expected_instance_id: str, command: m.InteractiveGoalReviewSubmissionV1,
    ) -> m.InteractiveGoalViewV1:
        call = Call("validation", Op.INTERACTIVE_GOAL_REVIEW_SUBMIT, control, expected_instance_id,
                    review_submission=command)
        return await self._receipt(call, command)

    async def _receipt(
        self, call: Call,
        command: m.InteractiveGoalCommandV1 | m.InteractiveGoalReviewSubmissionV1,
    ) -> m.InteractiveGoalViewV1:
        view = await self._required(call, m.InteractiveGoalViewV1, control=True)
        if (view.goal_id != command.goal_id or view.command is None
                or view.command.command_id != command.command_id or view.command.action != command.action):
            raise InvalidAppMessageError()
        return view
