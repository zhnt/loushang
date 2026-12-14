"Complete Product Worker receipt custody using existing history/native owners.\n\nProduct DTOs and selection policy remain caller bindings. These fixed platform\nprograms hold only the original owner's state; no additional runtime is created.\n"

from __future__ import annotations

import errno
import os
from collections.abc import Callable, Iterator, Mapping
from contextlib import AbstractContextManager, contextmanager, nullcontext
from dataclasses import dataclass, field
from functools import partial
from hashlib import sha256
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    ClassVar,
    Generic,
    Literal,
    NoReturn,
    Protocol,
    Self,
    TypeVar,
    cast,
)

from loushang.harness.capabilities.contracts import CapabilityDefinition
from loushang.harness.capabilities.provider_admission import (
    CapabilityProviderCandidateEnvelope,
    CapabilityProviderOwnerAuthority,
    CapabilityWorkerProviderBindingSpec,
)
from loushang.harness.capabilities.providers import CapabilityBundleProvider
from loushang.harness.package_product.product_local_wheel_runtime import (
    PackageProductSelectedPluginManifestV1,
    PosixLocalWheelProductSessionOwner,
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.product_runtime import (
    PackageProductRuntimeActivationError,
    PackageProductRuntimeBindingV1,
)
from loushang.harness.package_product.product_worker_candidate import (
    ProductWorkerNativeLaunchMaterialFacts,
    ProductWorkerSelectedPayloadFacts,
    WorkerPackageCandidateV1,
    _capture_selected_worker_manifest,
    _capture_worker_opt_in_selection,
    _read_product_selected_worker_payload_facts,
    verify_product_selected_worker_candidate,
)
from loushang.harness.plugin_management.package_gc_reservation import (
    PluginPackageGcReservationJournal,
)
from loushang.harness.plugin_management.package_product import (
    PackageProductRuntimeReadError,
    PackageProductSelectedRootReader,
)
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    canonical_json_bytes,
)
from loushang.harness.resources.packages.plugin_lifecycle.tree_transfer import (
    PackagePhysicalStagingError,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    PackageProductLocalWheelBindingV1,
    PackageProductLocalWheelPolicy,
    PackageProductLocalWorkerAdmissionV1,
)
from loushang.harness.resources.plugins.declarations import (
    PluginLocalWorkerConfiguration,
)
from loushang.harness.resources.plugins.selection import PluginSelectionPlanV2
from loushang.harness.transcript._attached_discovery import (
    _AttachedDiscoveryMethods,
    _AttachedTranscriptReadPort,
    _read_worker_session_locator,
)
from loushang.harness.transcript.directory import AgentTranscriptDirectoryRuntime
from loushang.harness.transcript.discovery import SessionDiscoveryMetadata
from loushang.harness.worker._native_profile_bridge import (
    ProductWorkerNativeProfilePort,
    _bind_posix_static_contained_product_worker_profile,
    _plan_windows_lpac_product_worker_profile,
    _require_exact_binding,
    _WindowsLpacProductWorkerProfilePlan,
    _WindowsLpacProvisioningStateStore,
)
from loushang.harness.worker._ordinary_prepare import _Evidence, _Gate, _PendingLaunch
from loushang.harness.worker.capability_query import (
    CapabilityWorkerAuthorityV1,
    CapabilityWorkerBindingV1,
    CapabilityWorkerFacetGrantV1,
)
from loushang.harness.worker.contracts import (
    ManagedWorkerLaunchRequestV1,
    WorkerOperationError,
)
from loushang.harness.worker.facet_owner import (
    CapabilityWorkerFacetOwnerError,
    CapabilityWorkerFacetOwnerPolicy,
    WorkerSymbolQueryProfile,
)
from loushang.harness.worker.gated_start import (
    WorkerGatedStartWitnessV1,
    WorkerNativeProcessIdentityV1,
)
from loushang.harness.worker.history._opt_in import (
    CodingWorkerOptInDecisionV1,
    CodingWorkerOptInRetentionProjectionV1,
    CurrentOptIn,
    _OptInDecisionMethods,
    _OptInValue,
)
from loushang.harness.worker.history._opt_in_store import (
    CodingWorkerOptInJournal,
    OptInJournal,
)
from loushang.harness.worker.history._receipt_store import ReceiptHistory
from loushang.harness.worker.history._receipts import (
    WORKER_RECEIPT_JOURNAL_NAME,
    CodingWorkerReceiptError,
    CodingWorkerReceiptRecordV1,
    _ReceiptRecordMethods,
    first_receipt_record,
    is_receipt_fingerprint,
    latest_receipt_record,
)
from loushang.harness.worker.history._windows_record_journals import (
    CodingWindowsWorkerOptInJournal,
    CodingWindowsWorkerReceiptJournal,
    WindowsOptInRecords,
    WindowsReceiptRecords,
)
from loushang.harness.worker.journal import WorkerSupervisorJournal
from loushang.harness.worker.native_executable_format import (
    WorkerNativeExecutablePlatform,
)
from loushang.harness.worker.product_activation import (
    _POSIX_QUERY_CONTAINED_PROFILE_ID,
    ActivationWitness,
    ProductWorkerActivationAuthorityPort,
    ProductWorkerActivationPolicyV1,
    ProductWorkerActivationReceiptV1,
    _ActivationStateStore,
    _fingerprint,
)
from loushang.harness.worker.product_facts import (
    _NATIVE_PROFILES,
    CodingWorkerNativeClosureV1,
    CodingWorkerOptInV1,
    ProductWorkerNativeClosureFacts,
    ProductWorkerOptInFacts,
)
from loushang.hosting.windows_backend_material import (
    WINDOWS_LPAC_PLATFORM_IMPORTS,
    WindowsBackendMaterialExpectationV1,
)

from ._coding_worker_installed_native import (
    CodingProductInstalledWorkerReleaseReader,
    CodingWorkerNativeLaunchMaterialV1,
    open_coding_product_installed_worker_release_reader,
)
from ._coding_worker_native_release import CodingWorkerNativeClosureReadError
from ._coding_worker_windows_installed_backend import (
    CodingWindowsWorkerInstalledBackendError,
    CodingWindowsWorkerInstalledBackendReader,
    CodingWindowsWorkerInstalledBackendV1,
)
from ._windows_worker_backend_release import _WindowsBackendInstalledMethods
from ._worker_history_access import (
    WORKER_OPT_IN_JOURNAL_NAME,
    PosixProductWorkerHistoryAccess,
    WindowsProductActivationStateStore,
    WindowsProductWorkerHistoryAccess,
    _CodingReceiptHistory,
    bind_posix_product_worker_opt_in_journal,
    bind_windows_product_worker_journal,
    is_posix_worker_candidate_product,
    open_posix_product_worker_receipt_history,
    require_windows_worker_candidate_product,
)

if TYPE_CHECKING:
    from ._coding_windows_worker_launch_intent import CodingWindowsWorkerLaunchIntentV1
    from ._coding_windows_worker_recovery_inventory import (
        CodingWindowsWorkerRecoveryAttemptV1,
    )
    from ._coding_windows_worker_retirement import _CodingWindowsWorkerCleanupEvidence
    from ._posix_worker_journals import (
        CodingPosixPayloadProgram,
        CodingPosixProductWorkerStartGate,
    )
    from ._worker_payload_records import (
        CodingWindowsProductWorkerPendingLaunchV1,
        CodingWindowsWorkerPayloadLeaseV1,
    )
    from ._worker_windows_attempt import WindowsProductWorkerPayload

_STALE_WITNESS: ActivationWitness = ("0" * 64, "0" * 64, "stale", 0, 0)
R = TypeVar("R", bound=_ReceiptRecordMethods)
D = TypeVar("D", bound=_OptInDecisionMethods)
P = TypeVar("P", bound=_OptInValue)
PayloadT = TypeVar("PayloadT", bound=ProductWorkerSelectedPayloadFacts)
MaterialT = TypeVar("MaterialT", bound=ProductWorkerNativeLaunchMaterialFacts)
MaterialCo = TypeVar(
    "MaterialCo", bound=ProductWorkerNativeLaunchMaterialFacts, covariant=True
)


@dataclass(frozen=True, slots=True)
class _WorkerPreparationBindings:
    open_state: Callable[..., _ActivationStateStore]
    open_supervisor: Callable[..., WorkerSupervisorJournal]
    evidence: Callable[..., _Evidence]
    payload: _WorkerPayloadCustody


@dataclass(frozen=True, slots=True)
class _PosixWorkerPreparationBindings(_WorkerPreparationBindings):
    start_gate: Callable[..., _Gate]


@dataclass(frozen=True, slots=True)
class _WindowsWorkerPreparationBindings(_WorkerPreparationBindings):
    open_state: type[WindowsProductActivationStateStore]
    payload: WindowsProductWorkerPayload[
        CodingWindowsWorkerPayloadLeaseV1,
        CodingWindowsProductWorkerPendingLaunchV1,
        CodingWindowsWorkerRecoveryAttemptV1,
    ]
    commit_intent: Callable[..., CodingWindowsWorkerLaunchIntentV1]
    open_provisioning: Callable[..., _WindowsLpacProvisioningStateStore]


def bind_coding_windows_worker_preparation(
    *,
    evidence: Callable[..., _Evidence],
    receipt_owner_type: type[object],
) -> _WindowsWorkerPreparationBindings:
    """Bind the full Windows attempt to its original Product history owners."""
    from ._coding_windows_worker_activation_state_journal import (
        CodingWindowsWorkerActivationStateStore,
    )
    from ._coding_windows_worker_launch_intent import _INTENT_RECORDS
    from ._coding_windows_worker_recovery_inventory import bind_coding_windows_payload
    from ._coding_windows_worker_retirement import (
        _HISTORY_INVENTORY,
        CodingWindowsProductWorkerProvisioningStateStore,
    )
    from ._coding_windows_worker_supervisor_journal import (
        CodingWindowsProductWorkerSupervisorJournal,
    )

    payload = bind_coding_windows_payload(
        receipt_owner_type=receipt_owner_type, histories=_HISTORY_INVENTORY,
    )
    return _WindowsWorkerPreparationBindings(
        open_state=CodingWindowsWorkerActivationStateStore,
        open_supervisor=CodingWindowsProductWorkerSupervisorJournal,
        evidence=evidence,
        payload=payload,
        commit_intent=partial(_INTENT_RECORDS.commit_bound, payload_program=payload),
        open_provisioning=CodingWindowsProductWorkerProvisioningStateStore,
    )


class _IssuingWorkerReceiptOwner(Protocol):
    def issue(self) -> ProductWorkerActivationReceiptV1 | None: ...


_IssuingOwnerT = TypeVar("_IssuingOwnerT", bound=_IssuingWorkerReceiptOwner)


def _issue_selected_worker_receipt(
    open_owner: Callable[..., _IssuingOwnerT],
    *,
    product_owner: object,
    runtime: PackageProductRuntimeBindingV1,
    plugin_id: str,
    session_dir: Path,
    session_manager: _AttachedTranscriptReadPort,
    active_session: bool,
) -> tuple[_IssuingOwnerT, ProductWorkerActivationReceiptV1 | None]:
    """Issue under the selected transcript's original active or detached custody."""
    owner = open_owner(
        product_owner=product_owner,
        runtime=runtime,
        plugin_id=plugin_id,
        transcript_directory=AgentTranscriptDirectoryRuntime(session_dir=session_dir),
        session_manager=session_manager,
        active_session=active_session,
    )
    return owner, owner.issue()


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


class _ProductWorkerReceiptAuthority(Generic[PayloadT]):
    _product: PosixLocalWheelProductSessionOwner | WindowsLocalWheelProductSessionOwner
    _runtime: PackageProductRuntimeBindingV1
    _selected: PackageProductSelectedPluginManifestV1
    _session_discovery_reader: ProductSessionDiscoveryReadPort | None
    _opt_in: CurrentOptIn
    _policy_selection_error: ClassVar[type[Exception]]
    _native_error: ClassVar[type[Exception]]
    _receipt_error: ClassVar[type[RuntimeError]]
    _error_prefix: ClassVar[str]
    _product_id: ClassVar[str]
    _max_files: ClassVar[int]
    _max_total_bytes: ClassVar[int]
    _opt_in_type: ClassVar[type[ProductWorkerOptInFacts]]
    _native_closure_type: ClassVar[type[ProductWorkerNativeClosureFacts]]
    _payload_type: type[PayloadT]

    _receipt_factory_label: ClassVar[str]
    _receipt_session_label: ClassVar[str]

    _receipt_discovery: type[_CodingWorkerTranscriptDiscovery]

    _provider_native_platform: ClassVar[WorkerNativeExecutablePlatform]
    def _worker_preparation(self) -> _WorkerPreparationBindings:
        raise NotImplementedError

    @classmethod
    def _capture_selected_receipt_inputs(
        cls,
        *,
        session_manager: _AttachedTranscriptReadPort,
        transcript_directory: AgentTranscriptDirectoryRuntime,
        runtime: PackageProductRuntimeBindingV1,
        product_owner: PosixLocalWheelProductSessionOwner
        | WindowsLocalWheelProductSessionOwner,
        plugin_id: str,
    ) -> tuple[PackageProductSelectedPluginManifestV1, Path]:
        """Capture the attached transcript and manifest under their exact owners."""

        label = cls._receipt_factory_label
        if not isinstance(plugin_id, str) or not plugin_id or plugin_id != plugin_id.strip():
            raise ValueError(f"{label} Plugin identity is invalid")
        posix_owner = isinstance(product_owner, PosixLocalWheelProductSessionOwner)
        if posix_owner and runtime.session_id is None:
            raise ValueError(f"{label} Session identity is unavailable")
        if not isinstance(transcript_directory, AgentTranscriptDirectoryRuntime):
            raise TypeError(f"{label} requires a Transcript directory owner")
        if not isinstance(session_manager, cls._receipt_discovery._attached_session_type):
            raise TypeError(f"{label} requires a {cls._receipt_session_label}")
        selected_session_file = session_manager.get_session_file()
        if (
            not session_manager.is_persisted()
            or selected_session_file is None
            or session_manager.get_header().conversation_id != runtime.session_id
            or (
                Path(session_manager.get_cwd()).resolve(strict=True)
                != product_owner.workspace
            )
            or (
                not (
                    transcript_directory.is_authority_session_file(selected_session_file)
                    or transcript_directory.is_discovery_session_file(selected_session_file)
                )
            )
        ):
            raise ValueError(f"{label} selected Session owner changed")
        if posix_owner:
            root_reader = cast(
                PackageProductSelectedRootReader, runtime._selected_root_reader
            )
            manifest_reader = runtime._selected_manifest_reader
            if (
                not isinstance(root_reader, PackageProductSelectedRootReader)
                or getattr(manifest_reader, "root_reader", None) is not root_reader
                or root_reader.desired_state is not product_owner.desired_state
                or root_reader.bindings is not product_owner.gc_bindings
                or root_reader.gc_gate is not product_owner.gc_gate
                or root_reader.product_id != product_owner.policy.product_id
                or root_reader.scope_id != product_owner.policy.project_scope_id
            ):
                raise ValueError(f"{label} Product runtime owners changed")
        else:
            windows_owner = cast(WindowsLocalWheelProductSessionOwner, product_owner)
            windows_owner.assert_session_runtime_current(runtime)
        selected = _capture_selected_worker_manifest(runtime, plugin_id)
        return selected, selected_session_file

    @classmethod
    def _bind_selected_receipt_discovery(
        cls,
        transcript_directory: AgentTranscriptDirectoryRuntime,
        product_owner: PosixLocalWheelProductSessionOwner | WindowsLocalWheelProductSessionOwner,
        runtime: PackageProductRuntimeBindingV1,
        selected_session_file: Path,
        session_manager: _AttachedTranscriptReadPort,
        active_session: bool,
    ) -> ProductSessionDiscoveryReadPort:
        return cls._receipt_discovery(
            directory=transcript_directory,
            gc_gate=product_owner.gc_gate,
            session_id=cast(str, runtime.session_id),
            selected_session_file=selected_session_file,
            attached_session=session_manager if active_session else None,
        )

    def _receipt_product_changed(
        self,
        product: PosixLocalWheelProductSessionOwner | WindowsLocalWheelProductSessionOwner,
        runtime: PackageProductRuntimeBindingV1,
        selected: PackageProductSelectedPluginManifestV1,
    ) -> bool:
        return (
            product.policy.product_id != self._product_id
            or runtime.product_id != self._product_id
            or runtime.session_id is None
            or runtime.product_runtime_id is None
            or selected.snapshot.installation_key.scope_id != product.policy.project_scope_id
        )

    @property
    def product_owner(
        self,
    ) -> PosixLocalWheelProductSessionOwner | WindowsLocalWheelProductSessionOwner:
        return self._product

    @property
    def _worker_activation_authority(self) -> ProductWorkerActivationAuthorityPort:
        return cast(ProductWorkerActivationAuthorityPort, self)

    def _open_worker_state_store(self) -> _ActivationStateStore:
        return self._worker_preparation().open_state(self.product_owner)

    def _open_worker_supervisor_journal(self) -> WorkerSupervisorJournal:
        return self._worker_preparation().open_supervisor(self.product_owner)

    def _plan_worker_launch(
        self, receipt: ProductWorkerActivationReceiptV1, *, attempt_id: str
    ) -> _PendingLaunch:
        return self._worker_preparation().payload.plan(
            receipt_owner=self, receipt=receipt, attempt_id=attempt_id,
        )

    def _materialize_worker_payload(
        self, receipt: ProductWorkerActivationReceiptV1, attempt_id: str
    ) -> object:
        return self._worker_preparation().payload.materialize(
            receipt_owner=self, receipt=receipt, attempt_id=attempt_id,
        )

    def _bind_worker_launch_request(
        self,
        receipt: ProductWorkerActivationReceiptV1,
        payload: object,
        *,
        supervisor_epoch: int,
        pending_launch: _PendingLaunch | None = None,
    ) -> ManagedWorkerLaunchRequestV1:
        return self._worker_preparation().payload.bind(
            receipt_owner=self,
            receipt=receipt,
            payload_lease=payload,
            supervisor_epoch=supervisor_epoch,
            pending_launch=pending_launch,
        )

    @contextmanager
    def serialized_admission(self) -> Iterator[None]:
        raise NotImplementedError("the existing platform admission owner is required")
        yield

    @property
    def product_runtime(self) -> PackageProductRuntimeBindingV1:
        """The exact selected Product runtime bound when this receipt was issued."""
        return self._runtime

    def current_selected_manifest(
        self, receipt: ProductWorkerActivationReceiptV1
    ) -> PackageProductSelectedPluginManifestV1:
        """Reread the selected Store manifest under the receipt and GC gate."""
        with self._product.gc_gate.guard():
            if (
                self._provider_native_platform == "windows-amd64"
                and not isinstance(receipt, ProductWorkerActivationReceiptV1)
            ) or self.current_witness(receipt) != receipt.authority_witness:
                raise self._receipt_error(self._error_prefix + "receipt_stale")
            return self._capture_selected_manifest_under_gc_guard(receipt)

    def current_selected_payload(
        self, receipt: ProductWorkerActivationReceiptV1
    ) -> PayloadT:
        raise NotImplementedError("the existing payload owner is required")

    def _provider_payload_and_candidate(
        self,
        receipt: ProductWorkerActivationReceiptV1,
        selected: PackageProductSelectedPluginManifestV1,
    ) -> tuple[PayloadT, WorkerPackageCandidateV1]:
        payload = self.current_selected_payload(receipt)
        candidate = verify_product_selected_worker_candidate(
            selected,
            contribution_id=receipt.policy.contribution_id,
            native_platform=self._provider_native_platform,
        )
        return payload, candidate

    def prepare_provider_candidate(
        self,
        *,
        receipt: ProductWorkerActivationReceiptV1,
        definition: CapabilityDefinition,
        provider: CapabilityBundleProvider,
        base_policy_binding: _ProductWorkerBasePolicyGuard | None = None,
        failure: Callable[[str], RuntimeError],
    ) -> CapabilityProviderCandidateEnvelope:
        with self.serialized_admission():
            if base_policy_binding is not None:
                base_policy_binding.assert_current()
            if self.current_witness(receipt) != receipt.authority_witness:
                raise failure("receipt_stale")
            selected = self._capture_selected_manifest_under_gc_guard(receipt)
            payload, candidate = self._provider_payload_and_candidate(receipt, selected)
            native_platform = type(self)._provider_native_platform
            trust = selected.source_trust_snapshot
            snapshot = selected.snapshot
            policy = receipt.policy
            if (
                trust is None
                or not trust.trusted
                or trust.source_trust_class != "local-worker-candidate"
                or (candidate.plugin_id != policy.plugin_id)
                or (candidate.contribution_id != policy.contribution_id)
                or (candidate.owner_id != self.current_worker_owner_id(receipt))
                or (candidate.owner_id != definition.owner_id)
                or (candidate.reservation_fingerprint != policy.reservation_fingerprint)
                or (candidate.declaration_fingerprint != policy.declaration_fingerprint)
                or (
                    candidate.worker_configuration_fingerprint
                    != policy.worker_configuration_fingerprint
                )
                or (candidate.declared_required != policy.declared_required)
                or (candidate.executable_digest != payload.digest)
                or (candidate.executable_size != len(payload.body))
                or (snapshot.root_ref.artifact_digest != policy.plugin_revision_digest)
                or (snapshot.installation_key.product_id != policy.product_id)
                or (provider.capability_id != definition.capability_id)
                or (provider.source_id != f"plugin:{candidate.plugin_id}")
                or provider.requirements
                or provider.required_authorities
                or (len(selected.declaration_documents) != 1)
            ):
                raise failure("selection_mismatch")
            spec = CapabilityWorkerProviderBindingSpec(
                plugin_id=candidate.plugin_id,
                contribution_id=candidate.contribution_id,
                capability_id=definition.capability_id,
                owner_id=definition.owner_id,
                package_content_digest=snapshot.package_revision.package_content_digest,
                dependency_lock_digest=snapshot.package_revision.dependency_lock_digest,
                manifest_digest=candidate.manifest_digest,
                reservation_fingerprint=candidate.reservation_fingerprint,
                declaration_fingerprint=candidate.declaration_fingerprint,
                worker_configuration_fingerprint=candidate.worker_configuration_fingerprint,
                executable_digest=candidate.executable_digest,
                executable_size=candidate.executable_size,
                declared_required=candidate.declared_required,
                native_platform=native_platform,
            )
            result = CapabilityProviderCandidateEnvelope(
                definition=definition,
                provider=provider,
                binding_spec=spec,
                plugin_candidate_fingerprint=receipt.fingerprint,
                declaration_fingerprint=candidate.declaration_fingerprint,
                declaration_evidence_fingerprint=selected.declaration_documents[0][
                    1
                ].bytes_digest,
                product_id=policy.product_id,
                scope_id=f"session:{policy.session_id}",
                product_policy_revision=base_policy_binding.policy_revision
                if base_policy_binding is not None
                else policy.product_policy_revision,
                instance_revision_ref=snapshot.instance_revision_ref,
                package_source_identity=trust.package_source_identity,
                source_trust_class=trust.source_trust_class,
                source_trust_policy_revision=trust.source_trust_policy_revision,
                source_trusted=trust.trusted,
                allowed_authority_ceiling=(),
            )
            if self.current_witness(receipt) != receipt.authority_witness:
                raise failure("receipt_stale")
            return result

    def _make_payload(
        self, *, configuration: PluginLocalWorkerConfiguration, body: bytes, digest: str
    ) -> PayloadT:
        return cast(Callable[..., PayloadT], self._payload_type)(
            configuration=configuration, body=body, digest=digest
        )

    def _derive_domain_policy(
        self,
        *,
        runtime: PackageProductRuntimeBindingV1,
        product_policy: PackageProductLocalWheelPolicy,
        selected: PackageProductSelectedPluginManifestV1,
        session_id: str,
        product_runtime_id: str,
        opt_in: ProductWorkerOptInFacts,
        native_closure: ProductWorkerNativeClosureFacts,
        session_discovery: SessionDiscoveryMetadata | None,
    ) -> ProductWorkerActivationPolicyV1 | None:
        raise NotImplementedError

    def _read_current_receipt_record(
        self, receipt: ProductWorkerActivationReceiptV1
    ) -> _ReceiptRecordMethods | None:
        raise NotImplementedError

    def _read_derivation_discovery(self) -> SessionDiscoveryMetadata | None:
        session_discovery = (
            None
            if self._session_discovery_reader is None
            else self._session_discovery_reader.current_discovery()
        )
        if self._session_discovery_reader is not None and not isinstance(
            session_discovery, SessionDiscoveryMetadata
        ):
            raise self._receipt_error(self._error_prefix + "session_discovery_invalid")
        return session_discovery

    def _read_derivation_facts(
        self,
    ) -> tuple[ProductWorkerNativeClosureFacts, SessionDiscoveryMetadata | None]:
        raise NotImplementedError

    def _derive(self, opt_in: object) -> ProductWorkerActivationPolicyV1 | None:
        if not isinstance(opt_in, self._opt_in_type):
            return None
        session_id = self._runtime.session_id
        runtime_id = self._runtime.product_runtime_id
        assert session_id is not None and runtime_id is not None
        native_closure, session_discovery = self._read_derivation_facts()
        return self._derive_domain_policy(
            runtime=self._runtime,
            product_policy=self._product.policy,
            selected=self._selected,
            session_id=session_id,
            product_runtime_id=runtime_id,
            opt_in=opt_in,
            native_closure=native_closure,
            session_discovery=session_discovery,
        )

    def issue(self) -> ProductWorkerActivationReceiptV1 | None:
        """Admit and persist one receipt under the same Product GC guard."""
        with self._product.gc_gate.guard(require_write=True):
            self._assert_receipt_issuance_current()
            issuance = self._current_receipt_issuance()
            return None if issuance is None else self._persist_issued_receipt(*issuance)

    def _assert_receipt_issuance_current(self) -> None:
        raise NotImplementedError

    def _persist_issued_receipt(
        self, policy: ProductWorkerActivationPolicyV1, decision: _OptInDecisionMethods,
    ) -> ProductWorkerActivationReceiptV1:
        raise NotImplementedError

    def _current_receipt_issuance(
        self,
    ) -> tuple[ProductWorkerActivationPolicyV1, _OptInDecisionMethods] | None:
        """Resolve allowed policy under the caller's existing GC write guard."""
        decision = self._opt_in.current(self._selected.snapshot.installation_key.plugin_id)
        if decision is None or decision.action != "allow":
            return None
        policy = self._derive(decision.opt_in)
        return (policy, decision) if policy is not None else None

    def _stale_derivation_errors(self) -> tuple[type[Exception], ...]:
        return (
            self._policy_selection_error,
            self._native_error,
            PackageProductRuntimeActivationError,
            PackageProductRuntimeReadError,
        )

    def _allowed_opt_in(self, decision: _OptInDecisionMethods | None) -> ProductWorkerOptInFacts | None:
        if (
            decision is not None
            and decision.action == "allow"
            and isinstance(decision.opt_in, self._opt_in_type)
        ):
            return decision.opt_in
        return None

    def current_witness(
        self, receipt: ProductWorkerActivationReceiptV1
    ) -> ActivationWitness:
        """Reject fabricated, replaced, revoked, or stale Product receipts."""

        with self._product.gc_gate.guard():
            if (
                not isinstance(receipt, ProductWorkerActivationReceiptV1)
                or receipt.policy.session_id != self._runtime.session_id
                or receipt.policy.product_runtime_id != self._runtime.product_runtime_id
                or receipt.policy.plugin_id
                != self._selected.snapshot.installation_key.plugin_id
            ):
                return _STALE_WITNESS
            record = self._read_current_receipt_record(receipt)
            if record is None or record.receipt != receipt:
                return _STALE_WITNESS
            decision = self._opt_in.current(receipt.policy.plugin_id)
            if (
                decision is None
                or decision.action != "allow"
                or decision.decision_digest != record.opt_in_decision_digest
            ):
                return _STALE_WITNESS
            try:
                current_policy = self._derive(decision.opt_in)
            except self._stale_derivation_errors():
                return _STALE_WITNESS
            if (
                current_policy is None
                or current_policy.fingerprint != receipt.policy.fingerprint
            ):
                return _STALE_WITNESS
            return receipt.authority_witness

    def current_worker_owner_id(self, receipt: ProductWorkerActivationReceiptV1) -> str:
        """Resolve the accepted domain owner without accepting caller input."""

        with self._product.gc_gate.guard():
            if (
                not isinstance(receipt, ProductWorkerActivationReceiptV1)
                or self.current_witness(receipt) != receipt.authority_witness
            ):
                raise self._receipt_error(self._error_prefix + "receipt_stale")
            opt_in = self._allowed_opt_in(self._opt_in.current(receipt.policy.plugin_id))
            if opt_in is None:
                raise self._receipt_error(self._error_prefix + "receipt_stale")
            return opt_in.owner_id

    def latch_kill_switch(self, *, expected_generation: int) -> int:
        """Persist revocation before the coordinator retires future requests."""

        if type(expected_generation) is not int or expected_generation < 0:
            raise ValueError(
                f"{self._receipt_factory_label} kill-switch generation is invalid"
            )
        with self._product.gc_gate.guard(require_write=True):
            self._product.assert_root_gc_authority_current()
            plugin_id = self._selected.snapshot.installation_key.plugin_id
            decision = self._opt_in.current(plugin_id)
            if decision is None:
                raise self._receipt_error(self._error_prefix + "kill_switch_absent")
            if (
                decision.action == "revoke"
                and decision.kill_switch_generation == expected_generation + 1
            ):
                return decision.kill_switch_generation
            if (
                decision.action != "allow"
                or decision.kill_switch_generation != expected_generation
            ):
                raise self._receipt_error(self._error_prefix + "kill_switch_stale")
            operation_id = (
                "worker-kill-"
                + sha256(
                    canonical_json_bytes(
                        {
                            "scopeId": self._product.policy.project_scope_id,
                            "pluginId": plugin_id,
                            "expectedGeneration": expected_generation,
                        }
                    )
                ).hexdigest()
            )
            revoked = self._revoke_opt_in_for_kill(plugin_id, operation_id, decision)
            return revoked.kill_switch_generation

    def _revoke_opt_in_for_kill(
        self, plugin_id: str, operation_id: str, decision: _OptInDecisionMethods
    ) -> _OptInDecisionMethods:
        raise NotImplementedError

    def _capture_selected_manifest_under_gc_guard(
        self, receipt: ProductWorkerActivationReceiptV1
    ) -> PackageProductSelectedPluginManifestV1:
        """Capture the selected root after the caller has checked the receipt."""

        try:
            selected = self._runtime.capture_selected_plugin_manifest_for(
                receipt.policy.plugin_id,
                max_files=self._max_files,
                max_total_bytes=self._max_total_bytes,
            )
        except (
            PackagePhysicalStagingError,
            PackageProductRuntimeActivationError,
            PackageProductRuntimeReadError,
        ) as exc:
            raise self._receipt_error(
                self._error_prefix + "selected_payload_stale"
            ) from exc
        if selected != self._selected:
            raise self._receipt_error(self._error_prefix + "selected_payload_stale")
        return selected

    def _read_selected_payload_facts(
        self,
        receipt: ProductWorkerActivationReceiptV1,
        selected: PackageProductSelectedPluginManifestV1,
    ) -> tuple[WorkerPackageCandidateV1, PluginLocalWorkerConfiguration, bytes | None]:
        return _read_product_selected_worker_payload_facts(
            selected,
            contribution_id=receipt.policy.contribution_id,
            native_platform=self._provider_native_platform,
        )

    @staticmethod
    def _selected_worker_payload_is_stale(
        receipt: ProductWorkerActivationReceiptV1,
        selected: PackageProductSelectedPluginManifestV1,
        candidate: WorkerPackageCandidateV1,
        body: bytes,
    ) -> bool:
        if candidate.executable_digest != sha256(body).hexdigest():
            return True
        if (
            candidate.worker_configuration_fingerprint
            != receipt.policy.worker_configuration_fingerprint
        ):
            return True
        return bool(
            selected.snapshot.root_ref.artifact_digest
            != receipt.policy.plugin_revision_digest
        )


class _WorkerBaseCompilationFacts(Protocol):
    @property
    def plan(self) -> PluginSelectionPlanV2: ...

    @property
    def selected_manifest(self) -> PackageProductSelectedPluginManifestV1: ...
    @property
    def selected_capability_manifests(
        self,
    ) -> tuple[PackageProductSelectedPluginManifestV1, ...]: ...
    @property
    def selected_external_data_manifests(
        self,
    ) -> tuple[PackageProductSelectedPluginManifestV1, ...]: ...


class _ProductWorkerBaseCompositionPolicyMethods(Generic[PayloadT]):
    """Original base selections and Worker receipt rejoined under one gate."""

    __slots__ = ()
    base: _WorkerBaseCompilationFacts
    receipt_owner: _ProductWorkerReceiptAuthority[PayloadT]
    receipt: ProductWorkerActivationReceiptV1
    _base_type: ClassVar[type[_WorkerBaseCompilationFacts]]
    _base_receipt_owner_types: ClassVar[tuple[type[object], ...]]
    _base_product_id: ClassVar[str]
    _base_plugin_id: ClassVar[str]
    _base_label: ClassVar[str]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.base, self._base_type)
            or type(self.receipt_owner) not in self._base_receipt_owner_types
            or not isinstance(self.receipt, ProductWorkerActivationReceiptV1)
            or self.base.plan.context.product_id != self._base_product_id
            or self.base.plan.context.scope_id != f"session:{self.receipt.policy.session_id}"
            or self.base.selected_manifest.manifest.name != self._base_plugin_id
            or self.receipt.policy.session_id != self.receipt_owner.product_runtime.session_id
            or self.receipt.policy.product_runtime_id
            != self.receipt_owner.product_runtime.product_runtime_id
        ):
            raise ValueError(f"{self._base_label} base Product policy owners changed")
        self.assert_current()

    @property
    def policy_revision(self) -> str:
        return self.base.plan.context.policy_revision

    @classmethod
    def _prepare_candidate(
        cls,
        *,
        receipt_owner: _ProductWorkerReceiptAuthority[PayloadT],
        receipt: ProductWorkerActivationReceiptV1,
        definition: CapabilityDefinition,
        provider: CapabilityBundleProvider,
        base_policy_binding: Self | None = None,
    ) -> CapabilityProviderCandidateEnvelope:
        if (
            type(receipt_owner) not in cls._base_receipt_owner_types
            or not isinstance(receipt, ProductWorkerActivationReceiptV1)
            or not isinstance(definition, CapabilityDefinition)
            or not isinstance(provider, CapabilityBundleProvider)
            or (
                base_policy_binding is not None
                and (
                    not isinstance(base_policy_binding, cls)
                    or base_policy_binding.receipt_owner is not receipt_owner
                    or base_policy_binding.receipt != receipt
                )
            )
        ):
            raise TypeError(f"{cls._base_label} Provider candidate inputs are invalid")
        return receipt_owner.prepare_provider_candidate(
            receipt=receipt,
            definition=definition,
            provider=provider,
            base_policy_binding=base_policy_binding,
            failure=cls._base_policy_failure,
        )

    @staticmethod
    def _base_policy_failure(code: str) -> RuntimeError:
        raise NotImplementedError

    def assert_current(self) -> None:
        """Recheck every base selection and the Worker under one Product gate."""
        with self.receipt_owner.serialized_admission():
            try:
                runtime = self.receipt_owner.product_runtime
                selections = (
                    self.base.selected_manifest,
                    *self.base.selected_capability_manifests,
                    *self.base.selected_external_data_manifests,
                )
                for selected in selections:
                    current = runtime.capture_pinned_plugin_manifest(
                        selected,
                        max_files=64,
                        max_total_bytes=1024 * 1024,
                    )
                    if current != selected:
                        raise self._base_policy_failure("base_selection_stale")
            except (
                PackagePhysicalStagingError,
                PackageProductRuntimeActivationError,
                PackageProductRuntimeReadError,
            ) as exc:
                raise self._base_policy_failure("base_selection_stale") from exc
            if (
                self.receipt_owner.current_witness(self.receipt)
                != self.receipt.authority_witness
            ):
                raise self._base_policy_failure("receipt_stale")


class _ProductWorkerCapabilityAuthority(Generic[PayloadT]):
    """Product freshness and exact facet-owner binding on the original object."""

    _capability_receipt_owner_types: ClassVar[tuple[type[object], ...]]
    _capability_invalid_inputs: ClassVar[str]
    _bind_query_facet_owner: ClassVar[Callable[..., CapabilityWorkerFacetOwnerPolicy]]

    @staticmethod
    def _capability_failure(code: str) -> RuntimeError:
        raise NotImplementedError

    @classmethod
    def _bind_query_authority(
        cls,
        *,
        receipt_owner: _ProductWorkerReceiptAuthority[PayloadT],
        receipt: ProductWorkerActivationReceiptV1,
        request: ManagedWorkerLaunchRequestV1,
        binding: CapabilityWorkerBindingV1,
        provider_owner: CapabilityProviderOwnerAuthority,
    ) -> Self:
        """Join the current query facet owner to the exact selected Worker."""
        return cls(
            receipt_owner=receipt_owner,
            receipt=receipt,
            request=request,
            binding=binding,
            owner_policy=cls._bind_query_facet_owner(
                binding=binding,
                provider_owner=provider_owner,
                current_owner_snapshot=provider_owner.snapshot,
            ),
        )

    def __init__(
        self,
        *,
        receipt_owner: _ProductWorkerReceiptAuthority[PayloadT],
        receipt: ProductWorkerActivationReceiptV1,
        request: ManagedWorkerLaunchRequestV1,
        binding: CapabilityWorkerBindingV1,
        owner_policy: CapabilityWorkerFacetOwnerPolicy,
    ) -> None:
        if (
            type(receipt_owner) not in self._capability_receipt_owner_types
            or not isinstance(receipt, ProductWorkerActivationReceiptV1)
            or not isinstance(request, ManagedWorkerLaunchRequestV1)
            or not isinstance(binding, CapabilityWorkerBindingV1)
            or not isinstance(owner_policy, CapabilityWorkerFacetOwnerPolicy)
        ):
            raise TypeError(self._capability_invalid_inputs)
        identity = request.identity
        authority = binding.authority
        if (
            identity.plugin_id != receipt.policy.plugin_id
            or identity.plugin_revision_digest != receipt.policy.plugin_revision_digest
            or identity.contribution_id != receipt.policy.contribution_id
            or (identity.product_id != receipt.policy.product_id)
            or (identity.scope_id != receipt.policy.product_scope_id)
            or (identity.owner_generation != receipt.policy.owner_selection_generation)
            or (
                identity.declaration_fingerprint
                != receipt.policy.declaration_fingerprint
            )
            or (identity.plugin_id != binding.plugin_id)
            or (identity.contribution_id != binding.contribution_id)
            or (identity.product_id != binding.product_id)
            or (identity.scope_id != binding.scope_id)
            or (identity.owner_id != binding.owner_id)
            or (identity.plugin_revision_digest != authority.plugin_revision_digest)
            or (identity.declaration_fingerprint != authority.declaration_fingerprint)
            or (identity.owner_generation != authority.owner_generation)
            or (
                receipt.policy.product_policy_revision
                != authority.product_policy_revision
            )
            or (owner_policy.binding != binding)
        ):
            raise self._capability_failure("capability_identity_mismatch")
        self._receipt_owner = receipt_owner
        self._receipt = receipt
        self._request = request
        self._binding = binding
        self._owner_policy = owner_policy
        self.current_authority()

    @property
    def binding(self) -> CapabilityWorkerBindingV1:
        return self._binding

    def issue_read_only_facet(
        self, *, capability_id: str, facet_id: str
    ) -> tuple[CapabilityWorkerFacetGrantV1, Callable[[object], object]]:
        """Issue one owner-approved facet grant and its fixed result decoder."""
        current = self.current_authority()
        if current != self._binding.authority:
            raise self._capability_failure("capability_owner_authority_stale")
        try:
            return self._owner_policy.issue_read_only_facet(
                capability_id=capability_id, facet_id=facet_id
            )
        except CapabilityWorkerFacetOwnerError as exc:
            raise self._capability_failure("capability_facet_not_approved") from exc

    def current_authority(self) -> CapabilityWorkerAuthorityV1:
        """Refuse changed Product selection before exposing owner authority."""
        self._request.validate_current()
        if (
            self._receipt_owner.current_witness(self._receipt)
            != self._receipt.authority_witness
        ):
            raise self._capability_failure("receipt_stale")
        if (
            self._receipt_owner.current_worker_owner_id(self._receipt)
            != self._binding.owner_id
        ):
            raise self._capability_failure("capability_owner_changed")
        try:
            authority = self._owner_policy.current_authority()
        except CapabilityWorkerFacetOwnerError as exc:
            raise self._capability_failure(
                "capability_owner_authority_unavailable"
            ) from exc
        if not isinstance(authority, CapabilityWorkerAuthorityV1):
            raise self._capability_failure("capability_owner_authority_invalid")
        return authority


class CodingWorkerProviderCandidateError(WorkerOperationError):
    pass


class CodingWorkerCapabilityBindingError(WorkerOperationError):
    pass


def bind_coding_worker_query_authorities(
    *,
    base_type: type[_WorkerBaseCompilationFacts],
    receipt_owner_types: tuple[type[object], ...],
    profile: WorkerSymbolQueryProfile,
) -> tuple[
    type[_ProductWorkerBaseCompositionPolicyMethods[CodingWorkerSelectedPayloadV1]],
    type[_ProductWorkerCapabilityAuthority[CodingWorkerSelectedPayloadV1]],
]:
    """Bind candidate and query admission to the same concrete receipt owners."""

    @dataclass(frozen=True, slots=True)
    class CodingWorkerBaseCompositionPolicyBinding(
        _ProductWorkerBaseCompositionPolicyMethods[CodingWorkerSelectedPayloadV1],
    ):
        base: _WorkerBaseCompilationFacts = field(repr=False)
        receipt_owner: _ProductWorkerReceiptAuthority[CodingWorkerSelectedPayloadV1] = field(repr=False)
        receipt: ProductWorkerActivationReceiptV1 = field(repr=False)

        _base_type = base_type
        _base_receipt_owner_types = receipt_owner_types
        _base_product_id = "coding"
        _base_plugin_id = "coding.base"
        _base_label = "Coding Worker"
        _base_policy_failure = staticmethod(
            lambda code: CodingWorkerProviderCandidateError("coding_worker_provider_" + code)
        )

    class CodingProductWorkerCapabilityAuthority(
        _ProductWorkerCapabilityAuthority[CodingWorkerSelectedPayloadV1],
    ):
        _capability_receipt_owner_types = receipt_owner_types
        _capability_invalid_inputs = "Coding Worker Capability authority inputs are invalid"
        _bind_query_facet_owner = staticmethod(profile.bind_owner)
        _capability_failure = staticmethod(
            lambda code: CodingWorkerCapabilityBindingError("coding_worker_" + code)
        )

    return CodingWorkerBaseCompositionPolicyBinding, CodingProductWorkerCapabilityAuthority


class _PosixWorkerProductReceiptAuthority(
    ReceiptHistory[R],
    _ProductWorkerReceiptAuthority[PayloadT],
    Generic[R, PayloadT, MaterialT],
):
    _provider_native_platform: ClassVar[WorkerNativeExecutablePlatform] = "linux-x86_64"

    def _worker_preparation(self) -> _PosixWorkerPreparationBindings:
        raise NotImplementedError

    def _materialize_worker_payload(
        self, receipt: ProductWorkerActivationReceiptV1, attempt_id: str
    ) -> AbstractContextManager[object]:
        return cast(
            AbstractContextManager[object], super()._materialize_worker_payload(receipt, attempt_id)
        )

    def _worker_evidence(
        self,
        receipt: ProductWorkerActivationReceiptV1,
        request: ManagedWorkerLaunchRequestV1 | None = None,
    ) -> _Evidence:
        return self._worker_preparation().evidence(self.product_owner)

    def _worker_start_gate(
        self,
        receipt: ProductWorkerActivationReceiptV1,
        request: ManagedWorkerLaunchRequestV1,
        attempt_id: str,
    ) -> _Gate:
        return self._worker_preparation().start_gate(
            receipt_owner=self,
            receipt=receipt,
            worker_request=request,
            attempt_id=attempt_id,
        )

    def _worker_payload_profile(
        self,
        receipt: ProductWorkerActivationReceiptV1,
        payload: object,
        request: ManagedWorkerLaunchRequestV1,
        gate: _Gate,
    ) -> ProductWorkerNativeProfilePort:
        native = cast(
            ProductWorkerNativeLaunchMaterialFacts, getattr(payload, "native_material")
        )
        return self._worker_profile_from_material(receipt, native, request, gate)

    def _worker_profile_from_material(
        self,
        receipt: ProductWorkerActivationReceiptV1,
        native: ProductWorkerNativeLaunchMaterialFacts,
        request: ManagedWorkerLaunchRequestV1,
        gate: _Gate,
    ) -> ProductWorkerNativeProfilePort:
        return _bind_posix_static_contained_product_worker_profile(
            receipt=receipt,
            worker_request=request,
            native_profile_catalog_revision=native.closure.native_profile_catalog_revision,
            launcher_path=native.launcher_path,
            launcher_sha256=native.closure.containment_launcher_digest,
            containment_profile_sha256=native.closure.containment_profile_digest,
            start_gate_read_fd=gate.start_gate_read_fd,
        )

    _product: PosixLocalWheelProductSessionOwner
    _native_closure_reader: ProductNativeClosureReadPort
    _native_reader_type: type[ProductNativeLaunchReadPort[MaterialT]]
    _open_installed_native_reader: Callable[[PosixLocalWheelProductSessionOwner], ProductNativeLaunchReadPort[MaterialT]]
    _native_profile_id: ClassVar[str]

    _receipt_history_type: type[ReceiptHistory[R]]

    def _initialize_receipt_owner(
        self,
        *,
        product_owner: PosixLocalWheelProductSessionOwner,
        runtime: PackageProductRuntimeBindingV1,
        selected: PackageProductSelectedPluginManifestV1,
        opt_in_journal: OptInJournal[D, OptInProjectionT, P],
        native_closure_reader: ProductNativeClosureReadPort,
        session_discovery_reader: ProductSessionDiscoveryReadPort | None = None,
    ) -> None:
        if (
            not isinstance(product_owner, PosixLocalWheelProductSessionOwner)
            or not isinstance(runtime, PackageProductRuntimeBindingV1)
            or not isinstance(selected, PackageProductSelectedPluginManifestV1)
            or not isinstance(
                opt_in_journal,
                cast(type[object], self._receipt_opt_in_journal_type()),
            )
            or not callable(getattr(native_closure_reader, "current_closure", None))
            or getattr(native_closure_reader, "gc_gate", None)
            is not product_owner.gc_gate
            or not _receipt_discovery_matches(
                session_discovery_reader, product_owner, runtime
            )
            or self._receipt_product_changed(product_owner, runtime, selected)
            or opt_in_journal.path != product_owner.state_root / WORKER_OPT_IN_JOURNAL_NAME
            or opt_in_journal.gc_gate is not product_owner.gc_gate
            or opt_in_journal.scope_id != product_owner.policy.project_scope_id
        ):
            raise ValueError(
                f"{self._receipt_factory_label} Product receipt owners changed"
            )
        self._product: PosixLocalWheelProductSessionOwner = product_owner
        self._runtime = runtime
        self._selected = selected
        self._opt_in = opt_in_journal
        self._native_closure_reader = native_closure_reader
        self._session_discovery_reader = session_discovery_reader
        initialize: Callable[..., None] = self._receipt_history_type.__init__
        initialize(
            self,
            product_owner.state_root / WORKER_RECEIPT_JOURNAL_NAME,
            access=PosixProductWorkerHistoryAccess(product_owner),
        )

    @staticmethod
    def _receipt_opt_in_journal_type() -> Callable[..., CurrentOptIn]:
        raise NotImplementedError

    @classmethod
    def _open_product_selected(
        cls,
        *,
        product_owner: PosixLocalWheelProductSessionOwner,
        runtime: PackageProductRuntimeBindingV1,
        plugin_id: str,
        transcript_directory: AgentTranscriptDirectoryRuntime,
        session_manager: _AttachedTranscriptReadPort,
        active_session: bool = False,
    ) -> Self:
        """Bind a selected Session using only the original Product's installed reader."""
        return cls._open_selected(
            product_owner=product_owner,
            runtime=runtime,
            plugin_id=plugin_id,
            native_closure_reader=cls._open_installed_native_reader(product_owner),
            transcript_directory=transcript_directory,
            session_manager=session_manager,
            active_session=active_session,
        )

    @classmethod
    def _open_selected(
        cls,
        *,
        product_owner: PosixLocalWheelProductSessionOwner,
        runtime: PackageProductRuntimeBindingV1,
        plugin_id: str,
        native_closure_reader: ProductNativeClosureReadPort,
        transcript_directory: AgentTranscriptDirectoryRuntime,
        session_manager: _AttachedTranscriptReadPort,
        active_session: bool = False,
    ) -> Self:
        """Bind one Product candidate to its exact attached Session owner.

        An attached active Session owns subsequent transcript appends. Detached
        selection retains the discovery locator revision as an exact snapshot.
        """

        if not isinstance(product_owner, PosixLocalWheelProductSessionOwner):
            raise TypeError(f"{cls._receipt_factory_label} requires a Product owner")
        if not isinstance(runtime, PackageProductRuntimeBindingV1):
            raise TypeError(
                f"{cls._receipt_factory_label} requires an active Product runtime"
            )
        selected, selected_session_file = cls._capture_selected_receipt_inputs(
            session_manager=session_manager,
            transcript_directory=transcript_directory,
            runtime=runtime,
            product_owner=product_owner,
            plugin_id=plugin_id,
        )
        opt_in = bind_posix_product_worker_opt_in_journal(
            cls._receipt_opt_in_journal_type(), product_owner
        )
        discovery = cls._bind_selected_receipt_discovery(
            transcript_directory, product_owner, runtime, selected_session_file,
            session_manager, active_session,
        )
        return cast(Callable[..., Self], cls)(
            product_owner=product_owner,
            runtime=runtime,
            selected=selected,
            opt_in_journal=opt_in,
            native_closure_reader=native_closure_reader,
            session_discovery_reader=discovery,
        )

    def _revoke_opt_in_for_kill(
        self, plugin_id: str, operation_id: str, decision: _OptInDecisionMethods
    ) -> _OptInDecisionMethods:
        journal = cast(
            OptInJournal[_OptInDecisionMethods, object, _OptInValue], self._opt_in
        )
        return journal.change(
            plugin_id=plugin_id,
            operation_id=operation_id,
            expected_generation=decision.generation,
            action="revoke",
            opt_in=None,
        )

    @classmethod
    def _history_for_product(
        cls, product: PosixLocalWheelProductSessionOwner
    ) -> ReceiptHistory[R]:
        return open_posix_product_worker_receipt_history(
            product, create=cls._receipt_history_type,
            product_label=cls._receipt_factory_label,
        )

    @classmethod
    def _read_receipt_records(
        cls, product: PosixLocalWheelProductSessionOwner, *, retained_only: bool = False
    ) -> tuple[R, ...]:
        """Read complete V1 history or explicitly retained V2 receipts."""
        return cls._history_for_product(product).read_records(retained_only=retained_only)

    @classmethod
    def _read_retained_receipt(
        cls, product: PosixLocalWheelProductSessionOwner, *, receipt_fingerprint: str
    ) -> R | None:
        if not isinstance(product, PosixLocalWheelProductSessionOwner):
            raise TypeError(f"{cls._receipt_factory_label} Product owner is required")
        if not is_receipt_fingerprint(receipt_fingerprint):
            raise ValueError(f"{cls._receipt_factory_label} receipt fingerprint is invalid")
        return cls._history_for_product(product).find_retained_record(receipt_fingerprint)

    @property
    def path(self) -> Path:
        return self._path

    @property
    def product_owner(self) -> PosixLocalWheelProductSessionOwner:
        return self._product

    def _assert_receipt_issuance_current(self) -> None:
        self._product.assert_root_gc_authority_current()

    _persist_issued_receipt = ReceiptHistory._issue_recorded_receipt

    @contextmanager
    def serialized_admission(self) -> Iterator[None]:
        """Hold the same Product selection gate through Worker first effect."""

        with self._product.gc_gate.guard(require_write=True):
            yield

    def _read_current_receipt_record(
        self, receipt: ProductWorkerActivationReceiptV1
    ) -> R | None:
        self._product.assert_root_gc_authority_current()
        return self._latest(
            self._history_for_product(self._product).read_records(retained_only=True),
            receipt.policy,
        )

    def _require_native_receipt_reader(
        self, receipt: ProductWorkerActivationReceiptV1
    ) -> ProductNativeLaunchReadPort[MaterialT]:
        reader = self._native_closure_reader
        if (
            not isinstance(reader, self._native_reader_type)
            or reader.product_owner is not self._product
        ):
            raise self._receipt_error(self._error_prefix + "native_launch_unbound")
        if (
            not isinstance(receipt, ProductWorkerActivationReceiptV1)
            or receipt.policy.native_profile_id != self._native_profile_id
        ):
            raise self._receipt_error(self._error_prefix + "native_launch_unsupported")
        return reader

    def _read_native_receipt_material_under_gc_guard(
        self,
        reader: ProductNativeLaunchReadPort[MaterialT],
        receipt: ProductWorkerActivationReceiptV1,
    ) -> MaterialT:
        if self.current_witness(receipt) != receipt.authority_witness:
            raise self._receipt_error(self._error_prefix + "receipt_stale")
        try:
            material = reader.current_launch_material()
        except self._native_error as exc:
            raise self._receipt_error(
                self._error_prefix + "native_launch_material_stale"
            ) from exc
        return material

    def current_native_launch_material(
        self, receipt: ProductWorkerActivationReceiptV1
    ) -> MaterialT:
        """Join an issued selected-Worker receipt to Product-owned Linux H6 bytes.

        The result only locates material for Hosting's descriptor capture. The
        activation coordinator must still hold admission through first effect.
        """
        reader = self._require_native_receipt_reader(receipt)
        with self._product.gc_gate.guard():
            material = self._read_native_receipt_material_under_gc_guard(
                reader, receipt
            )
            if (
                material.closure.native_profile_catalog_revision
                != receipt.policy.native_profile_catalog_revision
                or self.current_witness(receipt) != receipt.authority_witness
            ):
                raise self._receipt_error(self._error_prefix + "receipt_stale")
            return material

    def current_selected_payload(
        self, receipt: ProductWorkerActivationReceiptV1
    ) -> PayloadT:
        """Reread the selected Store executable under the receipt/GC gate."""
        with self._product.gc_gate.guard():
            material = self.current_native_launch_material(receipt)
            selected = self.current_selected_manifest(receipt)
            payload, _ = self._checked_selected_payload(receipt, selected, material)
            return payload

    def _provider_payload_and_candidate(
        self,
        receipt: ProductWorkerActivationReceiptV1,
        selected: PackageProductSelectedPluginManifestV1,
    ) -> tuple[PayloadT, WorkerPackageCandidateV1]:
        # Provider preparation retains the GC write guard and has just captured
        # the manifest. Native material and the final payload still recheck it.
        material = self.current_native_launch_material(receipt)
        return self._checked_selected_payload(receipt, selected, material)

    def _checked_selected_payload(
        self,
        receipt: ProductWorkerActivationReceiptV1,
        selected: PackageProductSelectedPluginManifestV1,
        material: MaterialT,
    ) -> tuple[PayloadT, WorkerPackageCandidateV1]:
        candidate, configuration, body = self._read_selected_payload_facts(receipt, selected)
        if (
            body is None
            or material.closure.native_platform != "linux-x86_64"
            or self._selected_worker_payload_is_stale(
                receipt, selected, candidate, body
            )
            or self.current_witness(receipt) != receipt.authority_witness
        ):
            raise self._receipt_error(self._error_prefix + "selected_payload_stale")
        return self._make_payload(
            configuration=configuration, body=body, digest=candidate.executable_digest
        ), candidate

    def current_runtime_binding(
        self, receipt: ProductWorkerActivationReceiptV1
    ) -> tuple[PayloadT, MaterialT, str]:
        """Capture one coherent selected payload, native release, and owner."""
        reader = self._require_native_receipt_reader(receipt)
        with self._product.gc_gate.guard():
            material = self._read_native_receipt_material_under_gc_guard(
                reader, receipt
            )
            selected = self._capture_selected_manifest_under_gc_guard(receipt)
            candidate, configuration, body = self._read_selected_payload_facts(receipt, selected)
            decision = self._opt_in.current(receipt.policy.plugin_id)
            if (
                body is None
                or material.closure.native_platform != "linux-x86_64"
                or material.closure.native_profile_catalog_revision
                != receipt.policy.native_profile_catalog_revision
                or self._selected_worker_payload_is_stale(
                    receipt, selected, candidate, body
                )
                or (opt_in := self._allowed_opt_in(decision)) is None
                or self.current_witness(receipt) != receipt.authority_witness
            ):
                raise self._receipt_error(self._error_prefix + "selected_payload_stale")
            return (
                self._make_payload(
                    configuration=configuration,
                    body=body,
                    digest=candidate.executable_digest,
                ),
                material,
                opt_in.owner_id,
            )

    def _read_derivation_facts(
        self,
    ) -> tuple[ProductWorkerNativeClosureFacts, SessionDiscoveryMetadata | None]:
        native_closure = self._native_closure_reader.current_closure()
        if not isinstance(native_closure, self._native_closure_type):
            raise self._receipt_error(self._error_prefix + "native_closure_invalid")
        return native_closure, self._read_derivation_discovery()


class _WindowsWorkerProductReceiptAuthority(
    _ProductWorkerReceiptAuthority[PayloadT], Generic[R, PayloadT]
):
    _provider_native_platform: ClassVar[WorkerNativeExecutablePlatform] = "windows-amd64"

    _backend_type: ClassVar[type[_WindowsBackendInstalledMethods]]

    def _stale_derivation_errors(self) -> tuple[type[Exception], ...]:
        return (*super()._stale_derivation_errors(), self._receipt_error, OSError, ValueError)

    def _worker_preparation(self) -> _WindowsWorkerPreparationBindings:
        raise NotImplementedError

    def _require_worker_activation_recovered(self, *, failure: Callable[[], RuntimeError]) -> None:
        self._worker_preparation().open_state.require_recovered(
            self.product_owner, failure=failure,
        )

    def _worker_evidence(
        self,
        receipt: ProductWorkerActivationReceiptV1,
        request: ManagedWorkerLaunchRequestV1 | None = None,
    ) -> _Evidence:
        evidence = self._worker_preparation().evidence
        if request is None:
            return cast(
                Callable[..., _Evidence],
                getattr(evidence, "for_resume_parent_enrollment"),
            )(receipt_owner=self, receipt=receipt)
        return evidence(receipt_owner=self, receipt=receipt, request=request)

    def _commit_worker_launch_intent(
        self,
        receipt: ProductWorkerActivationReceiptV1,
        request: ManagedWorkerLaunchRequestV1,
        payload: object,
    ) -> None:
        self._worker_preparation().commit_intent(
            self.product_owner, receipt_owner=self, receipt=receipt,
            request=request, payload_lease=payload,
        )

    def _worker_provisioning_store(
        self,
        selected: PackageProductSelectedPluginManifestV1,
        receipt: ProductWorkerActivationReceiptV1,
        request: ManagedWorkerLaunchRequestV1,
        plan: _WindowsLpacProductWorkerProfilePlan,
    ) -> _WindowsLpacProvisioningStateStore:
        return self._worker_preparation().open_provisioning(
            self.product_owner,
            runtime=self.product_runtime,
            selected=selected,
            receipt=receipt,
            worker_request=request,
            plan=plan,
        )

    _product: WindowsLocalWheelProductSessionOwner
    _journal: WindowsReceiptRecords[R]
    _native: ProductNativeClosureReadPort

    _receipt_source_trust_class: str
    _receipt_opt_in_factory: Callable[
        [WindowsLocalWheelProductSessionOwner], CurrentOptIn
    ]
    _receipt_native_factory: Callable[
        [WindowsLocalWheelProductSessionOwner], ProductNativeClosureReadPort
    ]
    _receipt_journal_factory: Callable[..., WindowsReceiptRecords[R]]

    def _initialize_receipt_owner(
        self,
        *,
        product: WindowsLocalWheelProductSessionOwner,
        runtime: PackageProductRuntimeBindingV1,
        selected: PackageProductSelectedPluginManifestV1,
        session_discovery_reader: ProductSessionDiscoveryReadPort | None = None,
    ) -> None:
        if (
            os.name != "nt"
            or type(product) is not WindowsLocalWheelProductSessionOwner
            or type(runtime) is not PackageProductRuntimeBindingV1
            or type(selected) is not PackageProductSelectedPluginManifestV1
            or self._receipt_product_changed(product, runtime, selected)
            or not _receipt_discovery_matches(
                session_discovery_reader, product, runtime
            )
            or not any(
                binding.source_trust_class == self._receipt_source_trust_class
                for binding in product.policy.bindings
            )
        ):
            raise ValueError(
                f"{self._receipt_factory_label} Product receipt owners changed"
            )
        product.assert_session_runtime_current(runtime)
        runtime.assert_selected_plugin_manifest_current(selected)
        self._product: WindowsLocalWheelProductSessionOwner = product
        self._runtime = runtime
        self._selected = selected
        self._opt_in = self._receipt_opt_in_factory(product)
        self._native = self._receipt_native_factory(product)
        self._session_discovery_reader = session_discovery_reader
        self._journal = bind_windows_product_worker_journal(
            self._receipt_journal_factory, product, WORKER_RECEIPT_JOURNAL_NAME
        )

    @classmethod
    def _read_retained_receipt(
        cls,
        product: WindowsLocalWheelProductSessionOwner,
        *,
        receipt_fingerprint: str,
    ) -> R | None:
        if (
            os.name != "nt"
            or type(product) is not WindowsLocalWheelProductSessionOwner
            or not is_receipt_fingerprint(receipt_fingerprint)
        ):
            raise ValueError(f"{cls._receipt_factory_label} receipt lookup is invalid")
        with product.gc_gate.guard():
            product.assert_root_gc_authority_current()
            journal = bind_windows_product_worker_journal(
                cls._receipt_journal_factory, product, WORKER_RECEIPT_JOURNAL_NAME
            )
            with product.epoch_runtime.borrow_product_state_root_descriptor() as root:
                records = journal.records(directory_fd=root)
            return first_receipt_record(records, receipt_fingerprint)

    @classmethod
    def _open_selected(
        cls,
        *,
        product_owner: WindowsLocalWheelProductSessionOwner,
        runtime: PackageProductRuntimeBindingV1,
        plugin_id: str,
        transcript_directory: AgentTranscriptDirectoryRuntime,
        session_manager: _AttachedTranscriptReadPort,
        active_session: bool = False,
    ) -> Self:
        """Bind an exact selected Windows Worker to its persisted attached Session."""

        if type(product_owner) is not WindowsLocalWheelProductSessionOwner:
            raise TypeError(f"{cls._receipt_factory_label} requires a Product owner")
        if type(runtime) is not PackageProductRuntimeBindingV1:
            raise TypeError(
                f"{cls._receipt_factory_label} requires an active Product runtime"
            )
        selected, selected_session_file = cls._capture_selected_receipt_inputs(
            session_manager=session_manager,
            transcript_directory=transcript_directory,
            runtime=runtime,
            product_owner=product_owner,
            plugin_id=plugin_id,
        )
        discovery = cls._bind_selected_receipt_discovery(
            transcript_directory, product_owner, runtime, selected_session_file,
            session_manager, active_session,
        )
        return cast(Callable[..., Self], cls)(
            product=product_owner,
            runtime=runtime,
            selected=selected,
            session_discovery_reader=discovery,
        )

    _open_product_selected = _open_selected

    def _revoke_opt_in_for_kill(
        self, plugin_id: str, operation_id: str, decision: _OptInDecisionMethods
    ) -> _OptInDecisionMethods:
        opt_in = cast(
            _WindowsWorkerProductOptInAuthority[_OptInDecisionMethods, _OptInValue],
            self._opt_in,
        )
        return opt_in.revoke(
            plugin_id=plugin_id,
            operation_id=operation_id,
            expected_generation=decision.generation,
        )

    @property
    def product_owner(self) -> WindowsLocalWheelProductSessionOwner:
        return self._product

    def _assert_receipt_issuance_current(self) -> None:
        self._product.assert_session_runtime_current(self._runtime)
        self._runtime.assert_selected_plugin_manifest_current(self._selected)

    def _persist_issued_receipt(
        self, policy: ProductWorkerActivationPolicyV1, decision: _OptInDecisionMethods,
    ) -> ProductWorkerActivationReceiptV1:
        with self._product.epoch_runtime.borrow_product_state_root_descriptor() as root:
            receipt = self._journal.issue(
                directory_fd=root,
                policy=policy,
                opt_in_decision_digest=decision.decision_digest,
            )
        self._product.assert_session_runtime_current(self._runtime)
        return receipt

    @contextmanager
    def serialized_admission(self) -> Iterator[None]:
        """Hold Product selection and GC through the first Worker effect."""

        with self._product.gc_gate.guard(require_write=True):
            self._product.assert_session_runtime_current(self._runtime)
            yield

    def _read_current_receipt_record(
        self, receipt: ProductWorkerActivationReceiptV1
    ) -> R | None:
        self._product.assert_session_runtime_current(self._runtime)
        with self._product.epoch_runtime.borrow_product_state_root_descriptor() as root:
            records = self._journal.records(directory_fd=root)
        return self._latest(records, receipt.policy)

    def current_backend_capture_expectation(
        self, receipt: ProductWorkerActivationReceiptV1
    ) -> WindowsBackendMaterialExpectationV1:
        """Derive Hosting's expectation only from a current Product receipt."""

        with self._product.gc_gate.guard():
            if (
                not isinstance(receipt, ProductWorkerActivationReceiptV1)
                or self.current_witness(receipt) != receipt.authority_witness
            ):
                raise self._receipt_error(self._error_prefix + "receipt_stale")
            material = self._backend_type._read(self._product)
            closure = material.native_closure()
            if (
                closure.native_profile_catalog_revision
                != receipt.policy.native_profile_catalog_revision
                or self.current_witness(receipt) != receipt.authority_witness
            ):
                raise self._receipt_error(self._error_prefix + "receipt_stale")
            return material.expectation

    def _payload_from_selected(
        self,
        receipt: ProductWorkerActivationReceiptV1,
        selected: PackageProductSelectedPluginManifestV1,
    ) -> PayloadT:
        candidate, configuration, body = self._read_selected_payload_facts(receipt, selected)
        if (
            body is None
            or _ProductWorkerReceiptAuthority._selected_worker_payload_is_stale(
                receipt, selected, candidate, body
            )
        ):
            raise self._receipt_error(self._error_prefix + "selected_payload_stale")
        return self._make_payload(
            configuration=configuration, body=body, digest=candidate.executable_digest
        )

    def current_selected_payload(
        self, receipt: ProductWorkerActivationReceiptV1
    ) -> PayloadT:
        """Read verified Windows PE bytes from the current Product selection."""

        with self._product.gc_gate.guard():
            self.current_backend_capture_expectation(receipt)
            selected = self.current_selected_manifest(receipt)
            payload = self._payload_from_selected(receipt, selected)
            if self.current_witness(receipt) != receipt.authority_witness:
                raise self._receipt_error(self._error_prefix + "selected_payload_stale")
            return payload

    def current_payload_and_worker_owner_id(
        self, receipt: ProductWorkerActivationReceiptV1
    ) -> tuple[PayloadT, str]:
        """Capture payload and owner in one Product read with two full rechecks.

        Each witness verifies the complete installed backend. The selected
        root is captured between them; the final witness rechecks receipt and
        opt-in authority before either value is returned.
        """

        with self._product.gc_gate.guard():
            if (
                not isinstance(receipt, ProductWorkerActivationReceiptV1)
                or self.current_witness(receipt) != receipt.authority_witness
            ):
                raise self._receipt_error(self._error_prefix + "receipt_stale")
            selected = self._capture_selected_manifest_under_gc_guard(receipt)
            payload = self._payload_from_selected(receipt, selected)
            opt_in = self._allowed_opt_in(self._opt_in.current(receipt.policy.plugin_id))
            if opt_in is None or self.current_witness(receipt) != receipt.authority_witness:
                raise self._receipt_error(self._error_prefix + "receipt_stale")
            return payload, opt_in.owner_id

    def plan_current_native_attempt(
        self,
        receipt: ProductWorkerActivationReceiptV1,
        worker_request: ManagedWorkerLaunchRequestV1,
    ) -> _WindowsLpacProductWorkerProfilePlan:
        """Build one LPAC plan from Product facts, including Hosting recheck."""

        if not isinstance(worker_request, ManagedWorkerLaunchRequestV1):
            raise TypeError("Windows Worker native request is invalid")
        with self._product.gc_gate.guard():
            expectation = self.current_backend_capture_expectation(receipt)
            candidate = verify_product_selected_worker_candidate(
                self._selected,
                contribution_id=receipt.policy.contribution_id,
                native_platform="windows-amd64",
            )
            identity = worker_request.identity
            if (
                identity.product_id != self._product_id
                or identity.scope_id != receipt.policy.product_scope_id
                or identity.plugin_id != receipt.policy.plugin_id
                or identity.plugin_revision_digest
                != receipt.policy.plugin_revision_digest
                or identity.contribution_id != receipt.policy.contribution_id
                or identity.owner_generation
                != receipt.policy.owner_selection_generation
                or worker_request.runtime.executable_digest
                != candidate.executable_digest
            ):
                raise self._receipt_error(self._error_prefix + "native_request_stale")
            material = self._backend_type._read(self._product)
            if worker_request.runtime.package_root.parent != self._product.state_root:
                raise self._receipt_error(
                    self._error_prefix + "native_payload_root_changed"
                )
            plan = _plan_windows_lpac_product_worker_profile(
                worker_request=worker_request,
                native_profile_catalog_revision=(
                    receipt.policy.native_profile_catalog_revision
                ),
                containment_launcher_sha256=(material.review.approval.launcher_sha256),
                platform_imports=WINDOWS_LPAC_PLATFORM_IMPORTS,
                backend_material_expectation=expectation,
                release_profile_sha256=material.review.approval.profile_sha256,
                owner_private_ancestors=True,
            )
            if (
                plan.expected_native_policy_closure_fingerprint
                != receipt.policy.expected_native_policy_closure_fingerprint
                or self.current_witness(receipt) != receipt.authority_witness
            ):
                raise self._receipt_error(self._error_prefix + "native_plan_stale")
            return plan

    def _read_derivation_facts(
        self,
    ) -> tuple[ProductWorkerNativeClosureFacts, SessionDiscoveryMetadata | None]:
        session_discovery = self._read_derivation_discovery()
        return self._native.current_closure(), session_discovery

    @staticmethod
    def _latest(
        records: tuple[R, ...],
        policy: ProductWorkerActivationPolicyV1,
    ) -> R | None:
        return latest_receipt_record(records, policy)


OptInProjectionT = TypeVar("OptInProjectionT")


_OptInJournalCommands = tuple[Callable[[str], D | None], Callable[..., D]]


class _ProductWorkerOptInPlanning(Generic[D, P]):
    _opt_in_error: ClassVar[type[RuntimeError]]
    _error_prefix: ClassVar[str]
    _opt_in_type: ClassVar[type[_OptInValue]]
    _product_id: ClassVar[str]
    _selection_error_prefix: ClassVar[str]
    _requiredness_error: ClassVar[str]
    _product: PosixLocalWheelProductSessionOwner | WindowsLocalWheelProductSessionOwner

    def _current_native_closure(self) -> ProductWorkerNativeClosureFacts:
        raise NotImplementedError("the installed native owner is required")

    def _capture_allowed_candidate(
        self, plugin_id: str,
    ) -> tuple[PackageProductLocalWheelBindingV1, PackageProductLocalWorkerAdmissionV1]:
        binding, admission = _capture_worker_opt_in_selection(
            self._product, plugin_id, product_id=self._product_id,
            error_type=self._opt_in_error, error_prefix=self._selection_error_prefix,
        )
        if self._current_native_closure().native_platform != admission.native_platform:
            raise self._opt_in_error(self._error_prefix + "opt_in_native_platform_changed")
        return binding, admission

    def _plan_allow(
        self,
        previous: _OptInDecisionMethods | None,
        *,
        binding: PackageProductLocalWheelBindingV1,
        admission: PackageProductLocalWorkerAdmissionV1,
        plugin_id: str,
        operation_id: str,
        expected_generation: int,
        require_worker: bool,
    ) -> P:
        """Validate a current allow or return the exact prior opt-in for replay."""
        generation = 0 if previous is None else previous.generation
        kill_generation = 0 if previous is None else previous.kill_switch_generation
        if (
            previous is not None
            and previous.operation_id == operation_id
            and (previous.action == "allow")
            and (previous.generation == expected_generation + 1)
        ):
            prior_opt_in = cast("ProductWorkerOptInFacts | None", previous.opt_in)
            if (
                prior_opt_in is None
                or prior_opt_in.plugin_id != plugin_id
                or prior_opt_in.contribution_id != admission.contribution_id
                or (prior_opt_in.owner_id != admission.owner_id)
                or (prior_opt_in.artifact_digest != binding.artifact_digest)
                or (prior_opt_in.native_platform != admission.native_platform)
                or (prior_opt_in.require_worker != require_worker)
            ):
                raise self._opt_in_error(
                    self._error_prefix + "opt_in_operation_conflict"
                )
            return cast(P, prior_opt_in)
        if generation != expected_generation:
            raise self._opt_in_error(self._error_prefix + "opt_in_stale")
        return cast(Callable[..., P], type(self)._opt_in_type)(
            plugin_id=plugin_id,
            contribution_id=admission.contribution_id,
            owner_id=admission.owner_id,
            artifact_digest=binding.artifact_digest,
            native_platform=admission.native_platform,
            owner_selection_generation=generation + 1,
            kill_switch_generation=kill_generation,
            require_worker=require_worker,
        )


    def _allow_commands(self) -> AbstractContextManager[_OptInJournalCommands[D]]:
        raise NotImplementedError("the native opt-in journal is required")

    def allow(
        self,
        *,
        plugin_id: str,
        operation_id: str,
        expected_generation: int,
        require_worker: bool,
    ) -> D:
        """Record the current candidate and approved native release in one transaction."""
        if type(require_worker) is not bool:
            raise TypeError(self._requiredness_error)
        with self._product.gc_gate.guard(require_write=True):
            binding, admission = self._capture_allowed_candidate(plugin_id)
            with self._allow_commands() as (current, change):
                opt_in = self._plan_allow(
                    current(plugin_id),
                    binding=binding,
                    admission=admission,
                    plugin_id=plugin_id,
                    operation_id=operation_id,
                    expected_generation=expected_generation,
                    require_worker=require_worker,
                )
                return change(
                    plugin_id=plugin_id,
                    operation_id=operation_id,
                    expected_generation=expected_generation,
                    action="allow",
                    opt_in=opt_in,
                )


class _PosixWorkerProductOptInAuthority(
    _ProductWorkerOptInPlanning[D, P], Generic[D, OptInProjectionT, P]
):
    _product: PosixLocalWheelProductSessionOwner
    _journal: OptInJournal[D, OptInProjectionT, P]

    _journal_type: type[OptInJournal[D, OptInProjectionT, P]]
    _open_native_reader: Callable[
        [PosixLocalWheelProductSessionOwner], ProductNativeClosureReadPort
    ]
    _candidate_required: ClassVar[str]

    def __init__(self, product_owner: PosixLocalWheelProductSessionOwner) -> None:
        if not is_posix_worker_candidate_product(product_owner, product_id=self._product_id):
            raise ValueError(self._candidate_required)
        self._product = product_owner
        self._journal = bind_posix_product_worker_opt_in_journal(self._journal_type, product_owner)

    def _current_native_closure(self) -> ProductWorkerNativeClosureFacts:
        return self._open_native_reader(self._product).current_closure()

    def current(self, plugin_id: str) -> D | None:
        return self._journal.current(plugin_id)

    def _allow_commands(self) -> AbstractContextManager[_OptInJournalCommands[D]]:
        return nullcontext((self._journal.current, self._journal.change))

    def revoke(
        self, *, plugin_id: str, operation_id: str, expected_generation: int
    ) -> D:
        """Revoke even when the selected candidate or native bytes disappeared."""
        with self._product.gc_gate.guard(require_write=True):
            self._product.assert_root_gc_authority_current()
            return self._journal.change(
                plugin_id=plugin_id,
                operation_id=operation_id,
                expected_generation=expected_generation,
                action="revoke",
                opt_in=None,
            )


class _WindowsWorkerProductOptInAuthority(
    _ProductWorkerOptInPlanning[D, P], Generic[D, P]
):
    _product: WindowsLocalWheelProductSessionOwner
    _journal: WindowsOptInRecords[D, P]

    _journal_type: type[WindowsOptInRecords[D, P]]

    _backend_type: ClassVar[type[_WindowsBackendInstalledMethods]]

    def __init__(self, product: WindowsLocalWheelProductSessionOwner) -> None:
        require_windows_worker_candidate_product(product, product_id=self._product_id)
        product.assert_root_gc_authority_current()
        self._product = product
        self._journal = bind_windows_product_worker_journal(
            self._journal_type, product, WORKER_OPT_IN_JOURNAL_NAME
        )

    def _current_native_closure(self) -> ProductWorkerNativeClosureFacts:
        return self._backend_type._read(self._product).native_closure()

    def current(self, plugin_id: str) -> D | None:
        with WindowsProductWorkerHistoryAccess(self._product).decision_root() as root:
            return self._journal.current(plugin_id, directory_fd=root)

    @contextmanager
    def _allow_commands(self) -> Iterator[_OptInJournalCommands[D]]:
        with self._product.epoch_runtime.borrow_product_state_root_descriptor() as root:
            yield (
                partial(self._journal.current, directory_fd=root),
                partial(self._journal.change, directory_fd=root),
            )

    def revoke(
        self,
        *,
        plugin_id: str,
        operation_id: str,
        expected_generation: int,
    ) -> D:
        """Persist a kill generation even if the release has disappeared."""

        with WindowsProductWorkerHistoryAccess(self._product).decision_root(
            require_write=True
        ) as root:
            return self._journal.change(
                directory_fd=root,
                plugin_id=plugin_id,
                operation_id=operation_id,
                expected_generation=expected_generation,
                action="revoke",
                opt_in=None,
            )


class CodingWorkerProductOptInError(WorkerOperationError):
    pass


class _CodingWorkerOptInPolicy:
    _opt_in_error: ClassVar[type[RuntimeError]] = CodingWorkerProductOptInError
    _error_prefix: ClassVar[str] = "coding_worker_"
    _product_id: ClassVar[str] = "coding"
    _requiredness_error: ClassVar[str] = "Coding Worker requiredness must be boolean"
    _selection_error_prefix: ClassVar[str] = "coding_worker"
    _opt_in_type: ClassVar[type[_OptInValue]] = CodingWorkerOptInV1


class CodingWorkerProductOptInOwner(
    _CodingWorkerOptInPolicy,
    _PosixWorkerProductOptInAuthority[
        CodingWorkerOptInDecisionV1,
        CodingWorkerOptInRetentionProjectionV1,
        CodingWorkerOptInV1,
    ],
):
    """Derive an operator decision from current Product facts, without launching."""

    _candidate_required = "Coding Worker candidate Product owner is required"
    _journal_type = CodingWorkerOptInJournal
    _open_native_reader = staticmethod(open_coding_product_installed_worker_release_reader)


class CodingWindowsWorkerProductOptInOwner(
    _CodingWorkerOptInPolicy,
    _WindowsWorkerProductOptInAuthority[CodingWorkerOptInDecisionV1, CodingWorkerOptInV1],
):
    _journal_type = CodingWindowsWorkerOptInJournal
    _backend_type = CodingWindowsWorkerInstalledBackendV1


_CrashProductT = TypeVar(
    "_CrashProductT",
    PosixLocalWheelProductSessionOwner,
    WindowsLocalWheelProductSessionOwner,
)


class ClosedProductWorkerCrashRecoveryAuthority(Generic[_CrashProductT]):
    """Provide Product serialization while refusing fresh activation authority."""

    _admission_error: str

    def __init__(self, product: _CrashProductT) -> None:
        self._product: _CrashProductT = product

    @contextmanager
    def serialized_admission(self) -> Iterator[None]:
        with self._product.gc_gate.guard(require_write=True):
            self._product.assert_root_gc_authority_current()
            yield
            self._product.assert_root_gc_authority_current()

    def current_witness(
        self, _receipt: ProductWorkerActivationReceiptV1
    ) -> ActivationWitness:
        return _STALE_WITNESS

    def latch_kill_switch(self, *, expected_generation: int) -> int:
        raise ValueError(self._admission_error)


class _GateJournalAppender(Protocol):
    def append(
        self,
        *,
        phase: Literal["intent", "bound"],
        attempt_id: str,
        worker_identity_fingerprint: str,
        receipt_fingerprint: str,
        policy_fingerprint: str,
        scope_id: str,
        native_closure_digest: str,
        identity: WorkerNativeProcessIdentityV1 | None = None,
    ) -> object: ...


class _GateClosureDocument(Protocol):
    def to_dict(self) -> dict[str, object]: ...


class _StartGateReceiptAuthority(Protocol):
    @property
    def product_owner(self) -> PosixLocalWheelProductSessionOwner: ...
    def current_witness(
        self, receipt: ProductWorkerActivationReceiptV1
    ) -> ActivationWitness: ...
    def current_native_launch_material(
        self, receipt: ProductWorkerActivationReceiptV1
    ) -> ProductWorkerNativeLaunchMaterialFacts: ...


_GateReceiptAuthorityT = TypeVar("_GateReceiptAuthorityT", bound=_StartGateReceiptAuthority)


def _open_start_gate_pipe() -> tuple[int, int]:
    pipe2 = getattr(os, "pipe2", None)
    cloexec = getattr(os, "O_CLOEXEC", None)
    if not callable(pipe2) or cloexec is None:
        raise OSError(
            errno.ENOSYS,
            "atomic close-on-exec pipes are unavailable on this platform",
        )
    return cast(tuple[int, int], pipe2(cloexec))


class PosixProductWorkerStartGate(Generic[_GateReceiptAuthorityT]):
    """Original pipe/Journal/release transaction; no additional custody state."""

    _error_type: type[RuntimeError]
    _error_prefix: str
    _journal_type: Callable[[PosixLocalWheelProductSessionOwner], _GateJournalAppender]
    _receipt_owner: _GateReceiptAuthorityT
    _receipt_owner_type: type[_GateReceiptAuthorityT]
    _receipt_owner_required: str

    def __init__(
        self,
        *,
        receipt_owner: _GateReceiptAuthorityT,
        receipt: ProductWorkerActivationReceiptV1,
        worker_request: ManagedWorkerLaunchRequestV1,
        attempt_id: str,
    ) -> None:
        if not isinstance(receipt_owner, self._receipt_owner_type):
            raise TypeError(self._receipt_owner_required)
        _require_exact_binding(receipt=receipt, worker_request=worker_request)
        if attempt_id != worker_request.identity.attempt_id:
            raise self._error_type(self._error_prefix + "_attempt_mismatch")
        product = receipt_owner.product_owner
        self._read_fd = -1
        self._write_fd = -1
        self._released = False
        self._receipt_owner = receipt_owner
        self._receipt = receipt
        self._worker_identity_fingerprint = worker_request.identity.fingerprint
        self._attempt_id = attempt_id
        self._journal = self._journal_type(product)
        with product.gc_gate.guard(require_write=True):
            self._recheck()
            self._native_closure_digest = self._current_closure_digest()
            read_fd, write_fd = _open_start_gate_pipe()
            self._read_fd, self._write_fd = (read_fd, write_fd)
            try:
                os.set_blocking(write_fd, False)
                self._journal.append(
                    phase="intent",
                    attempt_id=attempt_id,
                    worker_identity_fingerprint=self._worker_identity_fingerprint,
                    receipt_fingerprint=receipt.fingerprint,
                    policy_fingerprint=receipt.policy.fingerprint,
                    scope_id=receipt.policy.product_scope_id,
                    native_closure_digest=self._native_closure_digest,
                )
            except BaseException:
                self.close()
                raise

    @property
    def start_gate_read_fd(self) -> int:
        if self._read_fd < 0 or self._write_fd < 0 or self._released:
            raise self._error_type(self._error_prefix + "_closed")
        return self._read_fd

    @property
    def receipt_owner(self) -> _GateReceiptAuthorityT:
        return self._receipt_owner

    @property
    def receipt_fingerprint(self) -> str:
        return self._receipt.fingerprint

    @property
    def worker_identity_fingerprint(self) -> str:
        return self._worker_identity_fingerprint

    @property
    def attempt_id(self) -> str:
        return self._attempt_id

    def release(self, witness: WorkerGatedStartWitnessV1) -> None:
        """Persist exact native identity before allowing the captured child to exec."""
        if self._read_fd < 0 or self._write_fd < 0 or self._released:
            raise self._error_type(self._error_prefix + "_closed")
        try:
            with self._receipt_owner.product_owner.gc_gate.guard(require_write=True):
                self._recheck()
                if self._current_closure_digest() != self._native_closure_digest:
                    raise self._error_type(
                        self._error_prefix + "_native_closure_changed"
                    )
                if type(witness) is not WorkerGatedStartWitnessV1:
                    raise self._error_type(self._error_prefix + "_witness_invalid")
                gate = os.fstat(self._read_fd)
                if (witness.gate_device, witness.gate_inode) != (
                    gate.st_dev,
                    gate.st_ino,
                ):
                    raise self._error_type(self._error_prefix + "_child_mismatch")
                self._journal.append(
                    phase="bound",
                    attempt_id=self._attempt_id,
                    worker_identity_fingerprint=self._worker_identity_fingerprint,
                    receipt_fingerprint=self._receipt.fingerprint,
                    policy_fingerprint=self._receipt.policy.fingerprint,
                    scope_id=self._receipt.policy.product_scope_id,
                    native_closure_digest=self._native_closure_digest,
                    identity=witness.native_identity,
                )
                if os.write(self._write_fd, b"S") != 1:
                    raise self._error_type(self._error_prefix + "_release_failed")
                self._released = True
        finally:
            self.close()

    def close(self) -> None:
        for name in ("_write_fd", "_read_fd"):
            descriptor = getattr(self, name, -1)
            if descriptor >= 0:
                setattr(self, name, -1)
                os.close(descriptor)

    def _recheck(self) -> None:
        if (
            self._receipt_owner.current_witness(self._receipt)
            != self._receipt.authority_witness
        ):
            raise self._error_type(self._error_prefix + "_receipt_stale")

    def _current_closure_digest(self) -> str:
        material = self._receipt_owner.current_native_launch_material(self._receipt)
        return sha256(
            canonical_json_bytes(cast(_GateClosureDocument, material.closure).to_dict())
        ).hexdigest()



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

class _CodingWorkerReceiptCustody(
    _ProductWorkerReceiptAuthority[CodingWorkerSelectedPayloadV1]
):
    """Bounded receipt identity and payload for the retained Coding Worker format."""

    _receipt_error = CodingWorkerReceiptError
    _error_prefix = "coding_worker_"
    _product_id = "coding"
    _receipt_session_label = "Coding Session owner"
    _max_files = 64
    _max_total_bytes = 16 * 1024 * 1024
    _opt_in_type = CodingWorkerOptInV1
    _native_closure_type = CodingWorkerNativeClosureV1
    _native_profile_id = _POSIX_QUERY_CONTAINED_PROFILE_ID
    _policy_selection_error = CodingWorkerPolicySelectionError
    _payload_type = CodingWorkerSelectedPayloadV1
    _derive_domain_policy = staticmethod(_DERIVE_SELECTED_WORKER_POLICY)


class _CodingPosixWorkerReceiptCustody(
    _CodingReceiptHistory,
    _PosixWorkerProductReceiptAuthority[
        CodingWorkerReceiptRecordV1,
        CodingWorkerSelectedPayloadV1,
        CodingWorkerNativeLaunchMaterialV1,
    ],
    _CodingWorkerReceiptCustody,
):
    """Issue and recheck receipts using the original POSIX native and history owners."""

    _native_reader_type = CodingProductInstalledWorkerReleaseReader
    _open_installed_native_reader = staticmethod(open_coding_product_installed_worker_release_reader)
    _native_error = CodingWorkerNativeClosureReadError

    _preparation: ClassVar[_PosixWorkerPreparationBindings]

    def _worker_preparation(self) -> _PosixWorkerPreparationBindings:
        return self._preparation

    _receipt_factory_label = "Coding Worker"
    _receipt_opt_in_journal_type = staticmethod(lambda: CodingWorkerOptInJournal)
    _opt_in: CodingWorkerOptInJournal
    _receipt_history_type = _CodingReceiptHistory

    __init__ = _PosixWorkerProductReceiptAuthority._initialize_receipt_owner


class _CodingWindowsWorkerReceiptCustody(
    _WindowsWorkerProductReceiptAuthority[CodingWorkerReceiptRecordV1, CodingWorkerSelectedPayloadV1],
    _CodingWorkerReceiptCustody,
):
    """Issue and recheck receipts using the original Windows backend and journals."""

    _preparation: ClassVar[_WindowsWorkerPreparationBindings]

    def _worker_preparation(self) -> _WindowsWorkerPreparationBindings:
        return self._preparation

    _receipt_factory_label = "Windows Worker"
    _native_error = CodingWindowsWorkerInstalledBackendError
    _opt_in: CodingWindowsWorkerProductOptInOwner
    _receipt_source_trust_class = "local-worker-candidate"
    _receipt_opt_in_factory = staticmethod(CodingWindowsWorkerProductOptInOwner)
    _receipt_native_factory = staticmethod(CodingWindowsWorkerInstalledBackendReader)
    _receipt_journal_factory = staticmethod(CodingWindowsWorkerReceiptJournal)
    _backend_type = CodingWindowsWorkerInstalledBackendV1

    __init__ = _WindowsWorkerProductReceiptAuthority._initialize_receipt_owner


def bind_coding_windows_receipt_owner(
    discovery: type[_CodingWorkerTranscriptDiscovery], *, module: str,
) -> tuple[
    type[_CodingWindowsWorkerReceiptCustody],
    type[_CodingWindowsWorkerCleanupEvidence[_CodingWindowsWorkerReceiptCustody]],
    _WindowsWorkerPreparationBindings,
]:
    """Join the receipt, cleanup evidence, and native preparation to one transcript type."""
    from ._coding_windows_worker_retirement import _CodingWindowsWorkerCleanupEvidence

    class CodingWindowsWorkerProductReceiptOwner(_CodingWindowsWorkerReceiptCustody):
        _receipt_discovery = discovery

    receipt_owner = CodingWindowsWorkerProductReceiptOwner
    receipt_owner.__qualname__ = receipt_owner.__name__
    receipt_owner.__module__ = module

    class CodingWindowsWorkerCleanupEvidenceAuthority(
        _CodingWindowsWorkerCleanupEvidence[_CodingWindowsWorkerReceiptCustody],
    ):
        _cleanup_receipt_owner_type = receipt_owner

    CodingWindowsWorkerCleanupEvidenceAuthority.__qualname__ = "CodingWindowsWorkerCleanupEvidenceAuthority"
    CodingWindowsWorkerCleanupEvidenceAuthority.__module__ = receipt_owner.__module__
    preparation = bind_coding_windows_worker_preparation(
        evidence=CodingWindowsWorkerCleanupEvidenceAuthority, receipt_owner_type=receipt_owner,
    )
    receipt_owner._preparation = preparation
    return receipt_owner, CodingWindowsWorkerCleanupEvidenceAuthority, preparation


@dataclass(frozen=True, slots=True)
class WorkerReceiptPreparation:
    """Join the two native receipt routes to one admitted transcript type."""

    discovery: type[_CodingWorkerTranscriptDiscovery]
    posix_owner: type[_CodingPosixWorkerReceiptCustody]
    posix_start_gate: type[CodingPosixProductWorkerStartGate[_CodingPosixWorkerReceiptCustody]]
    posix_payload: CodingPosixPayloadProgram
    posix_preparation: _PosixWorkerPreparationBindings
    windows_owner: type[_CodingWindowsWorkerReceiptCustody]
    windows_evidence: type[_CodingWindowsWorkerCleanupEvidence[_CodingWindowsWorkerReceiptCustody]]
    windows_preparation: _WindowsWorkerPreparationBindings

    @classmethod
    def bind(
        cls, transcript: type[_AttachedTranscriptReadPort], *, module: str,
    ) -> Self:
        from ._posix_worker_journals import bind_coding_posix_receipt_owner

        discovery = bind_worker_transcript_discovery(transcript)
        posix = bind_coding_posix_receipt_owner(discovery, module=module)
        windows = bind_coding_windows_receipt_owner(discovery, module=module)
        return cls(discovery, *posix, *windows)

    @property
    def owner_types(self) -> tuple[type[object], type[object]]:
        return self.posix_owner, self.windows_owner
