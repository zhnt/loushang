"""Default-dark Product policy derivation from one selected Worker Wheel.

This module returns an authority-free Worker policy. It cannot issue an
activation receipt, reserve a native profile, or publish a Capability owner.
"""

from __future__ import annotations

from loushang.harness.package_product._coding_worker_native_release import (
    CodingWorkerNativeClosureReadError as CodingWorkerNativeClosureReadError,
)
from loushang.harness.package_product._worker_product_authority import (
    _DERIVE_SELECTED_WORKER_POLICY as _DERIVE_SELECTED_WORKER_POLICY,
)
from loushang.harness.package_product._worker_product_authority import (
    CodingWorkerPolicySelectionError,
    coding_worker_session_scope_id,
)
from loushang.harness.package_product._worker_product_authority import (
    coding_product_worker_session_fingerprint as coding_product_worker_session_fingerprint,
)
from loushang.harness.worker.product_activation import (
    _POSIX_QUERY_CONTAINED_PROFILE_ID,
    _WINDOWS_LPAC_PROFILE_ID,
)
from loushang.harness.worker.product_facts import (
    CodingWorkerNativeClosureV1,
    CodingWorkerOptInV1,
)

CODING_PRODUCT_WORKER_NATIVE_PROFILE_ID = _POSIX_QUERY_CONTAINED_PROFILE_ID
CODING_PRODUCT_WORKER_WINDOWS_NATIVE_PROFILE_ID = _WINDOWS_LPAC_PROFILE_ID


__all__ = [
    "CodingWorkerOptInV1",
    "CodingWorkerNativeClosureV1",
    "CodingWorkerPolicySelectionError",
    "coding_worker_session_scope_id",
]
