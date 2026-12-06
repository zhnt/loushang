"""Bounded, version-aware passive diagnostic state for one Coding session."""

from __future__ import annotations

from collections import OrderedDict as OrderedDict
from collections.abc import Callable
from pathlib import Path
from time import time
from typing import Protocol

from loushang.foundation.dataclass_records import compatibility_record
from loushang.harness.diagnostics.language_server import (
    LanguageServerDiagnosticInbox,
    LanguageServerDiagnosticSnapshot,
)
from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.workspace.process._lsp_model import (
    CodeDiagnostic,
    CodeRange,
    LspProtocolError,
)
from loushang.harness.workspace.process._lsp_positions import (
    parse_lsp_range,
    to_public_range,
)

DEFAULT_MAX_DIAGNOSTIC_DOCUMENTS = 128
DEFAULT_MAX_DIAGNOSTICS_PER_DOCUMENT = 100
DEFAULT_MAX_TOTAL_DIAGNOSTICS = 2_048
DEFAULT_MAX_DIAGNOSTIC_CHARACTERS = 256 * 1024
DEFAULT_MAX_RAW_DIAGNOSTICS_PER_PUBLICATION = 512
MAX_DIAGNOSTIC_MESSAGE_CHARACTERS = 2_000
MAX_DIAGNOSTIC_CODE_CHARACTERS = 256
MAX_DIAGNOSTIC_SOURCE_CHARACTERS = 128

class DiagnosticDocumentState(Protocol):
    @property
    def path(self) -> Path: ...

    @property
    def uri(self) -> str: ...

    @property
    def version(self) -> int: ...

    @property
    def content(self) -> str: ...


DiagnosticDocumentLookup = Callable[
    [int, str],
    DiagnosticDocumentState | None,
]


@compatibility_record
class DiagnosticInboxSnapshot(LanguageServerDiagnosticSnapshot):
    """The diagnostic counts exposed by Coding."""


class DiagnosticInbox(LanguageServerDiagnosticInbox[CodeRange, CodeDiagnostic]):
    """Bind Coding diagnostic values and display budgets to the shared inbox."""

    def __init__(
        self,
        *,
        workspace_root: Path,
        document_lookup: DiagnosticDocumentLookup,
        max_documents: int = DEFAULT_MAX_DIAGNOSTIC_DOCUMENTS,
        max_diagnostics_per_document: int = DEFAULT_MAX_DIAGNOSTICS_PER_DOCUMENT,
        max_total_diagnostics: int = DEFAULT_MAX_TOTAL_DIAGNOSTICS,
        max_total_characters: int = DEFAULT_MAX_DIAGNOSTIC_CHARACTERS,
        max_raw_diagnostics_per_publication: int = (
            DEFAULT_MAX_RAW_DIAGNOSTICS_PER_PUBLICATION
        ),
        clock: Callable[[], float] = time,
    ) -> None:
        super().__init__(
            workspace_root=workspace_root,
            document_lookup=document_lookup,
            max_documents=max_documents,
            max_diagnostics_per_document=max_diagnostics_per_document,
            max_total_diagnostics=max_total_diagnostics,
            max_total_characters=max_total_characters,
            max_raw_diagnostics_per_publication=max_raw_diagnostics_per_publication,
            clock=clock,
            decode_range=lambda content, raw: to_public_range(content, parse_lsp_range(raw)),
            range_error=LspProtocolError,
            make_diagnostic=CodeDiagnostic,
            message_limit=MAX_DIAGNOSTIC_MESSAGE_CHARACTERS,
            code_limit=MAX_DIAGNOSTIC_CODE_CHARACTERS,
            source_limit=MAX_DIAGNOSTIC_SOURCE_CHARACTERS,
        )

    def current(self, *, runtime_id: int | None = None) -> tuple[CodeDiagnostic, ...]:
        return super().current(runtime_id=runtime_id)

    def snapshot(self) -> DiagnosticInboxSnapshot:
        return self._read_snapshot(DiagnosticInboxSnapshot)


__all__ = [
    "DEFAULT_MAX_DIAGNOSTIC_CHARACTERS",
    "DEFAULT_MAX_DIAGNOSTIC_DOCUMENTS",
    "DEFAULT_MAX_DIAGNOSTICS_PER_DOCUMENT",
    "DEFAULT_MAX_RAW_DIAGNOSTICS_PER_PUBLICATION",
    "DEFAULT_MAX_TOTAL_DIAGNOSTICS",
    "DiagnosticDocumentLookup",
    "DiagnosticDocumentState",
    "DiagnosticInbox",
    "DiagnosticInboxSnapshot",
    "MAX_DIAGNOSTIC_CODE_CHARACTERS",
    "MAX_DIAGNOSTIC_MESSAGE_CHARACTERS",
    "MAX_DIAGNOSTIC_SOURCE_CHARACTERS",
]


_restore_module_identities(globals(), __name__, "loushang.coding.lsp.diagnostics")
