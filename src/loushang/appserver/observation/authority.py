"""In-process ports for a single approved control scope. Never serialized."""

from collections.abc import Callable
from typing import Protocol

from ..handoff.authority import Handoff
from . import MuxObservationV1


class RecipientV1(MuxObservationV1, Protocol):
    def renew(self, registration: bytes) -> None: ...


class ShareV1(Protocol):
    def bind(self, identity: object, pid: int, registration: bytes) -> RecipientV1: ...
    def approve(self, challenge: bytes) -> None: ...
    def renew(self, registration: bytes) -> None: ...
    def close(self) -> None: ...


class SharingV1(Protocol):
    @property
    def handoff(self) -> Handoff: ...

    def propose(
        self, attachment_id: str, generation: int, pid: int,
        sender: bytes, recipient: bytes, challenge: bytes, revoked: Callable[[], None],
    ) -> ShareV1: ...


Binding = Callable[[object], SharingV1]
