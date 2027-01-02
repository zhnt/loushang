"""Select an admitted language server through workspace path and marker access."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Generic, TypeVar

from loushang.harness.workspace.paths import (
    WorkspaceMarkerSearch,
    resolve_path_inside_workspace,
)

from .language_server_config import LanguageServerCatalog, LanguageServerDefinition

_DefinitionT = TypeVar("_DefinitionT", bound=LanguageServerDefinition)
_SelectionT = TypeVar("_SelectionT")


@dataclass(frozen=True, slots=True)
class _Candidate:
    definition: LanguageServerDefinition
    language_id: str
    root: Path


class LanguageServerSelector(WorkspaceMarkerSearch, Generic[_DefinitionT, _SelectionT]):
    _async_probe_error = "async LSP path existence checks require select_async()"
    _invalid_probe_error = "LSP path existence check must return bool"

    def __init__(
        self,
        *,
        workspace_root: Path,
        catalog: LanguageServerCatalog[_DefinitionT],
        path_exists: Callable[[Path], bool | Awaitable[bool]] | None,
        make_selection: Callable[[str, str, Path, Path, str], _SelectionT],
        invalid_input: type[Exception],
        unavailable: type[Exception],
        path_boundary_message: str,
    ) -> None:
        self._workspace_root = workspace_root.resolve()
        self._catalog = catalog
        self._path_exists = path_exists or Path.exists
        self._make_selection = make_selection
        self._invalid_input = invalid_input
        self._unavailable = unavailable
        self._path_boundary_message = path_boundary_message

    @property
    def workspace_root(self) -> Path:
        return self._workspace_root

    def select(
        self,
        path: str | Path,
        *,
        language_id: str | None = None,
    ) -> _SelectionT:
        file_path, requested, matches = self._selection_request(path, language_id)
        roots = (
            (
                definition,
                language,
                self._find_root(file_path.parent, definition.root_markers),
            )
            for definition, language in matches
        )
        return self._select_candidate(roots, file_path=file_path, requested=requested)

    async def select_async(
        self,
        path: str | Path,
        *,
        language_id: str | None = None,
    ) -> _SelectionT:
        """Select through a workspace facet that may implement async reads."""

        file_path, requested, matches = self._selection_request(path, language_id)
        roots = [
            (
                definition,
                language,
                await self._find_root_async(file_path.parent, definition.root_markers),
            )
            for definition, language in matches
        ]
        return self._select_candidate(roots, file_path=file_path, requested=requested)

    def _selection_request(
        self, path: str | Path, language_id: str | None
    ) -> tuple[Path, str, tuple[tuple[_DefinitionT, str], ...]]:
        file_path = resolve_path_inside_workspace(
            path,
            self._workspace_root,
            error_type=self._invalid_input,
            message=self._path_boundary_message,
        )
        normalized = language_id.strip().lower() if language_id else None
        requested = normalized or file_path.suffix.lower() or "unknown"
        return (
            file_path,
            requested,
            self._matching_definitions(file_path, language_id=normalized),
        )

    def _matching_definitions(
        self,
        file_path: Path,
        *,
        language_id: str | None,
    ) -> tuple[tuple[_DefinitionT, str], ...]:
        matches: list[tuple[_DefinitionT, str]] = []
        for definition in self._catalog.definitions():
            if language_id is not None:
                if language_id in definition.languages:
                    matches.append((definition, language_id))
                continue
            matched_language = definition.language_for_filename(file_path.name)
            if matched_language is not None:
                matches.append((definition, matched_language))
        return tuple(matches)

    def _select_candidate(
        self,
        roots: Iterable[tuple[_DefinitionT, str, Path | None]],
        *,
        file_path: Path,
        requested: str,
    ) -> _SelectionT:
        candidates = [
            _Candidate(definition, language, root)
            for definition, language, root in roots
            if root is not None
        ]
        if not candidates:
            raise self._unavailable(f"no admitted LSP server matches {requested!r}")
        selected = min(
            candidates,
            key=lambda candidate: (
                -candidate.definition.priority,
                -len(candidate.root.parts),
                candidate.definition.id,
            ),
        )
        reason_code = (
            "nearest_root"
            if selected.definition.root_markers
            else "priority"
            if len(candidates) > 1
            else "language_match"
        )
        return self._make_selection(
            selected.definition.id, selected.language_id, selected.root, file_path, reason_code,
        )
