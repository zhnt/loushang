from __future__ import annotations

import inspect
import re
import stat
import unicodedata
from collections.abc import Awaitable, Callable, Iterable, Iterator
from dataclasses import dataclass
from functools import partial
from os import stat_result
from pathlib import Path
from types import TracebackType
from typing import ClassVar, Generic, Protocol, TypeVar

PathNormalizer = Callable[[str], str]
PathVariantProvider = Callable[[Path], Iterable[Path]]
_BindingT = TypeVar("_BindingT")
_QueryT = TypeVar("_QueryT", covariant=True)
_RequestT = TypeVar("_RequestT")
_ResultT = TypeVar("_ResultT")


class OpenWorkspaceQuery(Protocol[_QueryT]):
    def __call__(
        self, workspace: Path, /, *, workspace_guard: Callable[[], None]
    ) -> _QueryT: ...


_UNICODE_SPACES_RE = re.compile(r"[\u00a0\u2000-\u200a\u202f\u205f\u3000]")
_NARROW_NO_BREAK_SPACE = "\u202f"


def resolve_checked_workspace_member(
    root: Path, name: str, *, directory: bool, admit_file: Callable[[stat_result], bool],
    error_type: type[Exception],
) -> Path:
    if not isinstance(name, str) or not name or name.startswith("-"):
        raise error_type("invalid task member")
    relative = Path(name)
    if (
        relative.is_absolute()
        or relative.as_posix() != name
        or any(part in ("", ".", "..") for part in name.split("/"))
    ):
        raise error_type("invalid task member")
    path = root
    for part in relative.parts:
        path /= part
        if path.is_symlink():
            raise error_type("symlink task member")
    if not path.resolve().is_relative_to(root):
        raise error_type("task member outside root")
    info = path.stat()
    if directory and stat.S_ISDIR(info.st_mode):
        return path
    if not admit_file(info):
        raise error_type("task member is not a bounded single-link file")
    return path


def expand_user_path(path: str | Path) -> Path:
    text = _path_text(path)
    if text == "~":
        return Path.home()
    if text.startswith("~/"):
        return Path(str(Path.home()) + text[1:])
    return Path(text)


def resolve_path_from_cwd(
    path: str | Path,
    *,
    cwd: str | Path | None,
) -> Path:
    resolved = expand_user_path(path)
    if resolved.is_absolute():
        return resolved
    base = Path.cwd() if cwd is None else expand_user_path(cwd)
    return base / resolved


def resolve_workspace_path(
    path: str | Path,
    *,
    cwd: str | Path | None,
    normalizers: Iterable[PathNormalizer] = (),
    variant_providers: Iterable[PathVariantProvider] = (),
) -> Path:
    text = _path_text(path)
    for normalizer in normalizers:
        text = _normalized_path_text(normalizer(text))

    selected = resolve_path_from_cwd(text, cwd=cwd)
    if selected.exists():
        return selected.resolve()

    for provider in variant_providers:
        for variant in provider(selected):
            candidate = variant if variant.is_absolute() else selected.parent / variant
            if candidate.exists():
                return candidate.resolve()
    return selected.resolve()


def canonicalize_workspace_path(path: str | Path) -> Path:
    canonical = Path(_path_text(path))
    if not canonical.is_absolute():
        raise ValueError("path must be absolute")
    return canonical.resolve()


def resolve_path_inside_workspace(
    path: str | Path,
    workspace: Path,
    *,
    error_type: type[Exception],
    message: str,
) -> Path:
    """Resolve an input path and require its target inside the canonical workspace."""
    candidate = Path(path).expanduser()
    if not candidate.is_absolute():
        candidate = workspace / candidate
    resolved = candidate.resolve()
    if not resolved.is_relative_to(workspace):
        raise error_type(message)
    return resolved


def ancestor_marker_paths(
    start: Path, markers: tuple[str, ...], *, boundary: Path | None = None,
) -> Iterator[tuple[Path, Path]]:
    """Yield literal marker paths in nearest-directory, then caller order."""
    directory = start
    while boundary is None or directory.is_relative_to(boundary):
        for marker in markers:
            yield directory, directory / marker
        if directory == boundary or directory == directory.parent:
            break
        directory = directory.parent


def nearest_matching_marker(
    paths: Iterable[tuple[Path, Path]], matches: Callable[[Path], bool],
) -> tuple[Path, Path] | None:
    for directory, path in paths:
        if matches(path):
            return directory, path
    return None


class WorkspaceMarkerSearch:
    """Find roots through the synchronous or asynchronous workspace access port."""

    _workspace_root: Path
    _path_exists: Callable[[Path], bool | Awaitable[bool]]
    _async_probe_error: str
    _invalid_probe_error: str

    def _marker_paths(self, start: Path, markers: tuple[str, ...]) -> Iterator[tuple[Path, Path]]:
        return ancestor_marker_paths(start, markers, boundary=self._workspace_root)

    def _require_probe_result(self, value: object) -> bool:
        if not isinstance(value, bool):
            raise TypeError(self._invalid_probe_error)
        return value

    def _find_root(self, start: Path, markers: tuple[str, ...]) -> Path | None:
        if not markers:
            return self._workspace_root

        def matches(path: Path) -> bool:
            result = self._path_exists(path)
            if inspect.isawaitable(result):
                if inspect.iscoroutine(result):
                    result.close()
                raise TypeError(self._async_probe_error)
            return self._require_probe_result(result)

        found = nearest_matching_marker(self._marker_paths(start, markers), matches)
        return found[0] if found is not None else None

    async def _find_root_async(self, start: Path, markers: tuple[str, ...]) -> Path | None:
        if not markers:
            return self._workspace_root
        for directory, path in self._marker_paths(start, markers):
            result = self._path_exists(path)
            if self._require_probe_result(await result if inspect.isawaitable(result) else result):
                return directory
        return None


def normalize_unicode_spaces(path: str) -> str:
    return _UNICODE_SPACES_RE.sub(" ", path)


def user_input_path_variants(path: Path) -> tuple[Path, ...]:
    path_text = str(path)
    nfd_variant = unicodedata.normalize("NFD", path_text)
    variants = (
        _macos_screenshot_path_variant(path_text),
        nfd_variant,
        _curly_quote_path_variant(path_text),
        _curly_quote_path_variant(nfd_variant),
    )
    return tuple(Path(variant) for variant in dict.fromkeys(variants) if variant != path_text)


def _path_text(path: str | Path) -> str:
    if isinstance(path, Path):
        return str(path)
    if isinstance(path, str) and path:
        return path
    raise TypeError("path must be a non-empty string or Path")


def _normalized_path_text(path: object) -> str:
    if isinstance(path, str) and path:
        return path
    raise TypeError("path normalizers must return a non-empty string")


def _macos_screenshot_path_variant(path: str) -> str:
    return re.sub(r" (AM|PM)\.", rf"{_NARROW_NO_BREAK_SPACE}\1.", path, flags=re.IGNORECASE)


def _curly_quote_path_variant(path: str) -> str:
    return path.replace("'", "\u2019")


def require_workspace_directory(path: str | Path, *, unavailable: str) -> Path:
    """Resolve an existing workspace before an owner checks its scope."""
    root = Path(path).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError(unavailable)
    return root


def capture_workspace_directory_identity(
    workspace: Path, *, unavailable: str
) -> tuple[int, int]:
    """Capture the root itself after the caller's admission checks."""
    identity = read_workspace_directory_identity(workspace)
    if identity is None:
        raise ValueError(unavailable)
    return identity


def read_workspace_directory_identity(workspace: Path) -> tuple[int, int] | None:
    """Observe the directory itself, leaving filesystem errors to the caller."""
    metadata = workspace.lstat()
    if not stat.S_ISDIR(metadata.st_mode):
        return None
    return metadata.st_dev, metadata.st_ino


def resolve_workspace_directory_identity(
    path: str | Path, *, unavailable: Callable[[], Exception]
) -> tuple[Path, tuple[int, int]]:
    """Resolve the caller's path, then pin the directory itself without following it again."""
    root = Path(path).expanduser().resolve(strict=True)
    identity = read_workspace_directory_identity(root)
    if identity is None:
        raise unavailable()
    return root, identity


def is_workspace_directory_identity(identity: object) -> bool:
    return (
        type(identity) is tuple
        and len(identity) == 2
        and all(type(item) is int and item >= 0 for item in identity)
    )


def assert_workspace_directory_identity(
    workspace: Path,
    identity: tuple[int, int] | None,
    *,
    changed: Callable[[], Exception],
    read_identity: Callable[[Path], tuple[int, int] | None] | None = None,
    translate_os_errors: bool = True,
) -> None:
    """Recheck a captured workspace, optionally preserving native lookup errors."""
    if read_identity is not None and (
        identity is None or read_identity(workspace) != identity
    ):
        raise changed()
    try:
        observed = read_workspace_directory_identity(workspace) if read_identity is None else identity
        if not translate_os_errors and observed is None:
            raise changed()
        current = workspace.resolve(strict=True)
    except OSError as exc:
        if not translate_os_errors:
            raise
        raise changed() from exc
    if observed is None or observed != identity or current != workspace:
        raise changed()


class _BoundWorkspaceDirectory:
    """Recheck the directory pinned by a read or command client."""

    __slots__ = ()
    workspace: Path
    workspace_identity: tuple[int, int]
    _translate_workspace_os_errors: ClassVar[bool] = True

    @staticmethod
    def _workspace_change_error() -> Exception:
        raise NotImplementedError

    def _assert_workspace_identity(self) -> None:
        assert_workspace_directory_identity(
            self.workspace, self.workspace_identity, changed=self._workspace_change_error,
            translate_os_errors=self._translate_workspace_os_errors,
        )

    def _project_workspace_query(
        self,
        bind: OpenWorkspaceQuery[_BindingT],
        request: Callable[[], _RequestT],
        project: Callable[[_BindingT, _RequestT], _ResultT],
    ) -> _ResultT:
        """Bind and project under the original workspace identity."""
        require_current = self._assert_workspace_identity
        with WorkspaceOperationGuard(require_current):
            return project(bind(self.workspace, workspace_guard=require_current), request())


_WorkspaceProductLayoutT = TypeVar("_WorkspaceProductLayoutT")


@dataclass(frozen=True, init=False, repr=False, eq=False)
class _BoundWorkspaceProductDirectory(_BoundWorkspaceDirectory, Generic[_WorkspaceProductLayoutT]):
    """The pinned directory and layout shared by Product clients."""

    __slots__ = ()
    workspace: Path
    layout: _WorkspaceProductLayoutT
    workspace_identity: tuple[int, int]


class WorkspaceOperationGuard:
    """Check the bound workspace before work and before publishing success."""

    def __init__(self, check: Callable[[], None] | None) -> None:
        self._check = check

    def __enter__(self) -> None:
        if self._check is not None:
            self._check()

    def bind_directory(
        self, path: str | Path, *, unavailable: str,
        bind: Callable[[Path], _BindingT],
    ) -> _BindingT:
        """Bind the canonical directory between the same owner checks."""
        with self:
            return bind(require_workspace_directory(path, unavailable=unavailable))

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if exc_type is None and self._check is not None:
            self._check()


def bind_workspace_directory_guard(
    workspace: Path,
    *,
    changed: str,
    workspace_guard: Callable[[], None] | None = None,
) -> Callable[[], None]:
    """Capture a canonical root and recheck it inside an outer authority, if any."""
    identity = capture_workspace_directory_identity(workspace, unavailable=changed)
    if workspace.resolve(strict=True) != workspace:
        raise ValueError(changed)

    def read_entry_identity(path: Path) -> tuple[int, int]:
        entry = path.lstat()
        return entry.st_dev, entry.st_ino

    def require_current() -> None:
        with WorkspaceOperationGuard(workspace_guard):
            try:
                assert_workspace_directory_identity(
                    workspace, identity, changed=partial(ValueError, changed),
                    read_identity=read_entry_identity,
                )
            except OSError as error:
                raise ValueError(changed) from error

    return require_current
