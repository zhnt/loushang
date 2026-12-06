"""Default-dark Product policy derivation from one selected Worker Wheel.

This module returns an authority-free Worker policy. It cannot issue an
activation receipt, reserve a native profile, or publish a Capability owner.
"""

from __future__ import annotations

from functools import partial

from loushang.harness.package_product._worker_product_authority import (
    _derive_product_selected_worker_policy,
    worker_session_discovery_fingerprint,
    worker_session_scope_id,
)
from loushang.harness.transcript.discovery import SessionDiscoveryMetadata
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.product_activation import (
    _POSIX_QUERY_CONTAINED_PROFILE_ID,
    _WINDOWS_LPAC_PROFILE_ID,
    ProductWorkerActivationPolicyV1,
)
from loushang.harness.worker.product_facts import (
    CodingWorkerNativeClosureV1,
    CodingWorkerOptInV1,
)

CODING_PRODUCT_WORKER_NATIVE_PROFILE_ID = _POSIX_QUERY_CONTAINED_PROFILE_ID
CODING_PRODUCT_WORKER_WINDOWS_NATIVE_PROFILE_ID = _WINDOWS_LPAC_PROFILE_ID
_NATIVE_PROFILES = {
    "linux-x86_64": CODING_PRODUCT_WORKER_NATIVE_PROFILE_ID,
    "windows-amd64": CODING_PRODUCT_WORKER_WINDOWS_NATIVE_PROFILE_ID,
}
class CodingWorkerPolicySelectionError(WorkerOperationError):
    pass


class CodingWorkerNativeClosureReadError(RuntimeError):
    """The Product-bound native closure is unavailable or changed."""


def coding_worker_session_scope_id(session_id: str) -> str:
    """Derive the exact Worker scope carried by a Product Session receipt."""

    return worker_session_scope_id(
        session_id, domain=b"loushang.coding-worker-session-scope/v1\0", label="Coding",
    )


def coding_product_worker_session_fingerprint(
    discovery: SessionDiscoveryMetadata,
) -> str:
    """Hash exact locator provenance without exposing a machine-local path."""

    return worker_session_discovery_fingerprint(
        discovery, domain="loushang.coding-product-worker-session/v1", label="Coding",
    )


# Keep the original pickle path, which still exports this same callable.
coding_product_worker_session_fingerprint.__module__ = (
    "loushang.coding._product_worker_canary"
)


_DERIVE_SELECTED_WORKER_POLICY = partial(
    _derive_product_selected_worker_policy,
    product_id="coding",
    source_trust_class="local-worker-candidate",
    opt_in_type=CodingWorkerOptInV1,
    native_closure_type=CodingWorkerNativeClosureV1,
    native_profiles=_NATIVE_PROFILES,
    session_scope_id=coding_worker_session_scope_id,
    session_fingerprint=coding_product_worker_session_fingerprint,
    activation_policy=partial(
        ProductWorkerActivationPolicyV1,
        product_id="coding",
        enabled=True,
        allowed_product_ids=("coding",),
        requested_owner="hosting",
        no_fallback=True,
    ),
    error_type=CodingWorkerPolicySelectionError,
    error_prefix="coding_worker_",
)


__all__ = [
    "CodingWorkerOptInV1",
    "CodingWorkerNativeClosureV1",
    "CodingWorkerPolicySelectionError",
    "coding_worker_session_scope_id",
]
