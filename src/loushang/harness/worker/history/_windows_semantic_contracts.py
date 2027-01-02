"""Borrowed immutable facts for Windows history reconstruction, without IO authority."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol

from loushang.harness.plugin_management.records import PluginPackageRevisionRefV1
from loushang.harness.worker._windows_provisioning_journal import (
    WindowsWorkerProvisioningAttemptV1,
)
from loushang.harness.worker.activation_state_journal import _StateRecord
from loushang.harness.worker.history._activation import _RetainedAttemptFields
from loushang.harness.worker.history._opt_in import _OptInDecisionMethods
from loushang.harness.worker.history._receipts import _ReceiptRecordMethods
from loushang.harness.worker.history._windows_recovery import (
    WindowsRecoveryAttemptV1,
    _WindowsOfflineRecoveryMethods,
)
from loushang.harness.worker.journal import WorkerAttemptRecordV1


class _SourceFileFacts(Protocol):
    @property
    def name(self) -> str: ...
    @property
    def size(self) -> int: ...
    @property
    def sha256_digest(self) -> str: ...


class _SourceFacts(Protocol):
    @property
    def scope_id(self) -> str: ...
    @property
    def store_id(self) -> str: ...
    @property
    def snapshot_digest(self) -> str: ...
    @property
    def files(self) -> tuple[_SourceFileFacts, ...]: ...
    @property
    def lease_owner_revision(self) -> int: ...
    def to_dict(self) -> dict[str, object]: ...


class _LaunchIntentFacts(Protocol):
    @property
    def fingerprint(self) -> str: ...
    @property
    def attempt_id(self) -> str: ...
    @property
    def stage_identity(self) -> tuple[int, int]: ...
    @property
    def receipt_fingerprint(self) -> str: ...
    @property
    def request_fingerprint(self) -> str: ...
    @property
    def identity_fingerprint(self) -> str: ...
    def to_dict(self) -> dict[str, object]: ...
    def to_bytes(self) -> bytes: ...


class _WorkerBackupObservationFacts(Protocol):
    @property
    def attempt_id(self) -> str: ...
    @property
    def owner_revision(self) -> str: ...
    @property
    def worker_backup_supported(self) -> bool: ...
    @property
    def references(self) -> tuple[object, ...]: ...


@dataclass(frozen=True, init=False, repr=False, eq=False)
class _RecoveryFacts(_WindowsOfflineRecoveryMethods):
    """Snapshot assembled by the Package recovery owner under its read guards."""

    __slots__ = ()
    store_id: str
    lease_owner_revision: int
    attempts: tuple[WindowsRecoveryAttemptV1, ...]
    opt_in_decisions: tuple[_OptInDecisionMethods, ...]
    receipt_records: tuple[_ReceiptRecordMethods, ...]
    supervisor_records: tuple[WorkerAttemptRecordV1, ...]
    activation_state_owner_present: bool
    activation_state_revision: int
    retained_activation_attempts: tuple[_RetainedAttemptFields, ...]
    native_job_absence: tuple[tuple[str, bool | None], ...]
    gc_reservation_revision: int
    gc_revision_refs: frozenset[PluginPackageRevisionRefV1]
    worker_backup_observations: tuple[_WorkerBackupObservationFacts, ...]
    activation_state_records: tuple[_StateRecord, ...] = ()
    launch_intents: tuple[_LaunchIntentFacts, ...] = ()
    native_provisioning_attempts: tuple[WindowsWorkerProvisioningAttemptV1, ...] = ()


_DIGEST = re.compile(r"[0-9a-f]{64}\Z")
_ATTEMPT = re.compile(r"[0-9a-f]{32}\Z")


def find_unique_worker_attempt(
    attempts: tuple[WindowsRecoveryAttemptV1, ...], attempt_id: str
) -> WindowsRecoveryAttemptV1 | None:
    """Return a matching attempt only when the inventory identifies exactly one."""
    matches = tuple(item for item in attempts if item.attempt_id == attempt_id)
    return matches[0] if len(matches) == 1 else None


def native_attempts_for(
    attempts: tuple[WindowsWorkerProvisioningAttemptV1, ...], attempt_id: str
) -> tuple[WindowsWorkerProvisioningAttemptV1, ...]:
    return tuple(item for item in attempts if item.attempt_id == attempt_id)


def native_attempt_history_matches(
    provisioned: WindowsWorkerProvisioningAttemptV1,
    attempt: WindowsRecoveryAttemptV1,
    *,
    phase: str | None,
    revision: int | None,
) -> bool:
    return (
        provisioned.phase == phase
        and provisioned.state_revision == revision
        and provisioned.phase_history == attempt.native_phase_history
        and provisioned.witness_present_history == attempt.native_witness_present_history
    )


def native_attempt_identity_matches(
    identity: Mapping[str, object],
    attempt: WindowsRecoveryAttemptV1,
    receipt: _ReceiptRecordMethods,
    *,
    request_fingerprint: str | None,
) -> bool:
    policy = receipt.receipt.policy
    return (
        identity["workerRequestFingerprint"] == request_fingerprint
        and identity["receiptFingerprint"] == receipt.receipt.fingerprint
        and identity["jobObjectName"] == attempt.native_job_name
        and identity["nativeProfileId"] == policy.native_profile_id
        and identity["nativeProfileCatalogRevision"] == policy.native_profile_catalog_revision
    )


def native_matches_intent(
    attempt: WindowsRecoveryAttemptV1, intent: _LaunchIntentFacts
) -> bool:
    if (
        attempt.native_worker_request_fingerprint != intent.request_fingerprint
        or attempt.native_receipt_fingerprint != intent.receipt_fingerprint
    ):
        return False
    return True


def launch_matches_intent(
    attempt: WindowsRecoveryAttemptV1, intent: _LaunchIntentFacts
) -> bool:
    if (
        attempt.launch_request_fingerprint != intent.request_fingerprint
        or attempt.launch_receipt_fingerprint != intent.receipt_fingerprint
        or attempt.launch_identity_fingerprint != intent.identity_fingerprint
    ):
        return False
    return True


def no_effect_history_matches(
    attempt: WindowsRecoveryAttemptV1, *, settled: bool
) -> bool:
    phases = ("reserved", "settled") if settled else ("reserved",)
    if (
        attempt.native_phase != phases[-1]
        or attempt.native_revision != len(phases)
        or attempt.native_phase_history != phases
        or attempt.native_witness_present_history != (False,) * len(phases)
        or attempt.supervisor_phase is not None
        or attempt.supervisor_revision is not None
        or attempt.supervisor_process_settled is not None
        or attempt.supervisor_identity_fingerprint is not None
    ):
        return False
    return True


class _WindowsHistorySemanticFacts(Protocol):
    @property
    def source_snapshot(self) -> _SourceFacts: ...
    @property
    def offline_recovery(self) -> _RecoveryFacts: ...
    @property
    def desired_inventory_revision(self) -> int | None: ...
    @property
    def desired_history_digest(self) -> str | None: ...


class _WindowsPreparationFacts(Protocol):
    def require_semantic_read(
        self, semantic: _WindowsHistorySemanticFacts
    ) -> None: ...
