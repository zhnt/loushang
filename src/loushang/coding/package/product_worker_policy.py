"""Default-dark Product policy derivation from one selected Worker Wheel.

This module returns an authority-free Worker policy. It cannot issue an
activation receipt, reserve a native profile, or publish a Capability owner.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import partial

from loushang.harness.package_product._worker_product_authority import (
    _derive_product_selected_worker_policy,
    worker_session_discovery_fingerprint,
    worker_session_scope_id,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PackageProductSelectedPluginManifestV1,
)
from loushang.harness.package_product.product_runtime import (
    PackageProductRuntimeBindingV1,
)
from loushang.harness.package_product.product_worker_candidate import (
    ProductWorkerNativeClosureFacts,
    ProductWorkerOptInFacts,
    _ProductWorkerFactPolicy,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    RecordSchema,
    compatibility_record,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    PackageProductLocalWheelPolicy,
)
from loushang.harness.transcript.discovery import SessionDiscoveryMetadata
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.product_activation import (
    _POSIX_QUERY_CONTAINED_PROFILE_ID,
    _WINDOWS_LPAC_PROFILE_ID,
    ProductWorkerActivationPolicyV1,
)

CODING_PRODUCT_WORKER_NATIVE_PROFILE_ID = _POSIX_QUERY_CONTAINED_PROFILE_ID
CODING_PRODUCT_WORKER_WINDOWS_NATIVE_PROFILE_ID = _WINDOWS_LPAC_PROFILE_ID
_NATIVE_PROFILES = {
    "linux-x86_64": CODING_PRODUCT_WORKER_NATIVE_PROFILE_ID,
    "windows-amd64": CODING_PRODUCT_WORKER_WINDOWS_NATIVE_PROFILE_ID,
}
_FACT_POLICY = _ProductWorkerFactPolicy(
    max_text=128,
    identifier=re.compile(r"[a-z0-9](?:[a-z0-9._-]*[a-z0-9])?\Z"),
    opaque=re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._:@+-]*[A-Za-z0-9])?\Z"),
    digest=re.compile(r"[0-9a-f]{64}\Z"),
    native_profiles=_NATIVE_PROFILES,
    label="Coding Worker",
)


class CodingWorkerPolicySelectionError(WorkerOperationError):
    pass


class CodingWorkerNativeClosureReadError(RuntimeError):
    """The Product-bound native closure is unavailable or changed."""


@dataclass(frozen=True, slots=True)
class CodingWorkerOptInV1(ProductWorkerOptInFacts):
    """An exact per-install decision input; this record grants no authority."""

    plugin_id: str
    contribution_id: str
    owner_id: str
    artifact_digest: str
    native_platform: str
    owner_selection_generation: int
    kill_switch_generation: int
    require_worker: bool

    _fact_policy = _FACT_POLICY

    @classmethod
    def from_dict(cls, value: object) -> CodingWorkerOptInV1:
        return cls._decode_opt_in(value)


CodingWorkerOptInV1._record_schema = RecordSchema.for_dataclass(
    CodingWorkerOptInV1, lambda value: value,
)


@compatibility_record
class CodingWorkerNativeClosureV1(ProductWorkerNativeClosureFacts):
    """Authority-free native facts supplied by a separate Product owner."""


    _fact_policy = _FACT_POLICY


CodingWorkerNativeClosureV1._record_schema = RecordSchema.for_dataclass(
    CodingWorkerNativeClosureV1, lambda value: value
)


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


def derive_coding_selected_worker_policy(
    *,
    runtime: PackageProductRuntimeBindingV1,
    product_policy: PackageProductLocalWheelPolicy,
    selected: PackageProductSelectedPluginManifestV1,
    session_id: str,
    product_runtime_id: str,
    opt_in: CodingWorkerOptInV1 | None,
    native_closure: CodingWorkerNativeClosureV1 | None = None,
    session_discovery: SessionDiscoveryMetadata | None = None,
) -> ProductWorkerActivationPolicyV1 | None:
    """Recheck Product selection and derive one explicit, authority-free policy."""

    return _DERIVE_SELECTED_WORKER_POLICY(
        runtime=runtime,
        product_policy=product_policy,
        selected=selected,
        session_id=session_id,
        product_runtime_id=product_runtime_id,
        opt_in=opt_in,
        native_closure=native_closure,
        session_discovery=session_discovery,
    )


__all__ = [
    "CodingWorkerOptInV1",
    "CodingWorkerNativeClosureV1",
    "CodingWorkerPolicySelectionError",
    "coding_worker_session_scope_id",
    "derive_coding_selected_worker_policy",
]
