"""Versioned, bounded replacement sets for passive diagnostic publishers."""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Callable, Hashable
from typing import Any, Generic, Protocol, TypeVar


class VersionedDocument(Protocol):
    @property
    def version(self) -> int: ...


Item = TypeVar("Item")
Document = TypeVar("Document", bound=VersionedDocument)


class DiagnosticPublication(Generic[Item]):
    """Field contract for a retained set, including historical product records."""

    __slots__ = ()
    runtime_id: int
    uri: str
    document_version: int
    diagnostics: tuple[Item, ...]
    characters: int


class VersionedDiagnosticInbox(Generic[Document, Item]):
    """Own replacement, global budgets, version invalidation and runtime release."""

    def __init__(
        self,
        *,
        document_lookup: Callable[[int, str], Document | None],
        max_documents: int,
        max_diagnostics_per_document: int,
        max_total_diagnostics: int,
        max_total_characters: int,
        max_raw_diagnostics_per_publication: int,
        clock: Callable[[], float],
    ) -> None:
        self._document_lookup = document_lookup
        self._max_documents = max_documents
        self._max_diagnostics_per_document = max_diagnostics_per_document
        self._max_total_diagnostics = max_total_diagnostics
        self._max_total_characters = max_total_characters
        self._max_raw_diagnostics_per_publication = max_raw_diagnostics_per_publication
        self._clock = clock
        self._entries: OrderedDict[
            tuple[int, str],
            DiagnosticPublication[Item],
        ] = OrderedDict()
        self._diagnostic_count = 0
        self._total_characters = 0
        self._publication_count = 0
        self._malformed_publication_count = 0
        self._unknown_document_publication_count = 0
        self._stale_publication_count = 0
        self._future_publication_count = 0
        self._omitted_diagnostic_count = 0
        self._truncated_value_count = 0
        self._evicted_document_count = 0

    def _replace_current_set(
        self,
        runtime_id: int,
        uri: str,
        version: int | None,
        diagnostics: list[object],
        document: Document,
        *,
        normalize: Callable[[object, float], tuple[Item | None, int]],
        identity: Callable[[Item], Hashable],
        order: Callable[[Item], tuple[Any, ...]],
        document_characters: Callable[[], int],
        item_characters: Callable[[Item], int],
        make_publication: Callable[
            [int, str, int, tuple[Item, ...], int], DiagnosticPublication[Item]
        ],
    ) -> bool:
        key = (runtime_id, uri)
        previous = self._entries.get(key)
        if previous is not None and previous.document_version != document.version:
            self._remove(key)
        if isinstance(version, int):
            if version < document.version:
                self._stale_publication_count += 1
                return False
            if version > document.version:
                self._future_publication_count += 1
                return False

        raw_items = diagnostics[: self._max_raw_diagnostics_per_publication]
        self._omitted_diagnostic_count += max(len(diagnostics) - len(raw_items), 0)
        received_at = self._clock()
        normalized: dict[Hashable, Item] = {}
        for item in raw_items:
            diagnostic, truncated_values = normalize(item, received_at)
            self._truncated_value_count += truncated_values
            if diagnostic is None:
                self._omitted_diagnostic_count += 1
                continue
            normalized.setdefault(identity(diagnostic), diagnostic)

        candidates = sorted(normalized.values(), key=order)
        retained: list[Item] = []
        characters = document_characters()
        item_limit = min(
            self._max_diagnostics_per_document,
            self._max_total_diagnostics,
        )
        for diagnostic in candidates:
            cost = item_characters(diagnostic)
            if (
                len(retained) >= item_limit
                or characters + cost > self._max_total_characters
            ):
                self._omitted_diagnostic_count += 1
                continue
            retained.append(diagnostic)
            characters += cost

        self._remove(key)
        if retained:
            publication = make_publication(
                runtime_id, uri, document.version, tuple(retained), characters
            )
            self._entries[key] = publication
            self._diagnostic_count += len(publication.diagnostics)
            self._total_characters += publication.characters
            self._enforce_total_limits()
        return True

    def current(self, *, runtime_id: int | None = None) -> tuple[Item, ...]:
        self._prune_obsolete(runtime_id)
        return tuple(
            diagnostic
            for publication in self._entries.values()
            if runtime_id is None or publication.runtime_id == runtime_id
            for diagnostic in publication.diagnostics
        )

    def counts(self, runtime_id: int) -> tuple[int, int]:
        self._prune_obsolete(runtime_id)
        publications = tuple(
            publication
            for publication in self._entries.values()
            if publication.runtime_id == runtime_id
        )
        return len(publications), sum(
            len(publication.diagnostics) for publication in publications
        )

    def release_runtime(self, runtime_id: int) -> None:
        for key in tuple(self._entries):
            if key[0] == runtime_id:
                self._remove(key)

    def _enforce_total_limits(self) -> None:
        while (
            len(self._entries) > self._max_documents
            or self._diagnostic_count > self._max_total_diagnostics
            or self._total_characters > self._max_total_characters
        ):
            _key, publication = self._entries.popitem(last=False)
            self._diagnostic_count -= len(publication.diagnostics)
            self._total_characters -= publication.characters
            self._omitted_diagnostic_count += len(publication.diagnostics)
            self._evicted_document_count += 1

    def _remove(self, key: tuple[int, str]) -> None:
        publication = self._entries.pop(key, None)
        if publication is None:
            return
        self._diagnostic_count -= len(publication.diagnostics)
        self._total_characters -= publication.characters

    def _prune_obsolete(self, runtime_id: int | None = None) -> None:
        for key, publication in tuple(self._entries.items()):
            if runtime_id is not None and publication.runtime_id != runtime_id:
                continue
            document = self._document_lookup(publication.runtime_id, publication.uri)
            if document is None or document.version != publication.document_version:
                self._remove(key)
