"""Policy, discovery and evidence for a selected Worker."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from hashlib import sha256
from typing import (
    Literal,
    NoReturn,
    Protocol,
    TypeVar,
)

from loushang.harness.package_product.product_local_wheel_runtime import (
    PackageProductSelectedPluginManifestV1,
    PosixLocalWheelProductSessionOwner,
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.product_runtime import (
    PackageProductRuntimeBindingV1,
)
from loushang.harness.package_product.product_worker_candidate import (
    ProductWorkerNativeLaunchMaterialFacts,
    ProductWorkerSelectedPayloadFacts,
    verify_product_selected_worker_candidate,
)
from loushang.harness.plugin_management.package_gc_reservation import (
    PluginPackageGcReservationJournal,
)
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    canonical_json_bytes,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    PackageProductLocalWheelPolicy,
)
from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.transcript._attached_discovery import (
    _AttachedDiscoveryMethods,
    _AttachedTranscriptReadPort,
    _read_worker_session_locator,
)
from loushang.harness.transcript.discovery import SessionDiscoveryMetadata
from loushang.harness.worker._ordinary_prepare import _PendingLaunch
from loushang.harness.worker.contracts import (
    ManagedWorkerLaunchRequestV1,
    WorkerOperationError,
)
from loushang.harness.worker.product_activation import (
    ProductWorkerActivationPolicyV1,
    _fingerprint,
)
from loushang.harness.worker.product_facts import (
    ProductWorkerNativeClosureFacts,
    ProductWorkerOptInFacts,
)

MaterialCo = TypeVar(
    "MaterialCo", bound=ProductWorkerNativeLaunchMaterialFacts, covariant=True
)


def worker_session_scope_id(session_id: str, *, domain: bytes, label: str) -> str:
    """Derive the receipt and history scope for the same Session identity."""
    if not isinstance(session_id, str) or not session_id:
        raise ValueError(f"{label} Worker Session identity is invalid")
    return "session." + sha256(domain + session_id.encode("utf-8")).hexdigest()


def coding_worker_session_scope_id(session_id: str) -> str:
    """Derive the exact Worker scope carried by a Product Session receipt."""

    return worker_session_scope_id(
        session_id, domain=b"loushang.coding-worker-session-scope/v1\0", label="Coding",
    )


def worker_session_discovery_fingerprint(
    discovery: SessionDiscoveryMetadata, *, domain: str, label: str,
) -> str:
    """Hash the bounded transcript locator used by the Product witness."""
    if not isinstance(discovery, SessionDiscoveryMetadata):
        raise TypeError(f"{label} Worker canary requires Session discovery metadata")
    return _fingerprint(domain, discovery.to_dict())


def _derive_product_selected_worker_policy(
    *,
    runtime: PackageProductRuntimeBindingV1,
    product_policy: PackageProductLocalWheelPolicy,
    selected: PackageProductSelectedPluginManifestV1,
    session_id: str,
    product_runtime_id: str,
    opt_in: ProductWorkerOptInFacts | None,
    native_closure: ProductWorkerNativeClosureFacts | None = None,
    session_discovery: SessionDiscoveryMetadata | None = None,
    product_id: str,
    source_trust_class: str,
    opt_in_type: type[ProductWorkerOptInFacts],
    native_closure_type: type[ProductWorkerNativeClosureFacts],
    native_profiles: Mapping[str, str],
    session_scope_id: Callable[[str], str],
    session_fingerprint: Callable[[SessionDiscoveryMetadata], str],
    activation_policy: Callable[..., ProductWorkerActivationPolicyV1],
    error_type: type[RuntimeError],
    error_prefix: str,
) -> ProductWorkerActivationPolicyV1 | None:
    """Recheck Product selection and derive one explicit, authority-free policy."""
    if opt_in is None:
        return None
    if (
        not isinstance(runtime, PackageProductRuntimeBindingV1)
        or not isinstance(product_policy, PackageProductLocalWheelPolicy)
        or (not isinstance(selected, PackageProductSelectedPluginManifestV1))
        or (not isinstance(opt_in, opt_in_type))
        or (not isinstance(native_closure, native_closure_type))
        or (opt_in.native_platform != native_closure.native_platform)
        or (runtime.product_id != product_id)
        or (runtime.session_id != session_id)
        or (runtime.product_runtime_id != product_runtime_id)
        or (product_policy.product_id != product_id)
        or (selected.snapshot.installation_key.product_id != product_id)
        or (
            selected.snapshot.installation_key.scope_id
            != product_policy.project_scope_id
        )
        or (selected.snapshot.installation_key.plugin_id != opt_in.plugin_id)
        or (selected.snapshot.root_ref.artifact_digest != opt_in.artifact_digest)
        or (not isinstance(session_id, str))
        or (not session_id)
        or (not isinstance(product_runtime_id, str))
        or (not product_runtime_id)
    ):
        raise error_type(error_prefix + "product_selection_invalid")
    trust = selected.source_trust_snapshot
    if selected.snapshot.committed_record.closure_lock.node_count != 1:
        raise error_type(error_prefix + "dependency_activation_unsupported")
    if (
        trust is None
        or not trust.trusted
        or trust.source_trust_class != source_trust_class
        or (trust.source_trust_policy_revision != product_policy.authority_revision)
    ):
        raise error_type(error_prefix + "product_trust_changed")
    bindings = tuple(
        (
            binding
            for binding in product_policy.bindings
            if binding.plugin_id == opt_in.plugin_id
            and binding.source_identity
            == selected.snapshot.package_revision.package_source_identity
            and (binding.artifact_digest == opt_in.artifact_digest)
            and (binding.source_trust_class == source_trust_class)
        )
    )
    if len(bindings) != 1:
        raise error_type(error_prefix + "product_binding_changed")
    admitted = bindings[0].worker_admission
    if (
        admitted is None
        or admitted.contribution_id != opt_in.contribution_id
        or admitted.owner_id != opt_in.owner_id
        or (admitted.native_platform != opt_in.native_platform)
    ):
        raise error_type(error_prefix + "product_binding_changed")
    candidate = verify_product_selected_worker_candidate(
        selected,
        contribution_id=opt_in.contribution_id,
        native_platform=admitted.native_platform,
    )
    if candidate.owner_id != opt_in.owner_id:
        raise error_type(error_prefix + "product_binding_changed")
    session_route: Literal["new", "selected"]
    if session_discovery is None:
        session_route = "new"
        locator_fingerprint = None
        locator_revision = "new-session-v1"
    else:
        def reject_session(_: str) -> NoReturn:
            raise error_type(error_prefix + "session_invalid")

        locator_revision, locator_fingerprint = _read_worker_session_locator(
            session_discovery,
            session_id,
            fingerprint=session_fingerprint,
            reject=reject_session,
        )
        session_route = "selected"
    runtime.assert_selected_plugin_manifest_current(selected)
    native_profile_id = native_profiles[opt_in.native_platform]
    closure = ProductWorkerActivationPolicyV1.native_policy_closure_fingerprint(
        native_profile_catalog_revision=native_closure.native_profile_catalog_revision,
        native_profile_id=native_profile_id,
        payload_sha256=candidate.executable_digest,
        containment_launcher_sha256=native_closure.containment_launcher_digest,
        containment_profile_sha256=native_closure.containment_profile_digest,
    )
    policy_revision = sha256(
        canonical_json_bytes(
            {
                "packagePolicy": product_policy.authority_revision,
                "optIn": opt_in.to_dict(),
                "nativeClosure": native_closure.to_dict(),
            }
        )
    ).hexdigest()
    return activation_policy(
        product_runtime_id=product_runtime_id,
        product_scope_id=session_scope_id(session_id),
        session_id=session_id,
        session_route=session_route,
        selected_locator_fingerprint=locator_fingerprint,
        selected_locator_revision=locator_revision,
        plugin_id=candidate.plugin_id,
        plugin_revision_digest=selected.snapshot.root_ref.artifact_digest,
        contribution_id=candidate.contribution_id,
        reservation_fingerprint=candidate.reservation_fingerprint,
        declaration_fingerprint=candidate.declaration_fingerprint,
        worker_configuration_fingerprint=candidate.worker_configuration_fingerprint,
        declared_required=candidate.declared_required,
        effective_required=candidate.declared_required or opt_in.require_worker,
        allowed_contribution_ids=(candidate.contribution_id,),
        owner_selection_generation=opt_in.owner_selection_generation,
        native_profile_id=native_profile_id,
        native_profile_catalog_revision=native_closure.native_profile_catalog_revision,
        allowed_native_profile_ids=(native_profile_id,),
        expected_native_policy_closure_fingerprint=closure,
        product_policy_revision=policy_revision,
        kill_switch_generation=opt_in.kill_switch_generation,
    )


class ProductNativeClosureReadPort(Protocol):
    @property
    def gc_gate(self) -> PluginPackageGcReservationJournal: ...
    def current_closure(self) -> ProductWorkerNativeClosureFacts: ...


class ProductNativeLaunchReadPort(ProductNativeClosureReadPort, Protocol[MaterialCo]):
    @property
    def product_owner(self) -> PosixLocalWheelProductSessionOwner: ...
    def current_launch_material(self) -> MaterialCo: ...


class ProductSessionDiscoveryReadPort(Protocol):
    @property
    def gc_gate(self) -> PluginPackageGcReservationJournal: ...
    @property
    def session_id(self) -> str: ...
    def current_discovery(self) -> SessionDiscoveryMetadata: ...


class _ProductWorkerBasePolicyGuard(Protocol):
    @property
    def policy_revision(self) -> str: ...
    def assert_current(self) -> None: ...


def _receipt_discovery_matches(
    reader: ProductSessionDiscoveryReadPort | None,
    product: PosixLocalWheelProductSessionOwner | WindowsLocalWheelProductSessionOwner,
    runtime: PackageProductRuntimeBindingV1,
) -> bool:
    return reader is None or not (
        getattr(reader, "gc_gate", None) is not product.gc_gate
        or getattr(reader, "session_id", None) != runtime.session_id
        or not callable(getattr(reader, "current_discovery", None))
    )


class _WorkerPayloadCustody(Protocol):
    @property
    def plan(self) -> Callable[..., _PendingLaunch]: ...
    @property
    def materialize(self) -> Callable[..., object]: ...
    @property
    def bind(self) -> Callable[..., ManagedWorkerLaunchRequestV1]: ...


class CodingWorkerPolicySelectionError(WorkerOperationError):
    pass


def coding_product_worker_session_fingerprint(
    discovery: SessionDiscoveryMetadata,
) -> str:
    """Hash exact locator provenance without exposing a machine-local path."""

    return worker_session_discovery_fingerprint(
        discovery, domain="loushang.coding-product-worker-session/v1", label="Coding",
    )


@dataclass(frozen=True, slots=True)
class CodingWorkerSelectedPayloadV1(ProductWorkerSelectedPayloadFacts):
    """Fresh Product Store bytes for one receipt; no executable authority."""


class _CodingWorkerTranscriptDiscovery(
    _AttachedDiscoveryMethods[PluginPackageGcReservationJournal, _AttachedTranscriptReadPort],
):
    _gc_gate_type = PluginPackageGcReservationJournal
    _attached_max_bytes = 64 * 1024 * 1024

    def _discovery_error(self, suffix: str) -> CodingWorkerPolicySelectionError:
        return CodingWorkerPolicySelectionError(f"coding_worker_{suffix}")


def bind_worker_transcript_discovery(
    session_type: type[_AttachedTranscriptReadPort],
) -> type[_CodingWorkerTranscriptDiscovery]:
    """Bind the original transcript type for both detached and attached receipt reads."""
    class WorkerTranscriptDiscovery(_CodingWorkerTranscriptDiscovery):
        _attached_session_type = session_type

    return WorkerTranscriptDiscovery


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._worker_product_authority"
)
