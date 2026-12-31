"Complete Product Worker receipt custody using existing history/native owners.\n\nProduct DTOs and selection policy remain caller bindings. These fixed platform\nprograms hold only the original owner's state; no additional runtime is created.\n"

from __future__ import annotations

import os
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    ClassVar,
    Generic,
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
from loushang.harness.package_product._coding_worker_installed_native import (
    CodingProductInstalledWorkerReleaseReader,
    CodingWorkerNativeLaunchMaterialV1,
    open_coding_product_installed_worker_release_reader,
)
from loushang.harness.package_product._coding_worker_native_release import (
    CodingWorkerNativeClosureReadError,
)
from loushang.harness.package_product._coding_worker_windows_installed_backend import (
    CodingWindowsWorkerInstalledBackendError,
    CodingWindowsWorkerInstalledBackendReader,
    CodingWindowsWorkerInstalledBackendV1,
)
from loushang.harness.package_product.execution.contracts import (
    PackageProductRuntimeActivationError,
)
from loushang.harness.package_product.execution.local_wheel import (
    PackageProductSelectedPluginManifestV1,
    PosixLocalWheelProductSessionOwner,
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.execution.runtime import (
    PackageProductRuntimeBindingV1,
)
from loushang.harness.package_product.execution.worker_candidate import (
    ProductWorkerNativeLaunchMaterialFacts,
    ProductWorkerSelectedPayloadFacts,
    WorkerPackageCandidateV1,
    _capture_selected_worker_manifest,
    verify_product_selected_worker_candidate,
)
from loushang.harness.package_product.execution.worker_candidate import (
    _read_product_selected_worker_payload_facts as _read_product_selected_worker_payload_facts,
)
from loushang.harness.package_product.worker.authority.opt_in import (
    CodingWindowsWorkerProductOptInOwner,
    D,
    OptInProjectionT,
    P,
    _WindowsWorkerProductOptInAuthority,
)
from loushang.harness.package_product.worker.authority.selection import (
    CodingWorkerPolicySelectionError,
    CodingWorkerSelectedPayloadV1,
    ProductNativeClosureReadPort,
    ProductNativeLaunchReadPort,
    ProductSessionDiscoveryReadPort,
    _CodingWorkerTranscriptDiscovery,
    _ProductWorkerBasePolicyGuard,
    _receipt_discovery_matches,
    _WorkerPayloadCustody,
)
from loushang.harness.package_product.worker.history.access import (
    WORKER_OPT_IN_JOURNAL_NAME,
    PosixProductWorkerHistoryAccess,
    WindowsProductActivationStateStore,
    _CodingReceiptHistory,
    bind_posix_product_worker_opt_in_journal,
    bind_windows_product_worker_journal,
    open_posix_product_worker_receipt_history,
)
from loushang.harness.package_product.worker.posix.start_gate import (
    _DERIVE_SELECTED_WORKER_POLICY,
)
from loushang.harness.package_product.worker.windows.backend_release import (
    _WindowsBackendInstalledMethods,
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
    PackageProductLocalWheelPolicy,
)
from loushang.harness.resources.plugins.declarations import (
    PluginLocalWorkerConfiguration,
)
from loushang.harness.resources.plugins.selection import PluginSelectionPlanV2
from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.transcript._attached_discovery import (
    _AttachedTranscriptReadPort,
)
from loushang.harness.transcript.directory import AgentTranscriptDirectoryRuntime
from loushang.harness.transcript.discovery import SessionDiscoveryMetadata
from loushang.harness.worker._native_profile_bridge import (
    ProductWorkerNativeProfilePort,
    _bind_posix_static_contained_product_worker_profile,
    _plan_windows_lpac_product_worker_profile,
    _WindowsLpacProductWorkerProfilePlan,
    _WindowsLpacProvisioningStateStore,
)
from loushang.harness.worker._ordinary_prepare import _Evidence, _PendingLaunch
from loushang.harness.worker._ordinary_prepare import _Gate as _Gate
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
from loushang.harness.worker.history._opt_in import (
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
    CodingWindowsWorkerReceiptJournal,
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
)
from loushang.harness.worker.product_facts import (
    CodingWorkerNativeClosureV1,
    CodingWorkerOptInV1,
    ProductWorkerNativeClosureFacts,
    ProductWorkerOptInFacts,
)
from loushang.hosting.windows_backend_material import (
    WINDOWS_LPAC_PLATFORM_IMPORTS,
    WindowsBackendMaterialExpectationV1,
)

if TYPE_CHECKING:
    from loushang.harness.package_product.worker.recovery.payload_records import (
        CodingWindowsProductWorkerPendingLaunchV1,
        CodingWindowsWorkerPayloadLeaseV1,
    )
    from loushang.harness.package_product.worker.windows.attempt import (
        WindowsProductWorkerPayload,
    )
    from loushang.harness.package_product.worker.windows.launch_intent import (
        CodingWindowsWorkerLaunchIntentV1,
    )
    from loushang.harness.package_product.worker.windows.recovery_inventory import (
        CodingWindowsWorkerRecoveryAttemptV1,
    )

_STALE_WITNESS: ActivationWitness = ("0" * 64, "0" * 64, "stale", 0, 0)
R = TypeVar("R", bound=_ReceiptRecordMethods)
PayloadT = TypeVar("PayloadT", bound=ProductWorkerSelectedPayloadFacts)
MaterialT = TypeVar("MaterialT", bound=ProductWorkerNativeLaunchMaterialFacts)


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


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._worker_product_authority"
)
