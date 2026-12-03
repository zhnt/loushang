"""LSP diagnostic wire admission and projection over the versioned inbox."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Generic, Protocol, TypeVar

from .publications import DiagnosticPublication, VersionedDiagnosticInbox

_SEVERITIES = {
    1: "error",
    2: "warning",
    3: "information",
    4: "hint",
}
_SEVERITY_ORDER = {
    "error": 0,
    "warning": 1,
    "information": 2,
    "hint": 3,
    "unknown": 4,
}
_TAGS = {1: "unnecessary", 2: "deprecated"}


class LanguageServerDiagnosticDocument(Protocol):
    @property
    def path(self) -> Path: ...

    @property
    def uri(self) -> str: ...

    @property
    def version(self) -> int: ...

    @property
    def content(self) -> str: ...


class _Position(Protocol):
    @property
    def line(self) -> int: ...

    @property
    def character(self) -> int: ...


class _Range(Protocol):
    @property
    def start(self) -> _Position: ...

    @property
    def end(self) -> _Position: ...


_RangeT = TypeVar("_RangeT", bound=_Range)


@dataclass(frozen=True, slots=True)
class LanguageServerDiagnostic(Generic[_RangeT]):
    """One normalized code diagnostic, distinct from Harness operations."""

    server_id: str
    uri: str
    path: str | None
    version: int | None
    severity: str
    message: str
    range: _RangeT
    code: str | None = None
    source: str | None = None
    tags: tuple[str, ...] = ()
    received_at: float = 0.0
    stale: bool = False


@dataclass(frozen=True, slots=True)
class LanguageServerDiagnosticSnapshot:
    document_count: int
    diagnostic_count: int
    total_characters: int
    publication_count: int
    malformed_publication_count: int
    unknown_document_publication_count: int
    stale_publication_count: int
    future_publication_count: int
    omitted_diagnostic_count: int
    truncated_value_count: int
    evicted_document_count: int


_DiagnosticT = TypeVar("_DiagnosticT", bound=LanguageServerDiagnostic[Any])
_SnapshotT = TypeVar("_SnapshotT", bound=LanguageServerDiagnosticSnapshot)


@dataclass(frozen=True, slots=True)
class _LanguageServerPublication(DiagnosticPublication[_DiagnosticT]):
    runtime_id: int
    uri: str
    document_version: int
    diagnostics: tuple[_DiagnosticT, ...]
    characters: int


class LanguageServerDiagnosticInbox(
    VersionedDiagnosticInbox[LanguageServerDiagnosticDocument, _DiagnosticT],
    Generic[_RangeT, _DiagnosticT],
):
    """Admit language server reports and update the existing diagnostic budgets."""

    def __init__(
        self,
        *,
        workspace_root: Path,
        document_lookup: Callable[[int, str], LanguageServerDiagnosticDocument | None],
        max_documents: int,
        max_diagnostics_per_document: int,
        max_total_diagnostics: int,
        max_total_characters: int,
        max_raw_diagnostics_per_publication: int,
        clock: Callable[[], float],
        decode_range: Callable[[str, Mapping[str, object]], _RangeT],
        range_error: type[Exception],
        make_diagnostic: type[_DiagnosticT],
        message_limit: int,
        code_limit: int,
        source_limit: int,
    ) -> None:
        limits = {
            "max_documents": max_documents,
            "max_diagnostics_per_document": max_diagnostics_per_document,
            "max_total_diagnostics": max_total_diagnostics,
            "max_total_characters": max_total_characters,
            "max_raw_diagnostics_per_publication": (
                max_raw_diagnostics_per_publication
            ),
        }
        for name, value in limits.items():
            if not isinstance(value, int) or isinstance(value, bool) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        self._workspace_root = workspace_root.resolve()
        self._decode_range = decode_range
        self._range_error = range_error
        self._make_diagnostic = make_diagnostic
        self._message_limit = message_limit
        self._code_limit = code_limit
        self._source_limit = source_limit
        super().__init__(
            document_lookup=document_lookup,
            max_documents=max_documents,
            max_diagnostics_per_document=max_diagnostics_per_document,
            max_total_diagnostics=max_total_diagnostics,
            max_total_characters=max_total_characters,
            max_raw_diagnostics_per_publication=max_raw_diagnostics_per_publication,
            clock=clock,
        )

    def replace_publication(
        self,
        *,
        runtime_id: int,
        server_id: str,
        uri: object,
        version: object,
        diagnostics: object,
    ) -> bool:
        """Replace one complete Server/document set; return whether it was accepted."""

        self._publication_count += 1
        if (
            not isinstance(runtime_id, int)
            or isinstance(runtime_id, bool)
            or runtime_id < 1
            or not isinstance(server_id, str)
            or not server_id
            or not isinstance(uri, str)
            or not uri
            or not isinstance(diagnostics, list)
        ):
            self._malformed_publication_count += 1
            return False
        if version is not None and (
            not isinstance(version, int) or isinstance(version, bool) or version < 0
        ):
            self._malformed_publication_count += 1
            return False

        document = self._document_lookup(runtime_id, uri)
        if document is None or document.uri != uri:
            self._unknown_document_publication_count += 1
            return False
        return self._replace_current_set(
            runtime_id,
            uri,
            version,
            diagnostics,
            document,
            normalize=lambda item, received_at: self._normalize_diagnostic(
                item,
                server_id=server_id,
                document=document,
                version=version,
                received_at=received_at,
            ),
            identity=_diagnostic_key,
            order=_diagnostic_sort_key,
            document_characters=lambda: (
                len(uri)
                + len(
                    _workspace_relative_path(document.path, self._workspace_root) or ""
                )
            ),
            item_characters=_diagnostic_characters,
            make_publication=_LanguageServerPublication,
        )

    def _read_snapshot(self, make_snapshot: type[_SnapshotT]) -> _SnapshotT:
        self._prune_obsolete()
        return make_snapshot(
            document_count=len(self._entries),
            diagnostic_count=self._diagnostic_count,
            total_characters=self._total_characters,
            publication_count=self._publication_count,
            malformed_publication_count=self._malformed_publication_count,
            unknown_document_publication_count=(
                self._unknown_document_publication_count
            ),
            stale_publication_count=self._stale_publication_count,
            future_publication_count=self._future_publication_count,
            omitted_diagnostic_count=self._omitted_diagnostic_count,
            truncated_value_count=self._truncated_value_count,
            evicted_document_count=self._evicted_document_count,
        )

    def _normalize_diagnostic(
        self,
        value: object,
        *,
        server_id: str,
        document: LanguageServerDiagnosticDocument,
        version: int | None,
        received_at: float,
    ) -> tuple[_DiagnosticT | None, int]:
        if not isinstance(value, Mapping):
            return None, 0
        raw_message = value.get("message")
        raw_range = value.get("range")
        if (
            not isinstance(raw_message, str)
            or not raw_message.strip()
            or not isinstance(raw_range, Mapping)
        ):
            return None, 0
        try:
            code_range = self._decode_range(document.content, raw_range)
        except self._range_error:
            return None, 0

        message, message_truncated = _bounded_text(
            raw_message.strip(),
            self._message_limit,
        )
        code = value.get("code")
        if isinstance(code, int) and not isinstance(code, bool):
            code = str(code)
        if not isinstance(code, str):
            code = None
        code, code_truncated = _bounded_optional_text(
            code,
            self._code_limit,
        )
        source, source_truncated = _bounded_optional_text(
            value.get("source") if isinstance(value.get("source"), str) else None,
            self._source_limit,
        )
        raw_tags = value.get("tags")
        tags_truncated = isinstance(raw_tags, list) and len(raw_tags) > 8
        tags = (
            tuple(
                tag
                for item in raw_tags[:8]
                if isinstance(item, int)
                and not isinstance(item, bool)
                and (tag := _TAGS.get(item)) is not None
            )
            if isinstance(raw_tags, list)
            else ()
        )
        severity_value = value.get("severity")
        severity = (
            _SEVERITIES.get(severity_value, "unknown")
            if isinstance(severity_value, int) and not isinstance(severity_value, bool)
            else "unknown"
        )
        return (
            self._make_diagnostic(
                server_id=server_id,
                uri=document.uri,
                path=_workspace_relative_path(document.path, self._workspace_root),
                version=version,
                severity=severity,
                message=message,
                range=code_range,
                code=code,
                source=source,
                tags=tags,
                received_at=received_at,
            ),
            sum(
                (
                    message_truncated,
                    code_truncated,
                    source_truncated,
                    tags_truncated,
                )
            ),
        )


def _workspace_relative_path(path: Path, workspace_root: Path) -> str | None:
    try:
        return path.resolve().relative_to(workspace_root).as_posix()
    except (OSError, ValueError):
        return None


def _bounded_text(value: str, limit: int) -> tuple[str, bool]:
    return (value, False) if len(value) <= limit else (value[:limit], True)


def _bounded_optional_text(
    value: str | None,
    limit: int,
) -> tuple[str | None, bool]:
    if value is None:
        return None, False
    bounded, truncated = _bounded_text(value, limit)
    return bounded, truncated


def _diagnostic_key(diagnostic: LanguageServerDiagnostic[_RangeT]) -> tuple[object, ...]:
    return (
        diagnostic.range.start.line,
        diagnostic.range.start.character,
        diagnostic.range.end.line,
        diagnostic.range.end.character,
        diagnostic.severity,
        diagnostic.code,
        diagnostic.source,
        diagnostic.message,
        diagnostic.tags,
    )


def _diagnostic_sort_key(diagnostic: LanguageServerDiagnostic[_RangeT]) -> tuple[object, ...]:
    return (
        _SEVERITY_ORDER[diagnostic.severity],
        diagnostic.range.start.line,
        diagnostic.range.start.character,
        diagnostic.message,
        diagnostic.code or "",
    )


def _diagnostic_characters(diagnostic: LanguageServerDiagnostic[_RangeT]) -> int:
    return (
        len(diagnostic.server_id)
        + len(diagnostic.uri)
        + len(diagnostic.path or "")
        + len(diagnostic.message)
        + len(diagnostic.code or "")
        + len(diagnostic.source or "")
        + sum(len(tag) for tag in diagnostic.tags)
        + 64
    )

