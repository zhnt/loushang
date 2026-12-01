"""Host-owned workspace membership used by Product session catalogs."""

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, Protocol


class WorkspaceRegistrationError(RuntimeError):
    """The new directory exists, but its membership could not be confirmed."""


class WorkspacePreviewError(RuntimeError):
    """Client-safe failure from a bounded Workspace read."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True, slots=True)
class WorkspaceFileRead:
    path: str
    text: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class WorkspaceDirectoryRead:
    path: str
    entries: tuple[tuple[str, Literal["directory", "file"]], ...]
    limited: bool


@dataclass(frozen=True, slots=True)
class WorkspacePath:
    id: str
    alias: str
    path: Path


@dataclass(frozen=True, slots=True)
class Workspace:
    id: str
    name: str
    paths: tuple[WorkspacePath, ...] = ()
    default_path_id: str | None = None
    legacy_origins: tuple[Path, ...] = ()
    default: bool = False

    @property
    def default_path(self) -> WorkspacePath | None:
        return next((item for item in self.paths if item.id == self.default_path_id), None)


class HostWorkspaceRegistryPort(Protocol):
    """The blocking registry operations used by a workspace catalog."""

    def open(self) -> None: ...
    def close(self) -> None: ...
    def list(self) -> tuple[Path, ...]: ...
    def create(self, value: str) -> Path: ...
    def register(self, value: str) -> Path: ...
    def unregister(self, value: str) -> None: ...
    def select(self, value: str) -> Path: ...
    def is_temporary(self, path: Path) -> bool: ...

    def workspaces(self) -> tuple[Workspace, ...]: ...
    def execution_workspace(self, workspace_id: str) -> Workspace | None: ...
    def workspace(self, workspace_id: str) -> Workspace: ...
    def default_workspace(self) -> Workspace: ...
    def create_workspace(self, name: str, *, path: str | None = None, alias: str | None = None) -> Workspace: ...
    def rename_workspace(self, workspace_id: str, name: str) -> None: ...
    def delete_workspace(self, workspace_id: str, *, history_deleted: bool = False) -> None: ...
    def add_path(self, workspace_id: str, alias: str, value: str) -> WorkspacePath: ...
    def update_path(self, workspace_id: str, path_id: str, alias: str, value: str) -> WorkspacePath: ...
    def remove_path(self, workspace_id: str, path_id: str) -> None: ...
    def set_default_path(self, workspace_id: str, path_id: str | None) -> None: ...
    def path_status(self, link: WorkspacePath) -> str: ...
    def path_identity(self, link: WorkspacePath) -> tuple[int, int] | None: ...
    def session_context(self, workspace_id: str) -> Path: ...

    def preview(self, root: Path, reference: str, base: str) -> WorkspaceFileRead | WorkspaceDirectoryRead: ...


@dataclass(frozen=True, slots=True)
class WorkspaceRuntimePaths:
    """One Session's admitted paths, with live checks against the registry."""

    roots: tuple[Path, ...]
    project_cwd: Path | None
    current_roots: Callable[[], tuple[Path, ...]]
    current_default: Callable[[], Path | None]


def capture_workspace_runtime_paths(
    registry: HostWorkspaceRegistryPort, workspace: Workspace
) -> WorkspaceRuntimePaths:
    observed = {
        link.id: (link.path, identity)
        for link in workspace.paths
        if (identity := registry.path_identity(link)) is not None
    }
    default = observed.get(workspace.default_path_id or "")

    def still_admitted(link: WorkspacePath) -> bool:
        return link.id in observed and observed[link.id] == (
            link.path, registry.path_identity(link)
        )

    def current_roots() -> tuple[Path, ...]:
        current = registry.execution_workspace(workspace.id)
        return () if current is None else tuple(
            link.path for link in current.paths if still_admitted(link)
        )

    def current_default() -> Path | None:
        current = registry.execution_workspace(workspace.id)
        link = None if current is None else current.default_path
        if link is not None and link.id == workspace.default_path_id and still_admitted(link):
            return link.path
        return None

    return WorkspaceRuntimePaths(
        tuple(path for path, _ in observed.values()),
        None if default is None else default[0],
        current_roots,
        current_default,
    )
