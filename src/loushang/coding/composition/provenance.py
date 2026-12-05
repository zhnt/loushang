"""Session-owned identity of the canonical Coding composition request."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from loushang.coding.composition.sets import (
    CodingCompositionSetPlan,
    resolve_coding_composition_set,
)
from loushang.foundation.json import JSONValue
from loushang.harness.session.composition_evidence import CompositionStartupEvidence

CODING_COMPOSITION_HEADER_KEY = "codingCompositionSetV1"
CODING_COMPOSITION_STARTUP_TYPE = "coding.composition-startup/v1"

_COMPOSITION_STARTUP = CompositionStartupEvidence(
    header_key=CODING_COMPOSITION_HEADER_KEY,
    extension_type=CODING_COMPOSITION_STARTUP_TYPE,
    label="Coding Session",
)


@dataclass(frozen=True, slots=True)
class CodingCompositionProvenanceV1:
    """Historical Session evidence, independent of the installed set registry."""

    set_id: str
    plan_fingerprint: str


def composition_header_metadata(plan: CodingCompositionSetPlan) -> dict[str, JSONValue]:
    return _COMPOSITION_STARTUP.write_header(
        plan, resolve=resolve_coding_composition_set,
        noncanonical="Coding composition header requires a canonical plan",
    )


def historical_composition_provenance(
    metadata: Mapping[str, object],
) -> CodingCompositionProvenanceV1 | None:
    """Decode the original Header as evidence without resolving today's plan."""

    identity = _COMPOSITION_STARTUP.read_header(metadata)
    return CodingCompositionProvenanceV1(*identity) if identity is not None else None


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
