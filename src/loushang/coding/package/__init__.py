"""Coding Product package policies, records and operations."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from loushang.harness.session.product_composition_assembly import (
        OrdinaryWorkerSessionPreparation,
    )

    from .product_worker_session_composition import (
        CodingProductWorkerOrdinarySessionBinding,
    )


def load_ordinary_worker_preparation() -> OrdinaryWorkerSessionPreparation[CodingProductWorkerOrdinarySessionBinding]:
    from .product_worker_session_composition import _ORDINARY_WORKER

    return _ORDINARY_WORKER
