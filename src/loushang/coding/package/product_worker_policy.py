"""Default-dark Product policy derivation from one selected Worker Wheel.

This module returns an authority-free Worker policy. It cannot issue an
activation receipt, reserve a native profile, or publish a Capability owner.
"""

from __future__ import annotations

from functools import partial

from loushang.harness.package_product._coding_worker_native_release import (
    CodingWorkerNativeClosureReadError as CodingWorkerNativeClosureReadError,
)
from loushang.harness.package_product._worker_product_authority import (
    CodingWorkerPolicySelectionError,
    _derive_product_selected_worker_policy,
    coding_worker_session_scope_id,
)
from loushang.harness.package_product._worker_product_authority import (
    coding_product_worker_session_fingerprint as coding_product_worker_session_fingerprint,
)
from loushang.harness.worker.product_activation import (
    _POSIX_QUERY_CONTAINED_PROFILE_ID,
    _WINDOWS_LPAC_PROFILE_ID,
    ProductWorkerActivationPolicyV1,
)
from loushang.harness.worker.product_facts import (
    _NATIVE_PROFILES,
    CodingWorkerNativeClosureV1,
    CodingWorkerOptInV1,
)

CODING_PRODUCT_WORKER_NATIVE_PROFILE_ID = _POSIX_QUERY_CONTAINED_PROFILE_ID
CODING_PRODUCT_WORKER_WINDOWS_NATIVE_PROFILE_ID = _WINDOWS_LPAC_PROFILE_ID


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
