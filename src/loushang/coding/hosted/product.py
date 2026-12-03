"""Default-dark Coding Product integration for the AppHost G8 join."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal, Protocol, cast

from loushang.apphost import (
    AdmissionGenerationSourceV1,
    OpenedProductCandidateV1,
    ProductCandidateValidatorV1,
    ProductProfileBindingV1,
    ProductRegistrationV1,
    ScopedProductRuntimeV1,
    SessionBindingKeyV1,
)
from loushang.apphost._ownership import _ProductBindingView, _read_product_binding
from loushang.coding.composition.plan import CODING_PRODUCT_ID
from loushang.coding.hosted._worker_canary import CodingProductWorkerCanaryStatusV1
from loushang.harness.worker import ProductWorkerActivationReceiptV1
from loushang.harness.worker._product_attempt_lifecycle import (
    _BoundProductWorkerAttempt,
    _ProductWorkerRuntimeJoin,
    _require_worker_join_receipt,
    _require_worker_join_status,
)

CODING_APPHOST_PRODUCT_JOIN_VERSION = 1

_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_ATTEMPT_ID = re.compile(r"[0-9a-f]{32}\Z")
_STATUS_CODE = re.compile(r"[a-z0-9](?:[a-z0-9._-]{0,127})\Z")


class CodingAppHostProductError(RuntimeError):
    """Stable Product-owned failure hidden by the AppHost error boundary."""

    def __init__(self, *, code: str) -> None:
        if not isinstance(code, str) or _STATUS_CODE.fullmatch(code) is None:
            raise ValueError("Coding AppHost Product error code is invalid")
        self.code = code
        super().__init__(code)


class CodingAppHostWorkerAttemptV1(Protocol):
    """Fresh Product-owned Worker attempt consumed by one AppHost binding."""

    @property
    def status(self) -> CodingProductWorkerCanaryStatusV1: ...

    def receipt_for_entrypoint(
        self,
        entrypoint: str,
    ) -> ProductWorkerActivationReceiptV1 | None: ...

    async def recover(self) -> tuple[str, ...]: ...

    async def start(
        self,
        *,
        correlation_id: str,
    ) -> CodingProductWorkerCanaryStatusV1: ...

    async def close(self) -> None: ...


class CodingAppHostWorkerAttemptFactoryV1(Protocol):
    """Synchronous effect-free minting seam for one unpublished attempt."""

    def create_attempt(
        self,
        *,
        binding_key: SessionBindingKeyV1,
        opaque_session_binding: object,
    ) -> CodingAppHostWorkerAttemptV1: ...


@dataclass(frozen=True, slots=True)
class CodingAppHostProductBindingV1:
    """Frozen non-owning Worker facts visible to Product profile adapters."""

    binding_key: SessionBindingKeyV1
    receipt_fingerprint: str
    attempt_id: str
    owner_generation: int
    required: bool
    requested_owner: Literal["hosting"]
    effective_owner: Literal["hosting"]
    readiness: Literal["ready", "degraded"]
    status_code: str
    join_version: int = CODING_APPHOST_PRODUCT_JOIN_VERSION

    def __post_init__(self) -> None:
        if type(self.binding_key) is not SessionBindingKeyV1:
            raise TypeError("Coding AppHost binding key is invalid")
        if _SHA256.fullmatch(self.receipt_fingerprint) is None:
            raise ValueError("Coding AppHost receipt fingerprint is invalid")
        if _ATTEMPT_ID.fullmatch(self.attempt_id) is None:
            raise ValueError("Coding AppHost attempt identity is invalid")
        if type(self.owner_generation) is not int or self.owner_generation < 1:
            raise ValueError("Coding AppHost owner generation is invalid")
        if type(self.required) is not bool:
            raise TypeError("Coding AppHost requiredness is invalid")
        if self.requested_owner != "hosting" or self.effective_owner != "hosting":
            raise ValueError("Coding AppHost Worker owner is invalid")
        if self.readiness not in {"ready", "degraded"}:
            raise ValueError("Coding AppHost readiness is invalid")
        if self.required and self.readiness != "ready":
            raise ValueError("Required Coding AppHost Worker is not ready")
        if _STATUS_CODE.fullmatch(self.status_code) is None:
            raise ValueError("Coding AppHost status code is invalid")
        if self.join_version != CODING_APPHOST_PRODUCT_JOIN_VERSION:
            raise ValueError("Coding AppHost Product join version is unsupported")


class _WorkerAttemptOwner(_BoundProductWorkerAttempt[CodingProductWorkerCanaryStatusV1]):
    __slots__ = ()
    _status_type = CodingProductWorkerCanaryStatusV1
    _failure = staticmethod(lambda reason: CodingAppHostProductError(code=f"coding_apphost_{reason}"))


class _CodingScopedProductRuntime:
    __slots__ = ("_attempt", "_profile")

    def __init__(
        self,
        attempt: _BoundProductWorkerAttempt[CodingProductWorkerCanaryStatusV1],
        binding: CodingAppHostProductBindingV1,
    ) -> None:
        self._attempt = attempt
        self._profile = _ProductBindingView(binding.binding_key, binding)

    @property
    def binding_key(self) -> SessionBindingKeyV1:
        return self._profile.binding_key

    @property
    def profile_binding(self) -> ProductProfileBindingV1:
        return self._profile

    async def close(self) -> None:
        await self._attempt.close()


class CodingAppHostProductFactoryV1(_ProductWorkerRuntimeJoin[CodingProductWorkerCanaryStatusV1]):
    """Concrete Coding Product factory implementing the default-dark G8 join."""

    __slots__ = ()
    _join_attempt_type = _WorkerAttemptOwner
    _join_error_type = CodingAppHostProductError
    _join_product_id = CODING_PRODUCT_ID
    _join_label = "Coding AppHost"

    def __init__(
        self,
        attempt_factory: CodingAppHostWorkerAttemptFactoryV1,
        *,
        correlation_id_factory: Callable[[], str] | None = None,
    ) -> None:
        super().__init__(attempt_factory, correlation_id_factory=correlation_id_factory)

    async def create_runtime(
        self,
        candidate: OpenedProductCandidateV1,
    ) -> ScopedProductRuntimeV1:
        return await self._create_worker_runtime(
            read_candidate=lambda: _read_product_binding(
                candidate, invalid=lambda: CodingAppHostProductError(code="coding_apphost_candidate_invalid"),
            ),
            require_receipt=_require_receipt_binding,
            bind_status=_bind_status,
            runtime_type=_CodingScopedProductRuntime,
        )


def coding_apphost_product_registration(
    *,
    generation_id: str,
    product_version: str,
    compatibility_id: str,
    supported_profile_ids: tuple[str, ...],
    admission_source: AdmissionGenerationSourceV1,
    candidate_validator: ProductCandidateValidatorV1,
    product_factory: CodingAppHostProductFactoryV1,
) -> ProductRegistrationV1:
    """Register one explicitly outer-owned Coding Product factory."""

    if type(product_factory) is not CodingAppHostProductFactoryV1:
        raise TypeError("Coding AppHost Product factory is invalid")
    return ProductRegistrationV1.for_generation(
        generation_id=generation_id,
        product_id=CODING_PRODUCT_ID,
        product_version=product_version,
        compatibility_id=compatibility_id,
        supported_profile_ids=supported_profile_ids,
        factory=product_factory,
        candidate_validator=candidate_validator,
        admission_source=admission_source,
    )


def _require_receipt_binding(
    receipt: ProductWorkerActivationReceiptV1,
    key: SessionBindingKeyV1,
) -> None:
    _require_worker_join_receipt(receipt, key, failure=_WorkerAttemptOwner._failure)


def _bind_status(
    key: SessionBindingKeyV1,
    receipt: ProductWorkerActivationReceiptV1,
    status: CodingProductWorkerCanaryStatusV1,
) -> CodingAppHostProductBindingV1:
    _require_worker_join_status(
        receipt, status, failure=_WorkerAttemptOwner._failure,
    )
    return CodingAppHostProductBindingV1(
        binding_key=key,
        receipt_fingerprint=receipt.fingerprint,
        attempt_id=cast(str, status.attempt_id),
        owner_generation=cast(int, status.owner_generation),
        required=status.required,
        requested_owner="hosting",
        effective_owner="hosting",
        readiness=cast(Literal["ready", "degraded"], status.readiness),
        status_code=status.code,
    )


__all__ = [
    "CODING_APPHOST_PRODUCT_JOIN_VERSION",
    "CodingAppHostProductBindingV1",
    "CodingAppHostProductError",
    "CodingAppHostProductFactoryV1",
    "CodingAppHostWorkerAttemptFactoryV1",
    "CodingAppHostWorkerAttemptV1",
    "coding_apphost_product_registration",
]
