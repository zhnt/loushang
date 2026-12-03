"""Runtime-local publication of full-text workspace document revisions."""

from __future__ import annotations

import asyncio
import hashlib
from collections.abc import Awaitable, Callable
from typing import Generic, Protocol, TypeVar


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
