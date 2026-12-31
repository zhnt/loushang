"""Compose native Worker custody with a single transcript discovery."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from typing import TYPE_CHECKING, Self

from loushang.harness.package_product.worker.authority.receipts import (
    _CodingPosixWorkerReceiptCustody,
    _CodingWindowsWorkerReceiptCustody,
    _PosixWorkerPreparationBindings,
    _WindowsWorkerPreparationBindings,
)
from loushang.harness.package_product.worker.authority.selection import (
    _CodingWorkerTranscriptDiscovery,
    bind_worker_transcript_discovery,
)
from loushang.harness.transcript._attached_discovery import _AttachedTranscriptReadPort
from loushang.harness.worker._ordinary_prepare import _Evidence

if TYPE_CHECKING:
    from loushang.harness.package_product.worker.posix.journals import (
        CodingPosixPayloadProgram,
        CodingPosixProductWorkerStartGate,
    )

    from .._coding_windows_worker_retirement import _CodingWindowsWorkerCleanupEvidence


def bind_coding_windows_worker_preparation(
    *,
    evidence: Callable[..., _Evidence],
    receipt_owner_type: type[object],
) -> _WindowsWorkerPreparationBindings:
    """Bind the full Windows attempt to its original Product history owners."""
    from loushang.harness.package_product.worker.windows.activation_state_journal import (
        CodingWindowsWorkerActivationStateStore,
    )
    from loushang.harness.package_product.worker.windows.launch_intent import (
        _INTENT_RECORDS,
    )
    from loushang.harness.package_product.worker.windows.recovery_inventory import (
        bind_coding_windows_payload,
    )
    from loushang.harness.package_product.worker.windows.supervisor_journal import (
        CodingWindowsProductWorkerSupervisorJournal,
    )

    from .._coding_windows_worker_retirement import (
        _HISTORY_INVENTORY,
        CodingWindowsProductWorkerProvisioningStateStore,
    )

    payload = bind_coding_windows_payload(
        receipt_owner_type=receipt_owner_type,
        histories=_HISTORY_INVENTORY,
    )
    return _WindowsWorkerPreparationBindings(
        open_state=CodingWindowsWorkerActivationStateStore,
        open_supervisor=CodingWindowsProductWorkerSupervisorJournal,
        evidence=evidence,
        payload=payload,
        commit_intent=partial(_INTENT_RECORDS.commit_bound, payload_program=payload),
        open_provisioning=CodingWindowsProductWorkerProvisioningStateStore,
    )


def bind_coding_windows_receipt_owner(
    discovery: type[_CodingWorkerTranscriptDiscovery],
    *,
    module: str,
) -> tuple[
    type[_CodingWindowsWorkerReceiptCustody],
    type[_CodingWindowsWorkerCleanupEvidence[_CodingWindowsWorkerReceiptCustody]],
    _WindowsWorkerPreparationBindings,
]:
    """Join the receipt, cleanup evidence, and native preparation to one transcript type."""
    from .._coding_windows_worker_retirement import _CodingWindowsWorkerCleanupEvidence

    class CodingWindowsWorkerProductReceiptOwner(_CodingWindowsWorkerReceiptCustody):
        _receipt_discovery = discovery

    receipt_owner = CodingWindowsWorkerProductReceiptOwner
    receipt_owner.__qualname__ = receipt_owner.__name__
    receipt_owner.__module__ = module

    class CodingWindowsWorkerCleanupEvidenceAuthority(
        _CodingWindowsWorkerCleanupEvidence[_CodingWindowsWorkerReceiptCustody],
    ):
        _cleanup_receipt_owner_type = receipt_owner

    CodingWindowsWorkerCleanupEvidenceAuthority.__qualname__ = (
        "CodingWindowsWorkerCleanupEvidenceAuthority"
    )
    CodingWindowsWorkerCleanupEvidenceAuthority.__module__ = receipt_owner.__module__
    preparation = bind_coding_windows_worker_preparation(
        evidence=CodingWindowsWorkerCleanupEvidenceAuthority,
        receipt_owner_type=receipt_owner,
    )
    receipt_owner._preparation = preparation
    return receipt_owner, CodingWindowsWorkerCleanupEvidenceAuthority, preparation


@dataclass(frozen=True, slots=True)
class WorkerReceiptPreparation:
    """Join the two native receipt routes to one admitted transcript type."""

    discovery: type[_CodingWorkerTranscriptDiscovery]
    posix_owner: type[_CodingPosixWorkerReceiptCustody]
    posix_start_gate: type[
        CodingPosixProductWorkerStartGate[_CodingPosixWorkerReceiptCustody]
    ]
    posix_payload: CodingPosixPayloadProgram
    posix_preparation: _PosixWorkerPreparationBindings
    windows_owner: type[_CodingWindowsWorkerReceiptCustody]
    windows_evidence: type[
        _CodingWindowsWorkerCleanupEvidence[_CodingWindowsWorkerReceiptCustody]
    ]
    windows_preparation: _WindowsWorkerPreparationBindings

    @classmethod
    def bind(
        cls,
        transcript: type[_AttachedTranscriptReadPort],
        *,
        module: str,
    ) -> Self:
        from loushang.harness.package_product.worker.posix.journals import (
            bind_coding_posix_receipt_owner,
        )

        discovery = bind_worker_transcript_discovery(transcript)
        posix = bind_coding_posix_receipt_owner(discovery, module=module)
        windows = bind_coding_windows_receipt_owner(discovery, module=module)
        return cls(discovery, *posix, *windows)

    @property
    def owner_types(self) -> tuple[type[object], type[object]]:
        return self.posix_owner, self.windows_owner
