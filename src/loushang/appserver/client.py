"""Shared service-operation ports with legacy client-type compatibility."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from .protocol import (
    AckV1,
    AppErrorCodeV1,
    AppServiceError,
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
    MuxSpaceV1,
    SessionListResultV1,
    SessionListV1,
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


class AppConnectionClosedError(AppServiceError):
    """The local client connection is unusable; not a remote close ACK."""

    def __init__(self) -> None:
        super().__init__(AppErrorCodeV1.SERVICE_CLOSED)


class AppClientV1(Protocol):
    """Legacy type identity for the canonical AppServicePortV1 contract."""

    async def workspace(self, request: WorkspaceRequestV1) -> WorkspaceResultV1: ...

    async def create_mux(self, request: MuxCreateV1) -> MuxSpaceV1: ...

    async def list_muxes(self, request: MuxListV1 = MuxListV1()) -> MuxListResultV1: ...

    async def read_mux(self, request: MuxReadV1) -> MuxSpaceV1: ...

    async def attach_mux(self, request: MuxAttachV1) -> MuxAttachmentV1: ...

    async def detach_mux(self, request: MuxDetachV1) -> AckV1: ...

    async def close_mux(self, request: MuxCloseV1) -> AckV1: ...

    async def open_member(self, request: MuxMemberOpenV1) -> MuxSpaceV1: ...

    async def close_member(self, request: MuxMemberCloseV1) -> MuxSpaceV1: ...

    async def snapshot_session(
        self, request: SessionSnapshotRequestV1
    ) -> SessionSnapshotV1: ...

    async def list_session_models(self, request: SessionSnapshotRequestV1) -> SessionModelsV1: ...

    async def select_session_model(self, request: SessionModelSelectV1) -> SessionModelsV1: ...

    async def start_turn(self, request: TurnTextV1) -> AckV1: ...

    async def steer_turn(self, request: TurnTextV1) -> AckV1: ...

    async def follow_up_turn(self, request: TurnTextV1) -> AckV1: ...

    async def interrupt_turn(self, request: TurnInterruptV1) -> AckV1: ...

    async def respond_interaction(self, request: InteractionRespondV1) -> AckV1: ...

    async def read_events(
        self,
        *,
        attachment_id: str,
        controller_generation: int,
        limit: int = 64,
    ) -> tuple[AttachmentEventV1, ...]: ...


@runtime_checkable
class WorkspaceModelsPortV1(Protocol):
    """Read-only model choices supplied by a managed Workspace owner."""

    async def workspace_models(self, request: WorkspaceModelsRequestV1) -> SessionModelsV1: ...


class SessionDiscoveryClientV1(Protocol):
    """Optional borrowed capability, supplied only after explicit admission."""

    async def list_sessions(self, request: SessionListV1) -> SessionListResultV1: ...


AppServicePortV1 = AppClientV1
SessionDiscoveryPortV1 = SessionDiscoveryClientV1

__all__ = ["AppClientV1", "AppConnectionClosedError", "SessionDiscoveryClientV1", "AppServicePortV1", "SessionDiscoveryPortV1"]
