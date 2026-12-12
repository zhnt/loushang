"""Runtime-local publication of full-text workspace document revisions."""

from __future__ import annotations

import asyncio
import hashlib
import inspect
from collections.abc import Awaitable, Callable, Mapping
from pathlib import Path
from typing import Generic, Protocol, TypeVar

from .paths import resolve_path_inside_workspace


class _Revision(Protocol):
    @property
    def version(self) -> int: ...

    @property
    def content_hash(self) -> str: ...


Snapshot = TypeVar("Snapshot", bound=_Revision)


class WorkspaceDocumentRevisions(Generic[Snapshot]):
    def __init__(self) -> None:
        self._snapshots: dict[tuple[int, str], Snapshot] = {}
        self._locks: dict[tuple[int, str], asyncio.Lock] = {}

    async def _publish_document(
        self,
        runtime_id: int,
        uri: str,
        *,
        read: Callable[[], Awaitable[str]],
        make_snapshot: Callable[[int, str, str], Snapshot],
        notify: Callable[[Snapshot, bool], Awaitable[None]],
    ) -> Snapshot:
        key = (runtime_id, uri)
        async with self._locks.setdefault(key, asyncio.Lock()):
            content = await read()
            digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
            previous = self._snapshots.get(key)
            if previous is not None and previous.content_hash == digest:
                return previous

            version = 1 if previous is None else previous.version + 1
            snapshot = make_snapshot(version, content, digest)
            # A consumer may observe the revision while handling the notification.
            self._snapshots[key] = snapshot
            try:
                await notify(snapshot, previous is None)
            except BaseException:
                # Release can discard this lock and allow a fresh publication.
                if self._snapshots.get(key) is snapshot:
                    if previous is None:
                        self._snapshots.pop(key, None)
                    else:
                        self._snapshots[key] = previous
                raise
            return snapshot

    def _document_count(self, runtime_id: int | None) -> int:
        if runtime_id is None:
            return len(self._snapshots)
        return sum(key[0] == runtime_id for key in self._snapshots)

    def _current_document(self, runtime_id: int, uri: str) -> Snapshot | None:
        return self._snapshots.get((runtime_id, uri))

    def _release_documents(self, runtime_id: int) -> None:
        for key in [key for key in self._snapshots if key[0] == runtime_id]:
            self._snapshots.pop(key, None)
        for key in [key for key in self._locks if key[0] == runtime_id]:
            self._locks.pop(key, None)


class _FullTextRevision(_Revision, Protocol):
    @property
    def content(self) -> str: ...


class _NotificationClient(Protocol):
    async def notify(self, method: str, params: Mapping[str, object]) -> None: ...


class _LanguageServerDocumentRuntime(Protocol):
    @property
    def runtime_id(self) -> int: ...

    @property
    def client(self) -> _NotificationClient: ...


FullTextSnapshot = TypeVar("FullTextSnapshot", bound=_FullTextRevision)
_SnapshotCo = TypeVar("_SnapshotCo", bound=_FullTextRevision, covariant=True)


class _FullTextRevisionFactory(Protocol[_SnapshotCo]):
    def __call__(
        self, *, path: Path, uri: str, language_id: str,
        version: int, content: str, content_hash: str,
    ) -> _SnapshotCo: ...


class LanguageServerDocumentRevisions(WorkspaceDocumentRevisions[FullTextSnapshot]):
    """Read, bound, and publish full-text documents under one runtime revision."""

    def __init__(
        self,
        *,
        workspace_root: Path,
        read_text: Callable[[Path], str | Awaitable[str]],
        max_document_bytes: int,
        make_snapshot: _FullTextRevisionFactory[FullTextSnapshot],
        input_error: type[Exception],
    ) -> None:
        self._workspace_root = workspace_root.resolve()
        self._read_text = read_text
        self._max_document_bytes = max_document_bytes
        self._make_snapshot = make_snapshot
        self._input_error = input_error
        super().__init__()

    async def _ensure_language_server_document(
        self,
        runtime: _LanguageServerDocumentRuntime,
        path: Path,
        *,
        language_id: str,
    ) -> FullTextSnapshot:
        canonical = self.canonical_path(path)
        uri = canonical.as_uri()

        async def notify(snapshot: FullTextSnapshot, opened: bool) -> None:
            if opened:
                await runtime.client.notify(
                    "textDocument/didOpen",
                    {
                        "textDocument": {
                            "uri": uri,
                            "languageId": language_id,
                            "version": snapshot.version,
                            "text": snapshot.content,
                        }
                    },
                )
            else:
                await runtime.client.notify(
                    "textDocument/didChange",
                    {
                        "textDocument": {"uri": uri, "version": snapshot.version},
                        "contentChanges": [{"text": snapshot.content}],
                    },
                )

        return await self._publish_document(
            runtime.runtime_id,
            uri,
            read=lambda: self.read_path(canonical),
            make_snapshot=lambda version, content, digest: self._make_snapshot(
                path=canonical,
                uri=uri,
                language_id=language_id,
                version=version,
                content=content,
                content_hash=digest,
            ),
            notify=notify,
        )

    def canonical_path(self, path: str | Path) -> Path:
        return resolve_path_inside_workspace(
            path,
            self._workspace_root,
            error_type=self._input_error,
            message="LSP document must stay within the workspace",
        )

    async def read_path(self, path: str | Path) -> str:
        canonical = self.canonical_path(path)
        result = self._read_text(canonical)
        content = await result if inspect.isawaitable(result) else result
        if not isinstance(content, str):
            raise TypeError("workspace text reader must return str")
        if len(content.encode("utf-8")) > self._max_document_bytes:
            raise self._input_error(
                f"LSP document exceeds {self._max_document_bytes} bytes"
            )
        return content

    def open_document_count(self, runtime_id: int | None = None) -> int:
        return self._document_count(runtime_id)

    def release_runtime(self, runtime_id: int) -> None:
        self._release_documents(runtime_id)
