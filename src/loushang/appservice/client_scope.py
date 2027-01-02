"""Opt-in semantic client lifetimes; no transport, Product or process ownership.

Only the owning application composes this edge. It must not expose its legacy
unscoped client alongside these scoped clients to untrusted callers.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field, replace
from typing import TypeVar

from loushang.appserver.managed_mux import (
    ManagedMuxCreatedV1,
    ManagedMuxCreateV1,
    ManagedMuxCreationPortV1,
)
from loushang.appserver.managed_mux_close import (
    ManagedMuxClosePortV1,
    ManagedMuxCloseStateV1,
    ManagedMuxCloseV1,
)
from loushang.appserver.protocol import (
    AckV1,
    AppErrorCodeV1,
    AppServiceError,
    AttachmentEventV1,
    AttachmentReadEventsV1,
    InteractionRespondV1,
    MuxAttachmentV1,
    MuxAttachV1,
    MuxCloseV1,
    MuxCreateV1,
    MuxDetachV1,
    MuxListResultV1,
    MuxListV1,
    MuxMemberCloseV1,
    MuxMemberOpenV1,
    MuxReadV1,
    MuxSelectorV1,
    MuxSpaceV1,
    SessionModelSelectV1,
    SessionModelsV1,
    SessionSnapshotRequestV1,
    SessionSnapshotV1,
    TurnInterruptV1,
    TurnTextV1,
    WorkspaceModelsRequestV1,
    WorkspaceRequestV1,
    WorkspaceResultV1,
)

from ._operations import _observe, _OwnedAppOperations
from ._scope_interactions import _ScopeInteractions
from .execution_registry import ExecutionErrorCodeV1, ExecutionServiceErrorV1
from .execution_service import ScopedExecutionClientV1
from .goal import ScopedGoalClientV1, ScopedGoalExecutionObserverV1
from .handoff.registry import Offer, Port, Registry, require
from .method_work import ScopedMethodWorkClientV1
from .observation import MuxObservationV1
from .observation._grants import _ObservationGrants
from .observation._lease import Share, Sharing
from .resume_ports import (
    _current_resume_subject,
    _current_resume_submission_id,
    _lookup_scoped_resume_input,
    _require_current_resume_subject,
    _require_scoped_session,
    _resume_subject_digest,
    _resume_subject_scope,
)
from .runtime import AppServiceV1, _SessionOwner
from .session_discovery import SessionDiscoveryViewV1

_Result = TypeVar("_Result")


@dataclass(eq=False, slots=True)
class _Controller:
    scope: ScopedAppServicePortV1
    mux_id: str
    attachment: MuxAttachmentV1 | None = None
    operation: asyncio.Task[object] | None = None
    cleanup: asyncio.Task[None] | None = None
    fenced: bool = False
    observations: _ObservationGrants | None = None

    moving: bool = False
    offer: Offer[_Controller] | None = None
    shares: set[Share] = field(default_factory=set)

    def revoke_observations(self) -> None:
        if self.offer is not None:
            self.offer.cancel()
        for share in tuple(self.shares):
            share.close()
        if self.observations is not None:
            self.observations.revoke_all()
            self.observations = None

    def fence(self) -> None:
        self.fenced = True
        self.revoke_observations()


class ScopedAppServiceV1:
    """One application's bounded client-scope and accepted-work owner."""

    def __init__(self, service: AppServiceV1, *, close_timeout: float = 10.0) -> None:
        if type(service) is not AppServiceV1:
            raise TypeError("service must be AppServiceV1")
        if service._client_scopes is not None or service._attachments or service._closed:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        if (
            len(service._sessions) + len(service._cleanup_debt) > 64
            or len(service._mux_by_id) > 32
        ):
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        self._operations = _OwnedAppOperations(close_timeout=close_timeout)
        self._service = service
        self._timeout = float(close_timeout)
        self._scopes: set[ScopedAppServicePortV1] = set()
        self._controllers: dict[str, _Controller] = {}
        self._offers: Registry[_Controller] = Registry()
        self._opening = 0
        self._creating = 0
        self._closed = False
        self._close_task: asyncio.Task[None] | None = None
        self._interactions = _ScopeInteractions(self._operations, self._authority)
        service._client_scopes = self
        if service._discovery is not None:
            service._discovery.select_scoped()
        for session in service._sessions.values():
            session.event_handler = self._interactions.on_event

    @property
    def pending_counts(self) -> tuple[int, int]:
        return self._operations.pending_counts

    def open_client_scope(self) -> ScopedAppServicePortV1:
        if self._closed or self._service._closed:
            raise AppServiceError(AppErrorCodeV1.SERVICE_CLOSED)
        if len(self._scopes) >= 8:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        scope = ScopedAppServicePortV1(self, _token=self)
        self._scopes.add(scope)
        return scope

    def bind_sharing(self, scope: object) -> Sharing:
        """Application-only. Do not attach this issuer to the client port."""
        if (self._closed or type(scope) is not AppClientScopeV1
                or scope not in self._scopes or scope._owner is not self):
            raise AppServiceError(AppErrorCodeV1.PERMISSION_DENIED)
        scope._require_open()

        def source(attachment_id: str, generation: int) -> tuple[
            set[Share], Callable[[], object], Callable[[], MuxObservationV1],
        ]:
            controller = scope._attachment(attachment_id, generation)
            value = controller.attachment
            if value is None:
                raise AppServiceError(AppErrorCodeV1.STALE_ATTACHMENT)
            self._activity(controller, value, project=False)
            return (controller.shares, lambda: self._activity(controller, value, project=False),
                    lambda: self.grant_mux_observation(scope, value))

        def offer(
            attachment_id: str, generation: int, pid: int, alive: Callable[[], bool],
        ) -> Offer[_Controller]:
            slot = scope._attachment(attachment_id, generation)
            value = slot.attachment
            assert value is not None
            require(slot.offer is None and alive())
            scope._controller(slot.mux_id)
            self._activity(slot, value, project=False)

            def valid() -> bool:
                self._activity(slot, value, project=False)
                return slot.offer is intent and alive()

            def remove() -> None:
                slot.offer = None

            intent = Offer(self._offers, slot, value.mux_space.name, pid, valid, remove)
            slot.offer = intent
            return intent

        def join(locator: bytes, pid: int, alive: Callable[[], bool]) -> Offer[_Controller]:
            scope._require_open()
            require(not scope._used and not scope._controllers)
            scope._used = scope._restricted = True
            intent = self._offers.pending.get(locator)
            if intent is None or intent.source.scope is scope:
                raise AppServiceError(AppErrorCodeV1.PERMISSION_DENIED)

            def release() -> None:
                scope._incoming = None

            intent.join(pid, lambda: not scope._closed and alive(), release)
            scope._incoming = intent
            return intent

        return Sharing(source, Port(offer, join))

    def grant_mux_observation(
        self, scope: ScopedAppServicePortV1, attachment: MuxAttachmentV1,
    ) -> MuxObservationV1:
        """Delegate activity only, after explicit approval by the owning application."""
        if (
            type(scope) is not AppClientScopeV1 or scope not in self._scopes
            or scope._owner is not self or type(attachment) is not MuxAttachmentV1
        ):
            raise AppServiceError(AppErrorCodeV1.STALE_ATTACHMENT)
        controller = scope._attachment(attachment.attachment_id, attachment.controller_generation)
        self._activity(controller, attachment, project=False)
        if controller.observations is None:
            controller.observations = _ObservationGrants(
                lambda: self._activity(controller, attachment)
            )
        return controller.observations.grant()

    def _activity(
        self, controller: _Controller, value: MuxAttachmentV1, *, project: bool = True,
    ) -> tuple[int, ...]:
        """Check and project in one loop step without reading the Product or mailbox."""
        service = self._service
        scope = controller.scope
        scope._require_open()
        service._require_open()
        if (
            controller.fenced or controller.cleanup is not None
            or controller.attachment is not value or scope not in self._scopes
            or self._controllers.get(controller.mux_id) is not controller
            or scope._controllers.get(controller.mux_id) is not controller
        ):
            raise AppServiceError(AppErrorCodeV1.STALE_ATTACHMENT)
        return self._verify(controller, value, project)

    def _verify(
        self, controller: _Controller, value: MuxAttachmentV1, project: bool,
    ) -> tuple[int, ...]:
        service = self._service
        pair = service._attachments.get(value.attachment_id)
        if pair is None:
            raise AppServiceError(AppErrorCodeV1.STALE_ATTACHMENT)
        mux, attachment = pair
        if (
            service._mux_by_id.get(controller.mux_id) is not mux or mux.closed
            or mux.attachments.get(value.attachment_id) is not attachment
            or not attachment.active or mux.next_generation != value.controller_generation
            or attachment.controller_generation != value.controller_generation
            or mux.revision != value.mux_space.revision
            or len(mux.members) != len(value.sessions)
        ):
            raise AppServiceError(AppErrorCodeV1.STALE_ATTACHMENT)
        cursors = []
        for member, attached in zip(mux.members, value.sessions, strict=True):
            session = member.session
            if (
                member.member_id != attached.member.member_id
                or attachment.member_ids.get(session.identity.session_id) != member.member_id
                or session.identity is not attached.member.session
                or service._sessions.get(session.identity.session_id) is not session
                or not session._accepting
            ):
                raise AppServiceError(AppErrorCodeV1.STALE_ATTACHMENT)
            if project:
                cursors.append(session._latest_cursor)
        return tuple(cursors)

    def fence(self) -> None:
        """Reject new client actions synchronously, without cancelling accepted work."""
        self._closed = True
        for controller in self._controllers.values():
            controller.revoke_observations()
        if self._service._discovery is not None:
            self._service._discovery.fence()

    async def close(self) -> None:
        self.fence()
        task = self._close_task
        if task is None or (task.done() and (task.cancelled() or task.exception())):
            operation = self._close_once()
            try:
                task = asyncio.create_task(operation)
            except BaseException:
                operation.close()
                raise
            task.add_done_callback(_observe)
            self._close_task = task
        await asyncio.shield(task)

    async def _close_once(self) -> None:
        results = await asyncio.gather(
            *(scope.close() for scope in tuple(self._scopes)), return_exceptions=True
        )
        try:
            await asyncio.wait_for(
                self._interactions.revoke(None), timeout=self._timeout
            )
        except (AppServiceError, TimeoutError):
            results.append(AppServiceError(AppErrorCodeV1.CLEANUP_INCOMPLETE))
        if any(isinstance(result, BaseException) for result in results):
            # Keep internal settlement admission available on an unclean stop.
            # AppService still closes Product ports, then retries this debt.
            self._operations.cancel_ordinary()
            raise AppServiceError(AppErrorCodeV1.CLEANUP_INCOMPLETE)
        await self._operations.close()

    def _authority(self, session_id: str) -> str | None:
        for controller in self._controllers.values():
            attachment = controller.attachment
            if controller.fenced or controller.scope._closed or attachment is None:
                continue
            if any(
                item.member.session.session_id == session_id
                for item in attachment.sessions
            ):
                return attachment.attachment_id
        return None

    async def _reset_attachment(self, controller: _Controller) -> None:
        attachment = controller.attachment
        if attachment is None:
            return
        execution = controller.scope._execution_client
        if execution is not None:
            execution.detach(attachment.attachment_id)
        await self._interactions.revoke(attachment.attachment_id)
        try:
            await self._service.detach_mux(MuxDetachV1(
                attachment.attachment_id, attachment.controller_generation
            ))
        except AppServiceError as error:
            # Managed close can retire the attachment before shutdown fences
            # public detach. A still-registered attachment remains cleanup debt.
            stopping = self._service._closed or (
                self._service._managed_shutdown and error.code is AppErrorCodeV1.SERVICE_CLOSED
            )
            retired = stopping and attachment.attachment_id not in self._service._attachments
            if error.code is not AppErrorCodeV1.STALE_ATTACHMENT and not retired:
                raise
        controller.attachment = None

    async def _release_controller(self, controller: _Controller) -> None:
        operation = controller.operation
        if (
            operation is not None and not operation.done()
            and operation is not asyncio.current_task()
        ):
            await asyncio.wait({operation}, timeout=self._timeout)
            if not operation.done():
                raise AppServiceError(AppErrorCodeV1.CLEANUP_INCOMPLETE)
        if self._controllers.get(controller.mux_id) is not controller:
            return
        await self._reset_attachment(controller)
        if self._controllers.get(controller.mux_id) is controller:
            self._controllers.pop(controller.mux_id)
            controller.scope._controllers.pop(controller.mux_id, None)


class AppClientScopeV1:
    """Application-owned scoped service-port implementation.

    Outer composition can inject this capability into a connection. Transport
    and authentication remain on that edge. Close fences delivery authority;
    existing application owners retain accepted work and interaction settlement.
    The legacy class name preserves type identity for ScopedAppServicePortV1.
    """

    def __init__(self, owner: ScopedAppServiceV1, *, _token: object) -> None:
        if _token is not owner:
            raise TypeError("client scopes require the application factory")
        self._used = self._restricted = False
        self._incoming: Offer[_Controller] | None = None
        self._retired: set[str] = set()
        self._owner = owner
        self._service = owner._service
        self._discovery = (
            None if self._service._discovery is None
            else self._service._discovery.open_view()
        )
        self._controllers: dict[str, _Controller] = {}
        self._closed = False
        self._close_task: asyncio.Task[None] | None = None
        self._execution_client: ScopedExecutionClientV1 | None = None
        self._method_work_client: ScopedMethodWorkClientV1 | None = None
        self._goal_client: ScopedGoalClientV1 | None = None

    @property
    def execution_client(self) -> ScopedExecutionClientV1 | None:
        self._require_open()
        config = self._service._execution_config
        if config is not None and (config.select_work_port is not None or config.select_goal_port is not None):
            return None
        return self._borrow_execution_client()

    def _borrow_execution_client(self) -> ScopedExecutionClientV1 | None:
        registry = self._service._execution_registry
        if registry is None:
            return None
        if self._execution_client is None:
            self._execution_client = ScopedExecutionClientV1(self, registry)
        return self._execution_client

    @property
    def method_work_client(self) -> ScopedMethodWorkClientV1 | None:
        self._require_open()
        config = self._service._execution_config
        if config is None or config.select_work_port is None:
            return None
        if self._method_work_client is None:
            execution = self._borrow_execution_client()
            assert execution is not None
            self._method_work_client = ScopedMethodWorkClientV1(execution)
        return self._method_work_client

    @property
    def goal_client(self) -> ScopedGoalClientV1 | None:
        self._require_open()
        config = self._service._execution_config
        if config is None or config.select_goal_port is None:
            return None
        if self._goal_client is None:
            execution = self._borrow_execution_client()
            assert execution is not None
            self._goal_client = ScopedGoalClientV1(execution)
        return self._goal_client

    @property
    def goal_execution_observer(self) -> ScopedGoalExecutionObserverV1 | None:
        goal = self.goal_client
        return None if goal is None else ScopedGoalExecutionObserverV1(goal)

    @property
    def discovery_client(self) -> SessionDiscoveryViewV1 | None:
        self._require_open()
        return self._discovery

    def _require_open(self) -> None:
        if self._closed or self._owner._closed or self._service._closed or self._service._managed_shutdown:
            raise AppServiceError(AppErrorCodeV1.SERVICE_CLOSED)

    @property
    def managed_mux_client(self) -> ManagedMuxCreationPortV1 | None:
        self._require_open()
        return self if self._service._managed_mux is not None else None

    async def create_managed_mux(self, request: ManagedMuxCreateV1) -> ManagedMuxCreatedV1:
        require(not self._restricted)
        self._used = True
        self._require_open()
        self._service._require_request(request, ManagedMuxCreateV1)
        if self._service._managed_mux is None:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        # The existing application operation owner retains accepted creation
        # across client EOF. It does not grant deployment admission itself.
        return await self._owner._operations.execute(
            lambda: self._service.create_managed_mux(request),
        )

    @property
    def managed_mux_close_client(self) -> ManagedMuxClosePortV1 | None:
        self._require_open()
        binding = self._service._managed_mux
        return self if binding is not None and binding.closing is not None else None

    async def close_managed_mux(self, request: ManagedMuxCloseV1) -> ManagedMuxCloseStateV1:
        require(not self._restricted)
        self._used = True
        self._require_open()
        self._service._require_request(request, ManagedMuxCloseV1)
        if self.managed_mux_close_client is None:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        return await self._owner._operations.execute(lambda: self._service.close_managed_mux(request))

    async def read_managed_mux_close(self, request: ManagedMuxCloseV1) -> ManagedMuxCloseStateV1 | None:
        self._require_open()
        self._service._require_request(request, ManagedMuxCloseV1)
        if self.managed_mux_close_client is None:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        return await self._owner._operations.execute(lambda: self._service.read_managed_mux_close(request), control=True)

    async def create_mux(self, request: MuxCreateV1) -> MuxSpaceV1:
        require(not self._restricted)
        self._used = True
        self._require_open()
        self._service._require_legacy_mux_mutation()
        self._service._require_request(request, MuxCreateV1)
        owner = self._owner
        if len(self._service._mux_by_id) + owner._creating >= 32:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        released = False

        def release(_task: object = None) -> None:
            nonlocal released
            if not released:
                released = True
                owner._creating -= 1

        async def create() -> MuxSpaceV1:
            try:
                return await self._service.create_mux(request)
            finally:
                release()

        task = owner._operations.admit(create)
        owner._creating += 1
        task.add_done_callback(release)
        return await asyncio.shield(task)

    async def list_muxes(self, request: MuxListV1 = MuxListV1()) -> MuxListResultV1:
        self._require_open()
        return await self._service.list_muxes(request)

    async def read_mux(self, request: MuxReadV1) -> MuxSpaceV1:
        self._require_open()
        return await self._service.read_mux(request)

    async def _canonical(self, selector: MuxSelectorV1) -> MuxSpaceV1:
        self._require_open()
        mux = await self._service.read_mux(MuxReadV1(selector))
        self._require_open()
        return mux

    def _controller(self, mux_id: str) -> _Controller:
        self._require_open()
        controller = self._controllers.get(mux_id)
        if controller is None or controller.moving or controller.cleanup is not None:
            raise AppServiceError(AppErrorCodeV1.STALE_ATTACHMENT)
        if controller.operation is not None and not controller.operation.done():
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        return controller

    async def workspace(self, request: WorkspaceRequestV1) -> WorkspaceResultV1:
        self._require_open()
        return await self._service.workspace(request)

    async def workspace_models(self, request: WorkspaceModelsRequestV1) -> SessionModelsV1:
        self._require_open()
        return await self._service.workspace_models(request)

    async def attach_mux(self, request: MuxAttachV1) -> MuxAttachmentV1:
        self._service._require_request(request, MuxAttachV1)
        self._used = True
        if self._restricted:
            intent, self._incoming = self._incoming, None
            if intent is None:
                raise AppServiceError(AppErrorCodeV1.PERMISSION_DENIED)
            try:
                mux = await self._canonical(request.selector)
                return await self._take_control(intent, request, mux)
            finally:
                intent.cancel()
        mux = await self._canonical(request.selector)
        require(mux.mux_space_id not in self._retired)
        controller = self._owner._controllers.get(mux.mux_space_id)
        fresh = controller is None
        if controller is not None and controller.scope is not self:
            raise AppServiceError(AppErrorCodeV1.ALREADY_ATTACHED)
        if controller is None:
            controller = _Controller(self, mux.mux_space_id)
        else:
            controller = self._controller(mux.mux_space_id)
        selected = controller

        async def attach() -> MuxAttachmentV1:
            await self._owner._reset_attachment(selected)
            await self._owner._interactions.settle_unowned(frozenset(
                member.session.session_id for member in mux.members
            ))
            value = await self._service.attach_mux(replace(
                request, selector=MuxSelectorV1(mux_space_id=selected.mux_id)
            ))
            selected.attachment = value
            await self._owner._interactions.settle_unowned(frozenset(
                member.session.session_id for member in value.mux_space.members
            ))
            if self._closed:
                await self._owner._reset_attachment(selected)
                raise AppServiceError(AppErrorCodeV1.SERVICE_CLOSED)
            selected.fenced = False
            return value

        task = self._owner._operations.admit(attach)
        selected.fence()
        selected.operation = task
        if fresh:
            self._owner._controllers[selected.mux_id] = selected
            self._controllers[selected.mux_id] = selected
        return await asyncio.shield(task)

    async def _take_control(
        self, intent: Offer[_Controller], request: MuxAttachV1, mux: MuxSpaceV1,
    ) -> MuxAttachmentV1:
        owner, old = self._owner, intent.source
        intent.ready()
        original = old.attachment
        if original is None or original.mux_space != mux or old.offer is not intent:
            raise AppServiceError(AppErrorCodeV1.STALE_ATTACHMENT)
        old.scope._controller(old.mux_id)
        require(owner._interactions.transferable(original.attachment_id))
        sessions = frozenset(item.session.session_id for item in mux.members)
        loop = asyncio.get_running_loop()
        deadline = loop.time() + owner._timeout

        async def switch() -> MuxAttachmentV1:
            try:
                async with asyncio.timeout_at(deadline):
                    await owner._reset_attachment(old)
                    await owner._operations.join_sessions(sessions)
                    await owner._interactions.settle_unowned(sessions)
                    self._require_open()
                    value = await self._service.attach_mux(replace(
                        request, selector=MuxSelectorV1(mux_space_id=old.mux_id)
                    ))
                    old.attachment = value  # Provisional. Only old cleanup can release it.
                    await owner._interactions.settle_unowned(sessions)
                    self._require_open()
                    require(self in owner._scopes and not self._controllers
                            and old.operation is asyncio.current_task()
                            and owner._controllers.get(old.mux_id) is old
                            and old.scope._controllers.get(old.mux_id) is old
                            and value.mux_space == mux
                            and value.controller_generation > original.controller_generation)
                    owner._verify(old, value, False)
                    new = _Controller(self, old.mux_id, value)
                    require(loop.time() < deadline)
                    # No await from this final connection check through publication.
                    intent.publish()
                    del old.scope._controllers[old.mux_id]
                    old.attachment = None
                    owner._controllers[old.mux_id] = self._controllers[old.mux_id] = new
                    self._restricted = False
                    return value
            except BaseException:
                intent.finish()
                if old.attachment is not original:
                    await owner._release_controller(old)
                raise

        task = owner._operations.admit(switch)
        intent.begin()
        old.moving = True
        old.scope._retired.intersection_update(self._service._mux_by_id)
        old.scope._retired.add(old.mux_id)
        old.operation = task
        old.fence()
        try:
            async with asyncio.timeout_at(deadline):
                return await asyncio.shield(task)
        except TimeoutError:
            intent.finish()
            raise AppServiceError(AppErrorCodeV1.CLEANUP_INCOMPLETE) from None

    def _attachment(self, attachment_id: str, generation: int) -> _Controller:
        self._require_open()
        for controller in self._controllers.values():
            value = controller.attachment
            if (
                not controller.fenced and value is not None
                and value.attachment_id == attachment_id
                and value.controller_generation == generation
            ):
                return controller
        raise AppServiceError(AppErrorCodeV1.STALE_ATTACHMENT)

    async def detach_mux(self, request: MuxDetachV1) -> AckV1:
        self._service._require_request(request, MuxDetachV1)
        controller = self._attachment(
            request.attachment_id, request.controller_generation
        )
        task = self._owner._operations.admit(
            lambda: self._owner._release_controller(controller), control=True
        )
        controller.fence()
        controller.cleanup = task
        await asyncio.shield(task)
        return AckV1()

    async def _change(
        self, selector: MuxSelectorV1,
        operation: Callable[[MuxSelectorV1], Awaitable[_Result]],
        *, opening: bool = False, closing: bool = False,
        stopping_member: str | None = None,
    ) -> _Result:
        mux = await self._canonical(selector)
        controller = self._controller(mux.mux_space_id)
        owner = self._owner
        stopped_sessions = frozenset(
            member.session.session_id for member in mux.members
            if closing or member.member_id == stopping_member
        )
        if opening and (
            len(self._service._sessions) + len(self._service._cleanup_debt)
            + owner._opening >= 64
        ):
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)

        opening_released = False

        def release_opening(_task: object = None) -> None:
            nonlocal opening_released
            if opening and not opening_released:
                opening_released = True
                owner._opening -= 1

        async def change() -> _Result:
            try:
                await owner._reset_attachment(controller)
                owner._operations.cancel_sessions(stopped_sessions)
                result = await operation(MuxSelectorV1(mux_space_id=controller.mux_id))
                await owner._operations.join_sessions(stopped_sessions)
                if closing:
                    await owner._release_controller(controller)
                return result
            finally:
                release_opening()

        task = owner._operations.admit(change)
        controller.fence()
        controller.operation = task
        if opening:
            owner._opening += 1
            task.add_done_callback(release_opening)
        return await asyncio.shield(task)

    async def open_member(self, request: MuxMemberOpenV1) -> MuxSpaceV1:
        self._service._require_request(request, MuxMemberOpenV1)
        return await self._change(
            request.selector,
            lambda selector: self._service.open_member(replace(request, selector=selector)),
            opening=True,
        )

    async def close_member(self, request: MuxMemberCloseV1) -> MuxSpaceV1:
        self._service._require_request(request, MuxMemberCloseV1)
        return await self._change(
            request.selector,
            lambda selector: self._service.close_member(replace(request, selector=selector)),
            stopping_member=request.member_id if request.close_session else None,
        )

    async def close_mux(self, request: MuxCloseV1) -> AckV1:
        self._service._require_legacy_mux_mutation()
        self._service._require_request(request, MuxCloseV1)
        return await self._change(
            request.selector, lambda selector: self._service.close_mux(MuxCloseV1(selector)),
            closing=True,
        )

    async def _session(
        self, attachment_id: str, generation: int, member_id: str
    ) -> _SessionOwner:
        controller = self._attachment(attachment_id, generation)
        session = await self._service._resolve_member_session(
            attachment_id, generation, member_id
        )
        if self._attachment(attachment_id, generation) is not controller:
            raise AppServiceError(AppErrorCodeV1.STALE_ATTACHMENT)
        return session

    # Optional Resume functions bind to this exact original scope instance.
    # Controller/session tables and execution ownership remain on their owners.
    _require_current_session = _require_scoped_session
    resume_subject_digest = _resume_subject_digest
    require_current_resume_subject = _require_current_resume_subject
    resume_subject_scope = _resume_subject_scope
    current_resume_subject = staticmethod(_current_resume_subject)
    current_resume_submission_id = staticmethod(_current_resume_submission_id)

    async def snapshot_session(
        self, request: SessionSnapshotRequestV1
    ) -> SessionSnapshotV1:
        self._service._require_request(request, SessionSnapshotRequestV1)
        session = await self._session(
            request.attachment_id, request.controller_generation, request.member_id
        )
        value = await session.snapshot()
        self._attachment(request.attachment_id, request.controller_generation)
        return value

    async def list_session_models(
        self, request: SessionSnapshotRequestV1,
    ) -> SessionModelsV1:
        self._service._require_request(request, SessionSnapshotRequestV1)
        session = await self._session(
            request.attachment_id, request.controller_generation, request.member_id
        )
        value = await session.list_models()
        self._attachment(request.attachment_id, request.controller_generation)
        return value

    async def select_session_model(
        self, request: SessionModelSelectV1,
    ) -> SessionModelsV1:
        self._service._require_request(request, SessionModelSelectV1)
        session = await self._session(
            request.attachment_id, request.controller_generation, request.member_id
        )
        control = SessionSnapshotRequestV1(
            request.attachment_id, request.controller_generation, request.member_id,
        )

        async def select() -> SessionModelsV1:
            self._require_current_session(control, session)
            if self._service._execution_registry is None:
                return await session.select_model(request.model_id, request.thinking_level)
            with self.resume_subject_scope(control):
                return await session.select_model(request.model_id, request.thinking_level)

        value = await self._owner._operations.execute(select, key=session.identity.session_id)
        self._require_current_session(control, session)
        return value

    lookup_resume_input = _lookup_scoped_resume_input

    async def start_turn(self, request: TurnTextV1) -> AckV1:
        self._service._require_request(request, TurnTextV1)
        self._service._require_legacy_input()
        session = await self._session(
            request.attachment_id, request.controller_generation, request.member_id
        )
        registry = self._service._execution_registry
        if registry is not None:
            try:
                binding = self._service._execution_binding(session)
            except ExecutionServiceErrorV1 as error:
                if error.code is not ExecutionErrorCodeV1.UNSUPPORTED:
                    raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE) from None
            else:
                self._require_current_session(SessionSnapshotRequestV1(
                    request.attachment_id, request.controller_generation, request.member_id
                ), session)
                with self.resume_subject_scope(SessionSnapshotRequestV1(
                    request.attachment_id, request.controller_generation, request.member_id,
                )):
                    await registry.start_legacy(binding, request.text)
                return AckV1()
        await self._owner._operations.execute(
            lambda: session.start_turn(request.text), key=session.identity.session_id
        )
        return AckV1()

    async def steer_turn(self, request: TurnTextV1) -> AckV1:
        self._service._require_request(request, TurnTextV1)
        self._service._require_legacy_input()
        session = await self._session(
            request.attachment_id, request.controller_generation, request.member_id
        )
        session.steer_turn(request.text, request.observed_cursor)
        return AckV1()

    async def follow_up_turn(self, request: TurnTextV1) -> AckV1:
        self._service._require_request(request, TurnTextV1)
        self._service._require_legacy_input()
        session = await self._session(
            request.attachment_id, request.controller_generation, request.member_id
        )
        session.follow_up_turn(request.text)
        return AckV1()

    async def interrupt_turn(self, request: TurnInterruptV1) -> AckV1:
        self._service._require_request(request, TurnInterruptV1)
        self._service._require_legacy_input()
        session = await self._session(
            request.attachment_id, request.controller_generation, request.member_id
        )
        session.interrupt_turn()
        return AckV1()

    async def respond_interaction(self, request: InteractionRespondV1) -> AckV1:
        self._service._require_request(request, InteractionRespondV1)
        session = await self._session(
            request.attachment_id, request.controller_generation, request.member_id
        )
        task = self._owner._interactions.respond(
            session, request.interaction_id, request.attachment_id, request.outcome
        )
        await asyncio.shield(task)
        return AckV1()

    async def read_event_frame(
        self, request: AttachmentReadEventsV1, can_batch: Callable[[AttachmentEventV1], bool],
    ) -> tuple[AttachmentEventV1, ...]:
        attachment_id, generation = request.attachment_id, request.controller_generation
        self._attachment(attachment_id, generation)
        _, attachment = await self._service._resolve_attachment(attachment_id, generation)
        # The controller may have been fenced while waiting for the service lock.
        self._attachment(attachment_id, generation)
        return attachment.read(limit=request.limit, can_batch=can_batch)

    async def read_events(
        self, *, attachment_id: str, controller_generation: int, limit: int = 64
    ) -> tuple[AttachmentEventV1, ...]:
        self._attachment(attachment_id, controller_generation)
        result = await self._service.read_events(
            attachment_id=attachment_id,
            controller_generation=controller_generation, limit=limit,
        )
        self._attachment(attachment_id, controller_generation)
        return result

    async def close(self) -> None:
        self._closed = True
        if self._incoming is not None:
            self._incoming.cancel()
        if self._execution_client is not None:
            self._execution_client.detach()
        if self._discovery is not None:
            self._discovery.fence()
        for controller in self._controllers.values():
            controller.fence()
        task = self._close_task
        if task is None or (task.done() and (task.cancelled() or task.exception())):
            # One retained waiter per bounded scope, not a Product operation.
            # It must not occupy the control slot needed by its own denial.
            operation = self._settle()
            try:
                task = asyncio.create_task(operation)
            except BaseException:
                operation.close()
                raise
            task.add_done_callback(_observe)
            self._close_task = task
        try:
            await asyncio.wait_for(asyncio.shield(task), timeout=self._owner._timeout)
        except (TimeoutError, AppServiceError):
            raise AppServiceError(AppErrorCodeV1.CLEANUP_INCOMPLETE) from None

    async def _settle(self) -> None:
        for controller in tuple(self._controllers.values()):
            cleanup = controller.cleanup
            if cleanup is not None and not cleanup.done():
                await asyncio.shield(cleanup)
            if self._controllers.get(controller.mux_id) is controller:
                await self._owner._release_controller(controller)
        self._owner._scopes.discard(self)


ScopedAppServicePortV1 = AppClientScopeV1

__all__ = ["AppClientScopeV1", "ScopedAppServiceV1", "ScopedAppServicePortV1"]
