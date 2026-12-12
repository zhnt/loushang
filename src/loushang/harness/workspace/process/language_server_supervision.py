"""Language-server process setup, observations and retirement over Workspace custody."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Generic, Literal, Protocol, TypeVar

from ..paths import resolve_path_inside_workspace
from .language_server import LanguageServerJsonRpcClient
from .language_server_config import LanguageServerDefinition
from .supervision import ProcessClientSupervisor
from .types import AuthorizedProcessLauncher, ProcessHandle, ProcessLaunchRequest

LspServerRuntimeState = Literal["starting", "ready", "failed", "stopped"]


@dataclass(frozen=True, slots=True)
class LanguageServerRuntimeStatus:
    """One known session-local Server runtime without process or source data."""

    definition_id: str
    workspace_root: str
    state: LspServerRuntimeState
    runtime_id: int | None = None
    open_document_count: int = 0
    request_count: int = 0
    timeout_count: int = 0
    replacement_count: int = 0
    accepted_diagnostic_publications: int = 0
    discarded_diagnostic_publications: int = 0
    diagnostic_document_count: int = 0
    current_diagnostic_count: int = 0
    last_request_duration_ms: float | None = None
    last_error: str | None = None


_StatusT = TypeVar("_StatusT", bound=LanguageServerRuntimeStatus)


@dataclass(frozen=True, slots=True)
class LanguageServerSessionStatus(Generic[_StatusT]):
    """Read-only status for one language server Session."""

    scope: Literal["session"] = "session"
    enabled: bool = True
    disposed: bool = False
    servers: tuple[_StatusT, ...] = ()

    @property
    def starting_count(self) -> int:
        return sum(server.state == "starting" for server in self.servers)

    @property
    def ready_count(self) -> int:
        return sum(server.state == "ready" for server in self.servers)

    @property
    def failed_count(self) -> int:
        return sum(server.state == "failed" for server in self.servers)


class _ServerKey(Protocol):
    def __hash__(self) -> int: ...

    @property
    def definition_id(self) -> str: ...

    @property
    def workspace_root(self) -> Path: ...


class _RuntimeDiagnostics(Protocol):
    def replace_publication(
        self, *, runtime_id: int, server_id: str,
        uri: object, version: object, diagnostics: object,
    ) -> bool: ...

    def counts(self, runtime_id: int) -> tuple[int, int]: ...

    def release_runtime(self, runtime_id: int) -> None: ...


_KeyT = TypeVar("_KeyT", bound=_ServerKey)
_KeyCo = TypeVar("_KeyCo", bound=_ServerKey, covariant=True)
_ClientT = TypeVar("_ClientT", bound=LanguageServerJsonRpcClient)
_ClientCo = TypeVar("_ClientCo", bound=LanguageServerJsonRpcClient, covariant=True)
_SessionStatusT = TypeVar("_SessionStatusT", bound=LanguageServerSessionStatus[Any])


@dataclass(frozen=True, slots=True)
class DormantLanguageServerAccess(Generic[_SessionStatusT]):
    """Report an enabled Session capability before it has a Server to stop."""

    status_type: type[_SessionStatusT]

    def status(self) -> _SessionStatusT:
        return self.status_type(enabled=True)

    async def stop(self, *, definition_id: str, workspace_root: str | Path) -> bool:
        return False


class _ServerRuntime(Protocol[_KeyCo, _ClientCo]):
    @property
    def key(self) -> _KeyCo: ...

    @property
    def runtime_id(self) -> int: ...

    @property
    def client(self) -> _ClientCo: ...


_RuntimeT = TypeVar("_RuntimeT", bound=_ServerRuntime[Any, Any])
_StartupInputs = tuple[LanguageServerDefinition, dict[str, str]]


class LanguageServerSupervisor(
    ProcessClientSupervisor[_KeyT, _RuntimeT, _StartupInputs, _ClientT],
):
    """Bind one language-server client and its runtime-local document and diagnostic custody."""

    def __init__(
        self,
        *,
        definition_for: Callable[[str], LanguageServerDefinition],
        client_type: Callable[[], type[_ClientT]],
        make_runtime: Callable[[_KeyT, int, _ClientT], _RuntimeT],
        launcher: AuthorizedProcessLauncher,
        baseline_environment: Mapping[str, str],
        open_document_count: Callable[[int], int] | None = None,
        release_runtime_documents: Callable[[int], None] | None = None,
        diagnostics: _RuntimeDiagnostics | None = None,
    ) -> None:
        self._definition_for = definition_for
        self._client_type = client_type
        self._make_runtime = make_runtime
        self._launcher = launcher
        self._baseline_environment = dict(baseline_environment)
        super().__init__()
        self._accepted_diagnostic_counts: dict[_KeyT, int] = {}
        self._diagnostic_counts: dict[_KeyT, int] = {}
        self._open_document_count = open_document_count or (lambda _runtime_id: 0)
        self._release_runtime_documents = release_runtime_documents or (
            lambda _runtime_id: None
        )
        self._diagnostics = diagnostics

    async def stop_in_workspace(
        self,
        *,
        definition_id: str,
        workspace_root: str | Path,
        workspace_boundary: Path,
        make_key: Callable[[str, Path], _KeyT],
        input_error: type[ValueError],
        boundary_message: str,
    ) -> bool:
        """Validate the definition and workspace before stopping the original runtime."""
        try:
            self._definition_for(definition_id)
        except KeyError as exc:
            raise input_error(f"unknown LSP server definition: {definition_id!r}") from exc
        root = resolve_path_inside_workspace(
            workspace_root, workspace_boundary,
            error_type=input_error, message=boundary_message,
        )
        return await self._stop_process_runtime(make_key(definition_id, root))

    def _startup_inputs(
        self, key: _KeyT
    ) -> _StartupInputs:
        definition = self._definition_for(key.definition_id)
        environment = dict(self._baseline_environment)
        environment.update(definition.environment)
        return definition, environment

    def _launch_request(
        self, key: _KeyT, inputs: _StartupInputs
    ) -> ProcessLaunchRequest:
        definition, environment = inputs
        return ProcessLaunchRequest(
            command=definition.command,
            cwd=str(key.workspace_root),
            effective_environment=tuple(sorted(environment.items())),
        )

    def _new_client(
        self,
        handle: ProcessHandle,
        key: _KeyT,
        runtime_id: int,
        inputs: _StartupInputs,
    ) -> _ClientT:
        definition, _ = inputs
        return self._client_type()(
            handle,
            request_timeout_seconds=definition.request_timeout_seconds,
            shutdown_timeout_seconds=definition.shutdown_timeout_seconds,
            settings=definition.settings,
            on_publish_diagnostics=(
                lambda params: (
                    self._diagnostics is not None
                    and self._replace_diagnostics(
                        runtime_id=runtime_id,
                        server_id=key.definition_id,
                        params=params,
                    )
                )
            ),
            on_close=lambda: self._release_diagnostics(runtime_id),
        )

    async def _initialize_client(
        self,
        client: _ClientT,
        key: _KeyT,
        inputs: _StartupInputs,
    ) -> None:
        definition, _ = inputs
        await client.initialize(
            root_uri=key.workspace_root.as_uri(),
            initialization_options=definition.initialization_options,
            timeout_seconds=definition.startup_timeout_seconds,
        )

    def _runtime_record(
        self, key: _KeyT, runtime_id: int, client: _ClientT
    ) -> _RuntimeT:
        return self._make_runtime(key, runtime_id, client)

    def _retire_failed_client(
        self, key: _KeyT, runtime_id: int, client: _ClientT | None
    ) -> None:
        if client is not None:
            self._accumulate_client(key, client)
            self._release_runtime_documents(runtime_id)
        if self._diagnostics is not None:
            self._diagnostics.release_runtime(runtime_id)

    def _language_server_status(
        self, server_status: type[_StatusT], session_status: type[_SessionStatusT]
    ) -> _SessionStatusT:
        """Return one read-only snapshot without starting or stopping a Server."""

        servers: list[_StatusT] = []
        for key in sorted(
            self._known_process_keys(),
            key=lambda item: (item.definition_id, str(item.workspace_root)),
        ):
            runtime, state, replacements, last_error = self._observe_process(key)
            client = runtime.client if runtime is not None else None
            request_count, timeout_count, last_duration = self._request_totals(key, client)
            accepted_diagnostic_count = self._accepted_diagnostic_counts.get(key, 0)
            diagnostic_count = self._diagnostic_counts.get(key, 0)
            if client is not None:
                accepted_diagnostic_count += client.accepted_diagnostic_publications
                diagnostic_count += client.discarded_diagnostic_publications
            diagnostic_document_count = 0
            current_diagnostic_count = 0
            if (
                runtime is not None
                and state == "ready"
                and self._diagnostics is not None
            ):
                (
                    diagnostic_document_count,
                    current_diagnostic_count,
                ) = self._diagnostics.counts(runtime.runtime_id)
            if state == "failed" and last_error is None:
                last_error = (
                    "connection_closed"
                    if client is not None and client.is_closed
                    else client.last_error
                    if client is not None
                    else "runtime_failed"
                )
            servers.append(
                server_status(
                    definition_id=key.definition_id,
                    workspace_root=str(key.workspace_root),
                    state=state,
                    runtime_id=runtime.runtime_id if runtime is not None else None,
                    open_document_count=(
                        self._open_document_count(runtime.runtime_id)
                        if runtime is not None and state == "ready"
                        else 0
                    ),
                    request_count=request_count,
                    timeout_count=timeout_count,
                    replacement_count=replacements,
                    accepted_diagnostic_publications=accepted_diagnostic_count,
                    discarded_diagnostic_publications=diagnostic_count,
                    diagnostic_document_count=diagnostic_document_count,
                    current_diagnostic_count=current_diagnostic_count,
                    last_request_duration_ms=last_duration,
                    last_error=last_error,
                )
            )
        return session_status(disposed=self._disposed, servers=tuple(servers))

    def _retire_runtime(self, runtime: _RuntimeT) -> None:
        self._accumulate_client(runtime.key, runtime.client)
        if self._diagnostics is not None:
            self._diagnostics.release_runtime(runtime.runtime_id)
        self._release_runtime_documents(runtime.runtime_id)

    def _replace_diagnostics(
        self,
        *,
        runtime_id: int,
        server_id: str,
        params: Mapping[str, object],
    ) -> bool:
        diagnostics = self._diagnostics
        if diagnostics is None:
            return False
        return diagnostics.replace_publication(
            runtime_id=runtime_id,
            server_id=server_id,
            uri=params.get("uri"),
            version=params.get("version"),
            diagnostics=params.get("diagnostics"),
        )

    def _release_diagnostics(self, runtime_id: int) -> None:
        if self._diagnostics is not None:
            self._diagnostics.release_runtime(runtime_id)

    def _accumulate_client(self, key: _KeyT, client: _ClientT) -> None:
        self._retain_client_requests(key, client)
        self._diagnostic_counts[key] = (
            self._diagnostic_counts.get(key, 0)
            + client.discarded_diagnostic_publications
        )
        self._accepted_diagnostic_counts[key] = (
            self._accepted_diagnostic_counts.get(key, 0)
            + client.accepted_diagnostic_publications
        )

    def _forget_protocol_statistics(self, key: _KeyT) -> None:
        self._accepted_diagnostic_counts.pop(key, None)
        self._diagnostic_counts.pop(key, None)


class _SessionDocuments(Protocol):
    def snapshot_for_uri(self, runtime_id: int, uri: str) -> object: ...
    def open_document_count(self, runtime_id: int) -> int: ...
    def release_runtime(self, runtime_id: int) -> None: ...


_DefinitionT = TypeVar("_DefinitionT", bound=LanguageServerDefinition)
_SupervisorT = TypeVar("_SupervisorT", bound=LanguageServerSupervisor[Any, Any, Any])
_DiagnosticsT = TypeVar("_DiagnosticsT")
_QueryT = TypeVar("_QueryT")


class LanguageServerSessionOwner(Generic[_DiagnosticsT, _SupervisorT, _QueryT]):
    """Keep session assembly and retirement with the original Workspace supervisor."""

    _stop_key: type[_ServerKey]
    _stop_error: type[ValueError]
    _stop_boundary_message: str

    def __init__(
        self,
        *,
        workspace_root: str | Path,
        definitions: Iterable[_DefinitionT],
        launcher: AuthorizedProcessLauncher,
        read_text: Callable[[Path], str | Awaitable[str]],
        baseline_environment: Mapping[str, str],
        path_exists: Callable[[Path], bool | Awaitable[bool]] | None,
        make_catalog: Callable[[Iterable[_DefinitionT]], object],
        make_selector: Callable[..., object],
        make_documents: Callable[..., _SessionDocuments],
        make_diagnostics: Callable[..., _DiagnosticsT],
        make_supervisor: Callable[..., _SupervisorT],
        make_queries: Callable[..., _QueryT],
    ) -> None:
        root = Path(workspace_root).expanduser().resolve()
        catalog = make_catalog(definitions)
        selector = make_selector(workspace_root=root, catalog=catalog, path_exists=path_exists)
        documents = make_documents(workspace_root=root, read_text=read_text)
        diagnostics = make_diagnostics(
            workspace_root=root, document_lookup=documents.snapshot_for_uri,
        )
        supervisor = make_supervisor(
            catalog=catalog, launcher=launcher, baseline_environment=baseline_environment,
            open_document_count=documents.open_document_count,
            release_runtime_documents=documents.release_runtime, diagnostics=diagnostics,
        )
        queries = make_queries(selector=selector, supervisor=supervisor, documents=documents)
        self._workspace_root = root
        self._diagnostics = diagnostics
        self._supervisor = supervisor
        self._tools = queries

    async def stop(self, *, definition_id: str, workspace_root: str | Path) -> bool:
        return await self._supervisor.stop_in_workspace(
            definition_id=definition_id, workspace_root=workspace_root,
            workspace_boundary=self._workspace_root, make_key=self._stop_key,
            input_error=self._stop_error, boundary_message=self._stop_boundary_message,
        )

    async def dispose(self) -> None:
        await self._supervisor.dispose()

    async def __aexit__(self, *exc_info: object) -> None:
        await self.dispose()


class _LanguageServerSessionControl(Protocol):
    async def stop(self, *, definition_id: str, workspace_root: str | Path) -> bool: ...
    async def dispose(self) -> None: ...


class LanguageServerRuntimeControl:
    """Use the same session custody from the deferred runtime and Provider."""

    __slots__ = ()

    if TYPE_CHECKING:
        @property
        def _binding(self) -> _LanguageServerSessionControl: ...

    async def stop(self, *, definition_id: str, workspace_root: str | Path) -> bool:
        return await self._binding.stop(definition_id=definition_id, workspace_root=workspace_root)

    async def close(self) -> None:
        await self._binding.dispose()
