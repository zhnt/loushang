"""Pure Coding Resume comparison of historical and current composition facts.

This result can seed planning. It cannot admit a writable Session, grant
authority, or substitute for the current Plugin and Resource owners' selection.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from loushang.coding.composition.plan import CODING_PRODUCT_ID
from loushang.coding.composition.sets import (
    CodingCompositionSetPlan,
    resolve_coding_composition_set,
)
from loushang.harness.session._coding_resume_history import CodingResumeHistoryPreview
from loushang.harness.session._resume_continuation import (
    compare_resume_composition,
)
from loushang.harness.session.composition_evidence import CodingCompositionProvenanceV1


@dataclass(frozen=True, slots=True)
class CodingResumeCompositionComparisonV1:
    status: Literal["same", "changed", "legacy_unknown", "unavailable"]
    origin: CodingCompositionProvenanceV1 | None
    candidate_set_id: str
    candidate_fingerprint: str
    difference_codes: tuple[str, ...] = ()
    reason_codes: tuple[str, ...] = ()


def compare_coding_resume_composition(
    history: CodingResumeHistoryPreview,
    current: CodingCompositionSetPlan,
) -> CodingResumeCompositionComparisonV1:
    """Compare one owner-selected canonical set with bounded history evidence.

    Unknown Binding or damaged ancestry blocks this planning comparison; it
    remains viewable history. A `same` result says only that this one static
    composition request matches, not that present execution is authorized.
    """

    return compare_resume_composition(
        history, current,
        history_type=CodingResumeHistoryPreview,
        composition_type=CodingCompositionSetPlan,
        resolve=resolve_coding_composition_set,
        product_id=CODING_PRODUCT_ID,
        label="Coding Resume",
        make_comparison=CodingResumeCompositionComparisonV1,
    )


__all__ = [
    "CodingResumeCompositionComparisonV1",
    "compare_coding_resume_composition",
]
