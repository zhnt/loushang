"""Coding Product inputs and public entry points for Windows Worker recovery reads."""

from __future__ import annotations

from typing import Literal as Literal

# Retained records resolve their annotations through this published SDK module.
from loushang.harness.package_product._backup_topology import (
    CodingWorkerBackupReferenceObservationV1 as CodingWorkerBackupReferenceObservationV1,
)
from loushang.harness.package_product._coding_backup_topology import (
    observe_coding_worker_backup_references_under_gc_guard,
)
from loushang.harness.package_product._coding_windows_worker_launch_intent import (
    CodingWindowsWorkerLaunchIntentV1 as CodingWindowsWorkerLaunchIntentV1,
)
from loushang.harness.package_product._coding_windows_worker_recovery_inventory import (
    _RECOVERY_ADMISSION,
)
from loushang.harness.package_product._coding_windows_worker_recovery_inventory import (
    CodingWindowsWorkerAttemptGcObservationV1 as CodingWindowsWorkerAttemptGcObservationV1,
)
from loushang.harness.package_product._coding_windows_worker_recovery_inventory import (
    CodingWindowsWorkerAttemptReferenceV1 as CodingWindowsWorkerAttemptReferenceV1,
)
from loushang.harness.package_product._coding_windows_worker_recovery_inventory import (
    CodingWindowsWorkerOfflineRecoverySnapshotV1 as CodingWindowsWorkerOfflineRecoverySnapshotV1,
)
from loushang.harness.package_product._coding_windows_worker_recovery_inventory import (
    CodingWindowsWorkerRecoveryAdmissionError as CodingWindowsWorkerRecoveryAdmissionError,
)
from loushang.harness.package_product._coding_windows_worker_recovery_inventory import (
    CodingWindowsWorkerRecoveryAttemptV1 as CodingWindowsWorkerRecoveryAttemptV1,
)
from loushang.harness.package_product._coding_windows_worker_retirement import (
    bind_windows_worker_stage_recovery,
)
from loushang.harness.worker.history._activation import (
    CodingProductWorkerRetainedAttemptV1 as CodingProductWorkerRetainedAttemptV1,
)
from loushang.harness.worker.history._opt_in import (
    CodingWorkerOptInDecisionV1 as CodingWorkerOptInDecisionV1,
)
from loushang.harness.worker.history._receipts import (
    CodingWorkerReceiptRecordV1 as CodingWorkerReceiptRecordV1,
)

__all__ = [
    "CodingWindowsWorkerRecoveryAdmissionError",
    "CodingWindowsWorkerAttemptGcObservationV1",
    "CodingWindowsWorkerAttemptReferenceV1",
    "CodingWindowsWorkerRecoveryAttemptV1",
    "CodingWindowsWorkerOfflineRecoverySnapshotV1",
    "inspect_coding_windows_product_worker_offline_recovery",
    "inspect_coding_windows_product_worker_attempt_references",
    "inspect_coding_windows_product_worker_attempt_gc_observations",
    "inspect_coding_windows_product_worker_recovery_inventory",
    "require_coding_windows_worker_current_attempt",
]


require_coding_windows_worker_current_attempt = _RECOVERY_ADMISSION.require_current
require_coding_windows_worker_native_release_attempt = (
    _RECOVERY_ADMISSION.require_native_release
)
require_coding_windows_worker_terminal_cleanup_attempt = (
    _RECOVERY_ADMISSION.require_terminal_cleanup
)


_HISTORY_INVENTORY, _STAGE_REVIEWS, _retirements = bind_windows_worker_stage_recovery(
    observe_backup=observe_coding_worker_backup_references_under_gc_guard,
)


# The compatibility entries and native operator use the same stage owners.
_NORMAL_STAGE_RETIREMENT = _retirements.complete
retire_coding_windows_product_worker_complete_stage = _NORMAL_STAGE_RETIREMENT.retire
_PARTIAL_STAGE = _retirements.partial
_CRASH_STAGE = _retirements.crash
_UNLAUNCHED_STAGE = _retirements.unlaunched
_retirement_proofs = _retirements.proofs


def _load_cleanup_evidence_type():
    from .product_worker_windows_cleanup_evidence import (
        CodingWindowsWorkerCleanupEvidenceAuthority,
    )

    return CodingWindowsWorkerCleanupEvidenceAuthority


_open_crash_recovery, _RECOVER_CRASH = _retirements.bind_crash_recovery(
    _load_cleanup_evidence_type,
)


inspect_coding_windows_product_worker_recovery_inventory = (
    _HISTORY_INVENTORY.inspect_inventory
)
inspect_coding_windows_product_worker_attempt_references = (
    _HISTORY_INVENTORY.inspect_references
)
inspect_coding_windows_product_worker_attempt_gc_observations = (
    _HISTORY_INVENTORY.inspect_gc_observations
)
inspect_coding_windows_product_worker_offline_recovery = (
    _HISTORY_INVENTORY.inspect_offline
)
