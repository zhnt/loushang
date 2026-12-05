"""Explicit adaptation from legacy RPC handlers to JSONL command routes."""

from __future__ import annotations

import inspect
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any, Generic, Protocol, TypeVar

from loushang.harness.host.jsonl_command_host import JsonlCommand
from loushang.harness.host.jsonl_command_router import JsonlCommandRoute
from loushang.harness.workspace.paths import OpenWorkspaceQuery, WorkspaceOperationGuard

LegacyRpcHandler = Callable[[str | None, dict[str, Any]], object]


def legacy_rpc_routes(
    bindings: Iterable[tuple[str, LegacyRpcHandler]],
) -> tuple[JsonlCommandRoute, ...]:
    """Bind an explicit command/handler table without name-based lookup."""

    return tuple(
        _legacy_rpc_route(command_type, handler)
        for command_type, handler in bindings
    )


def _legacy_rpc_route(
    command_type: str,
    handler: LegacyRpcHandler,
) -> JsonlCommandRoute:
    async def route(command: JsonlCommand) -> None:
        result = handler(command.command_id, dict(command.payload))
        if inspect.isawaitable(result):
            await result

    return JsonlCommandRoute(command_type=command_type, handler=route)


class _WorkspacePin(Protocol):
    @property
    def workspace(self) -> Path: ...

    @property
    def workspace_identity(self) -> tuple[int, int]: ...


class _WorkspaceClient(Protocol):
    @property
    def workspace(self) -> Path: ...

    def assert_workspace_current(self) -> None: ...


class _SessionWorkspaceWitness(Protocol):
    @property
    def workspace(self) -> Path: ...

    def assert_current(self) -> None: ...


class _PinnedWorkspaceClient(_WorkspaceClient, _WorkspacePin, Protocol):
    pass


class _LocalCommandClient(Protocol):
    @property
    def local(self) -> _WorkspacePin: ...


_QueryT = TypeVar("_QueryT", covariant=True)


_WorkspaceClientT = TypeVar("_WorkspaceClientT", bound=_WorkspaceClient)
_PinnedClientT = TypeVar("_PinnedClientT", bound=_PinnedWorkspaceClient)
_CommandClientT = TypeVar("_CommandClientT", bound=_LocalCommandClient)
_DesiredClientT = TypeVar("_DesiredClientT", bound=_LocalCommandClient)
_RepairClientT = TypeVar("_RepairClientT", bound=_LocalCommandClient)
_PreviewQueryT = TypeVar("_PreviewQueryT")
_ExplanationQueryT = TypeVar("_ExplanationQueryT")


class RpcWorkspaceScope(Generic[_WorkspaceClientT]):
    """Pin a client to the workspace admitted by the current Session."""

    def __init__(self, *, unavailable: Callable[[], Exception]) -> None:
        self._unavailable = unavailable
        self._binding: tuple[_WorkspaceClientT, Callable[[], None]] | None = None

    def clear(self) -> None:
        self._binding = None

    def bind_session(
        self,
        session: object,
        *,
        read_witness: Callable[[object], _SessionWorkspaceWitness | None],
        open_client: Callable[[Path], _WorkspaceClientT],
    ) -> None:
        """Release the old pin before admitting the newly selected Session."""
        self.clear()
        witness = read_witness(session)
        if witness is None:
            return
        manager = getattr(session, "session_manager", None)
        get_cwd = getattr(manager, "get_cwd", None)
        if callable(get_cwd):
            self.bind(
                witness.workspace, get_cwd=get_cwd,
                require_current=witness.assert_current, open_client=open_client,
            )

    def bind(
        self,
        workspace: Path,
        *,
        get_cwd: Callable[[], object],
        require_current: Callable[[], None],
        open_client: Callable[[Path], _WorkspaceClientT],
    ) -> None:
        self.clear()
        try:
            require_current()
            current = get_cwd()
            if not isinstance(current, str | Path):
                return
            if Path(current).expanduser().resolve(strict=True) != workspace:
                return
            client = open_client(workspace)
            require_current()
            self._binding = client, require_current
        except (OSError, RuntimeError, TypeError, ValueError):
            return

    def client_for(self, cwd: str) -> _WorkspaceClientT:
        binding = self._binding
        if binding is None or not isinstance(cwd, str) or not cwd:
            raise self._unavailable()
        client, require_current = binding
        self._require_current(require_current)
        with WorkspaceOperationGuard(client.assert_workspace_current):
            try:
                current = Path(cwd).expanduser().resolve(strict=True)
            except OSError as exc:
                raise self._unavailable() from exc
            if current != client.workspace:
                raise self._unavailable()
        self._require_current(require_current)
        return client

    def _require_current(self, check: Callable[[], None]) -> None:
        try:
            check()
        except (OSError, RuntimeError, ValueError) as exc:
            raise self._unavailable() from exc

    def command_for(
        self: RpcWorkspaceScope[_PinnedClientT],
        cwd: str,
        open_client: Callable[[Path], _CommandClientT],
    ) -> _CommandClientT:
        """Open a command client and verify that it pins the same workspace."""
        client = self.client_for(cwd)
        bound = open_client(client.workspace)
        client.assert_workspace_current()
        if (
            bound.local.workspace != client.workspace
            or bound.local.workspace_identity != client.workspace_identity
        ):
            raise self._unavailable()
        return bound

    def query_for(self, cwd: str, open_query: OpenWorkspaceQuery[_QueryT]) -> _QueryT:
        """Pass the original directory guard to a read-only query."""
        client = self.client_for(cwd)
        return open_query(client.workspace, workspace_guard=client.assert_workspace_current)


class RpcWorkspaceManagementScope(
    Generic[_PinnedClientT, _DesiredClientT, _RepairClientT, _PreviewQueryT, _ExplanationQueryT],
):
    """Bind every management route to one admitted Session workspace."""

    def __init__(
        self,
        *,
        witness_attribute: str,
        witness_type: type[_SessionWorkspaceWitness],
        unavailable: Callable[[], Exception],
        open_management: Callable[[Path], _PinnedClientT],
        open_desired: Callable[[Path], _DesiredClientT],
        open_package_repair: Callable[[Path], _RepairClientT],
        open_preview: OpenWorkspaceQuery[_PreviewQueryT],
        open_explanation: OpenWorkspaceQuery[_ExplanationQueryT],
    ) -> None:
        self._scope = RpcWorkspaceScope[_PinnedClientT](unavailable=unavailable)
        self._witness_attribute = witness_attribute
        self._witness_type = witness_type
        self._open_management = open_management
        self._open_desired = open_desired
        self._open_package_repair = open_package_repair
        self._open_preview = open_preview
        self._open_explanation = open_explanation

    def _read_witness(self, session: object) -> _SessionWorkspaceWitness | None:
        witness = getattr(session, self._witness_attribute, None)
        return witness if isinstance(witness, self._witness_type) else None

    def bind_session(self, session: object) -> None:
        self._scope.bind_session(
            session, read_witness=self._read_witness, open_client=self._open_management,
        )

    def bind_management(self, cwd: str) -> _PinnedClientT:
        return self._scope.client_for(cwd)

    def bind_desired(self, cwd: str) -> _DesiredClientT:
        return self._scope.command_for(cwd, self._open_desired)

    def bind_package_repair(self, cwd: str) -> _RepairClientT:
        return self._scope.command_for(cwd, self._open_package_repair)

    def bind_preview(self, cwd: str) -> _PreviewQueryT:
        return self._scope.query_for(cwd, self._open_preview)

    def bind_explanation(self, cwd: str) -> _ExplanationQueryT:
        return self._scope.query_for(cwd, self._open_explanation)


__all__ = ["LegacyRpcHandler", "RpcWorkspaceManagementScope", "RpcWorkspaceScope", "legacy_rpc_routes"]
