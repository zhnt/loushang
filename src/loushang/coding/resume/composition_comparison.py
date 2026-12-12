"""Coding bindings for the Harness Resume comparison and its original result."""

from __future__ import annotations

from functools import partial

from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.coding.composition.sets import (
    CodingCompositionSetPlan,
    resolve_coding_composition_set,
)
from loushang.harness.session._coding_resume_history import CodingResumeHistoryPreview
from loushang.harness.session._resume_continuation import (
    CodingResumeCompositionComparisonV1 as CodingResumeCompositionComparisonV1,
)
from loushang.harness.session._resume_continuation import (
    compare_resume_composition,
)

_compare_composition = partial(
    compare_resume_composition,
    history_type=CodingResumeHistoryPreview,
    composition_type=CodingCompositionSetPlan,
    resolve=resolve_coding_composition_set,
    product_id=CODING_PRODUCT_ID,
    label="Coding Resume",
    make_comparison=CodingResumeCompositionComparisonV1,
)

def compare_coding_resume_composition(
    history: CodingResumeHistoryPreview,
    current: CodingCompositionSetPlan,
) -> CodingResumeCompositionComparisonV1:
    """Compare retained history with the current canonical Coding composition."""
    return _compare_composition(history, current)


__all__ = [
    "CodingResumeCompositionComparisonV1",
    "compare_coding_resume_composition",
]
