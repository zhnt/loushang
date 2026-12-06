"""Ordered full-text document synchronization before active LSP queries."""

from __future__ import annotations

import asyncio as asyncio
import hashlib as hashlib
from dataclasses import dataclass
from pathlib import Path

from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.workspace.documents import LanguageServerDocumentRevisions
from loushang.harness.workspace.process._lsp_model import LspInvalidInputError
from loushang.harness.workspace.process._lsp_ports import WorkspaceTextReader
from loushang.harness.workspace.process._lsp_supervisor import LspRuntimeHandle

_DEFAULT_MAX_DOCUMENT_BYTES = 2 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class DocumentSnapshot:
    path: Path
    uri: str
    language_id: str
    version: int
    content: str
    content_hash: str


class LspDocumentManager(LanguageServerDocumentRevisions[DocumentSnapshot]):
    def __init__(
        self,
        *,
        workspace_root: Path,
        read_text: WorkspaceTextReader,
        max_document_bytes: int = _DEFAULT_MAX_DOCUMENT_BYTES,
    ) -> None:
        super().__init__(
            workspace_root=workspace_root,
            read_text=read_text,
            max_document_bytes=max_document_bytes,
            make_snapshot=DocumentSnapshot,
            input_error=LspInvalidInputError,
        )

    async def ensure_document(
        self,
        runtime: LspRuntimeHandle,
        path: Path,
        *,
        language_id: str,
    ) -> DocumentSnapshot:
        return await self._ensure_language_server_document(runtime, path, language_id=language_id)

    def snapshot_for_uri(
        self,
        runtime_id: int,
        uri: str,
    ) -> DocumentSnapshot | None:
        """Return the current runtime-local snapshot without opening a document."""

        return self._current_document(runtime_id, uri)


__all__ = ["DocumentSnapshot", "LspDocumentManager"]


_restore_module_identities(globals(), __name__, "loushang.coding.lsp.documents")
