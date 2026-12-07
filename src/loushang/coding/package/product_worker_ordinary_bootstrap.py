"""Explicit Product selection of one Worker for an ordinary Coding Session."""

from __future__ import annotations

from collections.abc import Callable

from loushang.coding.composition.base_product import CodingBaseProductSessionAssembly
from loushang.coding.composition.provenance import CODING_COMPOSITION_STARTUP_TYPE
from loushang.coding.session.manager import SessionManager
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.product_runtime import (
    PackageProductRuntimeBindingV1,
)
from loushang.harness.resume_effects import ResumeEffectParentContextV1
from loushang.harness.session.product_composition_assembly import (
    OrdinaryWorkerSessionPreparation,
)

from .product_worker_ordinary_error import CodingWorkerOrdinaryBootstrapError
from .product_worker_pending_host import _PENDING_INPUTS as _POSIX_PENDING
from .product_worker_session_composition import (
    _WORKER_SESSION_COMPOSITION,
    CodingProductWorkerOrdinarySessionBinding,
)
from .product_worker_windows_pending_host import _PENDING_INPUTS as _WINDOWS_PENDING

_ORDINARY_WORKER = OrdinaryWorkerSessionPreparation(
    composition=_WORKER_SESSION_COMPOSITION,
    transcript_type=SessionManager,
    ordinary_type=CodingBaseProductSessionAssembly,
    posix=_POSIX_PENDING,
    windows=_WINDOWS_PENDING,
    invalid_inputs="Coding Worker ordinary Product inputs are invalid",
    startup_type=CODING_COMPOSITION_STARTUP_TYPE,
    startup_label="Coding Session",
    startup_failure=lambda code: CodingWorkerOrdinaryBootstrapError(f"coding_worker_ordinary_{code}"),
    eligibility_duration=300_000,
    admission_duration=180_000,
    binding_type=CodingProductWorkerOrdinarySessionBinding,
)


def prepare_coding_product_worker_ordinary_binding(
    *,
    product_owner: PosixLocalWheelProductSessionOwner | WindowsLocalWheelProductSessionOwner,
    runtime: PackageProductRuntimeBindingV1,
    session_manager: SessionManager,
    plugin_id: str,
    ordinary: CodingBaseProductSessionAssembly,
    clock: Callable[[], int],
    resume_parent_context: ResumeEffectParentContextV1 | None = None,
) -> CodingProductWorkerOrdinarySessionBinding:
    """Prepare an admitted Worker graph request for deferred Session startup."""
    return _ORDINARY_WORKER.prepare(
        product_owner=product_owner, runtime=runtime, session_manager=session_manager,
        plugin_id=plugin_id, ordinary=ordinary, clock=clock,
        resume_parent_context=resume_parent_context,
    )


__all__ = [
    "CodingWorkerOrdinaryBootstrapError",
    "prepare_coding_product_worker_ordinary_binding",
]
