"""Compatibility binding for an explicitly selected Package Product Worker attempt."""

from __future__ import annotations

from collections.abc import Callable
from functools import partial
from typing import Protocol
from typing import Literal as Literal

from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.transcript.discovery import SessionDiscoveryMetadata
from loushang.harness.worker import (
    CapabilityWorkerAuthorityV1,
    CapabilityWorkerBindingV1,
    ManagedWorkerLaunchRequestV1,
    ManagedWorkerSessionLaunchPort,
    WorkerSupervisor,
)
from loushang.harness.worker._coding_canary_status import (
    CODING_PRODUCT_WORKER_CANARY_VERSION,
    CodingProductWorkerCanaryStatusV1,
)
from loushang.harness.worker._coding_canary_status import (
    CodingWorkerCanaryReadiness as CodingWorkerCanaryReadiness,
)
from loushang.harness.worker._native_profile_bridge import (
    _WindowsLpacProductWorkerProfilePlan,
)
from loushang.harness.worker._product_attempt_lifecycle import (
    _bind_product_worker_attempt,
    _ProductWorkerAttemptLifecycle,
    _WorkerCleanupPort,
    _WorkerDomainPort,
    _WorkerRecoveryPort,
)
from loushang.harness.worker._product_attempt_lifecycle import (
    _project_worker_attempt_status as _project_worker_attempt_status,
)
from loushang.harness.worker.product_activation import (
    ProductWorkerActivationAuthorityPort,
    ProductWorkerActivationPolicyV1,
    ProductWorkerActivationReceiptV1,
)

from loushang.harness.worker.product_activation import (
    _POSIX_QUERY_CONTAINED_PROFILE_ID as CODING_PRODUCT_WORKER_NATIVE_PROFILE_ID,
)
from loushang.harness.worker.product_activation import (
    _WINDOWS_LPAC_PROFILE_ID as CODING_PRODUCT_WORKER_WINDOWS_NATIVE_PROFILE_ID,
)

from ._posix_worker_journals import CodingPosixProductWorkerStartGate, CodingWorkerStartGateError
from ._worker_product_authority import (
    _CodingPosixWorkerReceiptCustody,
    coding_product_worker_session_fingerprint,
)

CODING_PRODUCT_ID = "coding"

CODING_PRODUCT_WORKER_CANARY_ENTRYPOINTS = ("cli", "product", "tui")
CODING_PRODUCT_WORKER_NATIVE_PROFILE_IDS = (
    CODING_PRODUCT_WORKER_NATIVE_PROFILE_ID,
    CODING_PRODUCT_WORKER_WINDOWS_NATIVE_PROFILE_ID,
)


class CodingProductWorkerCanaryError(RuntimeError):
    """Stable, redacted Product-composition failure."""

    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code


class CodingProductWorkerCanaryDomainPort(_WorkerDomainPort, Protocol):
    "Capability-owner operations needed by the Product composition."


class CodingProductWorkerCleanupPort(_WorkerCleanupPort, Protocol):
    "Platform owner that records settlement or durable cleanup debt."


class CodingProductWorkerRecoveryPort(_WorkerRecoveryPort, Protocol):
    "Durable recovery drill owned by the injected lifecycle authorities."


class CodingProductWorkerCanary(
    _ProductWorkerAttemptLifecycle[CodingProductWorkerCanaryStatusV1]
):
    """One selected attempt shared by every canary-capable Coding entrypoint."""

    _status_type = CodingProductWorkerCanaryStatusV1

    _entrypoints = CODING_PRODUCT_WORKER_CANARY_ENTRYPOINTS
    _lifecycle_code_prefix = "coding_"
    _make_lifecycle_error = staticmethod(CodingProductWorkerCanaryError)
    _lifecycle_messages = {
        "entrypoint_unsupported": "Coding entrypoint cannot activate the Worker canary",
        "closed": "Coding Worker canary is closed",
        "gate_consumed": "Coding Worker gated attempt is no longer available",
        "required_start": "Required Coding Worker canary is unavailable",
        "cleanup_contract": "Coding Worker cleanup contract is unsupported",
        "native_settlement": "Coding Worker native containment is unsettled",
        "required_rejected": "Required Coding Worker canary was rejected",
        "composition": "Coding Worker canary composition is incomplete",
        "recovery_incomplete": "Coding Worker recovery evidence is incomplete",
    }


def bind_coding_product_worker_canary(
    *,
    policy: ProductWorkerActivationPolicyV1 | None = None,
    receipt: ProductWorkerActivationReceiptV1 | None = None,
    session_discovery: SessionDiscoveryMetadata | None = None,
    validate_product_session: Callable[[], None] | None = None,
    authority: ProductWorkerActivationAuthorityPort | None = None,
    evidence_authority: object | None = None,
    trusted_evidence_authority_id: str | None = None,
    trusted_evidence_authority_fingerprint: str | None = None,
    activation_state_store: object | None = None,
    restart_budget: int = 3,
    supervisor: WorkerSupervisor | None = None,
    worker_request: ManagedWorkerLaunchRequestV1 | None = None,
    current_owner: ManagedWorkerSessionLaunchPort | None = None,
    hosting: object | None = None,
    containment_launcher_path: str | None = None,
    containment_launcher_sha256: str | None = None,
    containment_profile_sha256: str | None = None,
    start_gate: CodingPosixProductWorkerStartGate[_CodingPosixWorkerReceiptCustody] | None = None,
    windows_lpac_plan: _WindowsLpacProductWorkerProfilePlan | None = None,
    windows_platform_imports: tuple[str, ...] | None = None,
    native_provisioning_state_store: object | None = None,
    capability_binding: CapabilityWorkerBindingV1 | None = None,
    capability_authority_reader: Callable[[], CapabilityWorkerAuthorityV1]
    | None = None,
    domain: CodingProductWorkerCanaryDomainPort | None = None,
    cleanup: CodingProductWorkerCleanupPort | None = None,
    recovery: CodingProductWorkerRecoveryPort | None = None,
    host_identity: str | None = None,
    boot_identity: str | None = None,
) -> CodingProductWorkerCanary:
    """Bind the sole explicit Coding Product canary; omission remains Current."""

    return _bind_product_worker_attempt(
        **locals(),
        attempt_type=CodingProductWorkerCanary,
        product_id=CODING_PRODUCT_ID,
        product_label="Coding",
        session_fingerprint=coding_product_worker_session_fingerprint,
        posix_profile_id=CODING_PRODUCT_WORKER_NATIVE_PROFILE_ID,
        windows_profile_id=CODING_PRODUCT_WORKER_WINDOWS_NATIVE_PROFILE_ID,
        failure=_canary_native_failure,
        error_code_prefix="coding_",
        start_gate_types=partial(_coding_start_gate_types, authority),
    )


def _coding_start_gate_types(
    authority: ProductWorkerActivationAuthorityPort | None,
) -> tuple[type[CodingPosixProductWorkerStartGate] | None, type[RuntimeError]]:
    # The platform binding stores the exact gate constructor on the receipt owner.
    if isinstance(authority, _CodingPosixWorkerReceiptCustody):
        gate_type = authority._worker_preparation().start_gate
        if isinstance(gate_type, type) and issubclass(gate_type, CodingPosixProductWorkerStartGate):
            return gate_type, CodingWorkerStartGateError
    return None, CodingWorkerStartGateError


def _canary_native_failure(message: str, code: str) -> CodingProductWorkerCanaryError:
    return CodingProductWorkerCanaryError(f"Coding {message}", code=code)


__all__ = [
    "CODING_PRODUCT_WORKER_CANARY_ENTRYPOINTS",
    "CODING_PRODUCT_WORKER_CANARY_VERSION",
    "CODING_PRODUCT_WORKER_NATIVE_PROFILE_ID",
    "CODING_PRODUCT_WORKER_NATIVE_PROFILE_IDS",
    "CODING_PRODUCT_WORKER_WINDOWS_NATIVE_PROFILE_ID",
    "CodingProductWorkerCanary",
    "CodingProductWorkerCanaryDomainPort",
    "CodingProductWorkerCanaryError",
    "CodingProductWorkerCanaryStatusV1",
    "CodingProductWorkerCleanupPort",
    "CodingProductWorkerRecoveryPort",
    "bind_coding_product_worker_canary",
    "coding_product_worker_session_fingerprint",
]

for _value in (
    CodingProductWorkerCanary,
    CodingProductWorkerCanaryDomainPort,
    CodingProductWorkerCanaryError,
    CodingProductWorkerCleanupPort,
    CodingProductWorkerRecoveryPort,
    bind_coding_product_worker_canary,
):
    _restore_identity(_value, __name__, "loushang.coding.hosted._worker_canary", set())
