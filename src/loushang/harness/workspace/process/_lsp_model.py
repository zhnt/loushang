"""Transport-independent values for Coding's LSP capability."""

from __future__ import annotations

from collections.abc import Mapping as Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from loushang.foundation.dataclass_records import compatibility_record
from loushang.harness.diagnostics.language_server import LanguageServerDiagnostic
from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.workspace.process.language_server_config import (
    LanguageServerDefinition,
)

LspQuery = Literal["definition", "references", "hover", "implementation"]


class LspError(RuntimeError):
    """Base class for stable Coding LSP failures."""


class LspUnavailableError(LspError):
    """The requested language service is unavailable."""


class LspProtocolError(LspError):
    """The language server violated the supported protocol contract."""


class LspInvalidInputError(LspError, ValueError):
    """A semantic query is outside the admitted workspace or input contract."""


@compatibility_record
class LspServerDefinition(LanguageServerDefinition):
    """The server definition exposed by the Coding SDK."""


@dataclass(frozen=True, slots=True)
class LspServerSelection:
    definition_id: str
    language_id: str
    workspace_root: Path
    file_path: Path
    reason_code: str


@dataclass(frozen=True, slots=True)
class LspServerKey:
    definition_id: str
    workspace_root: Path


@dataclass(frozen=True, slots=True)
class CodePosition:
    """A public, one-based code-point position."""

    line: int
    character: int


@dataclass(frozen=True, slots=True)
class CodeRange:
    start: CodePosition
    end: CodePosition


@dataclass(frozen=True, slots=True)
class CodeLocation:
    path: str | None
    uri: str
    range: CodeRange
    external: bool = False
    readable: bool = True


@dataclass(frozen=True, slots=True)
class CodeHover:
    """One bounded hover payload normalized away from LSP wire variants."""

    contents: str
    kind: Literal["markdown", "plaintext"]
    range: CodeRange | None = None


@compatibility_record
class CodeDiagnostic(LanguageServerDiagnostic[CodeRange]):
    """One normalized code diagnostic, distinct from Harness operations."""

    range: CodeRange


@dataclass(frozen=True, slots=True)
class CodeQueryResult:
    items: tuple[CodeLocation | CodeHover, ...]
    count: int
    truncated: bool
    server_id: str
    document_version: int | None
    readiness: str = "ready"
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class CodeSymbol:
    """One normalized document symbol with bounded nested children."""

    name: str
    kind: int
    kind_name: str
    range: CodeRange
    selection_range: CodeRange
    detail: str | None = None
    container_name: str | None = None
    children: tuple[CodeSymbol, ...] = ()


@dataclass(frozen=True, slots=True)
class DocumentOutlineResult:
    items: tuple[CodeSymbol, ...]
    count: int
    truncated: bool
    server_id: str
    document_version: int | None
    readiness: str = "ready"
    warnings: tuple[str, ...] = ()


__all__ = [
    "CodeDiagnostic",
    "CodeHover",
    "CodeLocation",
    "CodePosition",
    "CodeQueryResult",
    "CodeRange",
    "CodeSymbol",
    "DocumentOutlineResult",
    "LspError",
    "LspInvalidInputError",
    "LspProtocolError",
    "LspQuery",
    "LspServerDefinition",
    "LspServerKey",
    "LspServerSelection",
    "LspUnavailableError",
]


_restore_module_identities(globals(), __name__, "loushang.coding.lsp.model")
