"""Bounded readiness evidence shared by Coding Worker and AppHost probes."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.worker._product_attempt_lifecycle import (
    _WorkerReadiness,
    _WorkerReadinessStatus,
)

CODING_PRODUCT_WORKER_CANARY_VERSION = 1
CodingWorkerCanaryReadiness = _WorkerReadiness


@dataclass(frozen=True, slots=True)
class CodingProductWorkerCanaryStatusV1(_WorkerReadinessStatus):
    """Bounded pathless readiness projection for the Coding canary."""

    readiness: CodingWorkerCanaryReadiness
    status_version: int = CODING_PRODUCT_WORKER_CANARY_VERSION
    _status_label = "Coding Worker canary"
    _expected_status_version = CODING_PRODUCT_WORKER_CANARY_VERSION


# Retain the public field annotations after the dataclass has inherited defaults.
CodingProductWorkerCanaryStatusV1.__annotations__ = {
    **_WorkerReadinessStatus.__annotations__,
    **CodingProductWorkerCanaryStatusV1.__annotations__,
}
