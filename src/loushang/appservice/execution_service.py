"""Explicit execution composition and scoped semantic client capability."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from secrets import token_hex
from typing import TYPE_CHECKING

from loushang.appserver.execution.model import (
    ExecutionInterruptDispositionV1,
    ExecutionInterruptResultV1,
    ExecutionSessionSnapshotV1,
    ExecutionSessionViewV1,
    ResourceRefV1,
)
from loushang.appserver.execution.resources import (
    SessionResourceQueryV1,
    SessionResourceResultV1,
)
from loushang.appserver.execution.session_commands import (
    SessionCommandCatalogV1,
    SessionCommandInvocationV1,
    SessionCommandResultV1,
)
from loushang.appserver.protocol import (
    AppErrorCodeV1,
    AppServiceError,
    SessionEventKindV1,
    SessionSnapshotRequestV1,
)

from .execution_contract import _identifier
from .execution_goal import _ScopedInteractiveGoal, goal_capabilities
from .execution_ports import (
    HostedExecutionPortV1,
)
from .execution_registry import (
    ExecutionBindingV1,
    ExecutionLimitsV1,
    ExecutionRecordV1,
    ExecutionRegistryV1,
)
from .execution_snapshot import (
    ExecutionDeliveryV1,
    ExecutionSnapshotBufferV1,
    _ExecutionSnapshotAttachment,
    capture_execution_snapshot,
)
from .ports import HostedSessionPortV1
from .resume_ports import ResumeInputLookupQueryV1, ResumeInputLookupResultV1

if TYPE_CHECKING:
    from .client_scope import ScopedAppServicePortV1
    from .goal import HostedGoalPortV1
    from .method_work import HostedMethodWorkPortV1
    from .runtime import _SessionOwner


@dataclass(frozen=True, slots=True)
class HostedExecutionServiceBindingV1:
    application_id: str
    service_instance_id: str
    select_port: Callable[[HostedSessionPortV1], HostedExecutionPortV1 | None]
    limits: ExecutionLimitsV1 = ExecutionLimitsV1()
    select_work_port: Callable[[HostedSessionPortV1], HostedMethodWorkPortV1 | None] | None = None

    select_goal_port: Callable[[HostedSessionPortV1], HostedGoalPortV1 | None] | None = field(default=None, kw_only=True)

    def __post_init__(self) -> None:
        _identifier(self.application_id)
        _identifier(self.service_instance_id)
        if not callable(self.select_port) or type(self.limits) is not ExecutionLimitsV1:
            raise TypeError("invalid execution service binding")
        if self.select_work_port is not None and not callable(self.select_work_port):
            raise TypeError("invalid Work service binding")
        if self.select_goal_port is not None and (not callable(self.select_goal_port) or self.select_work_port is not None):
            raise TypeError("invalid or competing Goal service binding")

    @classmethod
    def _for_profile(
        cls,
        application_id: str,
        select_port: Callable[[HostedSessionPortV1], HostedExecutionPortV1 | None],
        *,
        service_instance_id: str | None,
        limits: ExecutionLimitsV1,
        select_work_port: Callable[[HostedSessionPortV1], HostedMethodWorkPortV1 | None] | None = None,
        select_goal_port: Callable[[HostedSessionPortV1], HostedGoalPortV1 | None] | None = None,
    ) -> HostedExecutionServiceBindingV1:
        """Create the execution registry binding for an application profile."""
        return cls(
            application_id, service_instance_id or token_hex(16), select_port, limits,
            select_work_port, select_goal_port=select_goal_port,
        )


class ScopedExecutionClientV1(_ScopedInteractiveGoal):
    """Borrowed capability; every operation proves current controller authority.

    A snapshot replaces this member's bounded two-stream subscription. Losing
    the client scope discards delivery, while the registry keeps execution.
    """

    def __init__(self, scope: ScopedAppServicePortV1, registry: ExecutionRegistryV1) -> None:
        self._scope, self._registry = scope, registry
        self._streams: dict[tuple[str, str], _ExecutionSnapshotAttachment] = {}

    @property
    def service_instance_id(self) -> str:
        self._scope._require_open()
        return self._registry.service_instance_id

    def _check(self, control: SessionSnapshotRequestV1, session: _SessionOwner) -> None:
        self._scope._require_current_session(control, session)

    async def _resolve(
        self, control: SessionSnapshotRequestV1, expected_instance_id: str,
    ) -> tuple[_SessionOwner, ExecutionBindingV1]:
        scope = self._scope
        scope._service._require_request(control, SessionSnapshotRequestV1)
        session = await scope._session(
            control.attachment_id, control.controller_generation, control.member_id
        )
        self._check(control, session)
        self._registry.require_instance(expected_instance_id)
        binding = scope._service._execution_binding(session)
        self._check(control, session)
        return session, binding

    async def session_resource(
        self, control: SessionSnapshotRequestV1, expected_instance_id: str,
        query: SessionResourceQueryV1,
    ) -> SessionResourceResultV1:
        _, binding = await self._resolve(control, expected_instance_id)
        exchange = getattr(binding.port, "session_resource", None)
        if exchange is None:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        return exchange(query)

    async def session_command_catalog(
        self, control: SessionSnapshotRequestV1, expected_instance_id: str, prefix: str = "",
    ) -> SessionCommandCatalogV1:
        session, binding = await self._resolve(control, expected_instance_id)
        catalog = getattr(binding.port, "session_command_catalog", None)
        if catalog is None:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        result = await catalog(prefix)
        self._check(control, session)
        return result

    async def control_command(
        self, control: SessionSnapshotRequestV1, expected_instance_id: str,
        command: SessionCommandInvocationV1,
    ) -> SessionCommandResultV1:
        session, binding = await self._resolve(control, expected_instance_id)
        if type(command) is SessionCommandInvocationV1 and command.name == "permissions":
            permissions = getattr(binding.port, "control_permissions", None)
            if permissions is None:
                raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
            self._check(control, session)
            result = await permissions(command.args)
            self._check(control, session)
            if type(result) is not SessionCommandResultV1:
                raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
            return result
        perform = getattr(binding.port, "control_command", None)
        if type(command) is not SessionCommandInvocationV1 or command.name not in {"jobs", "queue", "archive", "aside"} or perform is None:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        self._check(control, session)
        result = perform(command)
        if type(result) is not SessionCommandResultV1:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        return result

    async def read_session_command(
        self, control: SessionSnapshotRequestV1, expected_instance_id: str,
        command: SessionCommandInvocationV1,
    ) -> SessionCommandResultV1:
        session, binding = await self._resolve(control, expected_instance_id)
        read = getattr(binding.port, "read_session_command", None)
        if read is None:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        result = await read(command)
        self._check(control, session)
        return result

    async def submit_session_command(
        self, control: SessionSnapshotRequestV1, expected_instance_id: str,
        submission_id: str, command: SessionCommandInvocationV1,
    ) -> ExecutionRecordV1:
        _, binding = await self._resolve(control, expected_instance_id)
        with self._scope.resume_subject_scope(control, submission_id=submission_id):
            return self._registry.submit(binding, "", submission_id, command=command)

    async def session_command_result(
        self, control: SessionSnapshotRequestV1, expected_instance_id: str, execution_id: str,
    ) -> SessionCommandResultV1 | None:
        record = await self.get_execution(control, expected_instance_id, execution_id)
        outcome = record.state.outcome
        return outcome.command_result if outcome is not None else None

    async def submit_execution(
        self, control: SessionSnapshotRequestV1, expected_instance_id: str,
        submission_id: str, text: str, resource_refs: tuple[ResourceRefV1, ...] = (),
    ) -> ExecutionRecordV1:
        _, binding = await self._resolve(control, expected_instance_id)
        # Resolve duplicates before capacity checks, without awaiting or reserving a slot.
        with self._scope.resume_subject_scope(control, submission_id=submission_id):
            return self._registry.submit(binding, text, submission_id, resource_refs)

    async def get_execution(
        self, control: SessionSnapshotRequestV1, expected_instance_id: str,
        execution_id: str,
    ) -> ExecutionRecordV1:
        session, _ = await self._resolve(control, expected_instance_id)
        return self._registry.get(session.identity, execution_id)

    async def lookup_resume_input(
        self, control: SessionSnapshotRequestV1, expected_instance_id: str,
        query: ResumeInputLookupQueryV1,
    ) -> ResumeInputLookupResultV1:
        self._scope._require_open()
        self._registry.require_instance(expected_instance_id)
        result = await self._scope.lookup_resume_input(control, query)
        self._registry.require_instance(expected_instance_id)
        return result

    async def find_execution_by_submission(
        self, control: SessionSnapshotRequestV1, expected_instance_id: str,
        submission_id: str,
    ) -> ExecutionRecordV1 | None:
        session, _ = await self._resolve(control, expected_instance_id)
        return self._registry.find(session.identity, submission_id)

    async def interrupt_execution(
        self, control: SessionSnapshotRequestV1, expected_instance_id: str,
        execution_id: str,
    ) -> ExecutionInterruptResultV1:
        _, binding = await self._resolve(control, expected_instance_id)
        record = self._registry.interrupt(binding, execution_id)
        return ExecutionInterruptResultV1(
            record, ExecutionInterruptDispositionV1.ALREADY_TERMINAL if record.state.status.terminal
            else ExecutionInterruptDispositionV1.REQUESTED,
        )

    async def snapshot_execution_session(
        self, control: SessionSnapshotRequestV1, expected_instance_id: str,
    ) -> ExecutionSessionSnapshotV1:
        session, binding = await self._resolve(control, expected_instance_id)
        key = control.attachment_id, control.member_id
        prior = self._streams.pop(key, None)
        if prior is not None:
            prior.close()
        if len(self._streams) >= 64:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        buffer = ExecutionSnapshotBufferV1(binding.view.binding, session.identity)
        unsubscribe_content = binding.port.subscribe_execution_content(buffer.push)
        try:
            unsubscribe_metadata = binding.subscribe(buffer.push)
        except BaseException:
            unsubscribe_content()
            raise
        stream = _ExecutionSnapshotAttachment(buffer, unsubscribe_content, unsubscribe_metadata)
        self._streams[key] = stream

        def read_view():
            self._check(control, session)
            if self._streams.get(key) is not stream:
                raise AppServiceError(AppErrorCodeV1.STALE_ATTACHMENT)
            return binding.view

        try:
            snapshot = await capture_execution_snapshot(binding.port, read_view, buffer)
            self._consume_legacy_copy(control, buffer, preserve_interactions=True)
            view = snapshot.executions
            return ExecutionSessionSnapshotV1(
                self.service_instance_id, snapshot.source,
                ExecutionSessionViewV1(
                    view.identity, view.revision, view.quiescent, view.active, view.latest_terminal
                ),
                **goal_capabilities(binding.port),
            )
        except BaseException:
            if self._streams.get(key) is stream:
                self._streams.pop(key)
            stream.close()
            raise

    async def read_execution_events(
        self, control: SessionSnapshotRequestV1, expected_instance_id: str,
    ) -> tuple[ExecutionDeliveryV1, ...]:
        session, binding = await self._resolve(control, expected_instance_id)
        self._check(control, session)
        stream = self._streams.get((control.attachment_id, control.member_id))
        if stream is None:
            raise AppServiceError(AppErrorCodeV1.SNAPSHOT_REQUIRED)
        stream.buffer.require_current(binding.view)
        events = stream.buffer.read()
        self._consume_legacy_copy(control, stream.buffer)
        return events

    def _consume_legacy_copy(
        self, control: SessionSnapshotRequestV1, buffer: ExecutionSnapshotBufferV1,
        *, preserve_interactions: bool = False,
    ) -> None:
        # Both envelopes carry the same Product content. Consuming the optional
        # projection also consumes its covered legacy copy, preventing an unused
        # legacy queue from revoking an otherwise healthy execution attachment.
        _, attachment = self._scope._service._attachments[control.attachment_id]
        for event in attachment._drain_raw():
            if (
                event.member_id != control.member_id
                or event.event.cursor > buffer.content_cursor
                # The snapshot contains transcript and execution state only.
                # Keep questions covered by this cut until the next event read.
                or preserve_interactions and event.event.kind in {
                    SessionEventKindV1.INTERACTION_REQUESTED,
                    SessionEventKindV1.INTERACTION_DISMISSED,
                }
            ):
                attachment._put(event)

    def detach(self, attachment_id: str | None = None) -> None:
        for key, stream in tuple(self._streams.items()):
            if attachment_id is None or key[0] == attachment_id:
                self._streams.pop(key)
                stream.close()
