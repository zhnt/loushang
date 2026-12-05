"""Bind Coding Resume intent context to the original Worker C5 owner."""

from __future__ import annotations

from loushang.coding.resume.activation_attempt import (
    CodingActivationAttemptV1,
    CodingResumeRecoveryRequired,
)
from loushang.coding.resume.activation_attempt_v2 import (
    CodingActivationAttemptV2,
)
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.product_activation import (
    WORKER_RESUME_EFFECT_OWNER_ID as WORKER_RESUME_EFFECT_OWNER_ID,
)
from loushang.harness.worker.product_activation import (
    _WorkerResumeSettlementMethods,
)


class CodingWorkerResumeParentError(WorkerOperationError):
    pass


def _parent_failure(code: str) -> CodingWorkerResumeParentError:
    return CodingWorkerResumeParentError("coding_worker_resume_" + code)


class CodingWorkerResumeSettlementBinding(_WorkerResumeSettlementMethods):
    """Bind Coding intent policy to the original Worker C5 settlement owner."""

    _invalid_settlement_inputs = "Coding Worker Resume settlement inputs are invalid"
    _invalid_settlement_owner = "Coding Worker Resume settlement owner is invalid"
    _settlement_failure = staticmethod(_parent_failure)

    def require_current(self, attempt: CodingActivationAttemptV2) -> None:
        """Require sealed exact membership and current live or cleanup proof."""

        _require_coding_worker_resume_settlement(attempt, self, require_unique=False)


def _require_coding_worker_resume_settlement(
    attempt: CodingActivationAttemptV1,
    settlement: CodingWorkerResumeSettlementBinding | None,
    *,
    require_unique: bool = True,
) -> None:
    _WorkerResumeSettlementMethods.require_intent_settlement(
        attempt if type(attempt) is CodingActivationAttemptV2 else None,
        settlement,
        require_unique=require_unique,
        unsupported=lambda: CodingResumeRecoveryRequired("input.effect_owner_set_unsupported"),
        failure=lambda _code: CodingResumeRecoveryRequired("input.effect_settlement_unknown"),
    )


__all__ = [
    "CodingWorkerResumeParentError",
    "CodingWorkerResumeSettlementBinding",
]
