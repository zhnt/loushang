"""Injected Product Session ports consumed by the G11 AppService."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from enum import Enum
from typing import Protocol, runtime_checkable

from loushang.appserver.protocol import (
    InteractionOutcomeV1,
    SessionEventV1,
    SessionIdentityV1,
    SessionModelsV1,
    SessionOpenSpecV1,
    SessionSnapshotV1,
    WorkspaceRequestV1,
    WorkspaceResultV1,
)

HostedSessionEventListenerV1 = Callable[
    [SessionEventV1], Awaitable[None] | None
]


class HostedSessionResolutionFailureV1(str, Enum):
    MISSING = "missing"
    UNAVAILABLE = "unavailable"


class HostedSessionResolutionErrorV1(RuntimeError):
    """Closed Product failure; missing requires a complete successful lookup."""

    def __init__(self, reason: HostedSessionResolutionFailureV1) -> None:
        if type(reason) is not HostedSessionResolutionFailureV1:
            raise TypeError("invalid Session resolution failure")
        self.reason = reason
        super().__init__(reason.value)


class HostedSessionPortV1(Protocol):
    """One independently owned, Product-adapted hosted Session."""

    @property
    def identity(self) -> SessionIdentityV1: ...

    async def snapshot(self) -> SessionSnapshotV1: ...

    def subscribe(
        self,
        listener: HostedSessionEventListenerV1,
    ) -> Callable[[], None]: ...

    async def start_turn(self, text: str) -> None: ...

    def steer_turn(self, text: str) -> None: ...

    def follow_up_turn(self, text: str) -> None: ...

    def interrupt_turn(self) -> bool: ...

    async def respond_interaction(
        self,
        interaction_id: str,
        outcome: InteractionOutcomeV1,
    ) -> bool: ...

    async def close(self) -> None: ...


@runtime_checkable
class HostedCompositionSelectionPort(Protocol):
    """Optional create-only admission by the configured Product owner."""

    def admits_composition(self, set_id: str) -> bool: ...


class HostedSessionResolverV1(Protocol):
    """Product-owned create/resume resolver returning one owned Session."""

    async def open_session(self, request: SessionOpenSpecV1) -> HostedSessionPortV1: ...


__all__ = [
    "HostedSessionEventListenerV1",
    "HostedSessionPortV1",
    "HostedSessionResolverV1",
    "HostedSessionResolutionFailureV1",
    "HostedSessionResolutionErrorV1",
]


class HostedWorkspacePort(Protocol):
    async def workspace(self, request: WorkspaceRequestV1) -> WorkspaceResultV1: ...


@runtime_checkable
class HostedWorkspaceModelsPort(Protocol):
    async def workspace_models(self, path: str | None, model_id: str | None = None, *, workspace_id: str | None = None) -> SessionModelsV1: ...


@runtime_checkable
class HostedSessionHistoryDeletionPort(Protocol):
    async def delete_session_history(self, identity: SessionIdentityV1) -> None: ...


@runtime_checkable
class HostedWorkspaceHistoryDeletionPort(Protocol):
    async def workspace_deletion_scopes(self, workspace_id: str) -> frozenset[str]: ...
