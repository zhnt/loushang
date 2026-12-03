"""Ordered full-text document synchronization before active LSP queries."""

from __future__ import annotations

import asyncio as asyncio
import hashlib as hashlib
import inspect
from dataclasses import dataclass
from pathlib import Path

from loushang.coding.lsp.model import LspInvalidInputError
from loushang.coding.lsp.ports import WorkspaceTextReader
from loushang.coding.lsp.supervisor import LspRuntimeHandle
from loushang.harness.workspace.documents import (
    WorkspaceDocumentRevisions as _WorkspaceDocumentRevisions,
)
from loushang.harness.workspace.paths import resolve_path_inside_workspace

_DEFAULT_MAX_DOCUMENT_BYTES = 2 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class DocumentSnapshot:
    path: Path
    uri: str
    language_id: str
    version: int
    content: str
    content_hash: str


class LspDocumentManager(_WorkspaceDocumentRevisions[DocumentSnapshot]):
    def __init__(
        self,
        *,
        workspace_root: Path,
        read_text: WorkspaceTextReader,
        max_document_bytes: int = _DEFAULT_MAX_DOCUMENT_BYTES,
    ) -> None:
        self._workspace_root = workspace_root.resolve()
        self._read_text = read_text
        self._max_document_bytes = max_document_bytes
        super().__init__()

    async def ensure_document(
        self,
        runtime: LspRuntimeHandle,
        path: Path,
        *,
        language_id: str,
    ) -> DocumentSnapshot:
        canonical = self.canonical_path(path)
        uri = canonical.as_uri()

        async def notify(snapshot: DocumentSnapshot, opened: bool) -> None:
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
            make_snapshot=lambda version, content, digest: DocumentSnapshot(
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
            error_type=LspInvalidInputError,
            message="LSP document must stay within the workspace",
        )

    async def read_path(self, path: str | Path) -> str:
        canonical = self.canonical_path(path)
        result = self._read_text(canonical)
        content = await result if inspect.isawaitable(result) else result
        if not isinstance(content, str):
            raise TypeError("workspace text reader must return str")
        if len(content.encode("utf-8")) > self._max_document_bytes:
            raise LspInvalidInputError(
                f"LSP document exceeds {self._max_document_bytes} bytes"
            )
        return content

    def open_document_count(self, runtime_id: int | None = None) -> int:
        return self._document_count(runtime_id)

    def snapshot_for_uri(
        self,
        runtime_id: int,
        uri: str,
    ) -> DocumentSnapshot | None:
        """Return the current runtime-local snapshot without opening a document."""

        return self._current_document(runtime_id, uri)

    def release_runtime(self, runtime_id: int) -> None:
        self._release_documents(runtime_id)


__all__ = ["DocumentSnapshot", "LspDocumentManager"]
