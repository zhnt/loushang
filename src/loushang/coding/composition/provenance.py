"""Session-owned identity of the canonical Coding composition request."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from loushang.coding.composition.sets import (
    CodingCompositionSetPlan,
    resolve_coding_composition_set,
)
from loushang.foundation.json import JSONValue
from loushang.harness.session.composition_evidence import (
    CODING_COMPOSITION_HEADER_KEY,
    CODING_COMPOSITION_STARTUP_TYPE,
    CodingCompositionProvenanceV1,
    read_coding_composition_provenance,
)
from loushang.harness.session.composition_evidence import (
    CODING_COMPOSITION_STARTUP_EVIDENCE as _COMPOSITION_STARTUP,
)


def composition_header_metadata(plan: CodingCompositionSetPlan) -> dict[str, JSONValue]:
    return _COMPOSITION_STARTUP.write_header(
        plan, resolve=resolve_coding_composition_set,
        noncanonical="Coding composition header requires a canonical plan",
    )


def historical_composition_provenance(
    metadata: Mapping[str, object],
) -> CodingCompositionProvenanceV1 | None:
    """Decode the original Header as evidence without resolving today's plan."""

    return read_coding_composition_provenance(metadata)


def pinned_composition_plan(metadata: Mapping[str, object]) -> CodingCompositionSetPlan | None:
    """Resolve an exact current plan for the legacy writable startup gate."""

    return _COMPOSITION_STARTUP.resolve_pinned_plan(
        metadata, resolve=resolve_coding_composition_set,
    )


def startup_composition_record(entries: Iterable[object]) -> dict[str, object] | None:
    """Read a receipt for the existing exact-current writable startup gate."""

    return _COMPOSITION_STARTUP.read_current_receipt(
        entries, resolve=resolve_coding_composition_set,
    )


def historical_startup_composition_record(
    entries: Iterable[object],
) -> dict[str, object] | None:
    """Decode a historical receipt without consulting the current set registry."""

    return _COMPOSITION_STARTUP.read_receipt(entries)


__all__ = [
    "CODING_COMPOSITION_HEADER_KEY",
    "CODING_COMPOSITION_STARTUP_TYPE",
    "CodingCompositionProvenanceV1",
    "composition_header_metadata",
    "historical_composition_provenance",
    "historical_startup_composition_record",
    "pinned_composition_plan",
    "startup_composition_record",
]
