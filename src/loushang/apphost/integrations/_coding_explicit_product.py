"""Default-dark Coding Product integration for the AppHost G8 join."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal as Literal
from typing import Protocol

from loushang.apphost import (
    AdmissionGenerationSourceV1,
    ProductCandidateValidatorV1,
    ProductRegistrationV1,
    SessionBindingKeyV1,
)
from loushang.apphost.integrations.session_product import (
    _CANARY_STABLE_CODE,
    _HostedWorkerBindingFacts,
    _HostedWorkerProductFactory,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.worker import ProductWorkerActivationReceiptV1
from loushang.harness.worker._coding_canary_status import (
    CodingProductWorkerCanaryStatusV1,
)
from loushang.harness.worker._product_attempt_lifecycle import (
    _BoundProductWorkerAttempt,
)

CODING_PRODUCT_ID = "coding"

CODING_APPHOST_PRODUCT_JOIN_VERSION = 1

class CodingAppHostProductError(RuntimeError):
    """Stable Product-owned failure hidden by the AppHost error boundary."""

    def __init__(self, *, code: str) -> None:
        if not isinstance(code, str) or _CANARY_STABLE_CODE.fullmatch(code) is None:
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
class CodingAppHostProductBindingV1(_HostedWorkerBindingFacts):
    """Frozen non-owning Worker facts visible to Product profile adapters."""

    join_version: int = CODING_APPHOST_PRODUCT_JOIN_VERSION
    _binding_label = "Coding AppHost"
    _expected_join_version = CODING_APPHOST_PRODUCT_JOIN_VERSION


# Retain the public field annotations after the dataclass has inherited defaults.
CodingAppHostProductBindingV1.__annotations__ = {
    **_HostedWorkerBindingFacts.__annotations__,
    **CodingAppHostProductBindingV1.__annotations__,
}


class _WorkerAttemptOwner(_BoundProductWorkerAttempt[CodingProductWorkerCanaryStatusV1]):
    __slots__ = ()
    _status_type = CodingProductWorkerCanaryStatusV1
    _failure = staticmethod(lambda reason: CodingAppHostProductError(code=f"coding_apphost_{reason}"))


class CodingAppHostProductFactoryV1(_HostedWorkerProductFactory[CodingProductWorkerCanaryStatusV1]):
    """Concrete Coding Product factory implementing the default-dark G8 join."""

    __slots__ = ()
    _join_attempt_type = _WorkerAttemptOwner
    _join_error_type = CodingAppHostProductError
    _join_product_id = CODING_PRODUCT_ID
    _join_label = "Coding AppHost"
    _status_binding = CodingAppHostProductBindingV1

    def __init__(
        self,
        attempt_factory: CodingAppHostWorkerAttemptFactoryV1,
        *,
        correlation_id_factory: Callable[[], str] | None = None,
    ) -> None:
        super().__init__(attempt_factory, correlation_id_factory=correlation_id_factory)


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


__all__ = [
    "CODING_APPHOST_PRODUCT_JOIN_VERSION",
    "CodingAppHostProductBindingV1",
    "CodingAppHostProductError",
    "CodingAppHostProductFactoryV1",
    "CodingAppHostWorkerAttemptFactoryV1",
    "CodingAppHostWorkerAttemptV1",
    "coding_apphost_product_registration",
]


_seen: set[int] = set()
for _value in (
    CodingAppHostProductError,
    CodingAppHostWorkerAttemptV1,
    CodingAppHostWorkerAttemptFactoryV1,
    CodingAppHostProductBindingV1,
    CodingAppHostProductFactoryV1,
    coding_apphost_product_registration,
):
    _restore_identity(_value, __name__, "loushang.coding.apphost_product", _seen)
