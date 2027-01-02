"""Exhaustive typed dispatch onto an injected application service port."""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol, cast, runtime_checkable

from .client import AppServicePortV1, SessionDiscoveryPortV1, WorkspaceModelsPortV1
from .protocol import (
    AppErrorCodeV1,
    AppOperationV1,
    AppRequestV1,
    AppResultPayloadV1,
    AppServiceError,
    AttachmentEventsV1,
    AttachmentEventV1,
    AttachmentReadEventsV1,
    InteractionRespondV1,
    MuxAttachV1,
    MuxCloseV1,
    MuxCreateV1,
    MuxDetachV1,
    MuxListV1,
    MuxMemberCloseV1,
    MuxMemberOpenV1,
    MuxReadV1,
    SessionEventKindV1,
    SessionListV1,
    SessionModelSelectV1,
    SessionSnapshotRequestV1,
    TurnInterruptV1,
    TurnTextV1,
    WorkspaceModelsRequestV1,
    WorkspaceRequestV1,
)


@runtime_checkable
class _EventFramePort(Protocol):
    """Optional scoped read. Legacy service ports only need single-event reads."""

    async def read_event_frame(
        self, request: AttachmentReadEventsV1, can_batch: Callable[[AttachmentEventV1], bool],
    ) -> tuple[AttachmentEventV1, ...]: ...


def _can_batch(item: AttachmentEventV1) -> bool:
    # V1: 64 * (1024 * 6 escaped bytes + 4 * 512 ID bytes + 512 metadata)
    # + 2048 envelope bytes fits MAX_MESSAGE_BYTES. Keep bad UTF-8 isolated.
    event = item.event
    if (
        event.kind is not SessionEventKindV1.ASSISTANT_DELTA
        or event.text is None or len(event.text) > 1024 or event.cursor.bit_length() > 63
    ):
        return False
    try:
        event.text.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


async def dispatch_request(
    client: AppServicePortV1, request: AppRequestV1,
    *, discovery: SessionDiscoveryPortV1 | None = None,
) -> AppResultPayloadV1:
    service_port = client
    value = request.payload
    match request.operation:
        case AppOperationV1.WORKSPACE:
            return await service_port.workspace(cast(WorkspaceRequestV1, value))
        case AppOperationV1.WORKSPACE_MODELS:
            if not isinstance(service_port, WorkspaceModelsPortV1):
                raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
            return await service_port.workspace_models(cast(WorkspaceModelsRequestV1, value))
        case AppOperationV1.MUX_CREATE:
            return await service_port.create_mux(cast(MuxCreateV1, value))
        case AppOperationV1.MUX_LIST:
            listing = cast(MuxListV1, value)
            if listing.query is not None:
                return await service_port.list_muxes(listing)
            return await service_port.list_muxes()
        case AppOperationV1.SESSIONS_LIST:
            if discovery is None:
                raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
            return await discovery.list_sessions(cast(SessionListV1, value))
        case AppOperationV1.MUX_READ:
            return await service_port.read_mux(cast(MuxReadV1, value))
        case AppOperationV1.MUX_ATTACH:
            return await service_port.attach_mux(cast(MuxAttachV1, value))
        case AppOperationV1.MUX_DETACH:
            return await service_port.detach_mux(cast(MuxDetachV1, value))
        case AppOperationV1.MUX_CLOSE:
            return await service_port.close_mux(cast(MuxCloseV1, value))
        case AppOperationV1.MEMBER_OPEN:
            return await service_port.open_member(cast(MuxMemberOpenV1, value))
        case AppOperationV1.MEMBER_CLOSE:
            return await service_port.close_member(cast(MuxMemberCloseV1, value))
        case AppOperationV1.SESSION_SNAPSHOT:
            return await service_port.snapshot_session(cast(SessionSnapshotRequestV1, value))
        case AppOperationV1.SESSION_MODELS:
            return await service_port.list_session_models(cast(SessionSnapshotRequestV1, value))
        case AppOperationV1.SESSION_MODEL_SELECT:
            return await service_port.select_session_model(cast(SessionModelSelectV1, value))
        case AppOperationV1.TURN_START:
            return await service_port.start_turn(cast(TurnTextV1, value))
        case AppOperationV1.TURN_STEER:
            return await service_port.steer_turn(cast(TurnTextV1, value))
        case AppOperationV1.TURN_FOLLOW_UP:
            return await service_port.follow_up_turn(cast(TurnTextV1, value))
        case AppOperationV1.TURN_INTERRUPT:
            return await service_port.interrupt_turn(cast(TurnInterruptV1, value))
        case AppOperationV1.INTERACTION_RESPOND:
            return await service_port.respond_interaction(cast(InteractionRespondV1, value))
        case AppOperationV1.ATTACHMENT_READ_EVENTS:
            poll = cast(AttachmentReadEventsV1, value)
            if poll.limit > 1 and isinstance(service_port, _EventFramePort):
                return AttachmentEventsV1(await service_port.read_event_frame(poll, _can_batch))
            return AttachmentEventsV1(
                await service_port.read_events(
                    attachment_id=poll.attachment_id,
                    controller_generation=poll.controller_generation,
                    limit=1,
                )
            )
    raise AssertionError("unhandled app operation")
