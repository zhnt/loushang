"""Product-neutral in-process AppService and named MuxSpace coordination."""

from __future__ import annotations

import asyncio
import inspect
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass, replace
from hashlib import sha256
from secrets import token_hex
from typing import TYPE_CHECKING, TypeVar, cast

from loushang.appserver.managed_mux import ManagedMuxCreatedV1, ManagedMuxCreateV1
from loushang.appserver.managed_mux_close import (
    ManagedMuxClosePhaseV1,
    ManagedMuxCloseStateV1,
    ManagedMuxCloseV1,
)
from loushang.appserver.protocol import (
    MAX_MEMBERS,
    MAX_MUX_SPACES,
    AckV1,
    AppErrorCodeV1,
    AppServiceError,
    AttachedSessionV1,
    AttachmentEventV1,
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
    MuxSpaceMemberV1,
    MuxSpaceV1,
    SessionEventV1,
    SessionIdentityV1,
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
from loushang.appserver.protocol.model import MAX_TITLE_CHARS
from loushang.foundation._owned_tasks import _join_failure_first
from loushang.foundation._owned_tasks import (
    _observe_task_result as _observe_managed_close,
)

from .continuity import (
    APPLICATION_CONTINUITY_VERSION,
    MANAGED_CLOSE_CONTINUITY_VERSION,
    MANAGED_CONTINUITY_VERSION,
    MAX_MANAGED_CLOSURES,
    MAX_MANAGED_CREATIONS,
    ApplicationContinuityError,
    ApplicationContinuityErrorCodeV1,
    ApplicationContinuityLeaseV1,
    ApplicationContinuityRecordV1,
    MuxMemberContinuityV1,
    MuxSpaceContinuityV1,
    encode_application_continuity_record,
)
from .discovery_ports import HostedSessionDiscoveryBindingV1
from .execution_registry import (
    ExecutionBindingV1,
    ExecutionErrorCodeV1,
    ExecutionRegistryV1,
    ExecutionServiceErrorV1,
)
from .execution_service import HostedExecutionServiceBindingV1
from .managed_mux import (
    TEMPORARY_MUX,
    ManagedMuxAdmissionV1,
    ManagedMuxServiceBindingV1,
    project_mux_name,
)
from .managed_mux_close import ManagedMuxCloseAdmissionV1, ManagedMuxCloseUseV1
from .ports import (
    HostedCompositionSelectionPort,
    HostedSessionHistoryDeletionPort,
    HostedSessionPortV1,
    HostedSessionResolutionErrorV1,
    HostedSessionResolutionFailureV1,
    HostedSessionResolverV1,
    HostedWorkspaceHistoryDeletionPort,
    HostedWorkspaceModelsPort,
    HostedWorkspacePort,
)
from .resume_ports import (
    ResumeInputLookupQueryV1,
    ResumeInputLookupResultV1,
    _lookup_resume_product_input,
)
from .session_discovery import SessionDiscoveryOwnerV1, SessionDiscoveryViewV1

if TYPE_CHECKING:
    from .client_scope import ScopedAppServiceV1

_CONTINUITY_TOKEN = object()


def _error(code: AppErrorCodeV1) -> AppServiceError:
    return AppServiceError(code)


class _Attachment:
    __slots__ = (
        "attachment_id",
        "controller_generation",
        "lagged",
        "member_cursors",
        "member_ids",
        "mux_space_id",
        "queue",
        "settled",
    )

    def __init__(
        self,
        *,
        attachment_id: str,
        mux_space_id: str,
        controller_generation: int,
        mailbox_capacity: int,
    ) -> None:
        self.attachment_id = attachment_id
        self.mux_space_id = mux_space_id
        self.controller_generation = controller_generation
        self.queue: asyncio.Queue[AttachmentEventV1] = asyncio.Queue(
            maxsize=mailbox_capacity
        )
        self.member_ids: dict[str, str] = {}
        self.member_cursors: dict[str, int] | None = None
        self.lagged = False
        self.settled = False

    @property
    def active(self) -> bool:
        return not self.settled and not self.lagged

    def bind_member(self, identity: SessionIdentityV1, member_id: str) -> None:
        self.member_ids[identity.session_id] = member_id

    def activate(self, snapshots: tuple[SessionSnapshotV1, ...]) -> None:
        if self.settled or self.lagged:
            raise _error(AppErrorCodeV1.SNAPSHOT_REQUIRED)
        self.member_cursors = {
            snapshot.identity.session_id: snapshot.cursor for snapshot in snapshots
        }
        retained = tuple(self._drain_raw())
        for event in retained:
            threshold = self.member_cursors.get(event.event.session_id)
            if threshold is None or event.event.cursor <= threshold:
                continue
            self._put(event)
        if self.lagged:
            raise _error(AppErrorCodeV1.SNAPSHOT_REQUIRED)

    def push(self, event: SessionEventV1) -> None:
        if self.settled or self.lagged:
            return
        member_id = self.member_ids.get(event.session_id)
        if member_id is None:
            return
        if self.member_cursors is not None:
            threshold = self.member_cursors.get(event.session_id)
            if threshold is None or event.cursor <= threshold:
                return
        self._put(AttachmentEventV1(self.attachment_id, member_id, event))

    def _put(self, event: AttachmentEventV1) -> None:
        try:
            self.queue.put_nowait(event)
        except asyncio.QueueFull:
            self.lagged = True
            self._drain_raw()

    def read(self, *, limit: int) -> tuple[AttachmentEventV1, ...]:
        if self.settled:
            raise _error(AppErrorCodeV1.STALE_ATTACHMENT)
        if self.lagged:
            raise _error(AppErrorCodeV1.ATTACHMENT_LAGGED)
        values: list[AttachmentEventV1] = []
        while len(values) < limit:
            try:
                values.append(self.queue.get_nowait())
            except asyncio.QueueEmpty:
                break
        return tuple(values)

    def invalidate(self) -> None:
        self.lagged = True
        self._drain_raw()

    def settle(self) -> None:
        self.settled = True
        self._drain_raw()
        self.member_ids.clear()
        self.member_cursors = None

    def _drain_raw(self) -> list[AttachmentEventV1]:
        values: list[AttachmentEventV1] = []
        while True:
            try:
                values.append(self.queue.get_nowait())
            except asyncio.QueueEmpty:
                return values


class _SessionOwner:
    __slots__ = (
        "_accepting",
        "_attachments",
        "_close_lock",
        "_close_task",
        "_execution",
        "_execution_registry",
        "_latest_cursor",
        "_port",
        "_settled",
        "_unsubscribe",
        "_unsubscribed",
        "identity",
        "event_handler",
    )

    def __init__(self, port: HostedSessionPortV1) -> None:
        close = getattr(port, "close", None)
        subscribe = getattr(port, "subscribe", None)
        if not inspect.iscoroutinefunction(close) or not callable(subscribe):
            raise _error(AppErrorCodeV1.SESSION_UNAVAILABLE)
        try:
            identity = port.identity
        except BaseException:
            raise _error(AppErrorCodeV1.SESSION_UNAVAILABLE) from None
        if type(identity) is not SessionIdentityV1:
            raise _error(AppErrorCodeV1.SESSION_UNAVAILABLE)
        self.identity = identity
        self.event_handler: (
            Callable[[_SessionOwner, SessionEventV1], Awaitable[None]] | None
        ) = None
        self._port = port
        self._attachments: dict[str, _Attachment] = {}
        self._latest_cursor = 0
        self._accepting = True
        self._settled = False
        self._unsubscribed = False
        self._close_task: asyncio.Task[None] | None = None
        self._execution: ExecutionBindingV1 | None = None
        self._execution_registry: ExecutionRegistryV1 | None = None
        self._close_lock = asyncio.Lock()
        try:
            self._unsubscribe = subscribe(self._on_event)
        except BaseException:
            raise _error(AppErrorCodeV1.SESSION_UNAVAILABLE) from None
        if not callable(self._unsubscribe):
            raise _error(AppErrorCodeV1.SESSION_UNAVAILABLE)

    def add_attachment(self, attachment: _Attachment, member_id: str) -> None:
        if not self._accepting:
            raise _error(AppErrorCodeV1.SESSION_UNAVAILABLE)
        self._attachments[attachment.attachment_id] = attachment
        attachment.bind_member(self.identity, member_id)

    def remove_attachment(self, attachment: _Attachment) -> None:
        self._attachments.pop(attachment.attachment_id, None)

    def display_title(self, fallback: str) -> str:
        # The original Mux member label remains the fallback for continuity.
        try:
            project_title = getattr(self._port, "display_title", None)
            title = project_title() if callable(project_title) else None
        except Exception:
            return fallback
        return title if type(title) is str and len(title) <= MAX_TITLE_CHARS and title.strip() else fallback

    def matches_text(self, query: str) -> bool | None:
        """Unsupported, changing or unavailable history makes the search incomplete."""
        if not self._accepting:
            return None
        try:
            search = getattr(self._port, "matches_text", None)
            value = search(query) if callable(search) else None
            return value if type(value) is bool else None
        except Exception:
            return None

    async def snapshot(self) -> SessionSnapshotV1:
        if not self._accepting:
            raise _error(AppErrorCodeV1.SESSION_UNAVAILABLE)
        try:
            value = await self._port.snapshot()
        except asyncio.CancelledError:
            raise
        except BaseException:
            raise _error(AppErrorCodeV1.SESSION_UNAVAILABLE) from None
        if type(value) is not SessionSnapshotV1 or value.identity != self.identity:
            raise _error(AppErrorCodeV1.SESSION_UNAVAILABLE)
        self._latest_cursor = max(self._latest_cursor, value.cursor)
        return value

    async def list_models(self) -> SessionModelsV1:
        callback = getattr(self._port, "list_models", None)
        if not callable(callback):
            raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        value = await self._invoke_async(callback)
        if type(value) is not SessionModelsV1:
            raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        return value

    async def select_model(self, model_id: str, thinking_level: str | None = None) -> SessionModelsV1:
        callback = getattr(self._port, "select_model", None)
        if not callable(callback):
            raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        snapshot = await self.snapshot()
        if snapshot.running or (self._execution is not None and self._execution.active is not None):
            raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        args = (model_id,) if thinking_level is None else (model_id, thinking_level)
        value = await self._invoke_async(callback, *args)
        if type(value) is not SessionModelsV1 or value.current_id != model_id:
            raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        if thinking_level is not None:
            expected_level = None if thinking_level == "default" else thinking_level
            if value.thinking is None or value.thinking.current_level != expected_level:
                raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        return value

    async def lookup_resume_input(
        self, query: ResumeInputLookupQueryV1,
    ) -> ResumeInputLookupResultV1:
        if not self._accepting:
            raise _error(AppErrorCodeV1.SESSION_UNAVAILABLE)
        value = await _lookup_resume_product_input(self._port, query)
        if not self._accepting:
            raise _error(AppErrorCodeV1.SESSION_UNAVAILABLE)
        return value

    async def start_turn(self, text: str) -> None:
        await self._invoke_async(self._port.start_turn, text)

    def steer_turn(self, text: str, observed_cursor: int | None) -> None:
        """Keep legacy ports separate from execution-backed turn admission."""
        steer = getattr(self._port, "steer_observed_turn", None)
        if steer is not None:
            self._invoke_sync(steer, text, observed_cursor)
        else:
            self._invoke_sync(self._port.steer_turn, text)

    def follow_up_turn(self, text: str) -> None:
        self._invoke_sync(self._port.follow_up_turn, text)

    def interrupt_turn(self) -> None:
        result = self._invoke_sync(self._port.interrupt_turn)
        if type(result) is not bool:
            raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)

    async def respond_interaction(
        self,
        interaction_id: str,
        outcome: object,
    ) -> None:
        result = await self._invoke_async(
            self._port.respond_interaction,
            interaction_id,
            outcome,
        )
        if result is not True:
            raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)

    async def _invoke_async(
        self, callback: Callable[..., object], *args: object
    ) -> object:
        if not self._accepting:
            raise _error(AppErrorCodeV1.SESSION_UNAVAILABLE)
        try:
            value = callback(*args)
            if not inspect.isawaitable(value):
                raise TypeError
            return await value
        except asyncio.CancelledError:
            raise
        except AppServiceError:
            raise
        except BaseException:
            raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE) from None

    def _invoke_sync(self, callback: Callable[..., object], *args: object) -> object:
        if not self._accepting:
            raise _error(AppErrorCodeV1.SESSION_UNAVAILABLE)
        try:
            value = callback(*args)
            if inspect.isawaitable(value):
                raise TypeError
            return value
        except AppServiceError:
            raise
        except BaseException:
            raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE) from None

    async def _on_event(self, event: SessionEventV1) -> None:
        if not self._accepting:
            return
        if (
            type(event) is not SessionEventV1
            or event.session_id != self.identity.session_id
        ):
            self._invalidate_attachments()
            return
        if event.cursor <= self._latest_cursor:
            return
        if self._latest_cursor and event.cursor != self._latest_cursor + 1:
            self._invalidate_attachments()
        self._latest_cursor = event.cursor
        if self.event_handler is not None:
            await self.event_handler(self, event)
            if event.cursor < self._latest_cursor:
                return
        for attachment in tuple(self._attachments.values()):
            attachment.push(event)

    def _invalidate_attachments(self) -> None:
        for attachment in tuple(self._attachments.values()):
            attachment.invalidate()

    async def close(self) -> None:
        async with self._close_lock:
            if self._settled:
                return
            self._accepting = False
            if not self._unsubscribed:
                self._unsubscribed = True
                with suppress(BaseException):
                    self._unsubscribe()
                self._invalidate_attachments()
                self._attachments.clear()
            if self._close_task is None:
                self._close_task = asyncio.create_task(self._close_port())
            task = self._close_task
        try:
            await asyncio.shield(task)
        except asyncio.CancelledError:
            raise
        except BaseException:
            async with self._close_lock:
                if self._close_task is task:
                    self._close_task = None
            raise _error(AppErrorCodeV1.CLEANUP_INCOMPLETE) from None
        async with self._close_lock:
            if self._close_task is task:
                self._settled = True
                self._close_task = None

    async def _close_port(self) -> None:
        if self._execution_registry is not None and self._execution is not None:
            await self._execution_registry.close_binding(self._execution)
        await self._port.close()


@dataclass(frozen=True, slots=True)
class _Member:
    member_id: str
    title: str
    session: _SessionOwner


class _MuxOwner:
    __slots__ = (
        "attachments",
        "closed",
        "lock",
        "members",
        "mux_space_id",
        "name",
        "next_generation",
        "revision",
    )

    def __init__(self, mux_space_id: str, name: str) -> None:
        self.mux_space_id = mux_space_id
        self.name = name
        self.revision = 1
        self.members: list[_Member] = []
        self.attachments: dict[str, _Attachment] = {}
        self.next_generation = 0
        self.closed = False
        self.lock = asyncio.Lock()

    def projection(self) -> MuxSpaceV1:
        return MuxSpaceV1(
            mux_space_id=self.mux_space_id,
            name=self.name,
            revision=self.revision,
            members=tuple(
                MuxSpaceMemberV1(
                    member_id=member.member_id,
                    session=member.session.identity,
                    title=member.session.display_title(member.title),
                    position=index,
                )
                for index, member in enumerate(self.members, 1)
            ),
        )

    def take_attachments(self) -> tuple[_Attachment, ...]:
        attachments = tuple(self.attachments.values())
        self.attachments.clear()
        return attachments


@dataclass(slots=True)
class _PendingMuxClose:
    request: ManagedMuxCloseV1
    snapshot: MuxSpaceContinuityV1
    sessions: tuple[_SessionOwner, ...]
    task: asyncio.Task[None] | None = None


class AppServiceV1:
    """In-process hosted application boundary with no transport authority."""

    __slots__ = (
        "_attachments",
        "_cleanup_debt",
        "_client_scopes",
        "_close_timeout_seconds",
        "_closed",
        "_discovery",
        "_execution_config",
        "_execution_registry",
        "_workspaces",
        "_workspace_lock",
        "_workspace_pending",
        "_continuity_application_id",
        "_continuity_lease",
        "_continuity_owner_epoch",
        "_continuity_revision",
        "_id_factory",
        "_managed_mux",
        "_managed_creations",
        "_managed_admission",
        "_managed_uncertain",
        "_managed_closures",
        "_managed_closing_muxes",
        "_managed_shutdown",
        "_mux_by_id",
        "_mux_by_name",
        "_resolver",
        "_sessions",
        "_state_lock",
        "product_id",
    )

    def __init__(
        self,
        *,
        product_id: str,
        workspaces: HostedWorkspacePort | None = None,
        resolver: HostedSessionResolverV1,
        id_factory: Callable[[], str] | None = None,
        close_timeout_seconds: float = 10.0,
        discovery: HostedSessionDiscoveryBindingV1 | None = None,
        execution: HostedExecutionServiceBindingV1 | None = None,
        managed_mux: ManagedMuxServiceBindingV1 | None = None,
    ) -> None:
        if not product_id:
            raise ValueError("product_id must be non-empty")
        open_session = getattr(resolver, "open_session", None)
        if not inspect.iscoroutinefunction(open_session):
            raise TypeError("resolver must provide async open_session")
        if (
            isinstance(close_timeout_seconds, bool)
            or not isinstance(close_timeout_seconds, (int, float))
            or not 0 < close_timeout_seconds <= 60
        ):
            raise ValueError("close_timeout_seconds must be in (0, 60]")
        self.product_id = product_id
        self._workspaces = workspaces
        self._workspace_lock = asyncio.Lock()
        self._workspace_pending: dict[str, int] = {}
        if managed_mux is not None and type(managed_mux) is not ManagedMuxServiceBindingV1:
            raise TypeError("invalid managed Mux service binding")
        self._managed_mux = managed_mux
        self._managed_creations: dict[str, ManagedMuxCreatedV1] = {}
        self._managed_admission: ManagedMuxAdmissionV1 | ManagedMuxCloseAdmissionV1 | None = None
        self._managed_uncertain = False
        self._managed_closures: dict[str, ManagedMuxCloseStateV1] = {}
        self._managed_closing_muxes: dict[str, _PendingMuxClose] = {}
        self._managed_shutdown = False
        if execution is not None and type(execution) is not HostedExecutionServiceBindingV1:
            raise TypeError("invalid execution service configuration")
        self._execution_config = execution
        self._execution_registry = None if execution is None else ExecutionRegistryV1(
            application_id=execution.application_id,
            service_instance_id=execution.service_instance_id, limits=execution.limits,
        )
        if discovery is not None and (
            type(discovery) is not HostedSessionDiscoveryBindingV1
            or any(scope.product_id != product_id for scope in discovery.scopes)
        ):
            raise ValueError("invalid Product discovery binding")
        self._discovery = None if discovery is None else SessionDiscoveryOwnerV1(
            discovery, close_timeout=close_timeout_seconds
        )
        self._resolver = resolver
        self._id_factory = id_factory or (lambda: token_hex(16))
        self._state_lock = asyncio.Lock()
        self._mux_by_id: dict[str, _MuxOwner] = {}
        self._mux_by_name: dict[str, _MuxOwner] = {}
        self._sessions: dict[str, _SessionOwner] = {}
        self._attachments: dict[str, tuple[_MuxOwner, _Attachment]] = {}
        self._cleanup_debt: set[_SessionOwner] = set()
        self._close_timeout_seconds = float(close_timeout_seconds)
        self._closed = False
        self._client_scopes: ScopedAppServiceV1 | None = None
        self._continuity_lease: ApplicationContinuityLeaseV1 | None = None
        self._continuity_application_id: str | None = None
        self._continuity_owner_epoch: str | None = None
        self._continuity_revision: int | None = None

    async def workspace_models(self, request: WorkspaceModelsRequestV1) -> SessionModelsV1:
        self._require_request(request, WorkspaceModelsRequestV1)
        async with self._workspace_lock:
            self._require_open()
            owner = self._workspaces
            if not isinstance(owner, HostedWorkspaceModelsPort):
                raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
            if request.workspace_id is not None:
                return await owner.workspace_models(None, request.model_id, workspace_id=request.workspace_id)
            if request.model_id is None:
                return await owner.workspace_models(request.path)
            return await owner.workspace_models(request.path, request.model_id)

    async def workspace(self, request: WorkspaceRequestV1) -> WorkspaceResultV1:
        async with self._workspace_lock:
            return await self._workspace(request)

    async def _workspace(self, request: WorkspaceRequestV1) -> WorkspaceResultV1:
        self._require_open()
        if type(request) is not WorkspaceRequestV1 or self._workspaces is None:
            raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        if request.action == "delete-workspace-with-history":
            await _join_failure_first(
                _start_continuity_io(lambda: self._delete_workspace_with_history(request))
            )
            return WorkspaceResultV1(())
        if request.action == "delete-workspace":
            selected = await self._workspaces.workspace(WorkspaceRequestV1("open-workspace", workspace_id=request.workspace_id))
            fingerprints = {item.scope_fingerprint for item in selected.workspaces}
            owners = (*self._sessions.values(), *self._cleanup_debt)
            if fingerprints.intersection(self._workspace_pending) or any(
                session.identity.scope_fingerprint in fingerprints for session in owners
            ):
                raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        if request.action == "unregister":
            listed = await self._workspaces.workspace(WorkspaceRequestV1("list"))
            fingerprints = {w.scope_fingerprint for w in listed.workspaces if w.path == request.path}
            owners = (*self._sessions.values(), *self._cleanup_debt)
            if (fingerprints.intersection(self._workspace_pending)
                    or any(s.identity.scope_fingerprint in fingerprints for s in owners)):
                raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        result = await self._workspaces.workspace(request)
        binding = self._managed_mux
        if request.action in {"open", "open-workspace", "allocate-temporary"} and binding is not None and binding.ensure_named is not None:
            if len(result.workspaces) != 1:
                raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
            try:
                row = result.workspaces[0]
                mux_name = (project_mux_name(row.path) if request.action == "open" else TEMPORARY_MUX)
                if row.workspace is not None or request.action == "open-workspace":
                    projected = row.workspace.get("muxName") if row.workspace is not None else None
                    if type(projected) is not str:
                        raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
                    mux_name = projected
                await binding.ensure_named(mux_name, self.create_managed_mux)
            except AppServiceError:
                raise
            except Exception:
                raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE) from None
        return result

    async def _delete_workspace_with_history(self, request: WorkspaceRequestV1) -> None:
        owner = self._workspaces
        if not isinstance(owner, HostedWorkspaceHistoryDeletionPort):
            raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        assert request.workspace_id is not None
        try:
            fingerprints = await owner.workspace_deletion_scopes(request.workspace_id)
        except AppServiceError as error:
            if error.code is AppErrorCodeV1.NOT_FOUND:
                return
            raise
        if fingerprints.intersection(self._workspace_pending):
            raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        # The workspace lock prevents new opens while the original Mux
        # continuity path removes these members and settles their writers.
        async with self._state_lock:
            members = tuple(
                MuxMemberCloseV1(MuxSelectorV1(mux_space_id=mux.mux_space_id), member.member_id)
                for mux in self._mux_by_id.values()
                for member in mux.members
                if member.session.identity.scope_fingerprint in fingerprints
            )
        for member in members:
            try:
                await self._close_member(member)
            except AppServiceError as error:
                if error.code is not AppErrorCodeV1.NOT_FOUND:
                    raise
        async with self._state_lock:
            unsettled = tuple(
                session for session in {*self._sessions.values(), *self._cleanup_debt}
                if session.identity.scope_fingerprint in fingerprints
            )
        await self._close_sessions(unsettled)
        await owner.workspace(request)

    @property
    def continuity_enabled(self) -> bool:
        return self._continuity_lease is not None

    def _require_legacy_input(self) -> None:
        config = self._execution_config
        if config is not None and (config.select_work_port is not None or config.select_goal_port is not None):
            raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)

    def _execution_binding(self, session: _SessionOwner) -> ExecutionBindingV1:
        config, registry = self._execution_config, self._execution_registry
        if config is None or registry is None:
            raise ExecutionServiceErrorV1(ExecutionErrorCodeV1.UNSUPPORTED)
        if not session._accepting:
            raise _error(AppErrorCodeV1.SESSION_UNAVAILABLE)
        if session._execution is None:
            port = config.select_port(session._port)
            if port is None:
                raise ExecutionServiceErrorV1(ExecutionErrorCodeV1.UNSUPPORTED)
            if port.identity != session.identity:
                raise _error(AppErrorCodeV1.SESSION_UNAVAILABLE)
            session._execution = registry.bind(port)
            session._execution_registry = registry
        return session._execution

    @property
    def discovery_client(self) -> SessionDiscoveryViewV1 | None:
        if self._closed or self._discovery is None:
            return None
        return self._discovery.legacy_client

    @property
    def continuity_revision(self) -> int | None:
        return self._continuity_revision

    def _adopt_continuity_state(
        self,
        *,
        lease: ApplicationContinuityLeaseV1,
        record: ApplicationContinuityRecordV1 | None,
        sessions: dict[str, _SessionOwner],
        _token: object,
    ) -> None:
        if _token is not _CONTINUITY_TOKEN:
            raise TypeError("AppService continuity state requires recovery")
        if (
            self._continuity_lease is not None or self._mux_by_id or self._sessions
            or self._client_scopes is not None
        ):
            raise RuntimeError("AppService continuity state already initialized")
        application_id = lease.application_id
        if self._execution_config is not None and (
            self._execution_config.application_id != application_id
        ):
            raise ValueError("execution application identity mismatch")
        if record is not None and (
            record.application_id != application_id
            or record.product_id != self.product_id
            or any(item.phase is ManagedMuxClosePhaseV1.CLEANUP_PENDING for item in record.managed_closures)
        ):
            raise ValueError("AppService continuity identity mismatch")
        mux_by_id: dict[str, _MuxOwner] = {}
        mux_by_name: dict[str, _MuxOwner] = {}
        expected_sessions = {
            member.session.session_id
            for mux in (() if record is None else record.mux_spaces)
            for member in mux.members
        }
        if set(sessions) != expected_sessions:
            raise ValueError("AppService recovered Session set mismatch")
        if record is not None:
            for retained in record.mux_spaces:
                mux = _MuxOwner(retained.mux_space_id, retained.name)
                mux.revision = retained.revision
                mux.members.extend(
                    _Member(
                        member.member_id,
                        member.title,
                        sessions[member.session.session_id],
                    )
                    for member in retained.members
                )
                mux_by_id[mux.mux_space_id] = mux
                mux_by_name[mux.name] = mux
        self._continuity_lease = lease
        self._continuity_application_id = application_id
        self._continuity_owner_epoch = lease.owner_epoch
        self._continuity_revision = None if record is None else record.record_revision
        self._mux_by_id = mux_by_id
        self._mux_by_name = mux_by_name
        self._sessions = dict(sessions)
        self._managed_creations = {
            item.operation_id: item
            for item in (() if record is None else record.managed_creations)
        }
        self._managed_closures = {
            item.operation_id: item
            for item in (() if record is None else record.managed_closures)
        }

    def _require_legacy_mux_mutation(self) -> None:
        if self._managed_mux is not None:
            raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)

    async def create_managed_mux(self, request: ManagedMuxCreateV1) -> ManagedMuxCreatedV1:
        """Commit one admitted creation and its immutable receipt atomically.

        The original admission spans settled native commit and in-memory
        publication, including cancellation. It is never reconstructed for
        cleanup. Unknown commit outcome fences subsequent operations.
        """
        self._require_request(request, ManagedMuxCreateV1)
        async with self._state_lock:
            self._require_open()
            binding = self._managed_mux
            if (
                binding is None or self._continuity_lease is None
                or request.service_id != binding.service_id
                or request.instance_id != binding.instance_id
            ):
                raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
            try:
                admission = binding.prepare(request)
            except Exception:
                raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE) from None
            self._managed_admission = admission
            primary: BaseException | None = None
            try:
                cancellation = await _join_continuity_commit(
                    _start_continuity_io(admission.acquire)
                )
                if cancellation is not None:
                    raise cancellation
                previous = self._managed_creations.get(request.operation_id)
                try:
                    admission.check_creation(previous)
                except Exception:
                    raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE) from None
                if previous is not None:
                    if previous.name != request.name:
                        raise _error(AppErrorCodeV1.REVISION_CONFLICT)
                    return previous
                if request.name in self._mux_by_name or any(
                    item.snapshot.name == request.name for item in self._managed_closing_muxes.values()
                ):
                    raise _error(AppErrorCodeV1.ALREADY_EXISTS)
                if request.operation_id in self._managed_closures:
                    raise _error(AppErrorCodeV1.REVISION_CONFLICT)
                if (
                    len(self._mux_by_id) >= (32 if self._client_scopes is not None else MAX_MUX_SPACES)
                    or len(self._managed_creations) >= MAX_MANAGED_CREATIONS
                ):
                    raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
                mux_id = self._new_id()
                if mux_id in self._mux_by_id or any(
                    item.mux_space_id == mux_id for item in self._managed_creations.values()
                ):
                    raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
                mux = _MuxOwner(mux_id, request.name)
                result = ManagedMuxCreatedV1(
                    request.operation_id, request.instance_id, request.name, mux_id,
                )
                cancellation = await self._commit_continuity(
                    self._next_continuity_record(add_mux=mux, creation=result)
                )
                self._mux_by_id[mux_id] = mux
                self._mux_by_name[mux.name] = mux
                self._managed_creations[result.operation_id] = result
                if cancellation is not None:
                    raise cancellation
                return result
            except BaseException as error:
                primary = error
                raise
            finally:
                try:
                    cancellation = await self._release_managed_admission()
                    if cancellation is not None and primary is None:
                        raise cancellation
                except BaseException:
                    if primary is None:
                        raise
                    primary.add_note("managed admission cleanup incomplete")

    async def _release_managed_admission(self) -> asyncio.CancelledError | None:
        admission = self._managed_admission
        if admission is None:
            return None
        try:
            cancellation = await _join_continuity_commit(
                _start_continuity_io(admission.close)
            )
        except BaseException:
            raise _error(AppErrorCodeV1.CLEANUP_INCOMPLETE) from None
        self._managed_admission = None
        return cancellation

    def _managed_close_target(
        self, request: ManagedMuxCloseV1,
    ) -> tuple[ManagedMuxCreatedV1, ManagedMuxCloseStateV1 | None]:
        self._require_request(request, ManagedMuxCloseV1)
        binding = self._managed_mux
        if (binding is None or binding.closing is None or self._continuity_lease is None
                or request.service_id != binding.service_id or request.instance_id != binding.instance_id):
            raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        creation = self._managed_creations.get(request.creation_operation_id)
        previous = self._managed_closures.get(request.operation_id)
        if (creation is None or creation.name != request.name or creation.mux_space_id != request.mux_space_id
                or request.operation_id in self._managed_creations
                or (previous is not None and (previous.creation_operation_id != creation.operation_id
                    or previous.name != request.name or previous.mux_space_id != request.mux_space_id))
                or any(item.creation_operation_id == creation.operation_id
                       and item.operation_id != request.operation_id for item in self._managed_closures.values())):
            raise _error(AppErrorCodeV1.REVISION_CONFLICT)
        return creation, previous

    @asynccontextmanager
    async def _managed_close_permission(
        self, request: ManagedMuxCloseV1, use: ManagedMuxCloseUseV1,
        *, release_cancellations: list[asyncio.CancelledError] | None = None,
    ) -> AsyncIterator[tuple[ManagedMuxCloseStateV1 | None, str]]:
        creation, previous = self._managed_close_target(request)
        assert self._managed_mux is not None and self._managed_mux.closing is not None
        try:
            admission = self._managed_mux.closing.prepare(request, use)
        except Exception:
            raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE) from None
        self._managed_admission = admission
        primary: BaseException | None = None
        try:
            cancellation = await _join_continuity_commit(_start_continuity_io(admission.acquire))
            if cancellation is not None:
                raise cancellation
            try:
                origin = admission.check_closure(creation, previous)
            except Exception:
                raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE) from None
            yield previous, origin
        except BaseException as error:
            primary = error
            raise
        finally:
            try:
                cancellation = await self._release_managed_admission()
                if cancellation is not None and primary is None:
                    if release_cancellations is None:
                        raise cancellation
                    release_cancellations.append(cancellation)
            except BaseException:
                if primary is None:
                    raise
                primary.add_note("managed admission cleanup incomplete")

    async def read_managed_mux_close(self, request: ManagedMuxCloseV1) -> ManagedMuxCloseStateV1 | None:
        async with self._state_lock:
            self._require_open()
            async with self._managed_close_permission(request, ManagedMuxCloseUseV1.OBSERVE) as (previous, _origin):
                return previous

    async def close_managed_mux(self, request: ManagedMuxCloseV1) -> ManagedMuxCloseStateV1:
        cancellation: asyncio.CancelledError | None = None
        release_cancellations: list[asyncio.CancelledError] = []
        async with self._state_lock:
            self._require_open()
            async with self._managed_close_permission(
                request, ManagedMuxCloseUseV1.ADMIT, release_cancellations=release_cancellations,
            ) as (previous, origin):
                if previous is None:
                    if len(self._managed_closures) >= MAX_MANAGED_CLOSURES:
                        raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
                    mux = self._mux_by_id.get(request.mux_space_id)
                    if mux is None or mux.name != request.name:
                        raise _error(AppErrorCodeV1.NOT_FOUND)
                    async with mux.lock:
                        self._require_mux_open(mux)
                        state = ManagedMuxCloseStateV1(
                            request.operation_id, origin, request.creation_operation_id,
                            request.name, request.mux_space_id, ManagedMuxClosePhaseV1.CLEANUP_PENDING,
                        )
                        pending = _PendingMuxClose(request, self._continuity_mux(mux),
                                                   tuple(member.session for member in mux.members))
                        cancellation = await self._commit_continuity(self._next_continuity_record(closure=state))
                        self._managed_closures[state.operation_id] = state
                        self._managed_closing_muxes[state.operation_id] = pending
                        self._cleanup_debt.update(pending.sessions)
                        members = tuple(mux.members)
                        attachments = mux.take_attachments()
                        mux.closed = True
                        mux.members.clear()
                        self._mux_by_id.pop(mux.mux_space_id)
                        self._mux_by_name.pop(mux.name)
                        for session in pending.sessions:
                            self._sessions.pop(session.identity.session_id, None)
                        for attachment in attachments:
                            self._attachments.pop(attachment.attachment_id, None)
                        self._settle_attachments(attachments, members)
            # Native permission must be fully released before cleanup starts.
            if previous is not None and previous.phase is ManagedMuxClosePhaseV1.CLOSED:
                if release_cancellations:
                    raise release_cancellations[0]
                return previous
            pending = self._managed_closing_muxes[request.operation_id]
            task = self._start_managed_close(pending)
        if cancellation is not None:
            raise cancellation
        if release_cancellations:
            raise release_cancellations[0]
        await asyncio.shield(task)
        return self._managed_closures[request.operation_id]

    def _start_managed_close(self, pending: _PendingMuxClose) -> asyncio.Task[None]:
        task = pending.task
        if task is None or (task.done() and (task.cancelled() or task.exception() is not None)):
            task = _start_continuity_io(lambda: self._settle_managed_close(pending))
            pending.task = task
            task.add_done_callback(_observe_managed_close)
        return task

    async def _settle_managed_close(self, pending: _PendingMuxClose) -> None:
        await self._close_sessions(pending.sessions)
        async with self._state_lock:
            if self._closed or self._managed_uncertain or self._managed_admission is not None:
                raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
            request = pending.request
            async with self._managed_close_permission(request, ManagedMuxCloseUseV1.SETTLE) as (previous, _origin):
                if (previous is None or previous.phase is not ManagedMuxClosePhaseV1.CLEANUP_PENDING
                        or self._managed_closing_muxes.get(request.operation_id) is not pending):
                    raise _error(AppErrorCodeV1.REVISION_CONFLICT)
                state = replace(previous, phase=ManagedMuxClosePhaseV1.CLOSED)
                cancellation = await self._commit_continuity(self._next_continuity_record(closure=state))
                self._managed_closures[state.operation_id] = state
                self._managed_closing_muxes.pop(state.operation_id)
                if cancellation is not None:
                    raise cancellation

    async def _drain_managed_closes(self) -> None:
        deadline = asyncio.get_running_loop().time() + self._close_timeout_seconds
        # Join before retrying or releasing any original admission. No Session
        # owner is handed to generic service shutdown while this task can use it.
        for retry in (False, True):
            async with self._state_lock:
                if self._managed_uncertain:
                    raise _error(AppErrorCodeV1.CLEANUP_INCOMPLETE)
                if retry:
                    await self._release_managed_admission()
                    for pending in self._managed_closing_muxes.values():
                        if asyncio.get_running_loop().time() >= deadline:
                            raise _error(AppErrorCodeV1.CLEANUP_INCOMPLETE)
                        self._start_managed_close(pending)
                tasks = {item.task for item in self._managed_closing_muxes.values() if item.task is not None}
            if tasks:
                _done, unsettled = await asyncio.wait(tasks, timeout=max(0.0, deadline - asyncio.get_running_loop().time()))
                if unsettled:
                    raise _error(AppErrorCodeV1.CLEANUP_INCOMPLETE)
        if self._managed_closing_muxes or self._managed_uncertain:
            raise _error(AppErrorCodeV1.CLEANUP_INCOMPLETE)

    async def create_mux(self, request: MuxCreateV1) -> MuxSpaceV1:
        self._require_legacy_mux_mutation()
        if type(request) is not MuxCreateV1:
            raise _error(AppErrorCodeV1.INVALID_REQUEST)
        async with self._state_lock:
            self._require_open()
            if request.name in self._mux_by_name:
                raise _error(AppErrorCodeV1.ALREADY_EXISTS)
            if len(self._mux_by_id) >= MAX_MUX_SPACES:
                raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
            mux_space_id = self._new_id()
            if mux_space_id in self._mux_by_id:
                raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
            mux = _MuxOwner(mux_space_id, request.name)
            cancellation = await self._commit_continuity(
                self._next_continuity_record(add_mux=mux)
            )
            self._mux_by_id[mux_space_id] = mux
            self._mux_by_name[request.name] = mux
            projection = mux.projection()
        if cancellation is not None:
            raise cancellation
        return projection

    async def list_muxes(self, request: MuxListV1 = MuxListV1()) -> MuxListResultV1:
        async with self._state_lock:
            self._require_open()
            muxes = tuple(sorted(self._mux_by_id.values(), key=lambda item: item.name))
        if request.query is not None:
            # Only current members of this client's directory can contribute hits.
            remaining = set(request.session_ids)
            matches = []
            complete = True
            for mux in muxes:
                async with mux.lock:
                    if mux.closed:
                        continue
                    for member in mux.members:
                        session_id = member.session.identity.session_id
                        if session_id not in remaining:
                            continue
                        remaining.remove(session_id)
                        hit = member.session.matches_text(request.query)
                        if hit:
                            matches.append(session_id)
                        if hit is None:
                            complete = False
                if not remaining:
                    break
                await asyncio.sleep(0)
            return MuxListResultV1((), tuple(matches), complete and not remaining)
        projections: list[MuxSpaceV1] = []
        for mux in muxes:
            async with mux.lock:
                if not mux.closed:
                    projections.append(mux.projection())
        return MuxListResultV1(tuple(projections))

    async def read_mux(self, request: MuxReadV1) -> MuxSpaceV1:
        self._require_request(request, MuxReadV1)
        mux = await self._resolve_mux(request.selector)
        async with mux.lock:
            self._require_mux_open(mux)
            return mux.projection()

    async def attach_mux(self, request: MuxAttachV1) -> MuxAttachmentV1:
        self._require_request(request, MuxAttachV1)
        mux = await self._resolve_mux(request.selector)
        attachment = _Attachment(
            attachment_id=self._new_id(),
            mux_space_id=mux.mux_space_id,
            controller_generation=1,
            mailbox_capacity=request.mailbox_capacity,
        )
        members: tuple[_Member, ...] = ()
        registered = False
        try:
            async with self._state_lock:
                self._require_open()
                async with mux.lock:
                    self._require_mux_open(mux)
                    if attachment.attachment_id in self._attachments:
                        raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
                    mux.next_generation += 1
                    attachment.controller_generation = mux.next_generation
                    revision = mux.revision
                    members = tuple(mux.members)
                    mux.attachments[attachment.attachment_id] = attachment
                    self._attachments[attachment.attachment_id] = (mux, attachment)
                    registered = True
                    for member in members:
                        member.session.add_attachment(attachment, member.member_id)
            snapshots = tuple(
                await asyncio.gather(*(member.session.snapshot() for member in members))
            )
            async with mux.lock:
                if (
                    mux.closed
                    or mux.revision != revision
                    or mux.attachments.get(attachment.attachment_id) is not attachment
                ):
                    raise _error(AppErrorCodeV1.REVISION_CONFLICT)
                projection = mux.projection()
                attachment.activate(snapshots)
            return MuxAttachmentV1(
                attachment_id=attachment.attachment_id,
                mux_space=projection,
                controller_generation=attachment.controller_generation,
                sessions=tuple(
                    AttachedSessionV1(member, snapshot)
                    for member, snapshot in zip(
                        projection.members, snapshots, strict=True
                    )
                ),
            )
        except BaseException:
            if registered:
                await self._complete_cleanup(
                    self._discard_attachment(mux, attachment, members)
                )
            raise

    async def detach_mux(self, request: MuxDetachV1) -> AckV1:
        self._require_request(request, MuxDetachV1)
        async with self._state_lock:
            self._require_open()
            pair = self._attachments.get(request.attachment_id)
            if pair is None:
                raise _error(AppErrorCodeV1.STALE_ATTACHMENT)
            mux, attachment = pair
            if attachment.controller_generation != request.controller_generation:
                raise _error(AppErrorCodeV1.STALE_ATTACHMENT)
            async with mux.lock:
                mux.attachments.pop(attachment.attachment_id, None)
                self._attachments.pop(attachment.attachment_id, None)
                self._settle_attachments((attachment,), tuple(mux.members))
        return AckV1()

    async def close_mux(self, request: MuxCloseV1) -> AckV1:
        self._require_legacy_mux_mutation()
        self._require_request(request, MuxCloseV1)
        mux = await self._resolve_mux(request.selector)
        async with self._state_lock:
            self._require_open()
            async with mux.lock:
                if mux.closed:
                    return AckV1()
                cancellation = await self._commit_continuity(
                    self._next_continuity_record(remove_mux=mux)
                )
                mux.closed = True
                attachments = mux.take_attachments()
                members = tuple(mux.members)
                mux.members.clear()
                mux.revision += 1
                self._mux_by_id.pop(mux.mux_space_id, None)
                self._mux_by_name.pop(mux.name, None)
                for attachment in attachments:
                    self._attachments.pop(attachment.attachment_id, None)
                self._settle_attachments(attachments, members)
        await self._close_sessions(tuple(member.session for member in members))
        if cancellation is not None:
            raise cancellation
        return AckV1()

    async def open_member(self, request: MuxMemberOpenV1) -> MuxSpaceV1:
        if self._workspaces is None:
            return await self._open_member(request)
        self._require_request(request, MuxMemberOpenV1)
        fingerprint = request.session.scope_fingerprint
        async with self._workspace_lock:
            self._workspace_pending[fingerprint] = self._workspace_pending.get(fingerprint, 0) + 1
        try:
            return await self._open_member(request)
        finally:
            pending = self._workspace_pending[fingerprint] - 1
            if pending:
                self._workspace_pending[fingerprint] = pending
            else:
                del self._workspace_pending[fingerprint]

    async def _open_member(self, request: MuxMemberOpenV1) -> MuxSpaceV1:
        self._require_request(request, MuxMemberOpenV1)
        if request.session.product_id != self.product_id:
            raise _error(AppErrorCodeV1.PRODUCT_MISMATCH)
        mux = await self._resolve_mux(request.selector)
        try:
            choice = request.session.composition_set
            if choice is not None and (
                not isinstance(self._resolver, HostedCompositionSelectionPort)
                or self._resolver.admits_composition(choice) is not True
            ):
                raise _error(AppErrorCodeV1.SESSION_UNAVAILABLE)
            port = await self._resolver.open_session(request.session)
        except asyncio.CancelledError:
            raise
        except HostedSessionResolutionErrorV1 as error:
            code = (
                AppErrorCodeV1.NOT_FOUND
                if type(error) is HostedSessionResolutionErrorV1
                and error.reason is HostedSessionResolutionFailureV1.MISSING
                else AppErrorCodeV1.SESSION_UNAVAILABLE
            )
            raise _error(code) from None
        except BaseException:
            raise _error(AppErrorCodeV1.SESSION_UNAVAILABLE) from None
        try:
            session = _SessionOwner(port)
            if self._client_scopes is not None:
                session.event_handler = self._client_scopes._interactions.on_event
        except BaseException:
            close = getattr(port, "close", None)
            if inspect.iscoroutinefunction(close):
                try:
                    await asyncio.wait_for(
                        close(),
                        timeout=self._close_timeout_seconds,
                    )
                except BaseException:
                    raise _error(AppErrorCodeV1.CLEANUP_INCOMPLETE) from None
            raise
        if not self._identity_matches(request, session.identity):
            await self._complete_cleanup(self._close_sessions((session,)))
            raise _error(AppErrorCodeV1.PRODUCT_MISMATCH)
        published = False
        try:
            member = _Member(self._new_id(), request.session.title, session)
            async with self._state_lock:
                self._require_open()
                if session.identity.session_id in self._sessions or any(
                    item.identity.session_id == session.identity.session_id
                    for item in self._cleanup_debt
                ) or any(
                    member.session.session_id == session.identity.session_id
                    for pending in self._managed_closing_muxes.values() for member in pending.snapshot.members
                ):
                    raise _error(AppErrorCodeV1.ALREADY_EXISTS)
                async with mux.lock:
                    self._require_mux_open(mux)
                    if len(mux.members) >= MAX_MEMBERS:
                        raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
                    if any(item.member_id == member.member_id for item in mux.members):
                        raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
                    staged_members = (*mux.members, member)
                    cancellation = await self._commit_continuity(
                        self._next_continuity_record(
                            replace_mux=mux,
                            members=staged_members,
                            mux_revision=mux.revision + 1,
                        )
                    )
                    mux.members.append(member)
                    mux.revision += 1
                    attachments = mux.take_attachments()
                    self._sessions[session.identity.session_id] = session
                    for attachment in attachments:
                        self._attachments.pop(attachment.attachment_id, None)
                    self._settle_attachments(attachments, tuple(mux.members))
                    projection = mux.projection()
                    published = True
            if cancellation is not None:
                raise cancellation
            return projection
        except BaseException:
            if not published:
                await self._complete_cleanup(self._close_sessions((session,)))
            raise

    async def close_member(self, request: MuxMemberCloseV1) -> MuxSpaceV1:
        self._require_request(request, MuxMemberCloseV1)
        if not request.delete_history:
            return await self._close_member(request)
        owner = self._workspaces
        if not isinstance(owner, HostedSessionHistoryDeletionPort):
            raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        # Prevent an open from acquiring the selected transcript while it is
        # being closed and removed by its storage owner.
        async with self._workspace_lock:
            return await self._close_member(request, delete_history=owner.delete_session_history)

    async def _close_member(
        self, request: MuxMemberCloseV1, *,
        delete_history: Callable[[SessionIdentityV1], Awaitable[None]] | None = None,
    ) -> MuxSpaceV1:
        if self.continuity_enabled and not request.close_session:
            raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        mux = await self._resolve_mux(request.selector)
        async with self._state_lock:
            self._require_open()
            async with mux.lock:
                self._require_mux_open(mux)
                selected = next(
                    (
                        item
                        for item in mux.members
                        if item.member_id == request.member_id
                    ),
                    None,
                )
                if selected is None:
                    raise _error(AppErrorCodeV1.NOT_FOUND)
                if delete_history is not None and selected.session.identity.scope_fingerprint in self._workspace_pending:
                    raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
                prior_members = tuple(mux.members)
                staged_members = tuple(
                    item for item in mux.members if item is not selected
                )
                cancellation = await self._commit_continuity(
                    self._next_continuity_record(
                        replace_mux=mux,
                        members=staged_members,
                        mux_revision=mux.revision + 1,
                    )
                )
                mux.members.remove(selected)
                mux.revision += 1
                attachments = mux.take_attachments()
                for attachment in attachments:
                    self._attachments.pop(attachment.attachment_id, None)
                self._settle_attachments(attachments, prior_members)
                projection = mux.projection()
        if request.close_session:
            await self._close_sessions((selected.session,))
            if delete_history is not None:
                try:
                    await delete_history(selected.session.identity)
                except Exception:
                    raise _error(AppErrorCodeV1.CLEANUP_INCOMPLETE) from None
        elif self._execution_registry is not None and selected.session._execution is not None:
            await self._execution_registry.close_binding(selected.session._execution)
        if cancellation is not None:
            raise cancellation
        return projection

    async def snapshot_session(
        self,
        request: SessionSnapshotRequestV1,
    ) -> SessionSnapshotV1:
        self._require_request(request, SessionSnapshotRequestV1)
        session = await self._resolve_member_session(
            request.attachment_id,
            request.controller_generation,
            request.member_id,
        )
        return await session.snapshot()

    async def list_session_models(
        self, request: SessionSnapshotRequestV1,
    ) -> SessionModelsV1:
        self._require_request(request, SessionSnapshotRequestV1)
        session = await self._resolve_member_session(
            request.attachment_id, request.controller_generation, request.member_id
        )
        return await session.list_models()

    async def select_session_model(
        self, request: SessionModelSelectV1,
    ) -> SessionModelsV1:
        self._require_request(request, SessionModelSelectV1)
        session = await self._resolve_member_session(
            request.attachment_id, request.controller_generation, request.member_id
        )
        return await session.select_model(request.model_id, request.thinking_level)

    async def start_turn(self, request: TurnTextV1) -> AckV1:
        session = await self._resolve_text_session(request)
        if self._execution_registry is not None:
            try:
                binding = self._execution_binding(session)
            except ExecutionServiceErrorV1 as error:
                if error.code is not ExecutionErrorCodeV1.UNSUPPORTED:
                    raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE) from None
            else:
                await self._execution_registry.start_legacy(binding, request.text)
                return AckV1()
        await session.start_turn(request.text)
        return AckV1()

    async def steer_turn(self, request: TurnTextV1) -> AckV1:
        session = await self._resolve_text_session(request)
        session.steer_turn(request.text, request.observed_cursor)
        return AckV1()

    async def follow_up_turn(self, request: TurnTextV1) -> AckV1:
        session = await self._resolve_text_session(request)
        session.follow_up_turn(request.text)
        return AckV1()

    async def interrupt_turn(self, request: TurnInterruptV1) -> AckV1:
        self._require_request(request, TurnInterruptV1)
        self._require_legacy_input()
        session = await self._resolve_member_session(
            request.attachment_id,
            request.controller_generation,
            request.member_id,
        )
        session.interrupt_turn()
        return AckV1()

    async def respond_interaction(self, request: InteractionRespondV1) -> AckV1:
        self._require_request(request, InteractionRespondV1)
        session = await self._resolve_member_session(
            request.attachment_id,
            request.controller_generation,
            request.member_id,
        )
        await session.respond_interaction(request.interaction_id, request.outcome)
        return AckV1()

    async def read_events(
        self,
        *,
        attachment_id: str,
        controller_generation: int,
        limit: int = 64,
    ) -> tuple[AttachmentEventV1, ...]:
        if type(limit) is not int or not 1 <= limit <= 1024:
            raise _error(AppErrorCodeV1.INVALID_REQUEST)
        try:
            MuxDetachV1(attachment_id, controller_generation)
        except (TypeError, ValueError):
            raise _error(AppErrorCodeV1.INVALID_REQUEST) from None
        _mux, attachment = await self._resolve_attachment(
            attachment_id,
            controller_generation,
        )
        return attachment.read(limit=limit)

    async def close(self) -> None:
        scope_failure = False
        managed_failure = False
        managed_cancellation: asyncio.CancelledError | None = None
        if self._execution_registry is not None:
            self._execution_registry.fence()
        if self._discovery is not None:
            self._discovery.fence()
        if self._managed_mux is not None and self._managed_mux.closing is not None:
            self._managed_shutdown = True
            if self._client_scopes is not None:
                self._client_scopes.fence()
            await self._drain_managed_closes()
        if self._client_scopes is not None:
            try:
                await self._client_scopes.close()
            except AppServiceError:
                scope_failure = True
        async with self._state_lock:
            try:
                managed_cancellation = await self._release_managed_admission()
            except AppServiceError:
                managed_failure = True
            if self._closed:
                muxes: tuple[_MuxOwner, ...] = ()
                attachments: tuple[_Attachment, ...] = ()
                sessions = tuple(self._cleanup_debt)
            else:
                self._closed = True
                muxes = tuple(self._mux_by_id.values())
                sessions = tuple(dict.fromkeys((*self._sessions.values(), *self._cleanup_debt)))
                self._cleanup_debt.update(sessions)
                attachments = tuple(item[1] for item in self._attachments.values())
                self._mux_by_id.clear()
                self._mux_by_name.clear()
                self._sessions.clear()
                self._attachments.clear()
        for attachment in attachments:
            attachment.settle()
        for mux in muxes:
            async with mux.lock:
                mux.closed = True
                mux.attachments.clear()
                mux.members.clear()
                mux.revision += 1
        if self._discovery is not None:
            await self._discovery.close()
        await self._close_sessions(sessions)
        if scope_failure or managed_failure:
            raise _error(AppErrorCodeV1.CLEANUP_INCOMPLETE)
        if managed_cancellation is not None:
            raise managed_cancellation

    async def _resolve_mux(self, selector: MuxSelectorV1) -> _MuxOwner:
        async with self._state_lock:
            self._require_open()
            mux = (
                self._mux_by_id.get(selector.mux_space_id)
                if selector.mux_space_id is not None
                else self._mux_by_name.get(cast(str, selector.name))
            )
        if mux is None:
            raise _error(AppErrorCodeV1.NOT_FOUND)
        return mux

    async def _resolve_attachment(
        self,
        attachment_id: str,
        controller_generation: int,
    ) -> tuple[_MuxOwner, _Attachment]:
        async with self._state_lock:
            self._require_open()
            pair = self._attachments.get(attachment_id)
        if pair is None:
            raise _error(AppErrorCodeV1.STALE_ATTACHMENT)
        mux, attachment = pair
        if (
            attachment.controller_generation != controller_generation
            or not attachment.active
        ):
            code = (
                AppErrorCodeV1.ATTACHMENT_LAGGED
                if attachment.lagged and not attachment.settled
                else AppErrorCodeV1.STALE_ATTACHMENT
            )
            raise _error(code)
        return mux, attachment

    async def _resolve_member_session(
        self,
        attachment_id: str,
        controller_generation: int,
        member_id: str,
    ) -> _SessionOwner:
        async with self._state_lock:
            self._require_open()
            pair = self._attachments.get(attachment_id)
            if pair is None:
                raise _error(AppErrorCodeV1.STALE_ATTACHMENT)
            mux, attachment = pair
            if (
                attachment.controller_generation != controller_generation
                or not attachment.active
            ):
                raise _error(AppErrorCodeV1.STALE_ATTACHMENT)
            async with mux.lock:
                if (
                    not attachment.active
                    or attachment.controller_generation != mux.next_generation
                ):
                    raise _error(AppErrorCodeV1.STALE_ATTACHMENT)
                selected = next(
                    (member for member in mux.members if member.member_id == member_id),
                    None,
                )
        if selected is None:
            raise _error(AppErrorCodeV1.NOT_FOUND)
        return selected.session

    async def _resolve_text_session(self, request: TurnTextV1) -> _SessionOwner:
        self._require_request(request, TurnTextV1)
        self._require_legacy_input()
        return await self._resolve_member_session(
            request.attachment_id, request.controller_generation, request.member_id,
        )

    async def _discard_attachment(
        self,
        mux: _MuxOwner,
        attachment: _Attachment,
        members: tuple[_Member, ...],
    ) -> None:
        async with self._state_lock:
            async with mux.lock:
                mux.attachments.pop(attachment.attachment_id, None)
                self._attachments.pop(attachment.attachment_id, None)
                self._settle_attachments((attachment,), members)

    @staticmethod
    def _settle_attachments(
        attachments: tuple[_Attachment, ...],
        members: tuple[_Member, ...],
    ) -> None:
        for attachment in attachments:
            for member in members:
                member.session.remove_attachment(attachment)
            attachment.settle()

    @staticmethod
    async def _complete_cleanup(operation: Awaitable[None]) -> None:
        task: asyncio.Future[None] = asyncio.ensure_future(operation)
        try:
            await asyncio.shield(task)
        except asyncio.CancelledError:
            if not task.done():
                with suppress(BaseException):
                    await asyncio.shield(task)
            raise

    async def _close_sessions(self, sessions: tuple[_SessionOwner, ...]) -> None:
        if not sessions:
            return
        async with self._state_lock:
            for session in sessions:
                if self._sessions.get(session.identity.session_id) is session:
                    self._sessions.pop(session.identity.session_id)
                self._cleanup_debt.add(session)
        results = await asyncio.gather(
            *(
                asyncio.wait_for(
                    session.close(),
                    timeout=self._close_timeout_seconds,
                )
                for session in sessions
            ),
            return_exceptions=True,
        )
        completed = tuple(
            session
            for session, result in zip(sessions, results, strict=True)
            if not isinstance(result, BaseException)
        )
        if completed:
            async with self._state_lock:
                self._cleanup_debt.difference_update(completed)
        if any(isinstance(result, BaseException) for result in results):
            raise _error(AppErrorCodeV1.CLEANUP_INCOMPLETE)

    def _next_continuity_record(
        self,
        *,
        add_mux: _MuxOwner | None = None,
        remove_mux: _MuxOwner | None = None,
        replace_mux: _MuxOwner | None = None,
        members: tuple[_Member, ...] | None = None,
        mux_revision: int | None = None,
        creation: ManagedMuxCreatedV1 | None = None,
        closure: ManagedMuxCloseStateV1 | None = None,
    ) -> ApplicationContinuityRecordV1 | None:
        if self._continuity_lease is None:
            return None
        retained: list[MuxSpaceContinuityV1] = []
        for mux in self._mux_by_id.values():
            if mux is remove_mux:
                continue
            if mux is replace_mux:
                if members is None or mux_revision is None:
                    raise RuntimeError("incomplete continuity MuxSpace replacement")
                retained.append(
                    self._continuity_mux(
                        mux,
                        members=members,
                        revision=mux_revision,
                    )
                )
            else:
                retained.append(self._continuity_mux(mux))
        if add_mux is not None:
            retained.append(self._continuity_mux(add_mux))
        retained.extend(
            item.snapshot for operation, item in self._managed_closing_muxes.items()
            if closure is None or closure.operation_id != operation
            or closure.phase is not ManagedMuxClosePhaseV1.CLOSED
        )
        retained.sort(key=lambda item: (item.name, item.mux_space_id))
        application_id = self._continuity_application_id
        if application_id is None:
            raise RuntimeError("continuity application identity is unavailable")
        revision = (
            1 if self._continuity_revision is None else self._continuity_revision + 1
        )
        return ApplicationContinuityRecordV1(
            application_id=application_id,
            product_id=self.product_id,
            record_revision=revision,
            mux_spaces=tuple(retained),
            contract_version=(APPLICATION_CONTINUITY_VERSION if self._managed_mux is None
                              else MANAGED_CONTINUITY_VERSION if self._managed_mux.closing is None
                              else MANAGED_CLOSE_CONTINUITY_VERSION),
            managed_service_id=(None if self._managed_mux is None
                                else self._managed_mux.service_id),
            managed_creations=(
                *self._managed_creations.values(),
                *((creation,) if creation is not None else ()),
            ),
            managed_closures=(
                *(item for operation, item in self._managed_closures.items()
                  if closure is None or operation != closure.operation_id),
                *((closure,) if closure is not None else ()),
            ),
        )

    @staticmethod
    def _continuity_mux(
        mux: _MuxOwner,
        *,
        members: tuple[_Member, ...] | None = None,
        revision: int | None = None,
    ) -> MuxSpaceContinuityV1:
        retained = tuple(mux.members) if members is None else members
        return MuxSpaceContinuityV1(
            mux_space_id=mux.mux_space_id,
            name=mux.name,
            revision=mux.revision if revision is None else revision,
            members=tuple(
                MuxMemberContinuityV1(
                    member_id=member.member_id,
                    title=member.title,
                    position=position,
                    session=member.session.identity,
                )
                for position, member in enumerate(retained, 1)
            ),
        )

    async def _commit_continuity(
        self,
        record: ApplicationContinuityRecordV1 | None,
    ) -> asyncio.CancelledError | None:
        if record is None:
            return None
        lease = self._continuity_lease
        if lease is None:
            raise RuntimeError("continuity record has no lease")
        if self._managed_mux is not None:
            try:
                encode_application_continuity_record(record)
            except ApplicationContinuityError:
                # Capacity rejection before any commit IO is not an unknown
                # write outcome. Existing service operations remain available.
                raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE) from None
        try:
            task = _start_continuity_io(lambda: lease.commit(
                expected_revision=self._continuity_revision, record=record,
            ))
            cancellation = await _join_continuity_commit(task)
        except BaseException:
            if self._managed_mux is not None:
                # A failed receipt can follow replace/fsync. Never retry a new
                # mutation against stale in-memory state or claim durability
                # from a read alone. Recovery uses the original stored record.
                self._managed_uncertain = True
            raise
        self._continuity_revision = record.record_revision
        return cancellation

    def _identity_matches(
        self,
        request: MuxMemberOpenV1,
        identity: SessionIdentityV1,
    ) -> bool:
        spec = request.session
        return (
            identity.product_id == spec.product_id == self.product_id
            and identity.continuity_id == spec.continuity_id
            and identity.scope is spec.scope
            and identity.scope_fingerprint == spec.scope_fingerprint
            and (spec.session_id is None or identity.session_id == spec.session_id)
        )

    def _new_id(self) -> str:
        try:
            value = self._id_factory()
        except BaseException:
            raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE) from None
        if not isinstance(value, str) or not value:
            raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        owner_epoch = self._continuity_owner_epoch
        if owner_epoch is not None:
            digest = sha256(f"{owner_epoch}\0{value}".encode()).hexdigest()
            return f"g13-{digest}"
        return value

    def _require_open(self) -> None:
        if self._closed or self._managed_shutdown:
            raise _error(AppErrorCodeV1.SERVICE_CLOSED)
        if self._managed_uncertain or self._managed_admission is not None:
            raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE)

    @staticmethod
    def _require_request(request: object, expected: type[object]) -> None:
        if type(request) is not expected:
            raise _error(AppErrorCodeV1.INVALID_REQUEST)

    @staticmethod
    def _require_mux_open(mux: _MuxOwner) -> None:
        if mux.closed:
            raise _error(AppErrorCodeV1.NOT_FOUND)


_ContinuityResult = TypeVar("_ContinuityResult")


def _start_continuity_io(operation: Callable[[], Awaitable[_ContinuityResult]]) -> asyncio.Task[_ContinuityResult]:
    """Publish before effects, including task-factory receipt failure.

    Same publication gate as scoped _OwnedAppOperations: the factory can run
    the wrapper eagerly, but it cannot enter the actual operation until the
    original Task has been returned to its joining owner.
    """
    published = asyncio.get_running_loop().create_future()

    async def invoke() -> _ContinuityResult:
        await published
        return await operation()

    invocation = invoke()
    try:
        task = asyncio.create_task(invocation)
    except BaseException:
        invocation.close()
        raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE) from None
    published.set_result(None)
    return task


async def _join_continuity_commit(
    task: asyncio.Task[None],
) -> asyncio.CancelledError | None:
    cancellation: asyncio.CancelledError | None = None
    caller = asyncio.current_task()
    while not task.done():
        try:
            await asyncio.shield(task)
        except asyncio.CancelledError as error:
            if caller is None or caller.cancelling() == 0:
                break
            cancellation = error
        except BaseException:
            break
    try:
        task.result()
    except asyncio.CancelledError:
        raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE) from None
    except ApplicationContinuityError as error:
        code = (
            AppErrorCodeV1.REVISION_CONFLICT
            if error.code is ApplicationContinuityErrorCodeV1.CONFLICT
            else AppErrorCodeV1.OPERATION_UNAVAILABLE
        )
        raise _error(code) from None
    except BaseException:
        raise _error(AppErrorCodeV1.OPERATION_UNAVAILABLE) from None
    return cancellation


__all__ = ["AppServiceV1"]
