"""Only the foreground operations needed by one PPT request."""

from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from typing import Protocol

from loushang.appserver.protocol import (
    AckV1,
    MuxAttachmentV1,
    MuxAttachV1,
    MuxCloseV1,
    MuxCreateV1,
    MuxDetachV1,
    MuxMemberOpenV1,
    MuxSpaceV1,
    SessionIdentityV1,
    SessionSnapshotRequestV1,
    SessionSnapshotV1,
    TurnInterruptV1,
    TurnTextV1,
)


class CodingClient(Protocol):
    async def create_mux(self, request: MuxCreateV1) -> MuxSpaceV1: ...
    async def close_mux(self, request: MuxCloseV1) -> AckV1: ...
    async def open_member(self, request: MuxMemberOpenV1) -> MuxSpaceV1: ...
    async def attach_mux(self, request: MuxAttachV1) -> MuxAttachmentV1: ...
    async def detach_mux(self, request: MuxDetachV1) -> AckV1: ...
    async def snapshot_session(
        self, request: SessionSnapshotRequestV1
    ) -> SessionSnapshotV1: ...
    async def start_turn(self, request: TurnTextV1) -> AckV1: ...
    async def interrupt_turn(self, request: TurnInterruptV1) -> AckV1: ...


@dataclass(frozen=True, slots=True)
class CodingScope:
    """Borrowed from a dedicated host. The owner must close even on partial failure."""

    client: CodingClient
    fingerprint: str
    admit: Callable[[SessionIdentityV1, str], bool]
    confirm: Callable[[SessionIdentityV1, str, str], bool]


OpenCoding = Callable[[], AbstractAsyncContextManager[CodingScope]]
