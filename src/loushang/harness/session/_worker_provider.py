"""Session graph integration for an owner-admitted Worker Provider."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Coroutine
from dataclasses import dataclass, field
from functools import partial
from hashlib import sha256
from typing import TYPE_CHECKING, Any, ClassVar, Generic, Protocol, Self, TypeVar, cast

from loushang.harness.capabilities import MODEL_INPUT_CAPABILITY_DEFINITION
from loushang.harness.capabilities.consumer_requirements import (
    ProductCompositionAuthorityContext,
    ProductCompositionCompiler,
)
from loushang.harness.capabilities.contracts import (
    CapabilityDefinition,
    CapabilityRequirement,
)
from loushang.harness.capabilities.provider_admission import (
    CapabilityProviderCandidateEnvelope,
    CapabilityProviderOwnerAuthority,
    CapabilityWorkerProviderBindingSpec,
    _admit_provider_for_duration,
)
from loushang.harness.capabilities.provider_binding import (
    CapabilityBundleProviderBinding,
    CapabilityBundleValue,
    CapabilityFacetBinding,
    CapabilityProviderContext,
)
from loushang.harness.capabilities.provider_selection import (
    ResolvedCapabilityProvider,
    ResolvedCapabilityProviderSet,
)
from loushang.harness.resume_effects import ResumeEffectParentContextV1
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.session.capability_composition_inputs import (
    PreparedSessionWorkerCapabilityComponent,
    SessionCapabilityCompositionInputs,
    SessionCapabilityWorkerComponentRequest,
)
from loushang.harness.transcript._coding_resume_attempt import (
    CodingActivationAttemptV1,
    CodingResumeRecoveryRequired,
)
from loushang.harness.transcript._coding_resume_attempt_v2 import (
    CodingActivationAttemptV2,
)
from loushang.harness.worker._ordinary_prepare import (
    _NativeWorkerAttempt,
    _prepare_posix_native_worker,
    _prepare_windows_native_worker,
    _ResumeBinding,
)
from loushang.harness.worker.capability_query import (
    CapabilityQueryWorkerAdapter,
    CapabilityWorkerAdmissionV1,
    CapabilityWorkerAuthorityV1,
    CapabilityWorkerBindingV1,
    CapabilityWorkerFacetGrantV1,
    _admission_for_worker,
    _binding_for_worker,
    bind_capability_query_worker_adapter,
)
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.facet_proxy import CapabilityWorkerReadOnlyFacetProxy
from loushang.harness.worker.payload._selected_payload import _PendingPayload
from loushang.harness.worker.product_activation import (
    ProductWorkerActivationReceiptV1,
    _WorkerResumeSettlementMethods,
)

if TYPE_CHECKING:
    from loushang.harness.package_product._worker_product_authority import (
        _WorkerBaseCompilationFacts,
    )
    from loushang.harness.package_product.product_local_wheel_runtime import (
        PackageProductSelectedPluginManifestV1,
    )
    from loushang.harness.session.product_composition_assembly import (
        OrdinaryWorkerSessionPreparation,
        _PreparedBaseSession,
        _WorkerBindingT,
        _WorkerSessionComposition,
    )
    from loushang.harness.transcript.product_session import ProductTranscriptSession
    from loushang.harness.worker.contracts import WorkerLaunchIdentityV1
    from loushang.harness.worker.facet_owner import WorkerSymbolQueryProfile
    from loushang.harness.worker.facet_proxy import _WorkerSymbolFacetConsumer
    from loushang.harness.worker.native_executable_format import (
        WorkerNativeExecutablePlatform,
    )
    from loushang.harness.worker.supervisor import WorkerSupervisor


class _FacetGrantAuthority(Protocol):
    def issue_read_only_facet(
        self, *, capability_id: str, facet_id: str
    ) -> tuple[CapabilityWorkerFacetGrantV1, Callable[[object], object]]: ...


class _BasePolicyGuard(Protocol):
    def assert_current(self) -> None: ...


class _WorkerAttemptRelease:
    def __init__(self, release_attempt: Callable[[], Awaitable[None]]) -> None:
        self._release_attempt = release_attempt
        self._lock = asyncio.Lock()
        self._released = False

    async def release_once(self) -> bool:
        async with self._lock:
            if self._released:
                return False
            await self._release_attempt()
            self._released = True
            return True


def _prepare_worker_provider_binding(
    *,
    resolved: ResolvedCapabilityProvider,
    receipt: ProductWorkerActivationReceiptV1,
    binding: CapabilityWorkerBindingV1,
    capability_authority: _FacetGrantAuthority,
    adapter: CapabilityQueryWorkerAdapter,
    worker_admission: CapabilityWorkerAdmissionV1,
    graph_generation: int,
    clock: Callable[[], int],
    release_attempt: Callable[[], Awaitable[None]],
    candidate: CapabilityProviderCandidateEnvelope,
    read_candidate: Callable[[], CapabilityProviderCandidateEnvelope],
    base_policy_binding: _BasePolicyGuard | None,
    renewing_provider_owner: CapabilityProviderOwnerAuthority | None,
    error_type: Callable[[str], RuntimeError],
    error_prefix: str,
    fingerprint_namespace: bytes,
) -> tuple[CapabilityBundleProviderBinding, CapabilityWorkerReadOnlyFacetProxy, _WorkerAttemptRelease]:
    """Bind approved facts; Product rechecks may perform IO at the original grant point."""
    admission_window = resolved.admission.expires_at - resolved.admission.issued_at
    last_grant_time = resolved.admission.issued_at

    def issue_grant():
        nonlocal last_grant_time
        now = clock()
        if type(now) is not int or now < last_grant_time:
            raise error_type(f"{error_prefix}_admission_expired")
        if renewing_provider_owner is None:
            if now >= resolved.admission.expires_at:
                raise error_type(f"{error_prefix}_admission_expired")
        else:
            current_candidate = read_candidate()
            owner_snapshot = renewing_provider_owner.snapshot()
            if (
                current_candidate != candidate
                or owner_snapshot.capability_id != resolved.capability_id
                or owner_snapshot.policy_revision
                != resolved.admission.owner_policy_revision
                or (
                    owner_snapshot.revocation_epoch
                    != resolved.admission.revocation_epoch
                )
                or (admission_window <= 0)
            ):
                raise error_type(f"{error_prefix}_renewal_changed")
            renewed = _admit_provider_for_duration(
                renewing_provider_owner,
                current_candidate,
                issued_at=now,
                eligibility_duration=admission_window,
                admission_duration=admission_window,
            )
            if (
                renewed.candidate_fingerprint
                != resolved.admission.candidate_fingerprint
                or renewed.owner_policy_revision
                != resolved.admission.owner_policy_revision
                or renewed.revocation_epoch != resolved.admission.revocation_epoch
            ):
                raise error_type(f"{error_prefix}_renewal_changed")
        if base_policy_binding is not None:
            base_policy_binding.assert_current()
        grant = capability_authority.issue_read_only_facet(
            capability_id=resolved.capability_id, facet_id=facet_id
        )
        last_grant_time = now
        return grant

    facet_id = resolved.provider.facets[0]
    issue_grant()
    facet = CapabilityWorkerReadOnlyFacetProxy(
        adapter=adapter,
        admission=worker_admission,
        capability_id=resolved.capability_id,
        facet_id=facet_id,
        owner_generation=binding.authority.owner_generation,
        graph_generation=graph_generation,
        issue_grant=issue_grant,
    )
    release = _WorkerAttemptRelease(release_attempt)

    def create(context: CapabilityProviderContext) -> CapabilityBundleValue:
        if (
            context.generation != graph_generation
            or context.product_id != receipt.policy.product_id
            or context.dependencies
        ):
            raise error_type(f"{error_prefix}_graph_mismatch")
        return CapabilityBundleValue((CapabilityFacetBinding(facet_id, facet),))

    async def dispose(value: CapabilityBundleValue) -> None:
        if value.require(facet_id) is not facet or facet.state != "retired":
            raise error_type(f"{error_prefix}_retirement_stale")
        await release.release_once()

    binding_fingerprint = sha256(
        fingerprint_namespace
        + resolved.admission.fingerprint.encode("ascii")
        + b"\x00"
        + worker_admission.fingerprint.encode("ascii")
    ).hexdigest()
    graph_binding = CapabilityBundleProviderBinding(
        provider=resolved.provider,
        scope_instance_id=f"{receipt.policy.product_scope_id}:{worker_admission.worker_attempt_id}",
        binding_input_fingerprint=binding_fingerprint,
        create=create,
        dispose=dispose,
        visibility_gates=(facet.visibility_gate,),
    )
    return (graph_binding, facet, release)


def _commit_worker_provider(
    facet: CapabilityWorkerReadOnlyFacetProxy,
    commit: Callable[[], None] | None,
    error_type: Callable[[str], RuntimeError],
    error_prefix: str,
) -> None:
    if facet.state != "visible":
        raise error_type(f"{error_prefix}_publication_missing")
    if commit is not None:
        commit()


async def _abort_worker_provider(
    facet: CapabilityWorkerReadOnlyFacetProxy, release: _WorkerAttemptRelease
) -> bool:
    facet.retire()
    return await release.release_once()


def _require_current_worker_provider(
    facet: CapabilityWorkerReadOnlyFacetProxy,
    release: _WorkerAttemptRelease,
    error_type: Callable[[str], RuntimeError],
    error_prefix: str,
) -> None:
    if facet.state != "visible" or release._released:
        raise error_type(f"{error_prefix}_activation_not_current")
    facet.require_current_publication()


class _QueryAuthority(_FacetGrantAuthority, Protocol):
    @property
    def binding(self) -> CapabilityWorkerBindingV1: ...

    def current_authority(self) -> CapabilityWorkerAuthorityV1: ...


def _selected_query_worker_binding(
    identity: WorkerLaunchIdentityV1,
    receipt: ProductWorkerActivationReceiptV1,
    owner: CapabilityProviderOwnerAuthority,
) -> CapabilityWorkerBindingV1:
    policy = owner.policy
    return _binding_for_worker(
        identity,
        allowed_capability_ids=(policy.capability_id,),
        product_policy_revision=lambda: receipt.policy.product_policy_revision,
        owner_policy_revision=policy.policy_revision,
        revocation_epoch=policy.revocation_epoch,
    )


async def _admit_worker_query_adapter(
    *,
    supervisor: WorkerSupervisor,
    authority: _QueryAuthority,
    capability_id: str,
    facet_id: str,
    failure: Callable[[str], RuntimeError],
    descriptor_mismatch: str = "descriptor_mismatch",
    expected_admission: CapabilityWorkerAdmissionV1 | None = None,
) -> tuple[CapabilityQueryWorkerAdapter, CapabilityWorkerAdmissionV1]:
    """Admit and describe exactly one selected query facet before graph use."""
    adapter = bind_capability_query_worker_adapter(
        supervisor=supervisor,
        binding=authority.binding,
        authority_reader=authority.current_authority,
        enabled=True,
    )
    admitted = adapter.admit()
    if expected_admission is not None and admitted != expected_admission:
        raise failure("admission_changed")
    descriptors = await adapter.describe()
    if (
        len(descriptors) != 1
        or descriptors[0].capability_id != capability_id
        or descriptors[0].facet_ids != (facet_id,)
    ):
        raise failure(descriptor_mismatch)
    return adapter, admitted


_ReceiptOwnerT = TypeVar("_ReceiptOwnerT")
_QueryAuthorityT = TypeVar("_QueryAuthorityT", bound=_QueryAuthority)
_BasePolicyT = TypeVar("_BasePolicyT", bound=_BasePolicyGuard)
_ReceiptOwnerCo = TypeVar("_ReceiptOwnerCo", covariant=True)
_BasePolicyCo = TypeVar("_BasePolicyCo", bound=_BasePolicyGuard, covariant=True)


@dataclass(frozen=True, slots=True)
class _PendingProviderInputs(Generic[_ReceiptOwnerCo, _BasePolicyCo]):
    """Exact inputs retained for one deferred Worker graph preparation."""

    resolved_providers: ResolvedCapabilityProviderSet
    provider_owner: CapabilityProviderOwnerAuthority
    receipt_owner: _ReceiptOwnerCo
    receipt: ProductWorkerActivationReceiptV1
    pending_launch: _PendingPayload
    expected_admission: CapabilityWorkerAdmissionV1
    binding: CapabilityWorkerBindingV1
    base_policy_binding: _BasePolicyCo
    clock: Callable[[], int]
    resume_parent_context: ResumeEffectParentContextV1 | None = None
    resume_settlement: _ResumeBinding | None = None


@dataclass(frozen=True, slots=True)
class _PreparedWorkerProviderMethods(
    Generic[_ReceiptOwnerT, _QueryAuthorityT, _BasePolicyT]
):
    """Hold an admitted Worker Provider until graph publication or release."""

    binding: CapabilityBundleProviderBinding
    facet: CapabilityWorkerReadOnlyFacetProxy
    receipt_fingerprint: str
    worker_admission_fingerprint: str
    _release: _WorkerAttemptRelease = field(repr=False, compare=False)
    _commit: Callable[[], None] | None = field(default=None, repr=False, compare=False)
    _provider_error_type: ClassVar[type[RuntimeError]]
    _provider_error_prefix: ClassVar[str]
    _provider_fingerprint_namespace: ClassVar[bytes]
    _provider_receipt_owner_types: ClassVar[tuple[type[object], ...]]
    _provider_capability_authority_type: ClassVar[type[_QueryAuthority]]
    _provider_invalid_inputs: ClassVar[str]
    _provider_read_candidate: ClassVar[
        Callable[..., CapabilityProviderCandidateEnvelope]
    ]

    @classmethod
    def _provider_read_inputs(
        cls, **inputs: Any,
    ) -> tuple[CapabilityProviderCandidateEnvelope, CapabilityWorkerBindingV1]:
        return _read_worker_provider_inputs(
            **inputs,
            receipt_owner_types=cls._provider_receipt_owner_types,
            capability_authority_type=cls._provider_capability_authority_type,
            read_candidate=cls._provider_read_candidate,
            error_type=cls._provider_error_type,
            error_prefix=cls._provider_error_prefix,
            invalid_inputs=cls._provider_invalid_inputs,
        )

    def commit_after_graph_publication(self) -> None:
        _commit_worker_provider(
            self.facet,
            self._commit,
            self._provider_error_type,
            self._provider_error_prefix,
        )

    async def abort_uncommitted(self) -> bool:
        return await _abort_worker_provider(self.facet, self._release)

    def require_current_activation(self) -> None:
        _require_current_worker_provider(
            self.facet,
            self._release,
            self._provider_error_type,
            self._provider_error_prefix,
        )

    @classmethod
    def _prepare(
        cls,
        *,
        resolved: ResolvedCapabilityProvider,
        receipt_owner: _ReceiptOwnerT,
        receipt: ProductWorkerActivationReceiptV1,
        capability_authority: _QueryAuthorityT,
        adapter: CapabilityQueryWorkerAdapter,
        worker_admission: CapabilityWorkerAdmissionV1,
        graph_generation: int,
        clock: Callable[[], int],
        release_attempt: Callable[[], Awaitable[None]],
        base_policy_binding: _BasePolicyT | None = None,
        renewing_provider_owner: CapabilityProviderOwnerAuthority | None = None,
        on_graph_publication: Callable[[], None] | None = None,
    ) -> Self:
        """Prepare a graph binding only for an exact current Product/owner selection."""
        candidate, binding = cls._provider_read_inputs(
            resolved=resolved,
            receipt_owner=receipt_owner,
            receipt=receipt,
            capability_authority=capability_authority,
            adapter=adapter,
            worker_admission=worker_admission,
            graph_generation=graph_generation,
            clock=clock,
            release_attempt=release_attempt,
            base_policy_binding=base_policy_binding,
            renewing_provider_owner=renewing_provider_owner,
            on_graph_publication=on_graph_publication,
        )

        def read_candidate():
            return cls._provider_read_candidate(
                receipt_owner=receipt_owner,
                receipt=receipt,
                definition=resolved.definition,
                provider=resolved.provider,
                base_policy_binding=base_policy_binding,
            )

        graph_binding, facet, release = _prepare_worker_provider_binding(
            resolved=resolved,
            receipt=receipt,
            binding=binding,
            capability_authority=capability_authority,
            adapter=adapter,
            worker_admission=worker_admission,
            graph_generation=graph_generation,
            clock=clock,
            release_attempt=release_attempt,
            candidate=candidate,
            read_candidate=read_candidate,
            base_policy_binding=base_policy_binding,
            renewing_provider_owner=renewing_provider_owner,
            error_type=cls._provider_error_type,
            error_prefix=cls._provider_error_prefix,
            fingerprint_namespace=cls._provider_fingerprint_namespace,
        )
        return cast(Callable[..., Self], cls)(
            binding=graph_binding,
            facet=facet,
            receipt_fingerprint=receipt.fingerprint,
            worker_admission_fingerprint=worker_admission.fingerprint,
            _release=release,
            _commit=on_graph_publication,
        )

    @classmethod
    def _bind_pending_session_inputs(
        cls,
        *,
        definition: CapabilityDefinition,
        expected_provider_owner: Callable[[], CapabilityProviderOwnerAuthority],
        base_policy_type: type[_BasePolicyT],
        receipt_owner_type: type[_ReceiptOwnerT],
        pending_launch_type: type[_PendingLaunchT],
        resume_settlement_type: type[_ResumeSettlementT],
        prepare_session_inputs: Callable[..., SessionCapabilityCompositionInputs],
        policy: PendingWorkerSessionPolicy,
        native_prepare: Callable[..., Coroutine[None, None, _NativeWorkerAttempt]],
        bind_authority: Callable[..., _QueryAuthorityT],
        facet_id: str,
        parent_failure: Callable[[str], RuntimeError],
        require_recovered: Callable[[_ReceiptOwnerT], None] | None = None,
        require_bound_receipt_owner: bool = False,
    ) -> _PendingWorkerSessionInputs[_ReceiptOwnerT, _PendingLaunchT, _BasePolicyT, _ResumeSettlementT]:
        """Use one graph admission policy from selection through native preparation."""
        capability_id = definition.capability_id

        async def prepare(
            inputs: _PendingProviderInputs[_ReceiptOwnerT, _BasePolicyT], graph_generation: int
        ) -> PreparedSessionWorkerCapabilityComponent:
            if type(graph_generation) is not int or graph_generation < 1:
                raise TypeError(policy.invalid_generation)
            if require_recovered is not None or inputs.base_policy_binding is not None:
                inputs.base_policy_binding.assert_current()
            if require_recovered is not None:
                require_recovered(inputs.receipt_owner)
            return await cls._prepare_native(
                prepare_native=partial(
                    native_prepare,
                    launch_source=inputs.receipt_owner,
                    activation=inputs.receipt_owner,
                    pending_launch=inputs.pending_launch,
                    receipt=inputs.receipt,
                    resume_parent_context=inputs.resume_parent_context,
                    resume_settlement=inputs.resume_settlement,
                    failure=policy.failure,
                    parent_failure=parent_failure,
                    failure_code_prefix=policy.error_prefix,
                    task_name_prefix=policy.task_name_prefix,
                    cleanup_note=policy.cleanup_note,
                    correlation_id=policy.correlation_id,
                ),
                bind_authority=partial(
                    bind_authority,
                    receipt_owner=inputs.receipt_owner,
                    receipt=inputs.receipt,
                    binding=inputs.binding,
                    provider_owner=inputs.provider_owner,
                ),
                capability_id=capability_id,
                facet_id=facet_id,
                receipt_owner=inputs.receipt_owner,
                receipt=inputs.receipt,
                resolved_providers=inputs.resolved_providers,
                expected_admission=inputs.expected_admission,
                graph_generation=graph_generation,
                clock=inputs.clock,
                base_policy_binding=inputs.base_policy_binding,
                renewing_provider_owner=inputs.provider_owner,
                pending_failure=policy.failure,
                cleanup_note=policy.cleanup_note,
            )

        prepare.__annotations__ = {"graph_generation": int, "return": cls}
        return _PendingWorkerSessionInputs(
            definition=definition,
            expected_provider_owner=expected_provider_owner,
            base_policy_type=base_policy_type,
            receipt_owner_type=receipt_owner_type,
            pending_launch_type=pending_launch_type,
            resume_settlement_type=resume_settlement_type,
            prepare_host=prepare,
            prepare_session_inputs=prepare_session_inputs,
            policy=policy,
            require_bound_receipt_owner=require_bound_receipt_owner,
        )

    @classmethod
    async def _prepare_native(
        cls,
        *,
        prepare_native: Callable[[], Coroutine[None, None, _NativeWorkerAttempt]],
        bind_authority: Callable[..., _QueryAuthorityT],
        capability_id: str,
        facet_id: str,
        receipt_owner: _ReceiptOwnerT,
        receipt: ProductWorkerActivationReceiptV1,
        resolved_providers: ResolvedCapabilityProviderSet,
        expected_admission: CapabilityWorkerAdmissionV1,
        graph_generation: int,
        clock: Callable[[], int],
        base_policy_binding: _BasePolicyT | None,
        renewing_provider_owner: CapabilityProviderOwnerAuthority,
        pending_failure: Callable[[str], RuntimeError],
        cleanup_note: str,
    ) -> Self:
        attempt: _NativeWorkerAttempt | None = None
        try:
            attempt = await prepare_native()
            authority = bind_authority(request=attempt.request)
            adapter, admitted = await _admit_worker_query_adapter(
                supervisor=attempt.supervisor,
                authority=authority,
                capability_id=capability_id,
                facet_id=facet_id,
                failure=pending_failure,
                expected_admission=expected_admission,
            )
            [resolved] = resolved_providers.entries
            return cls._prepare(
                resolved=resolved,
                receipt_owner=receipt_owner,
                receipt=receipt,
                capability_authority=authority,
                adapter=adapter,
                worker_admission=admitted,
                graph_generation=graph_generation,
                clock=clock,
                release_attempt=attempt.release,
                base_policy_binding=base_policy_binding,
                renewing_provider_owner=renewing_provider_owner,
                on_graph_publication=attempt.commit_activation,
            )
        except BaseException as error:
            if attempt is not None:
                try:
                    await attempt.release()
                except BaseException as cleanup_error:
                    error.add_note(cleanup_note + type(cleanup_error).__name__)
            raise


def _read_worker_provider_inputs(
    *,
    resolved: ResolvedCapabilityProvider,
    receipt_owner: _SelectedWorkerManifestOwner,
    receipt: ProductWorkerActivationReceiptV1,
    capability_authority: _QueryAuthority,
    adapter: CapabilityQueryWorkerAdapter,
    worker_admission: CapabilityWorkerAdmissionV1,
    graph_generation: int,
    clock: Callable[[], int],
    release_attempt: Callable[[], Awaitable[None]],
    base_policy_binding: _BasePolicyGuard | None = None,
    renewing_provider_owner: CapabilityProviderOwnerAuthority | None = None,
    on_graph_publication: Callable[[], None] | None = None,
    receipt_owner_types: tuple[type[object], ...],
    capability_authority_type: type[_QueryAuthority],
    read_candidate: Callable[..., CapabilityProviderCandidateEnvelope],
    error_type: type[RuntimeError],
    error_prefix: str,
    invalid_inputs: str,
) -> tuple[CapabilityProviderCandidateEnvelope, CapabilityWorkerBindingV1]:
    """Prepare a graph binding only for an exact current Product/owner selection."""
    if (
        not isinstance(resolved, ResolvedCapabilityProvider)
        or type(receipt_owner) not in receipt_owner_types
        or (not isinstance(receipt, ProductWorkerActivationReceiptV1))
        or (not isinstance(capability_authority, capability_authority_type))
        or (not isinstance(adapter, CapabilityQueryWorkerAdapter))
        or (not isinstance(worker_admission, CapabilityWorkerAdmissionV1))
        or (type(graph_generation) is not int)
        or (graph_generation < 1)
        or (not callable(clock))
        or (not callable(release_attempt))
        or (on_graph_publication is not None and (not callable(on_graph_publication)))
        or (
            renewing_provider_owner is not None
            and (
                not isinstance(
                    renewing_provider_owner, CapabilityProviderOwnerAuthority
                )
            )
        )
    ):
        raise TypeError(invalid_inputs)
    spec = resolved.binding_spec
    if not isinstance(spec, CapabilityWorkerProviderBindingSpec):
        raise error_type(error_prefix + "_binding_not_worker")
    candidate = read_candidate(
        receipt_owner=receipt_owner,
        receipt=receipt,
        definition=resolved.definition,
        provider=resolved.provider,
        base_policy_binding=base_policy_binding,
    )
    authority = capability_authority.current_authority()
    binding = capability_authority.binding
    if (
        candidate != resolved.admission.candidate
        or candidate.binding_spec != spec
        or spec.native_platform != type(receipt_owner)._provider_native_platform
        or (authority.owner_policy_revision != resolved.admission.owner_policy_revision)
        or (authority.revocation_epoch != resolved.admission.revocation_epoch)
        or (authority.plugin_revision_digest != receipt.policy.plugin_revision_digest)
        or (authority.declaration_fingerprint != receipt.policy.declaration_fingerprint)
        or (authority.product_policy_revision != receipt.policy.product_policy_revision)
        or (binding.plugin_id != spec.plugin_id)
        or (binding.contribution_id != spec.contribution_id)
        or (binding.product_id != receipt.policy.product_id)
        or (binding.scope_id != receipt.policy.product_scope_id)
        or (binding.owner_id != spec.owner_id)
        or (resolved.capability_id not in binding.allowed_capability_ids)
        or (adapter.binding != binding)
        or (adapter.admission != worker_admission)
        or (len(resolved.provider.facets) != 1)
    ):
        raise error_type(error_prefix + "_host_mismatch")
    adapter.assert_admitted_current(worker_admission)
    return (candidate, binding)


class _SelectedWorkerManifestOwner(Protocol):
    _provider_native_platform: ClassVar[WorkerNativeExecutablePlatform]

    def current_selected_manifest(
        self, receipt: ProductWorkerActivationReceiptV1
    ) -> PackageProductSelectedPluginManifestV1: ...


@dataclass(frozen=True, slots=True)
class PendingWorkerSessionPolicy:
    invalid_generation: str
    error_type: type[RuntimeError]
    error_prefix: str
    task_name_prefix: str
    correlation_id: str
    cleanup_note: str

    def failure(self, code: str) -> RuntimeError:
        return self.error_type(f"{self.error_prefix}_pending_{code}")

    def recovery_required(self) -> RuntimeError:
        return self.failure("c5_owner_requires_recovery")


class CodingWorkerResumeParentError(WorkerOperationError):
    pass


def _parent_failure(code: str) -> CodingWorkerResumeParentError:
    return CodingWorkerResumeParentError("coding_worker_resume_" + code)


class CodingWorkerResumeSettlementBinding(_WorkerResumeSettlementMethods):
    """Bind Coding intent policy to the original Worker C5 settlement owner."""

    _invalid_settlement_inputs = "Coding Worker Resume settlement inputs are invalid"
    _invalid_settlement_owner = "Coding Worker Resume settlement owner is invalid"
    _settlement_failure = staticmethod(_parent_failure)

    def require_current(self, attempt: CodingActivationAttemptV2) -> None:
        """Require sealed exact membership and current live or cleanup proof."""

        _require_coding_worker_resume_settlement(attempt, self, require_unique=False)


def _require_coding_worker_resume_settlement(
    attempt: CodingActivationAttemptV1,
    settlement: CodingWorkerResumeSettlementBinding | None,
    *,
    require_unique: bool = True,
) -> None:
    _WorkerResumeSettlementMethods.require_intent_settlement(
        attempt if type(attempt) is CodingActivationAttemptV2 else None,
        settlement,
        require_unique=require_unique,
        unsupported=lambda: CodingResumeRecoveryRequired("input.effect_owner_set_unsupported"),
        failure=lambda _code: CodingResumeRecoveryRequired("input.effect_settlement_unknown"),
    )


_ResumeSettlementT = TypeVar("_ResumeSettlementT", bound=_WorkerResumeSettlementMethods)
_PendingLaunchT = TypeVar("_PendingLaunchT", bound=_PendingPayload)


@dataclass(frozen=True, slots=True)
class _PendingWorkerSessionInputs(
    Generic[_ReceiptOwnerT, _PendingLaunchT, _BasePolicyT, _ResumeSettlementT]
):
    """Admit Product-selected Worker inputs before deferred native preparation."""

    definition: CapabilityDefinition
    expected_provider_owner: Callable[[], CapabilityProviderOwnerAuthority]
    base_policy_type: type[_BasePolicyT]
    receipt_owner_type: type[_ReceiptOwnerT]
    pending_launch_type: type[_PendingLaunchT]
    resume_settlement_type: type[_ResumeSettlementT]
    prepare_host: Callable[
        [_PendingProviderInputs[_ReceiptOwnerT, _BasePolicyT], int],
        Awaitable[PreparedSessionWorkerCapabilityComponent],
    ]
    prepare_session_inputs: Callable[..., SessionCapabilityCompositionInputs]
    policy: PendingWorkerSessionPolicy
    require_bound_receipt_owner: bool = False

    def prepare(
        self,
        *,
        resolved_providers: ResolvedCapabilityProviderSet,
        provider_owner: CapabilityProviderOwnerAuthority,
        receipt_owner: _ReceiptOwnerT,
        receipt: ProductWorkerActivationReceiptV1,
        pending_launch: _PendingLaunchT,
        evaluated_at: int,
        clock: Callable[[], int],
        base_policy_binding: _BasePolicyT,
        resume_parent_context: ResumeEffectParentContextV1 | None = None,
        resume_settlement: _ResumeSettlementT | None = None,
    ) -> SessionCapabilityCompositionInputs:
        # A bound receipt owner requires the exact nominal types.
        if self.require_bound_receipt_owner:
            if (
                type(receipt_owner) is not self.receipt_owner_type
                or type(pending_launch) is not self.pending_launch_type
            ):
                raise self.policy.failure("selection_invalid")
        elif not isinstance(pending_launch, self.pending_launch_type):
            raise self.policy.failure("selection_invalid")
        if (
            not self.resume_settlement_type._matches_pending_parent(
                receipt, resume_parent_context, resume_settlement
            )
            or pending_launch.receipt_fingerprint != receipt.fingerprint
            or not isinstance(base_policy_binding, self.base_policy_type)
            or (
                self.require_bound_receipt_owner
                and getattr(base_policy_binding, "receipt_owner") is not receipt_owner
            )
            or len(resolved_providers.entries) != 1
            or resolved_providers.entries[0].capability_id
            != self.definition.capability_id
            or resolved_providers.entries[0].definition != self.definition
            or provider_owner.policy != self.expected_provider_owner().policy
        ):
            raise self.policy.failure("selection_invalid")
        base_policy_binding.assert_current()
        identity = pending_launch.identity
        binding = _selected_query_worker_binding(identity, receipt, provider_owner)
        admission = _admission_for_worker(binding, identity)
        inputs = _PendingProviderInputs(
            resolved_providers=resolved_providers,
            provider_owner=provider_owner,
            receipt_owner=receipt_owner,
            receipt=receipt,
            pending_launch=pending_launch,
            expected_admission=admission,
            binding=binding,
            base_policy_binding=base_policy_binding,
            clock=clock,
            resume_parent_context=resume_parent_context,
            resume_settlement=resume_settlement,
        )
        return self.prepare_session_inputs(
            resolved_providers=resolved_providers,
            provider_owner=provider_owner,
            receipt_owner=receipt_owner,
            receipt=receipt,
            capability_authority=None,
            adapter=None,
            worker_admission=admission,
            evaluated_at=evaluated_at,
            clock=clock,
            release_attempt=None,
            base_policy_binding=base_policy_binding,
            deferred_prepare=partial(self.prepare_host, inputs),
        )


class CodingWorkerPendingHostError(WorkerOperationError):
    pass


class CodingWindowsWorkerPendingHostError(WorkerOperationError):
    pass


class CodingWorkerSessionCompositionError(WorkerOperationError):
    pass


class CodingWorkerProviderHostError(WorkerOperationError):
    pass


for _graph_error, _graph_module in (
    (CodingWorkerPendingHostError, "pending_host"),
    (CodingWindowsWorkerPendingHostError, "windows_pending_host"),
    (CodingWorkerSessionCompositionError, "session_composition"),
):
    _restore_identity(
        _graph_error, __name__, f"loushang.coding.package_product_worker_{_graph_module}", set(),
    )


def bind_coding_worker_provider_host(
    *,
    receipt_owner_types: tuple[type[object], ...],
    capability_authority_type: type[_QueryAuthorityT],
    read_candidate: Callable[..., CapabilityProviderCandidateEnvelope],
) -> type[_PreparedWorkerProviderMethods[Any, _QueryAuthorityT, Any]]:
    """Bind the Coding profile to the original Session graph and release owner."""

    @dataclass(frozen=True, slots=True)
    class CodingPreparedWorkerProvider(_PreparedWorkerProviderMethods[Any, _QueryAuthorityT, Any]):
        _provider_error_type = CodingWorkerProviderHostError
        _provider_error_prefix = "coding_worker_provider"
        _provider_fingerprint_namespace = b"loushang.coding-worker-provider-binding/v1\x00"
        _provider_receipt_owner_types = receipt_owner_types
        _provider_capability_authority_type = capability_authority_type
        _provider_invalid_inputs = "Coding Worker Provider Host inputs are invalid"
        _provider_read_candidate = staticmethod(read_candidate)

    return CodingPreparedWorkerProvider


@dataclass(frozen=True, slots=True)
class WorkerSessionInputPreparation:
    """Compile an exact Worker selection through one Product's Provider policy."""

    worker_composition: _WorkerSessionComposition
    provider_type: type[_PreparedWorkerProviderMethods[Any, Any, Any]]
    base_policy_type: type[_BasePolicyGuard]
    bind_authority: Callable[..., _QueryAuthority]
    facet_id: str = field(init=False)
    invalid_inputs_message: str
    query_profile: WorkerSymbolQueryProfile

    def __post_init__(self) -> None:
        (facet_id,) = self.worker_composition.worker_requirement.facets
        object.__setattr__(self, "facet_id", facet_id)

    @classmethod
    def for_coding_symbol_query(
        cls,
        profile: WorkerSymbolQueryProfile,
        *,
        base_type: type[_WorkerBaseCompilationFacts],
        receipt_owner_types: tuple[type[object], ...],
    ) -> Self:
        """Bind one selected Worker contract for composition and native preparation."""
        from loushang.harness.package_product._worker_product_authority import (
            bind_coding_worker_query_authorities,
        )
        from loushang.harness.session.product_composition_assembly import (
            _WorkerSessionComposition,
        )

        base_policy_type, capability_authority_type = bind_coding_worker_query_authorities(
            base_type=base_type, receipt_owner_types=receipt_owner_types, profile=profile,
        )
        provider_type = bind_coding_worker_provider_host(
            receipt_owner_types=receipt_owner_types,
            capability_authority_type=capability_authority_type,
            read_candidate=base_policy_type._prepare_candidate,
        )
        return cls(
            worker_composition=_WorkerSessionComposition.for_symbol_query(
                profile,
                product_id="coding",
                read_candidate=provider_type._provider_read_candidate,
                error_type=CodingWorkerSessionCompositionError,
                error_prefix="coding_worker",
                invalid_composition_inputs="Coding Worker ordinary composition inputs are invalid",
                invalid_session_inputs="Coding Worker ordinary Session inputs are invalid",
            ),
            provider_type=provider_type,
            base_policy_type=base_policy_type,
            invalid_inputs_message="Coding Worker Session composition inputs are invalid",
            query_profile=profile,
            bind_authority=capability_authority_type._bind_query_authority,
        )

    def bind_coding_ordinary(
        self,
        *,
        transcript_type: type[ProductTranscriptSession],
        ordinary_type: type[_PreparedBaseSession],
        startup_type: str,
        error_type: type[WorkerOperationError],
        binding_type: type[_WorkerBindingT],
        query_consumer_type: type[_WorkerSymbolFacetConsumer],
        turn_tool_name: str,
        turn_tool_description: str,
    ) -> OrdinaryWorkerSessionPreparation[_WorkerBindingT]:
        """Use the same pending platform preparations for startup and SDK calls."""
        from loushang.harness.session.product_composition_assembly import (
            OrdinaryWorkerSessionPreparation,
        )

        posix_owner, windows_owner = self.provider_type._provider_receipt_owner_types
        return OrdinaryWorkerSessionPreparation(
            session_inputs=self,
            transcript_type=transcript_type,
            ordinary_type=ordinary_type,
            posix=self.bind_pending(receipt_owner_type=posix_owner),
            windows=self.bind_pending(receipt_owner_type=windows_owner),
            invalid_inputs="Coding Worker ordinary Product inputs are invalid",
            startup_type=startup_type,
            startup_label="Coding Session",
            startup_failure=lambda code: error_type(f"coding_worker_ordinary_{code}"),
            eligibility_duration=300_000,
            admission_duration=180_000,
            binding_type=binding_type,
            query_consumer_type=query_consumer_type,
            product_label="Coding",
            turn_tool_name=turn_tool_name,
            turn_tool_description=turn_tool_description,
        )

    def bind_pending(
        self,
        *,
        receipt_owner_type: type[_ReceiptOwnerT],
    ) -> _PendingWorkerSessionInputs[
        _ReceiptOwnerT, _PendingPayload, _BasePolicyGuard, CodingWorkerResumeSettlementBinding,
    ]:
        """Bind pending launch identity and native recovery to one platform choice."""
        from loushang.harness.package_product._worker_payload_records import (
            CodingProductWorkerPendingLaunchV1,
            CodingWindowsProductWorkerPendingLaunchV1,
        )
        from loushang.harness.package_product._worker_product_authority import (
            _WindowsWorkerProductReceiptAuthority,
        )

        windows_owner = (
            receipt_owner_type
            if issubclass(receipt_owner_type, _WindowsWorkerProductReceiptAuthority)
            else None
        )
        windows = windows_owner is not None
        pending_launch_type: type[_PendingPayload] = (
            CodingWindowsProductWorkerPendingLaunchV1 if windows else CodingProductWorkerPendingLaunchV1
        )
        composition = self.worker_composition
        platform_tag = "windows-" if windows else ""
        label = "Windows Worker" if windows else "Coding Worker"
        policy = PendingWorkerSessionPolicy(
            invalid_generation=f"{label} graph generation is invalid",
            error_type=(
                CodingWindowsWorkerPendingHostError if windows else CodingWorkerPendingHostError
            ),
            error_prefix="coding_worker",
            task_name_prefix=f"coding-{platform_tag}worker-release-",
            correlation_id=f"coding-product-{platform_tag}worker-ordinary-session",
            cleanup_note=f"{label} pending graph cleanup also failed: ",
        )
        return self.provider_type._bind_pending_session_inputs(
            definition=composition.worker_definition,
            expected_provider_owner=composition.make_provider_owner,
            base_policy_type=self.base_policy_type,
            bind_authority=self.bind_authority,
            facet_id=self.facet_id,
            prepare_session_inputs=self.prepare,
            resume_settlement_type=CodingWorkerResumeSettlementBinding,
            parent_failure=_parent_failure,
            receipt_owner_type=receipt_owner_type,
            pending_launch_type=pending_launch_type,
            native_prepare=_prepare_windows_native_worker if windows else _prepare_posix_native_worker,
            policy=policy,
            require_recovered=(
                partial(
                    windows_owner._require_worker_activation_recovered,
                    failure=policy.recovery_required,
                )
                if windows_owner is not None else None
            ),
            require_bound_receipt_owner=windows,
        )

    def prepare(
        self,
        *,
        resolved_providers: ResolvedCapabilityProviderSet,
        provider_owner: CapabilityProviderOwnerAuthority,
        receipt_owner: _SelectedWorkerManifestOwner,
        receipt: ProductWorkerActivationReceiptV1,
        capability_authority: _QueryAuthority | None,
        adapter: CapabilityQueryWorkerAdapter | None,
        worker_admission: CapabilityWorkerAdmissionV1,
        evaluated_at: int,
        clock: Callable[[], int],
        release_attempt: Callable[[], Awaitable[None]] | None,
        base_policy_binding: _BasePolicyGuard | None = None,
        deferred_prepare: Callable[
            [int], Awaitable[PreparedSessionWorkerCapabilityComponent]
        ]
        | None = None,
    ) -> SessionCapabilityCompositionInputs:
        """Rejoin exact Worker facts and compile the existing Session request."""
        provider_type = self.provider_type
        if (
            not isinstance(resolved_providers, ResolvedCapabilityProviderSet)
            or not isinstance(provider_owner, CapabilityProviderOwnerAuthority)
            or type(receipt_owner) not in provider_type._provider_receipt_owner_types
            or (not isinstance(receipt, ProductWorkerActivationReceiptV1))
            or (not isinstance(worker_admission, CapabilityWorkerAdmissionV1))
            or (type(evaluated_at) is not int)
            or (evaluated_at < 0)
            or (not callable(clock))
            or (
                deferred_prepare is None
                and (
                    not isinstance(capability_authority, provider_type._provider_capability_authority_type)
                    or not isinstance(adapter, CapabilityQueryWorkerAdapter)
                    or (not callable(release_attempt))
                )
            )
            or (
                deferred_prepare is not None
                and (
                    not callable(deferred_prepare)
                    or capability_authority is not None
                    or adapter is not None
                    or (release_attempt is not None)
                )
            )
        ):
            raise TypeError(self.invalid_inputs_message)
        if (
            len(resolved_providers.entries) != 1
            or resolved_providers.roots != (resolved_providers.entries[0].capability_id,)
            or resolved_providers.prebound_providers
            or resolved_providers.optional_decisions
        ):
            raise self.worker_composition._failure("session_provider_closure_invalid")
        resolved = resolved_providers.entries[0]
        spec = resolved.binding_spec
        if not isinstance(spec, CapabilityWorkerProviderBindingSpec):
            raise self.worker_composition._failure("session_provider_not_worker")
        candidate = self.worker_composition.read_candidate(
            receipt_owner=receipt_owner,
            receipt=receipt,
            definition=resolved.definition,
            provider=resolved.provider,
            base_policy_binding=base_policy_binding,
        )
        owner_snapshot = provider_owner.snapshot()
        selected = receipt_owner.current_selected_manifest(receipt)
        trust = selected.source_trust_snapshot
        if (
            candidate != resolved.admission.candidate
            or candidate.binding_spec != spec
            or owner_snapshot.capability_id != resolved.capability_id
            or (owner_snapshot.policy_revision != resolved.admission.owner_policy_revision)
            or (owner_snapshot.revocation_epoch != resolved.admission.revocation_epoch)
            or (trust is None)
            or (not trust.trusted)
            or (trust.plugin_id != spec.plugin_id)
            or (trust.package_source_identity != candidate.package_source_identity)
            or (trust.source_trust_class != candidate.source_trust_class)
            or (
                trust.source_trust_policy_revision != candidate.source_trust_policy_revision
            )
            or (
                not resolved.admission.issued_at
                <= evaluated_at
                < resolved.admission.expires_at
            )
            or (adapter is not None and adapter.admission != worker_admission)
            or (resolved_providers.product_id != receipt.policy.product_id)
            or (
                resolved_providers.product_policy_revision
                != candidate.product_policy_revision
            )
            or (resolved_providers.evaluated_at != evaluated_at)
        ):
            raise self.worker_composition._failure("session_selection_stale")
        host_consumer_requirements: tuple[CapabilityRequirement, ...] = ()
        worker_definition = self.worker_composition.worker_definition
        if resolved.capability_id == worker_definition.capability_id:
            if (
                resolved.definition != worker_definition
                or provider_owner.policy != self.worker_composition.make_provider_owner().policy
            ):
                raise self.worker_composition._failure("query_owner_contract_mismatch")
            host_consumer_requirements = (self.worker_composition.worker_requirement,)
        composition = ProductCompositionCompiler().compile(
            authority_context=ProductCompositionAuthorityContext(
                product_id=receipt.policy.product_id,
                scope_id=candidate.scope_id,
                product_policy_revision=candidate.product_policy_revision,
                evaluated_at=evaluated_at,
                owner_snapshots=(),
                trust_snapshots=(trust,),
            ),
            mandatory_roots=(
                MODEL_INPUT_CAPABILITY_DEFINITION.capability_id,
                resolved.capability_id,
            ),
            admissions=(),
            definitions=(MODEL_INPUT_CAPABILITY_DEFINITION, resolved.definition),
            optional_choices=(),
        )

        async def prepare(graph_generation: int):
            if deferred_prepare is not None:
                return await deferred_prepare(graph_generation)
            assert capability_authority is not None
            assert adapter is not None
            assert release_attempt is not None
            return provider_type._prepare(
                resolved=resolved,
                receipt_owner=receipt_owner,
                receipt=receipt,
                capability_authority=capability_authority,
                adapter=adapter,
                worker_admission=worker_admission,
                graph_generation=graph_generation,
                clock=clock,
                release_attempt=release_attempt,
                base_policy_binding=base_policy_binding,
            )

        return SessionCapabilityCompositionInputs(
            product_composition=composition,
            resolved_providers=resolved_providers,
            host_consumer_requirements=host_consumer_requirements,
            component_requests=(
                SessionCapabilityWorkerComponentRequest(
                    resolved=resolved,
                    owner_snapshot=owner_snapshot,
                    trust_snapshot=trust,
                    receipt_fingerprint=receipt.fingerprint,
                    worker_admission_fingerprint=worker_admission.fingerprint,
                    prepare=prepare,
                ),
            ),
        )
