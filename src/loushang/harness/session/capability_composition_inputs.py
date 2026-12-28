"""Immutable plugin graph inputs and exact-owner Consumer generation staging."""

from __future__ import annotations

import asyncio
import inspect
import json
from _thread import LockType
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from hashlib import sha256
from threading import Lock
from typing import TYPE_CHECKING, Literal, Protocol, TypeAlias, cast, runtime_checkable

from loushang.harness.capabilities.consumer_requirements import (
    ProductCapabilityConsumerRequirementEntry,
    ProductCompositionAuthorityContext,
    ProductCompositionCompilation,
)
from loushang.harness.capabilities.contracts import (
    CapabilityContractRange,
    CapabilityRequirement,
)
from loushang.harness.capabilities.contribution_admission import (
    OwnerContributionAdmissionRecord,
    OwnerContributionSnapshot,
)
from loushang.harness.capabilities.graph_runtime import CapabilityFacetSet
from loushang.harness.capabilities.provider_admission import (
    CapabilityProviderBindingSpec,
    CapabilityProviderOwnerSnapshot,
    CapabilityWorkerProviderBindingSpec,
)
from loushang.harness.capabilities.provider_binding import (
    CapabilityBundleProviderBinding,
)
from loushang.harness.capabilities.provider_selection import (
    ResolvedCapabilityProvider,
    ResolvedCapabilityProviderSet,
)
from loushang.harness.capabilities.providers import CapabilityBundleProvider
from loushang.harness.resources.plugins.selection import (
    PluginSourceTrustSnapshotV1,
)
from loushang.harness.resources.plugins.types import PublishedPluginPackage
from loushang.harness.runtime._owned_tasks import _await_cancellation_atomic
from loushang.harness.runtime.registration import (
    OwnerGenerationRetirementReceipt,
    RegistrationOwner,
    RegistrationScope,
    registration_scope_retirement_receipt,
)

if TYPE_CHECKING:
    from loushang.harness.capabilities.component_host import (
        CapabilityComponentAdmissionStart,
        CapabilityComponentHost,
    )

SessionCompositionChange = Literal["no_change", "restart_required"]


@runtime_checkable
class PreparedSessionCapabilityComponent(Protocol):
    @property
    def binding(self) -> CapabilityBundleProviderBinding: ...

    def commit_after_graph_publication(self) -> None: ...

    async def abort_uncommitted(self) -> bool: ...


@runtime_checkable
class PreparedSessionWorkerCapabilityComponent(
    PreparedSessionCapabilityComponent, Protocol
):
    @property
    def receipt_fingerprint(self) -> str: ...

    @property
    def worker_admission_fingerprint(self) -> str: ...


@dataclass(frozen=True, slots=True)
class SessionCapabilityComponentRequest:
    """Data/evidence needed for one Component Host activation consumption."""

    resolved: ResolvedCapabilityProvider
    package: PublishedPluginPackage = field(repr=False, compare=False)
    owner_snapshot: CapabilityProviderOwnerSnapshot
    trust_snapshot: PluginSourceTrustSnapshotV1
    activation_decision_id: str
    component_host: CapabilityComponentHost | None = field(
        default=None, repr=False, compare=False, kw_only=True
    )

    def __post_init__(self) -> None:
        if not isinstance(self.resolved, ResolvedCapabilityProvider):
            raise TypeError("Component request requires a resolved Provider")
        if not isinstance(self.package, PublishedPluginPackage):
            raise TypeError("Component request requires a published Plugin package")
        if not isinstance(self.owner_snapshot, CapabilityProviderOwnerSnapshot):
            raise TypeError("Component request requires an owner snapshot")
        if not isinstance(self.trust_snapshot, PluginSourceTrustSnapshotV1):
            raise TypeError("Component request requires a trust snapshot")
        _require_hex(
            self.activation_decision_id,
            length=48,
            name="activation decision id",
        )
        spec = self.resolved.binding_spec
        if not isinstance(spec, CapabilityProviderBindingSpec):
            raise TypeError(
                "In-process Component request requires an in-process Provider"
            )
        if (
            self.package.manifest.name != spec.plugin_id
            or self.package.content_digest != spec.package_content_digest
            or self.package.dependency_lock.digest != spec.dependency_lock_digest
        ):
            raise ValueError("Component request package does not exact-match Provider")

    @property
    def capability_id(self) -> str:
        return self.resolved.capability_id

    def begin_admission(
        self, host: CapabilityComponentHost
    ) -> CapabilityComponentAdmissionStart:
        return (self.component_host or host).begin_admission(
            self.resolved,
            owner_snapshot=self.owner_snapshot,
            trust_snapshot=self.trust_snapshot,
            decision_id=self.activation_decision_id,
        )

    def prepare_component(
        self,
        host: CapabilityComponentHost,
        admission_start: CapabilityComponentAdmissionStart,
    ) -> PreparedSessionCapabilityComponent:
        return (self.component_host or host).prepare_component(
            self.resolved,
            package=self.package,
            owner_snapshot=self.owner_snapshot,
            trust_snapshot=self.trust_snapshot,
            decision_id=self.activation_decision_id,
            admission_start=admission_start,
        )


@dataclass(frozen=True, slots=True)
class SessionCapabilityWorkerComponentRequest:
    """One explicit Product-selected Worker prepared through its owner Host."""

    resolved: ResolvedCapabilityProvider
    owner_snapshot: CapabilityProviderOwnerSnapshot
    trust_snapshot: PluginSourceTrustSnapshotV1
    receipt_fingerprint: str
    worker_admission_fingerprint: str
    prepare: Callable[[int], Awaitable[PreparedSessionWorkerCapabilityComponent]] = (
        field(repr=False, compare=False)
    )

    def __post_init__(self) -> None:
        if not isinstance(self.resolved, ResolvedCapabilityProvider):
            raise TypeError("Worker Component request requires a resolved Provider")
        if not isinstance(
            self.resolved.binding_spec, CapabilityWorkerProviderBindingSpec
        ):
            raise TypeError("Worker Component request requires a Worker Provider")
        if not isinstance(self.owner_snapshot, CapabilityProviderOwnerSnapshot):
            raise TypeError("Worker Component request requires an owner snapshot")
        if not isinstance(self.trust_snapshot, PluginSourceTrustSnapshotV1):
            raise TypeError("Worker Component request requires source trust")
        _require_hex(
            self.receipt_fingerprint, length=64, name="Worker receipt fingerprint"
        )
        _require_hex(
            self.worker_admission_fingerprint,
            length=64,
            name="Worker admission fingerprint",
        )
        if not callable(self.prepare):
            raise TypeError("Worker Component request requires a Host preparation")
        candidate = self.resolved.admission.candidate
        if (
            candidate.plugin_candidate_fingerprint != self.receipt_fingerprint
            or self.owner_snapshot.capability_id != self.resolved.capability_id
            or self.owner_snapshot.policy_revision
            != self.resolved.admission.owner_policy_revision
            or self.owner_snapshot.revocation_epoch
            != self.resolved.admission.revocation_epoch
            or self.trust_snapshot.plugin_id != self.resolved.binding_spec.plugin_id
            or self.trust_snapshot.package_source_identity
            != candidate.package_source_identity
            or self.trust_snapshot.source_trust_class != candidate.source_trust_class
            or self.trust_snapshot.source_trust_policy_revision
            != candidate.source_trust_policy_revision
            or not self.trust_snapshot.trusted
        ):
            raise ValueError("Worker Component request authority facts do not match")

    @property
    def capability_id(self) -> str:
        return self.resolved.capability_id

    async def prepare_component(
        self, graph_generation: int
    ) -> PreparedSessionCapabilityComponent:
        prepared = await self.prepare(graph_generation)
        if not isinstance(prepared, PreparedSessionWorkerCapabilityComponent):
            raise TypeError("Worker Host returned an invalid prepared component")
        if (
            not isinstance(prepared.binding, CapabilityBundleProviderBinding)
            or prepared.binding.provider != self.resolved.provider
            or not prepared.binding.visibility_gates
            or prepared.receipt_fingerprint != self.receipt_fingerprint
            or prepared.worker_admission_fingerprint
            != self.worker_admission_fingerprint
        ):
            await prepared.abort_uncommitted()
            raise ValueError("Worker Host returned a mismatched graph binding")
        return prepared


@dataclass(frozen=True, slots=True)
class SessionCapabilityCompositionInputs:
    """Pinned external Provider/Consumer facts merged into one Session graph."""

    product_composition: ProductCompositionCompilation
    resolved_providers: ResolvedCapabilityProviderSet
    component_requests: tuple[
        SessionCapabilityComponentRequest | SessionCapabilityWorkerComponentRequest,
        ...,
    ]
    host_consumer_requirements: tuple[CapabilityRequirement, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.product_composition, ProductCompositionCompilation):
            raise TypeError("Session composition requires Product compilation")
        if not isinstance(self.resolved_providers, ResolvedCapabilityProviderSet):
            raise TypeError("Session composition requires resolved Providers")
        requirements = self.product_composition.consumer_requirements
        if requirements.product_id != self.resolved_providers.product_id:
            raise ValueError("Session composition Product facts do not match")
        authority_context = self.product_composition.authority_context
        if (
            authority_context.product_id != self.resolved_providers.product_id
            or authority_context.product_policy_revision
            != self.resolved_providers.product_policy_revision
        ):
            raise ValueError("Session composition authority facts do not match")
        if any(
            item.admission.candidate.scope_id != authority_context.scope_id
            for item in self.resolved_providers.entries
        ):
            raise ValueError("Session composition scope facts do not match")
        admissions = (
            *self.product_composition.resource_admissions,
            *self.product_composition.catalog_admissions,
        )
        if any(item.product_id != requirements.product_id for item in admissions):
            raise ValueError(
                "Session contribution admission belongs to another Product"
            )
        requests = tuple(self.component_requests)
        if any(
            not isinstance(
                item,
                SessionCapabilityComponentRequest
                | SessionCapabilityWorkerComponentRequest,
            )
            for item in requests
        ):
            raise TypeError("Session component requests have invalid type")
        if requests != tuple(sorted(requests, key=lambda item: item.capability_id)):
            raise ValueError("Session component requests must be Capability-sorted")
        request_ids = tuple(item.capability_id for item in requests)
        entry_ids = tuple(
            item.capability_id for item in self.resolved_providers.entries
        )
        if request_ids != entry_ids:
            raise ValueError("Session component requests must cover resolved Providers")
        if any(
            request.resolved is not entry
            for request, entry in zip(
                requests,
                self.resolved_providers.entries,
                strict=True,
            )
        ):
            raise ValueError(
                "Session component request does not retain exact resolution"
            )
        host_consumers = tuple(self.host_consumer_requirements)
        if any(not isinstance(item, CapabilityRequirement) for item in host_consumers):
            raise TypeError("Session host Consumer requirement has invalid type")
        if host_consumers != tuple(
            sorted(host_consumers, key=lambda item: item.capability)
        ) or len({item.capability for item in host_consumers}) != len(host_consumers):
            raise ValueError("Session host Consumer requirements must be canonical")
        resolved_by_id = {
            item.capability_id: item for item in self.resolved_providers.entries
        }
        for requirement in host_consumers:
            resolved = resolved_by_id.get(requirement.capability)
            if (
                resolved is None
                or requirement.optional
                or requirement.binding != "direct"
                or requirement.compatible_contract
                != CapabilityContractRange.exact(resolved.definition.contract_version)
                or not set(requirement.facets).issubset(resolved.definition.facets)
            ):
                raise ValueError(
                    "Session host Consumer requirement is outside selected Provider"
                )
        object.__setattr__(self, "component_requests", requests)
        object.__setattr__(self, "host_consumer_requirements", host_consumers)

    @property
    def product_id(self) -> str:
        return self.resolved_providers.product_id

    @property
    def composition_fingerprint(self) -> str:
        resolved_by_id = {
            item.capability_id: item for item in self.resolved_providers.entries
        }
        document = {
            "authorityContext": (
                self.product_composition.authority_context.semantic_fingerprint
            ),
            "catalogAdmissions": [
                item.fingerprint for item in self.product_composition.catalog_admissions
            ],
            "consumerRequirements": (
                self.product_composition.consumer_requirements.fingerprint
            ),
            "hostConsumerRequirements": [
                {
                    "capability": item.capability,
                    "facets": list(item.facets),
                    "contractVersion": (
                        resolved_by_id[item.capability].definition.contract_version
                    ),
                }
                for item in self.host_consumer_requirements
            ],
            "providerClosure": self.resolved_providers.semantic_fingerprint,
            "providerAuthorities": [
                {
                    "capabilityId": item.capability_id,
                    "ownerSnapshot": item.owner_snapshot.to_dict(),
                    "trustSnapshot": {
                        "packageSourceIdentity": (
                            item.trust_snapshot.package_source_identity
                        ),
                        "pluginId": item.trust_snapshot.plugin_id,
                        "sourceTrustClass": (item.trust_snapshot.source_trust_class),
                        "sourceTrustPolicyRevision": (
                            item.trust_snapshot.source_trust_policy_revision
                        ),
                        "trusted": item.trust_snapshot.trusted,
                        "trustSnapshotVersion": (
                            item.trust_snapshot.trust_snapshot_version
                        ),
                    },
                    **(
                        {
                            "workerReceiptFingerprint": item.receipt_fingerprint,
                            "workerAdmissionFingerprint": (
                                item.worker_admission_fingerprint
                            ),
                        }
                        if isinstance(item, SessionCapabilityWorkerComponentRequest)
                        else {}
                    ),
                }
                for item in self.component_requests
            ],
            "resourceAdmissions": [
                item.fingerprint
                for item in self.product_composition.resource_admissions
            ],
        }
        payload = json.dumps(
            document,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
        return sha256(
            b"loushang.session-capability-composition/v1\0" + payload
        ).hexdigest()

    def compare(
        self, other: SessionCapabilityCompositionInputs
    ) -> SessionCompositionChange:
        if not isinstance(other, SessionCapabilityCompositionInputs):
            raise TypeError("Session composition comparison requires exact inputs")
        return (
            "no_change"
            if self.composition_fingerprint == other.composition_fingerprint
            else "restart_required"
        )


def validate_session_capability_composition_closure(
    product_composition: ProductCompositionCompilation,
    resolved_providers: ResolvedCapabilityProviderSet,
    *,
    host_capability_ids: tuple[str, ...],
    host_providers: tuple[CapabilityBundleProvider, ...],
) -> None:
    """Validate the exact host/external root split and Consumer metadata."""

    if not isinstance(product_composition, ProductCompositionCompilation):
        raise TypeError("Session closure validation requires Product compilation")
    if not isinstance(resolved_providers, ResolvedCapabilityProviderSet):
        raise TypeError("Session closure validation requires resolved Providers")
    host_ids = tuple(
        sorted(
            _require_nonempty(item, name="host Capability id")
            for item in host_capability_ids
        )
    )
    if len(host_ids) != len(set(host_ids)):
        raise ValueError("Session host Capability ids must be unique")
    providers = tuple(host_providers)
    if any(not isinstance(item, CapabilityBundleProvider) for item in providers):
        raise TypeError("Session host Providers have invalid type")
    host_id_set = set(host_ids)
    if {item.capability_id for item in providers} - host_id_set:
        raise ValueError("Session host Provider is outside the host Capability set")
    external_ids = {item.capability_id for item in resolved_providers.entries}
    if external_ids & host_id_set:
        raise ValueError("Session external Providers overlap host Capabilities")
    requirements = product_composition.consumer_requirements
    external_roots = set(requirements.roots) - host_id_set
    if external_roots != set(resolved_providers.roots):
        raise ValueError("Session external Provider roots do not match Consumer roots")
    requirements.validate_provider_metadata((*providers, *resolved_providers.providers))


@dataclass(frozen=True, slots=True)
class SessionCapabilityConsumerCapture:
    """One exact per-contribution Consumer view captured after graph publication."""

    entry: ProductCapabilityConsumerRequirementEntry
    facets: CapabilityFacetSet = field(repr=False, compare=False)

    def __post_init__(self) -> None:
        if not isinstance(self.entry, ProductCapabilityConsumerRequirementEntry):
            raise TypeError("Session Consumer capture requires a requirement entry")
        if not isinstance(self.facets, CapabilityFacetSet):
            raise TypeError("Session Consumer capture requires a facet set")
        if self.facets.requirement != self.entry.requirement:
            raise ValueError("Session Consumer capture does not match its entry")


def product_contribution_registration_owner(
    admission: OwnerContributionAdmissionRecord, scope_id: str
) -> RegistrationOwner:
    return RegistrationOwner(
        owner_kind="product",
        owner_id=admission.owner_id,
        runtime_id=f"{scope_id}:{admission.plugin_id}:{admission.contribution_id}",
        generation=admission.candidate.instance_revision_ref.revision,
    )


OwnerGenerationStage: TypeAlias = Callable[
    [tuple[SessionCapabilityConsumerCapture, ...]],
    object | Awaitable[object],
]
OwnerGenerationDispose: TypeAlias = Callable[[object], None | Awaitable[None]]
OwnerGenerationTransition: TypeAlias = Callable[[object], None]
OwnerGenerationReceiptProvider: TypeAlias = Callable[
    [object], OwnerGenerationRetirementReceipt
]
# A graph may outlast its admission window while preparing a native Worker.
# Its owner start is single-use and remains bounded even if preparation stalls.
_MAX_OWNER_STAGING_START_MS = 900_000


@dataclass(frozen=True, slots=True, eq=False)
class SessionCapabilityOwnerAdmissionStart:
    """One in-process start accepted before a potentially slow graph bind."""

    authority_gate: SessionCapabilityOwnerAuthorityGate = field(repr=False)
    admission_fingerprint: str
    started_at: int
    _token: object = field(repr=False, compare=False)


@dataclass(frozen=True, slots=True)
class SessionCapabilityOwnerAuthorityGate:
    """Host-owned last-moment authority gate for Tool/Command generation staging."""

    authority_context: ProductCompositionAuthorityContext
    owner_snapshot_reader: Callable[[str, str, str], OwnerContributionSnapshot] = field(
        repr=False, compare=False
    )
    trust_snapshot_reader: Callable[[str, str], PluginSourceTrustSnapshotV1] = field(
        repr=False, compare=False
    )
    product_policy_revision_reader: Callable[[str, str], str] = field(
        repr=False,
        compare=False,
    )
    clock: Callable[[], int] = field(repr=False, compare=False)
    _active_starts: dict[object, tuple[str, int, bool]] = field(
        default_factory=dict, init=False, repr=False, compare=False
    )
    _start_lock: LockType = field(
        default_factory=Lock, init=False, repr=False, compare=False
    )

    def __post_init__(self) -> None:
        if not isinstance(self.authority_context, ProductCompositionAuthorityContext):
            raise TypeError("Owner authority gate requires a composition context")
        if not all(
            callable(item)
            for item in (
                self.owner_snapshot_reader,
                self.trust_snapshot_reader,
                self.product_policy_revision_reader,
                self.clock,
            )
        ):
            raise TypeError("Owner authority gate requires current authority readers")

    def validate(self, admission: OwnerContributionAdmissionRecord) -> None:
        self._validate_current(admission, require_window=True)

    def begin(
        self, admission: OwnerContributionAdmissionRecord
    ) -> SessionCapabilityOwnerAdmissionStart:
        """Pin one timely admission for this graph preparation only."""

        started_at = self._validate_current(admission, require_window=True)
        token = object()
        with self._start_lock:
            self._active_starts[token] = (admission.fingerprint, started_at, False)
        return SessionCapabilityOwnerAdmissionStart(
            authority_gate=self,
            admission_fingerprint=admission.fingerprint,
            started_at=started_at,
            _token=token,
        )

    def validate_started(
        self,
        admission: OwnerContributionAdmissionRecord,
        start: SessionCapabilityOwnerAdmissionStart,
        *,
        consume: bool = False,
    ) -> None:
        """Recheck live authority after work started within the admission window."""

        if (
            type(start) is not SessionCapabilityOwnerAdmissionStart
            or start.authority_gate is not self
            or start.admission_fingerprint != admission.fingerprint
        ):
            raise ValueError("Owner contribution start witness is invalid")
        with self._start_lock:
            recorded = self._active_starts.get(start._token)
            if recorded is None or recorded[:2] != (
                start.admission_fingerprint,
                start.started_at,
            ):
                raise ValueError("Owner contribution start witness is not active")
            if consume:
                if not recorded[2]:
                    raise ValueError("Owner contribution start witness was not staged")
                del self._active_starts[start._token]
            else:
                if recorded[2]:
                    raise ValueError("Owner contribution start witness already staged")
                self._active_starts[start._token] = (*recorded[:2], True)
        now = self._validate_current(admission, require_window=False)
        if (
            now < start.started_at
            or now - start.started_at >= _MAX_OWNER_STAGING_START_MS
        ):
            raise ValueError("Owner contribution start witness expired")

    def abort(self, start: SessionCapabilityOwnerAdmissionStart) -> None:
        """Release a start whose graph never committed an owner generation."""

        if (
            type(start) is not SessionCapabilityOwnerAdmissionStart
            or start.authority_gate is not self
        ):
            raise ValueError("Owner contribution start witness is invalid")
        with self._start_lock:
            self._active_starts.pop(start._token, None)

    def _validate_current(
        self, admission: OwnerContributionAdmissionRecord, *, require_window: bool
    ) -> int:
        context = self.authority_context
        candidate = admission.candidate
        if (
            admission.product_id != context.product_id
            or candidate.scope_id != context.scope_id
            or candidate.product_policy_revision != context.product_policy_revision
        ):
            raise ValueError(
                "Owner admission belongs to another Product, scope, or policy"
            )
        now = self.clock()
        if isinstance(now, bool) or not isinstance(now, int) or now < 0:
            raise ValueError("Owner authority gate clock must be non-negative integer")
        if require_window and not admission.issued_at <= now < admission.expires_at:
            raise ValueError("Owner contribution admission is not current")
        current_product_policy = self.product_policy_revision_reader(
            context.product_id,
            context.scope_id,
        )
        if current_product_policy != candidate.product_policy_revision:
            raise ValueError("Owner contribution Product policy is stale")
        owner = self.owner_snapshot_reader(
            admission.owner_id,
            admission.contribution_kind,
            admission.product_id,
        )
        expected_owner = next(
            (
                item
                for item in context.owner_snapshots
                if item.owner_id == admission.owner_id
                and item.contribution_kind == admission.contribution_kind
                and item.product_id == admission.product_id
            ),
            None,
        )
        if (
            expected_owner is None
            or owner != expected_owner
            or owner.owner_id != admission.owner_id
            or owner.contribution_kind != admission.contribution_kind
            or owner.product_id != admission.product_id
            or owner.policy_revision != admission.owner_policy_revision
            or owner.revocation_epoch != admission.revocation_epoch
        ):
            raise ValueError("Owner contribution authority identity is stale")
        trust = self.trust_snapshot_reader(
            admission.plugin_id,
            candidate.package_source_identity,
        )
        expected_trust = next(
            (
                item
                for item in context.trust_snapshots
                if item.plugin_id == admission.plugin_id
                and item.package_source_identity == candidate.package_source_identity
            ),
            None,
        )
        if (
            expected_trust is None
            or trust != expected_trust
            or trust.plugin_id != admission.plugin_id
            or trust.package_source_identity != candidate.package_source_identity
            or not trust.trusted
            or trust.source_trust_class != candidate.source_trust_class
            or trust.source_trust_policy_revision
            != candidate.source_trust_policy_revision
        ):
            raise ValueError("Owner contribution source trust identity is stale")
        return now


@dataclass(frozen=True, slots=True)
class SessionCapabilityOwnerGenerationBinding:
    """Exact Tool/Command owner adapter; it receives only declared Consumers."""

    owner_id: str
    contribution_kind: str
    plugin_id: str
    contribution_id: str
    admission_fingerprint: str
    authority_gate: SessionCapabilityOwnerAuthorityGate = field(
        repr=False,
        compare=False,
    )
    stage: OwnerGenerationStage = field(repr=False, compare=False)
    dispose: OwnerGenerationDispose = field(repr=False, compare=False)
    retirement_receipt: OwnerGenerationReceiptProvider = field(
        repr=False,
        compare=False,
    )
    commit: OwnerGenerationTransition = field(
        repr=False,
        compare=False,
    )
    rollback_commit: OwnerGenerationTransition = field(
        repr=False,
        compare=False,
    )

    def __post_init__(self) -> None:
        for name, value in (
            ("Consumer owner id", self.owner_id),
            ("Consumer contribution kind", self.contribution_kind),
            ("Consumer Plugin id", self.plugin_id),
            ("Consumer contribution id", self.contribution_id),
        ):
            _require_nonempty(value, name=name)
        _require_hex(
            self.admission_fingerprint,
            length=64,
            name="Consumer admission fingerprint",
        )
        if not isinstance(self.authority_gate, SessionCapabilityOwnerAuthorityGate):
            raise TypeError("Owner generation binding requires an authority gate")
        if not all(
            callable(item)
            for item in (
                self.stage,
                self.dispose,
                self.retirement_receipt,
                self.commit,
                self.rollback_commit,
            )
        ):
            raise TypeError("Owner generation lifecycle callbacks must be callable")

    def matches(self, admission: OwnerContributionAdmissionRecord) -> bool:
        return (
            self.owner_id == admission.owner_id
            and self.contribution_kind == admission.contribution_kind
            and self.plugin_id == admission.plugin_id
            and self.contribution_id == admission.contribution_id
            and self.admission_fingerprint == admission.fingerprint
            and self.authority_gate.authority_context.product_id == admission.product_id
            and self.authority_gate.authority_context.scope_id
            == admission.candidate.scope_id
        )


@dataclass(frozen=True, slots=True)
class RegistrationScopeGeneration:
    """Staged registrations and any revocable operations they expose."""

    scope: RegistrationScope = field(repr=False)
    family: object = field(repr=False)
    invalidate: Callable[[], None] | None = field(default=None, repr=False)


def bind_owner_registration_scope(
    admission: OwnerContributionAdmissionRecord,
    authority_gate: SessionCapabilityOwnerAuthorityGate,
    *,
    stage: Callable[
        [tuple[SessionCapabilityConsumerCapture, ...]], RegistrationScopeGeneration
    ],
    generation_family: object,
    label: str,
    disposal_error: Callable[[], Exception],
    retirement_contribution_id: Callable[[], str] | None = None,
    inactive_retirement_message: str | None = None,
    disposal_label: str | None = None,
) -> SessionCapabilityOwnerGenerationBinding:
    """Use the same Graph lifecycle for admitted Tool and Command scopes."""

    def require_generation(
        value: object, *, error_label: str = label
    ) -> RegistrationScopeGeneration:
        if (
            not isinstance(value, RegistrationScopeGeneration)
            or value.family is not generation_family
        ):
            raise TypeError(f"{error_label} owner received a foreign generation")
        return value

    async def dispose(value: object) -> None:
        generation = require_generation(value, error_label=disposal_label or label)
        if generation.invalidate is not None:
            generation.invalidate()
        if (await generation.scope.dispose()).has_failures:
            raise disposal_error()

    def retirement_receipt(value: object) -> OwnerGenerationRetirementReceipt:
        scope = require_generation(value).scope
        if inactive_retirement_message is not None and scope.state not in {
            "open",
            "committed",
        }:
            raise RuntimeError(inactive_retirement_message)
        contribution_id = (
            retirement_contribution_id()
            if retirement_contribution_id is not None
            else admission.contribution_id
        )
        return registration_scope_retirement_receipt(
            scope, contribution_ids=(contribution_id,), allow_open=True
        )

    return SessionCapabilityOwnerGenerationBinding(
        owner_id=admission.owner_id,
        contribution_kind=admission.contribution_kind,
        plugin_id=admission.plugin_id,
        contribution_id=admission.contribution_id,
        admission_fingerprint=admission.fingerprint,
        authority_gate=authority_gate,
        stage=stage,
        dispose=dispose,
        retirement_receipt=retirement_receipt,
        commit=lambda value: require_generation(value).scope.commit(),
        rollback_commit=lambda value: require_generation(value).scope.rollback_commit(),
    )


@dataclass(slots=True)
class StagedSessionCapabilityOwnerGeneration:
    binding: SessionCapabilityOwnerGenerationBinding
    admission: OwnerContributionAdmissionRecord = field(repr=False)
    value: object = field(repr=False)
    started_admission: SessionCapabilityOwnerAdmissionStart | None = field(
        default=None, repr=False
    )
    commit_started: bool = False
    committed: bool = False
    disposed: bool = False
    _dispose_task: asyncio.Task[None] | None = field(
        default=None,
        init=False,
        repr=False,
        compare=False,
    )

    def commit_once(self) -> None:
        """Activate this exact staged generation at a synchronous boundary."""

        if self.disposed:
            raise RuntimeError("disposed owner generation cannot be committed")
        if self.committed:
            return
        if self.commit_started:
            raise RuntimeError("owner generation commit cleanup is pending")
        if self.started_admission is None:
            self.binding.authority_gate.validate(self.admission)
        else:
            self.binding.authority_gate.validate_started(
                self.admission, self.started_admission, consume=True
            )
        self.commit_started = True
        _run_owner_generation_transition(
            self.binding.commit,
            self.value,
            name="commit",
        )
        self.committed = True

    def rollback_commit_once(self) -> None:
        """Hide an attempted activation before asynchronous disposal."""

        if not self.commit_started:
            return
        _run_owner_generation_transition(
            self.binding.rollback_commit,
            self.value,
            name="rollback commit",
        )
        self.committed = False
        self.commit_started = False

    async def dispose_once(self) -> None:
        if self.disposed:
            return
        task = self._dispose_task
        if task is None:
            task = asyncio.create_task(self._dispose())
            self._dispose_task = task
        try:
            await _await_cancellation_atomic(task)
        except BaseException:
            if self._dispose_task is task:
                self._dispose_task = None
            raise

    def capture_retirement_receipt(self) -> OwnerGenerationRetirementReceipt:
        if not self.committed or self.disposed:
            raise RuntimeError(
                "only a committed live owner generation can mint retirement evidence"
            )
        return self.capture_prepared_retirement_receipt()

    def capture_prepared_retirement_receipt(
        self,
    ) -> OwnerGenerationRetirementReceipt:
        """Mint the stable cleanup identity before publication commits."""

        if self.disposed:
            raise RuntimeError(
                "a disposed owner generation cannot mint retirement evidence"
            )
        receipt = self.binding.retirement_receipt(self.value)
        if not isinstance(receipt, OwnerGenerationRetirementReceipt):
            raise TypeError("owner generation retirement receipt is invalid")
        return receipt

    async def _dispose(self) -> None:
        result = self.binding.dispose(self.value)
        if inspect.isawaitable(result):
            await result
        self.committed = False
        self.commit_started = False
        self.disposed = True


def capture_owner_generation_receipts(
    generations: tuple[StagedSessionCapabilityOwnerGeneration, ...],
    plugin_id: str,
    *,
    prepared: bool,
) -> list[OwnerGenerationRetirementReceipt]:
    return [
        (
            generation.capture_prepared_retirement_receipt()
            if prepared
            else generation.capture_retirement_receipt()
        )
        for generation in generations
        if generation.binding.plugin_id == plugin_id
    ]


class SessionCapabilityOwnerGenerationStagingError(RuntimeError):
    """Owner staging failed while some generations still require disposal."""

    def __init__(
        self,
        message: str,
        *,
        pending_generations: tuple[StagedSessionCapabilityOwnerGeneration, ...],
    ) -> None:
        super().__init__(message)
        self.pending_generations = pending_generations


async def stage_session_capability_owner_generations(
    *,
    admissions: tuple[OwnerContributionAdmissionRecord, ...],
    bindings: tuple[SessionCapabilityOwnerGenerationBinding, ...],
    captures: tuple[SessionCapabilityConsumerCapture, ...],
    started_admissions: tuple[SessionCapabilityOwnerAdmissionStart, ...] = (),
) -> tuple[StagedSessionCapabilityOwnerGeneration, ...]:
    """Stage exact owners transactionally after Consumer capture."""

    admission_values, binding_values = (
        validate_session_capability_owner_generation_bindings(
            admissions=admissions,
            bindings=bindings,
        )
    )
    if any(
        type(start) is not SessionCapabilityOwnerAdmissionStart
        for start in started_admissions
    ):
        raise TypeError("Owner contribution start witnesses have invalid type")
    starts_by_fingerprint = {
        start.admission_fingerprint: start for start in started_admissions
    }
    if started_admissions and (
        len(starts_by_fingerprint) != len(started_admissions)
        or set(starts_by_fingerprint)
        != {admission.fingerprint for admission in admission_values}
    ):
        raise ValueError("Owner contribution start witnesses do not match admissions")

    captures_by_admission: dict[str, list[SessionCapabilityConsumerCapture]] = {}
    for capture in captures:
        captures_by_admission.setdefault(
            capture.entry.admission_fingerprint,
            [],
        ).append(capture)
    if set(captures_by_admission) - {item.fingerprint for item in admission_values}:
        raise ValueError("Consumer capture belongs to an unknown owner admission")

    staged: list[StagedSessionCapabilityOwnerGeneration] = []
    try:
        for admission, binding in zip(
            admission_values,
            binding_values,
            strict=True,
        ):
            owner_captures = tuple(captures_by_admission.get(admission.fingerprint, ()))
            start = starts_by_fingerprint.get(admission.fingerprint)
            if start is None:
                binding.authority_gate.validate(admission)
            else:
                binding.authority_gate.validate_started(admission, start)
            result = binding.stage(owner_captures)
            stage_cancellation: asyncio.CancelledError | None = None
            if inspect.isawaitable(result):
                stage_task = asyncio.create_task(
                    _await_owner_stage(cast(Awaitable[object], result))
                )
                try:
                    result = await _await_cancellation_atomic(stage_task)
                except asyncio.CancelledError as exc:
                    if stage_task.cancelled():
                        raise
                    result = stage_task.result()
                    stage_cancellation = exc
            staged.append(
                StagedSessionCapabilityOwnerGeneration(
                    binding=binding,
                    admission=admission,
                    value=result,
                    started_admission=start,
                )
            )
            if stage_cancellation is not None:
                raise stage_cancellation
    except BaseException as error:
        pending: list[StagedSessionCapabilityOwnerGeneration] = []
        for generation in reversed(staged):
            try:
                await generation.dispose_once()
            except BaseException as cleanup_error:
                pending.append(generation)
                error.add_note(
                    f"Owner generation rollback also failed: {cleanup_error!r}"
                )
        if pending:
            raise SessionCapabilityOwnerGenerationStagingError(
                "Owner generation staging failed with pending rollback cleanup.",
                pending_generations=tuple(reversed(pending)),
            ) from error
        raise
    return tuple(staged)


def commit_session_capability_owner_generations(
    generations: tuple[StagedSessionCapabilityOwnerGeneration, ...],
) -> None:
    """Synchronously activate all owners or hide every attempted activation."""

    attempted: list[StagedSessionCapabilityOwnerGeneration] = []
    try:
        for generation in generations:
            if not isinstance(generation, StagedSessionCapabilityOwnerGeneration):
                raise TypeError("Owner generation commit received an invalid value")
            if generation.committed:
                continue
            attempted.append(generation)
            generation.commit_once()
    except BaseException as error:
        for generation in reversed(attempted):
            try:
                generation.rollback_commit_once()
            except BaseException as cleanup_error:
                error.add_note(
                    f"Owner generation commit rollback also failed: {cleanup_error!r}"
                )
        raise


async def _await_owner_stage(awaitable: Awaitable[object]) -> object:
    return await awaitable


def _run_owner_generation_transition(
    transition: OwnerGenerationTransition,
    value: object,
    *,
    name: str,
) -> None:
    """Enforce the no-await publication boundary at runtime."""

    result = cast(Callable[[object], object], transition)(value)
    if inspect.isawaitable(result):
        close = getattr(result, "close", None)
        if callable(close):
            close()
        raise TypeError(f"Owner generation {name} must be synchronous")
    if result is not None:
        raise TypeError(f"Owner generation {name} must return None")


def validate_session_capability_owner_generation_bindings(
    *,
    admissions: tuple[OwnerContributionAdmissionRecord, ...],
    bindings: tuple[SessionCapabilityOwnerGenerationBinding, ...],
) -> tuple[
    tuple[OwnerContributionAdmissionRecord, ...],
    tuple[SessionCapabilityOwnerGenerationBinding, ...],
]:
    admission_values = tuple(sorted(admissions, key=lambda item: item.fingerprint))
    binding_values = tuple(
        sorted(bindings, key=lambda item: item.admission_fingerprint)
    )
    if any(
        not isinstance(item, OwnerContributionAdmissionRecord)
        for item in admission_values
    ):
        raise TypeError("Catalog admissions have invalid type")
    if any(
        not isinstance(item, SessionCapabilityOwnerGenerationBinding)
        for item in binding_values
    ):
        raise TypeError("Owner generation bindings have invalid type")
    if len({item.fingerprint for item in admission_values}) != len(admission_values):
        raise ValueError("Catalog admissions must be unique")
    if len({item.admission_fingerprint for item in binding_values}) != len(
        binding_values
    ):
        raise ValueError("Owner generation bindings must be unique")
    if len(admission_values) != len(binding_values) or any(
        not binding.matches(admission)
        for admission, binding in zip(
            admission_values,
            binding_values,
            strict=True,
        )
    ):
        raise ValueError("Owner generation bindings do not exact-match admissions")
    return admission_values, binding_values


async def dispose_session_capability_owner_generations(
    generations: tuple[StagedSessionCapabilityOwnerGeneration, ...],
) -> None:
    errors: list[BaseException] = []
    for generation in reversed(generations):
        try:
            await generation.dispose_once()
        except BaseException as exc:
            errors.append(exc)
    if errors:
        primary = errors[0]
        for cleanup_error in errors[1:]:
            primary.add_note(
                f"Additional owner generation cleanup failure: {cleanup_error!r}"
            )
        raise primary


def _require_nonempty(value: object, *, name: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{name} must not be empty")
    return normalized


def _require_hex(value: object, *, length: int, name: str) -> None:
    if (
        not isinstance(value, str)
        or len(value) != length
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise ValueError(f"{name} must be {length} lowercase hexadecimal characters")


__all__ = [
    "PreparedSessionCapabilityComponent",
    "PreparedSessionWorkerCapabilityComponent",
    "SessionCapabilityComponentRequest",
    "SessionCapabilityCompositionInputs",
    "SessionCapabilityConsumerCapture",
    "SessionCapabilityWorkerComponentRequest",
    "SessionCapabilityOwnerGenerationBinding",
    "SessionCapabilityOwnerGenerationStagingError",
    "SessionCapabilityOwnerAuthorityGate",
    "SessionCapabilityOwnerAdmissionStart",
    "SessionCompositionChange",
    "StagedSessionCapabilityOwnerGeneration",
    "commit_session_capability_owner_generations",
    "dispose_session_capability_owner_generations",
    "stage_session_capability_owner_generations",
    "validate_session_capability_owner_generation_bindings",
]
