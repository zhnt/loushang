"""Request-scoped witnesses for reopening one owned local transcript."""

from __future__ import annotations

import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, cast


class _Header(Protocol):
    @property
    def conversation_id(self) -> str: ...


class _Transcript(Protocol):
    @property
    def persist(self) -> bool: ...

    def get_session_file(self) -> Path | None: ...
    def get_header(self) -> _Header: ...
    def get_cwd(self) -> str: ...
    def get_leaf_id(self) -> str | None: ...


def _identity(path: Path) -> tuple[int, int]:
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or not path.is_absolute() or path.resolve(strict=True) != path:
        raise ValueError("Reload requires a canonical directory")
    return info.st_dev, info.st_ino


@dataclass(frozen=True)
class ReloadTarget:
    path: Path
    directory: tuple[int, int]
    version: tuple[int, int, int, int, int]
    conversation_id: str
    leaf: str | None
    workspace: Path
    workspace_identity: tuple[int, int]

    @classmethod
    def capture(cls, manager: object) -> ReloadTarget:
        transcript = cast(_Transcript, manager)
        path = transcript.get_session_file()
        if not transcript.persist or path is None or path.suffix != ".jsonl":
            raise ValueError("Reload requires a saved conversation")
        workspace = Path(transcript.get_cwd())
        conversation_id = transcript.get_header().conversation_id
        return cls(
            path, _identity(path.parent), cls._version(path), conversation_id,
            transcript.get_leaf_id(), workspace, _identity(workspace),
        )

    @staticmethod
    def _version(path: Path) -> tuple[int, int, int, int, int]:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not info.st_size:
            raise ValueError("Reload requires an existing transcript")
        return info.st_dev, info.st_ino, info.st_size, info.st_ctime_ns, info.st_mtime_ns

    def require_paths(self) -> None:
        if (
            self.directory != _identity(self.path.parent)
            or self.version != self._version(self.path)
            or self.workspace_identity != _identity(self.workspace)
        ):
            raise RuntimeError("Reload target changed")

    def validate(self, manager: object) -> None:
        if self.capture(manager) != self:
            raise RuntimeError("Reloaded conversation differs from the original")
