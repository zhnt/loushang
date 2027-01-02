"""Session-owned identity of the canonical Coding composition request."""

from __future__ import annotations

from loushang.coding.composition.sets import (
    CodingCompositionSetPlan,
    resolve_coding_composition_set,
)
from loushang.foundation.json import JSONValue
from loushang.harness.session.composition_evidence import (
    CODING_COMPOSITION_HEADER_KEY,
    CODING_COMPOSITION_STARTUP_TYPE,
    CodingCompositionProvenanceV1,
)
from loushang.harness.session.composition_evidence import (
    CODING_COMPOSITION_STARTUP_EVIDENCE as _COMPOSITION_STARTUP,
)


def composition_header_metadata(plan: CodingCompositionSetPlan) -> dict[str, JSONValue]:
    return _COMPOSITION_STARTUP.write_header(
        plan, resolve=resolve_coding_composition_set,
        noncanonical="Coding composition header requires a canonical plan",
    )


__all__ = [
    "CODING_COMPOSITION_HEADER_KEY",
    "CODING_COMPOSITION_STARTUP_TYPE",
    "CodingCompositionProvenanceV1",
    "composition_header_metadata",
]
