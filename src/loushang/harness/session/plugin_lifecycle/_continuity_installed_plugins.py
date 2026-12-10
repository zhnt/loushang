"""Reopen exact installed Continuity revisions and bind their existing owners."""

from __future__ import annotations

import os
import secrets
from collections.abc import Awaitable, Callable, Mapping
from contextlib import ExitStack
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from time import time_ns
from typing import TYPE_CHECKING, ClassVar, Generic, Protocol, Self, TypeVar

from loushang.harness.approval._plugin_issuance import PluginApprovalWindow
from loushang.harness.approval.plugin_activation import (
    OwnerComponentActivationApprovalSubject,
)
from loushang.harness.approval.plugin_execution import (
    PluginApprovalAuthorizationV1,
    PluginApprovalDecisionRecordV1,
    PluginExecutionDecisionJournal,
)
from loushang.harness.capabilities.owner_component_host import (
    CapabilityOwnerComponentHost,
)
from loushang.harness.continuity._binding_lifetime import (
    _ContinuityBootstrapError,
    _ContinuityCompositionLifetime,
    configured_continuity_request_fingerprint,
)
from loushang.harness.continuity.plugin_declaration import (
    CONTINUITY_PROVIDER_COMPONENT_DEFINITION,
    CONTINUITY_PROVIDER_CONTRIBUTION_KIND,
)
from loushang.harness.continuity.plugin_runtime import (
    ResolvedContinuityPluginSelection,
    prepare_continuity_activation,
)
from loushang.harness.diagnostics.service import DiagnosticsService
from loushang.harness.plugin_authoring.host import (
    PluginDeclarationHost,
)
from loushang.harness.plugin_management.assembly import (
    _ManagedPluginLease,
    _ManagedPluginLifecycle,
    _migrate_managed_plugin_enablement,
)
from loushang.harness.plugin_management.configured_sources import (
    read_configured_plugin_selection,
)
from loushang.harness.plugin_management.continuity_adapter import (
    PluginContinuitySecurityRetirementJournal,
    PluginInstanceLedgerContinuityFamilyAuthority,
)
from loushang.harness.plugin_management.continuity_mutation import (
    PluginContinuityDeletionAuthority,
    PluginContinuityDeletionJournal,
)
from loushang.harness.plugin_management.instance_runtime import (
    PluginInstanceRuntimeLedger,
)
from loushang.harness.plugin_management.ledger import PluginDesiredStateLedger
from loushang.harness.plugin_management.package_lifecycle import (
    PluginPackageLifecycleLedger,
)
from loushang.harness.plugin_management.records import (
    PluginInstallationKeyV1,
    PluginInstallationStateV1,
    PluginPackageRevisionRefV1,
)
from loushang.harness.resources.packages._private_directory import (
    prepare_private_directory,
    prepare_private_directory_tree,
)
from loushang.harness.resources.packages.materializer import (
    PackageMaterializer,
    plugin_source_identity,
)
from loushang.harness.resources.plugins import (
    InstalledPlugin,
    PluginEffectiveConfigurationEntry,
    PluginExecutionApprovalSubject,
    PluginInspection,
    PluginInstanceRevisionRef,
    PluginResolutionAuthority,
    PluginRuntimeResolution,
    PluginSelection,
    PluginSelectionPlanV2,
    PluginSource,
    PluginSourceBinding,
    PluginSourceTrustSnapshotV1,
    PublishedPluginPackage,
    ResolvedPluginPackage,
    is_remote_plugin_source,
)
from loushang.harness.resources.plugins.distribution_evidence import (
    InstalledPythonDistributionEvidenceResolver,
)
from loushang.harness.resources.plugins.selection import (
    build_product_plugin_selection_plan,
)

if TYPE_CHECKING:
    from loushang.foundation.platform_paths import PlatformPaths
    from loushang.harness.package_product._coding_package_layout import (
        CodingPluginLifecycleStateLayout,
    )
    from loushang.harness.package_product._legacy_runtime import (
        LegacyPluginLifecycleLayout,
        LegacyPluginManagementStartup,
    )
    from loushang.harness.session._coding_continuity_lifetime import (
        CodingContinuityComposition,
        CodingContinuityRuntimePort,
        CodingContinuityStateLayout,
    )


class _ContinuitySelectionFailure(Protocol):
    def __call__(self, reason: str, *, retryable: bool = True) -> Exception: ...


class _InstalledContinuityLifecycle(_ManagedPluginLifecycle[_ManagedPluginLease], Protocol):
    @property
    def instances(self) -> PluginInstanceRuntimeLedger: ...
    @property
    def packages(self) -> PluginPackageLifecycleLedger: ...
    def complete_startup_recovery(self) -> None: ...


_CompositionT = TypeVar("_CompositionT", bound=_ContinuityCompositionLifetime)
_CompositionCo = TypeVar(
    "_CompositionCo", bound=_ContinuityCompositionLifetime, covariant=True
)
_PreparedActivation = tuple[
    ResolvedContinuityPluginSelection, CapabilityOwnerComponentHost, dict[str, str]
]


class _EnablementCompatibilityWriter(Protocol):
    def reconcile(self) -> None: ...



def _prepare_legacy_continuity_startup(
    lease: ExitStack,
    layout: _PluginLayoutT,
    *,
    startup: LegacyPluginManagementStartup[_PluginLayoutT],
    existing: _ContinuityCompositionLifetime | None,
    registration_required: bool,
    bind_compatibility: Callable[[_PluginLayoutT], _EnablementCompatibilityWriter | None],
) -> _EnablementCompatibilityWriter | None:
    """Retain a new registration until the existing publication or writer owns it."""
    from loushang.harness.package_product._legacy_runtime import (
        claim_legacy_process_startup,
    )

    def published() -> bool:
        return existing is not None and existing.plugin_publication is not None

    rollback = claim_legacy_process_startup(
        lambda: (registration_required or published())
        and startup.hold(layout, startup_id=startup.default_startup_id),
        partial(startup.release, layout, startup_id=startup.default_startup_id),
    )
    if rollback is not None and not published():
        lease.callback(rollback)

    writer = bind_compatibility(layout)
    if writer is not None:
        lease.pop_all()
        writer.reconcile()
    return writer


@dataclass(frozen=True, slots=True)
class _ConfiguredContinuitySelection(Generic[_CompositionT]):
    sources: tuple[str, ...]
    disabled_plugins: frozenset[str]
    request_fingerprint: str
    compatibility: _EnablementCompatibilityWriter | None
    bind_base: Callable[[], _CompositionT]
    record_ready: Callable[[int, int, int], None]


@dataclass(frozen=True, slots=True)
class InstalledContinuityInputs(Generic[_CompositionT]):
    """Package, approval and binding inputs for the selected Continuity providers."""

    materializer: PackageMaterializer
    product_id: str
    scope_id: str
    activation_id_prefix: str
    direct_host_reference: str
    lifecycle_error: _ContinuitySelectionFailure
    supports_secure_staging: Callable[[], bool]
    cleanup_note: str
    finalize_selection: Callable[
        [PluginRuntimeResolution, tuple[PluginInstanceRevisionRef, ...]], PluginSelection
    ]
    prepare_activation: Callable[[PluginSelection], _PreparedActivation]
    bind_generation: _BindInstalledGeneration[_CompositionT]


OpenedContinuityInstallation = tuple[
    "InstalledContinuityLifecycle", Callable[[], InstalledContinuityInputs[_CompositionT]]
]


@dataclass(frozen=True, slots=True)
class ConfiguredContinuityStartup:
    """Bind Product policy once for initial startup and explicit retry."""

    approval: InstalledContinuityApprovalPolicy
    request_digest_domain: bytes
    read_fenced_selection_type: Callable[[], type[object]]
    materializer_type: type[PackageMaterializer]
    distribution_evidence_resolver: Callable[[], InstalledPythonDistributionEvidenceResolver]

    async def bind(
        self, runtime: CodingContinuityRuntimePort, *,
        settings_manager: object | None, session_dir: str | Path,
        cwd: str | Path, all_sessions: bool = False,
        diagnostics_service: DiagnosticsService | None = None,
        materializer: PackageMaterializer | None = None,
        state_layout: CodingContinuityStateLayout | None = None,
        clock: Callable[[], int] = lambda: time_ns() // 1_000_000,
        runtime_id: str | None = None,
    ) -> CodingContinuityComposition:
        """Publish the configured generation or retain its original cleanup owner."""
        return await bind_configured_continuity(
            runtime, settings_manager=settings_manager, cwd=cwd, all_sessions=all_sessions,
            diagnostics_service=diagnostics_service, materializer=materializer,
            state_layout=state_layout, clock=clock, runtime_id=runtime_id,
            approval=self.approval, request_digest_domain=self.request_digest_domain,
            fenced_selection_type=self.read_fenced_selection_type(),
            materializer_type=self.materializer_type,
            distribution_evidence_resolver=self.distribution_evidence_resolver,
        )

    async def retry(
        self, runtime: CodingContinuityRuntimePort, **kwargs: object,
    ) -> CodingContinuityComposition:
        """Retry startup after a fail-closed pre-publication failure."""
        return await self.bind(runtime, **kwargs)  # type: ignore[arg-type]


async def bind_configured_continuity(
    runtime: CodingContinuityRuntimePort,
    *,
    diagnostics_service: DiagnosticsService | None,
    cwd: str | Path,
    all_sessions: bool,
    settings_manager: object | None,
    approval: InstalledContinuityApprovalPolicy,
    request_digest_domain: bytes,
    state_layout: CodingContinuityStateLayout | None,
    fenced_selection_type: type[object],
    materializer: PackageMaterializer | None,
    materializer_type: type[PackageMaterializer],
    clock: Callable[[], int],
    runtime_id: str | None,
    distribution_evidence_resolver: Callable[[], InstalledPythonDistributionEvidenceResolver],
) -> CodingContinuityComposition:
    """Carry configured selection and startup through the indexed Session binding."""
    from loushang.harness.package_product._coding_package_layout import (
        CodingPluginLifecycleStateLayout,
    )
    from loushang.harness.package_product._coding_plugin_enablement import (
        bind_coding_plugin_enablement_compatibility,
    )
    from loushang.harness.session._coding_continuity_lifetime import (
        CodingContinuityBootstrapError,
        CodingContinuityBootstrapStatus,
        bind_coding_continuity,
        get_coding_continuity_composition,
        resolve_coding_continuity_state_layout,
    )
    from loushang.harness.session.plugin_lifecycle._coding_owner_generations import (
        _MANAGEMENT_STARTUP,
    )

    status = CodingContinuityBootstrapStatus
    fenced_workspace = isinstance(getattr(runtime, "_product_owner_selection", None), fenced_selection_type)
    read_selection = partial(
        read_configured_plugin_selection,
        settings_manager,
        cwd=cwd,
        invalid=partial(approval.error, retryable=False),
    )
    try:
        sources, disabled = read_selection()
        if fenced_workspace and (sources or disabled):
            raise CodingContinuityBootstrapError(
                code="coding_product_legacy_plugin_configuration_unsupported", retryable=False,
            )
    except BaseException as error:
        status._raise_bootstrap_failure(runtime, diagnostics_service, error, configured_source_count=0)

    source_count = len(sources)
    lease = ExitStack()
    installing = False
    try:
        layout = state_layout or resolve_coding_continuity_state_layout(cwd)
        common_layout = layout.plugin_layout(CodingPluginLifecycleStateLayout)
        existing = get_coding_continuity_composition(runtime)
        writer = None
        if not fenced_workspace:
            writer = _prepare_legacy_continuity_startup(
                lease, common_layout, startup=_MANAGEMENT_STARTUP, existing=existing,
                registration_required=bool(sources) or settings_manager is not None,
                bind_compatibility=lambda layout: bind_coding_plugin_enablement_compatibility(
                    layout, settings_manager,
                ),
            )
            if writer is not None:
                sources, disabled = read_selection()
            source_count = len(sources)
        request_fingerprint = configured_continuity_request_fingerprint(
            sources,
            disabled_plugins=disabled,
            cwd=cwd,
            all_sessions=all_sessions,
            policy_revision=approval.policy_revision,
            digest_domain=request_digest_domain,
        )
        ready = partial(status._record_ready_status, runtime, diagnostics_service, configured_source_count=source_count)
        finish = partial(
            status._finish_configured_startup, runtime, diagnostics_service,
            lease=lease, existing=existing,
            bind_base=partial(bind_coding_continuity, runtime, cwd=cwd, all_sessions=all_sessions),
            request_fingerprint=request_fingerprint, has_sources=bool(sources),
            cwd=cwd, all_sessions=all_sessions, record_ready=ready,
        )
        if existing is not None or not sources:
            return finish()
        installing = True
        selected = _ConfiguredContinuitySelection(
            sources, disabled, request_fingerprint, writer,
            finish, ready,
        )
        # Opening is synchronous. Recovery takes over only after the lifecycle
        # opens, before the first operation on that lifecycle can run.
        lifecycle, read_inputs = InstalledContinuityLifecycle.prepare_configured_installation(
            layout, common_layout, runtime=runtime, approval=approval, cwd=cwd, all_sessions=all_sessions,
            materializer=materializer, materializer_type=materializer_type,
            runtime_id=runtime_id, clock=clock,
            distribution_evidence_resolver=distribution_evidence_resolver,
        )
        lease.pop_all()
        return await bind_installed_continuity(selected, lifecycle, read_inputs())
    except BaseException as error:
        status._raise_bootstrap_failure(
            runtime, diagnostics_service, error, configured_source_count=source_count,
            startup_lease=lease, preserve_ready_code=None if installing else status._already_bound_code,
        )


_PluginLayoutT = TypeVar("_PluginLayoutT", bound="LegacyPluginLifecycleLayout")


@dataclass(frozen=True)
class InstalledContinuityStateLayout:
    """Workspace and staging paths shared by installed Continuity recovery and startup."""

    # Product records keep their original concrete slots and field order.
    __slots__ = ()
    if TYPE_CHECKING:
        _public_error: ClassVar[type[_ContinuityBootstrapError]]
        _state_error: ClassVar[str]
        _temporary_error: ClassVar[str]

    root: Path
    private_state_base: Path
    package_root: Path
    private_data_base: Path
    scope_id: str
    runtime_root: Path
    temporary_base: Path
    temporary_root: Path
    desired_state: Path
    management_operations: Path
    retirement_intents: Path
    retirement_sets: Path
    instance_runtime: Path
    package_lifecycle: Path
    definition_decisions: Path
    activation_decisions: Path

    @classmethod
    def from_lifecycle(cls, lifecycle: LegacyPluginLifecycleLayout, paths: PlatformPaths) -> Self:
        from loushang.harness.approval._plugin_resume_parents import (
            PLUGIN_ACTIVATION_DECISIONS_FILENAME,
            PLUGIN_DEFINITION_DECISIONS_FILENAME,
        )

        digest = lifecycle.scope_id.removeprefix("workspace:")
        state_root = lifecycle.root
        return cls(
            root=state_root,
            private_state_base=lifecycle.private_state_base,
            package_root=lifecycle.package_root,
            private_data_base=lifecycle.private_data_base,
            scope_id=lifecycle.scope_id,
            runtime_root=paths.runtime,
            temporary_base=paths.temporary,
            temporary_root=paths.temporary / "continuity-import" / digest,
            desired_state=lifecycle.desired_state,
            management_operations=lifecycle.management_operations,
            retirement_intents=lifecycle.retirement_intents,
            retirement_sets=lifecycle.retirement_sets,
            instance_runtime=lifecycle.instance_runtime,
            package_lifecycle=lifecycle.package_lifecycle,
            definition_decisions=state_root / PLUGIN_DEFINITION_DECISIONS_FILENAME,
            activation_decisions=state_root / PLUGIN_ACTIVATION_DECISIONS_FILENAME,
        )

    def plugin_layout(self, layout_type: Callable[..., _PluginLayoutT]) -> _PluginLayoutT:
        """Use the exact supplied ledger paths, including older or customized layouts."""
        return layout_type(
            root=self.root,
            private_state_base=self.private_state_base,
            package_root=self.package_root,
            private_data_base=self.private_data_base,
            scope_id=self.scope_id,
            desired_state=self.desired_state,
            management_operations=self.management_operations,
            retirement_intents=self.retirement_intents,
            retirement_sets=self.retirement_sets,
            instance_runtime=self.instance_runtime,
            package_lifecycle=self.package_lifecycle,
        )

    def prepare_private_state(self) -> None:
        prepare_private_directory_tree(
            self.root,
            private_base=self.private_state_base,
            outside_base_error=lambda: self._public_error(code=self._state_error, retryable=False),
            private_error=lambda: self._public_error(code=self._state_error),
        )

    def prepare_installation_roots(self) -> None:
        self.prepare_private_state()
        self.prepare_runtime_roots()

    @classmethod
    def prepare_directory(cls, root: Path, *, code: str) -> None:
        try:
            prepare_private_directory(root)
        except OSError:
            raise cls._public_error(code=code) from None

    def prepare_runtime_roots(self) -> None:
        for root in (self.runtime_root, self.temporary_base, self.temporary_root.parent, self.temporary_root):
            self.prepare_directory(root, code=self._temporary_error)


@dataclass(slots=True)
class InstalledContinuityLifecycle:
    common: _InstalledContinuityLifecycle
    family_authority: PluginInstanceLedgerContinuityFamilyAuthority
    deletion_authority: PluginContinuityDeletionAuthority

    @classmethod
    def open(
        cls,
        instance_runtime: Path,
        build_lifecycle: Callable[
            [PluginContinuitySecurityRetirementJournal], _InstalledContinuityLifecycle
        ],
    ) -> InstalledContinuityLifecycle:
        security = PluginContinuitySecurityRetirementJournal.for_instance_runtime(
            instance_runtime
        )
        common = build_lifecycle(security)
        return cls(
            common=common,
            family_authority=PluginInstanceLedgerContinuityFamilyAuthority(
                ledger=common.instances,
                package_lifecycle=common.packages,
                security_acceptance_journal=security,
            ),
            deletion_authority=PluginContinuityDeletionAuthority(
                PluginContinuityDeletionJournal.for_instance_runtime(instance_runtime)
            ),
        )

    @staticmethod
    def prepare_configured_installation(
        layout: CodingContinuityStateLayout,
        common_layout: CodingPluginLifecycleStateLayout,
        *,
        runtime: CodingContinuityRuntimePort,
        materializer: PackageMaterializer | None,
        materializer_type: type[PackageMaterializer],
        runtime_id: str | None,
        approval: InstalledContinuityApprovalPolicy,
        clock: Callable[[], int],
        distribution_evidence_resolver: Callable[
            [], InstalledPythonDistributionEvidenceResolver
        ],
        cwd: str | Path,
        all_sessions: bool,
    ) -> OpenedContinuityInstallation[CodingContinuityComposition]:
        """Open installed owners under startup registration before recovery takes over."""
        from loushang.harness.session._coding_continuity_lifetime import (
            CodingContinuityBootstrapError,
            bind_coding_plugin_continuity,
            supports_coding_continuity_secure_staging,
        )
        from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
            build_coding_plugin_lifecycle,
        )

        generation_id = runtime_id or f"{approval.product_id}-process:{os.getpid()}:{secrets.token_hex(12)}"
        if (
            materializer is not None
            and not common_layout.matches_package_materializer(materializer)
        ):
            raise approval.error("package_authority_mismatch", retryable=False)
        resolved_materializer = materializer or common_layout.open_package_materializer(materializer_type)
        layout.prepare_installation_roots()

        def read_inputs() -> InstalledContinuityInputs[CodingContinuityComposition]:
            return InstalledContinuityInputs(
                materializer=resolved_materializer,
                product_id=approval.product_id,
                scope_id=layout.scope_id,
                activation_id_prefix="continuity-bootstrap-activate",
                direct_host_reference=f"coding-continuity-host:{layout.scope_id}",
                lifecycle_error=approval.error,
                supports_secure_staging=supports_coding_continuity_secure_staging,
                cleanup_note="Coding Continuity revision cleanup failed: ",
                finalize_selection=partial(
                    resolve_installed_continuity_definitions,
                    approval=approval,
                    scope_id=layout.scope_id,
                    journal_path=layout.definition_decisions,
                    clock=clock,
                    distribution_evidence_resolver=distribution_evidence_resolver,
                    error_code_prefix="coding_continuity",
                    error_factory=lambda _message, code: CodingContinuityBootstrapError(
                        code=code, retryable=False,
                    ),
                ),
                prepare_activation=partial(
                    approval.prepare_activation, layout=layout, clock=clock
                ),
                bind_generation=partial(
                    bind_coding_plugin_continuity, runtime, runtime_id=generation_id, cwd=cwd,
                    all_sessions=all_sessions, temporary_root=layout.temporary_root, fallback_cwd=cwd,
                ),
            )

        lifecycle = InstalledContinuityLifecycle.open(
            layout.instance_runtime,
            lambda security: build_coding_plugin_lifecycle(common_layout, security_acceptances=security),
        )
        return lifecycle, read_inputs


class _BindInstalledGeneration(Protocol[_CompositionCo]):
    def __call__(
        self,
        *,
        resolved_plugins: ResolvedContinuityPluginSelection,
        component_host: CapabilityOwnerComponentHost,
        activation_decision_ids: Mapping[str, str],
        instance_family_authority: PluginInstanceLedgerContinuityFamilyAuthority,
        deletion_authority: PluginContinuityDeletionAuthority,
        owned_cleanup: Callable[[], None],
    ) -> Awaitable[_CompositionCo]: ...


@dataclass(frozen=True, slots=True)
class InstalledContinuityApprovalPolicy:
    """Product facts for the original definition and activation issuers."""

    product_id: str
    product_label: str
    policy_revision: str
    owner_policy_revision: str
    source_trust_policy_revision: str
    allowed_authority_ceiling: tuple[str, ...]
    revocation_epoch: int
    ttl_ms: int
    authorization: Callable[[], PluginApprovalAuthorizationV1]
    error: _ContinuitySelectionFailure

    def _source_trust(self, binding: PluginSourceBinding) -> PluginSourceTrustSnapshotV1:
        return PluginSourceTrustSnapshotV1.trusted_binding(
            binding.plugin_id,
            binding,
            trust_class=(
                "materialized-remote"
                if binding.source_identity.startswith("remote:")
                else "configured-local"
            ),
            policy_revision=self.source_trust_policy_revision,
        )

    def _read_clock(self, clock: Callable[[], int]) -> int:
        value = clock()
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise TypeError(f"{self.product_label} Continuity clock must return a non-negative integer")
        return value

    def prepare_activation(
        self,
        selection: PluginSelection,
        *,
        layout: InstalledContinuityStateLayout,
        clock: Callable[[], int],
    ) -> _PreparedActivation:
        return prepare_continuity_activation(
            selection,
            owner_policy_revision=self.owner_policy_revision,
            revocation_epoch=self.revocation_epoch,
            decision_path=layout.activation_decisions,
            approval_ttl_ms=self.ttl_ms,
            clock=clock,
            read_clock=partial(self._read_clock, clock),
            validate_subject=partial(self._require_activation_subject, layout=layout),
            authorization=self.authorization,
        )

    def _require_activation_subject(
        self,
        subject: OwnerComponentActivationApprovalSubject,
        *,
        layout: InstalledContinuityStateLayout,
    ) -> None:
        definition = CONTINUITY_PROVIDER_COMPONENT_DEFINITION
        if (
            subject.capability_id != definition.capability_id
            or subject.owner_id != definition.owner_id
            or subject.component_kind != definition.component_kind
            or subject.product_id != self.product_id
            or subject.scope_id != layout.scope_id
            or subject.product_policy_revision != self.policy_revision
            or subject.owner_policy_revision != self.owner_policy_revision
            or subject.source_trust_policy_revision != self.source_trust_policy_revision
            or not set(subject.effective_authorities).issubset(self.allowed_authority_ceiling)
            or subject.execution_model != "in_process"
        ):
            raise self.error("activation_subject_rejected", retryable=False)


@dataclass(frozen=True, slots=True)
class _InstalledContinuityDefinitionIssuer:
    policy: InstalledContinuityApprovalPolicy
    plan: PluginSelectionPlanV2
    clock: Callable[[], int]

    def approve_definition(
        self,
        *,
        journal: PluginExecutionDecisionJournal,
        subject: PluginExecutionApprovalSubject,
    ) -> PluginApprovalDecisionRecordV1:
        policy = self.policy
        trust = {item.plugin_id: item for item in self.plan.source_trust_snapshots}
        expected = trust.get(subject.plugin_id)
        if (
            expected is None
            or subject.product_id != policy.product_id
            or subject.scope_id != self.plan.context.scope_id
            or subject.policy_revision != policy.policy_revision
            or subject.package_source_identity != expected.package_source_identity
            or subject.source_trust_class != expected.source_trust_class
            or subject.source_trust_policy_revision != policy.source_trust_policy_revision
            or not set(subject.requested_authorities).issubset(policy.allowed_authority_ceiling)
            or subject.allowed_authority_ceiling != policy.allowed_authority_ceiling
        ):
            raise policy.error("definition_subject_rejected", retryable=False)

        window = PluginApprovalWindow(
            policy._read_clock(self.clock), policy.ttl_ms, policy.authorization
        )
        return window.issue_definition(journal, subject, revocation_epoch=policy.revocation_epoch)


def resolve_installed_continuity_definitions(
    runtime: PluginRuntimeResolution,
    instance_refs: tuple[PluginInstanceRevisionRef, ...],
    *,
    approval: InstalledContinuityApprovalPolicy,
    scope_id: str,
    journal_path: Path,
    clock: Callable[[], int],
    distribution_evidence_resolver: Callable[
        [], InstalledPythonDistributionEvidenceResolver
    ],
    error_code_prefix: str,
    error_factory: Callable[[str, str], RuntimeError],
) -> PluginSelection:
    """Resolve installed Providers using the same Definition host and Product issuer."""
    bindings = {item.plugin_id: item for item in runtime.bindings}
    packages = tuple(sorted(runtime.packages, key=lambda item: item.manifest.name))
    # Package indexes already guarantee contribution order.
    contributions = tuple(
        (package, item)
        for package in packages
        for item in package.contribution_index.items
        if item.kind == CONTINUITY_PROVIDER_CONTRIBUTION_KIND
    )
    plan = build_product_plugin_selection_plan(
        product_id=approval.product_id,
        scope_id=scope_id,
        policy_revision=approval.policy_revision,
        instance_refs=instance_refs,
        plugin_ids=tuple(package.manifest.name for package in packages),
        source_trust=(
            approval._source_trust(bindings[package.manifest.name])
            for package in packages
        ),
        additions=(
            PluginEffectiveConfigurationEntry(
                plugin_id=package.manifest.name,
                contribution_id=item.contribution_id,
                configuration=item.configuration,
            )
            for package, item in contributions
        ),
        allowed_authority_ceiling=approval.allowed_authority_ceiling,
    )
    return PluginDeclarationHost.resolve_for_product(
        packages,
        bindings=tuple(bindings[item.manifest.name] for item in packages),
        plan=plan,
        journal_path=journal_path,
        scope_kind="workspace",
        scope_id=scope_id,
        clock=clock,
        required_writer_capabilities=frozenset(),
        approval_owner=lambda: _InstalledContinuityDefinitionIssuer(approval, plan, clock),
        distribution_evidence_resolver=distribution_evidence_resolver,
        resume_parent_context=lambda: None,
        approval_label="Continuity",
        error_code_prefix=error_code_prefix,
        error_factory=error_factory,
        include_preflight_notes=False,
    )


async def bind_installed_continuity(
    configured: _ConfiguredContinuitySelection[_CompositionT],
    lifecycle: InstalledContinuityLifecycle,
    inputs: InstalledContinuityInputs[_CompositionT],
) -> _CompositionT:
    """Recover, authorize and publish while keeping the exact revisions alive."""
    writer = configured.compatibility
    reconcile_compatibility = writer.reconcile if writer is not None else None
    lifecycle.common.reconcile_retirements()
    authority = PluginResolutionAuthority()
    replayed, inspections = resolve_installed_continuity_sources(
        configured.sources,
        authority=authority,
        materializer=inputs.materializer,
        desired_state=lifecycle.common.desired,
        product_id=inputs.product_id,
        scope_id=inputs.scope_id,
        lifecycle_error=inputs.lifecycle_error,
    )
    try:
        if reconcile_compatibility is not None:
            reconcile_compatibility()
        if not replayed.packages and not inspections:
            lifecycle.common.complete_startup_recovery()
            return configured.bind_base()
        staging_supported = inputs.supports_secure_staging()
    except BaseException as error:
        _close_runtime_after_failure(replayed, error, inputs.cleanup_note)
        raise
    if not staging_supported:
        replayed.close()
        raise inputs.lifecycle_error("secure_staging_unsupported", retryable=False)

    runtime = publish_continuity_runtime(
        replayed,
        inspections=inspections,
        authority=authority,
        materializer=inputs.materializer,
        lifecycle_error=inputs.lifecycle_error,
    )
    try:
        refs = reconcile_enabled_continuity_instances(
            runtime,
            lifecycle.common,
            activation_id_prefix=inputs.activation_id_prefix,
            direct_host_reference=inputs.direct_host_reference,
            lifecycle_error=inputs.lifecycle_error,
            legacy_disabled_plugin_ids=configured.disabled_plugins,
        )
        if reconcile_compatibility is not None:
            reconcile_compatibility()
        runtime = retain_enabled_continuity_runtime(
            runtime, enabled_plugin_ids=frozenset(item.plugin_id for item in refs)
        )
        lifecycle.common.complete_startup_recovery()
        if not runtime.packages:
            return configured.bind_base()
        selection = inputs.finalize_selection(runtime, refs)
        resolved, component_host, decisions = inputs.prepare_activation(selection)
        pending_before = len(lifecycle.deletion_authority.journal.pending())
        result = await inputs.bind_generation(
            resolved_plugins=resolved,
            component_host=component_host,
            activation_decision_ids=decisions,
            instance_family_authority=lifecycle.family_authority,
            deletion_authority=lifecycle.deletion_authority,
            owned_cleanup=runtime.close,
        )
        result.configured_request_fingerprint = configured.request_fingerprint
    except BaseException as error:
        _close_runtime_after_failure(runtime, error, inputs.cleanup_note)
        raise
    configured.record_ready(
        len(selection.plan.selected_plugin_ids), len(resolved.candidates), pending_before
    )
    return result


def _close_runtime_after_failure(
    runtime: PluginRuntimeResolution, error: BaseException, cleanup_note: str
) -> None:
    try:
        runtime.close()
    except BaseException as cleanup_error:
        error.add_note(cleanup_note + type(cleanup_error).__name__)


def resolve_installed_continuity_sources(
    sources: tuple[str, ...],
    *,
    authority: PluginResolutionAuthority,
    materializer: PackageMaterializer,
    desired_state: PluginDesiredStateLedger,
    product_id: str,
    scope_id: str,
    lifecycle_error: _ContinuitySelectionFailure,
) -> tuple[PluginRuntimeResolution, tuple[PluginInspection, ...]]:
    """Resolve seen sources from desired exact revisions; inspect only unseen ones."""

    desired_by_source = _desired_installations_by_source(
        desired_state, product_id=product_id, scope_id=scope_id,
        lifecycle_error=lifecycle_error,
    )
    replayed_packages: list[PublishedPluginPackage] = []
    replayed_bindings: list[PluginSourceBinding] = []
    replayed_plugins: list[InstalledPlugin] = []
    inspections: list[PluginInspection] = []
    plugin_ids: set[str] = set()
    try:
        for source in sources:
            desired = desired_by_source.get(plugin_source_identity(source))
            if desired is not None and desired.selection.desired_state == "absent":
                # A remove tombstone is authoritative.  Do not inspect or
                # republish the mutable Source merely because the selected
                # Package reference was intentionally cleared.
                continue
            if desired is not None and desired.selection.package_revision is not None:
                plugin_id = desired.installation_key.plugin_id
                if plugin_id in plugin_ids:
                    raise lifecycle_error(
                        "plugin_identity_ambiguous",
                        retryable=False,
                    )
                plugin_ids.add(plugin_id)
                selected_revision = desired.selection.package_revision
                assert selected_revision is not None
                replay_binding = materializer.get_plugin_binding_by_revision(
                    selected_revision.package_source_identity,
                    content_digest=selected_revision.package_content_digest,
                    dependency_lock_digest=(selected_revision.dependency_lock_digest),
                )
                if replay_binding is None:
                    raise lifecycle_error(
                        "binding_replay_unavailable",
                        retryable=False,
                    )
                package = materializer.reopen_plugin_package(replay_binding)
                actual_revision = PluginPackageRevisionRefV1.from_published_package(
                    package, source_identity=replay_binding.source_identity
                )
                if (
                    actual_revision != selected_revision
                    or not _has_continuity_contribution(package)
                ):
                    package.revision_handle.close()
                    raise lifecycle_error(
                        "selected_revision_invalid",
                        retryable=False,
                    )
                replayed_packages.append(package)
                replayed_bindings.append(replay_binding)
                replayed_plugins.append(authority.project_package(package))
                continue

            inspection = _inspect_continuity_source(
                source,
                authority=authority,
                materializer=materializer,
            )
            if inspection is None:
                continue
            inspected_package = inspection.package
            assert inspected_package is not None
            plugin_id = inspected_package.manifest.name
            if plugin_id in plugin_ids:
                raise lifecycle_error(
                    "plugin_identity_ambiguous",
                    retryable=False,
                )
            plugin_ids.add(plugin_id)
            inspections.append(inspection)
    except BaseException:
        for package in replayed_packages:
            package.revision_handle.close()
        raise
    return (
        PluginRuntimeResolution(
            packages=tuple(replayed_packages),
            plugins=tuple(replayed_plugins),
            bindings=tuple(replayed_bindings),
        ),
        tuple(inspections),
    )


def _inspect_continuity_source(
    source: str,
    *,
    authority: PluginResolutionAuthority,
    materializer: PackageMaterializer,
) -> PluginInspection | None:
    plugin_source: PluginSource
    if is_remote_plugin_source(source):
        record = materializer.get_record(source)
        if record is None or record.lifecycle != "installed":
            return None
        plugin_source = PluginSource(
            path=record.target_path,
            url=source,
            kind="remote",
        )
    else:
        plugin_source = PluginSource(path=Path(source).expanduser())
    inspection = authority.inspect(plugin_source)
    inspection.raise_for_error()
    package = inspection.package
    if (
        package is None
        or inspection.plugin is None
        or not _has_continuity_contribution(package)
    ):
        return None
    return inspection


def _has_continuity_contribution(
    package: PublishedPluginPackage | ResolvedPluginPackage,
) -> bool:
    return any(
        item.kind == CONTINUITY_PROVIDER_CONTRIBUTION_KIND
        for item in package.contribution_index.items
    )


def _desired_installations_by_source(
    desired_state: PluginDesiredStateLedger,
    *,
    product_id: str,
    scope_id: str,
    lifecycle_error: _ContinuitySelectionFailure,
) -> dict[str, PluginInstallationStateV1]:
    snapshot = desired_state.snapshot()
    states = {
        item.installation_key: item
        for item in snapshot.installations
        if item.installation_key.product_id == product_id
        and item.installation_key.scope_id == scope_id
    }
    source_keys: dict[str, set[PluginInstallationKeyV1]] = {}
    historical_states = [
        state
        for transition in desired_state.transitions()
        for state in (transition.previous_state, transition.committed_state)
    ]
    for state in (*states.values(), *historical_states):
        key = state.installation_key
        package = state.selection.package_revision
        if (
            key.product_id != product_id
            or key.scope_id != scope_id
            or package is None
        ):
            continue
        source_keys.setdefault(package.package_source_identity, set()).add(key)
    ambiguous = tuple(
        source_identity
        for source_identity, keys in source_keys.items()
        if len(keys) != 1
    )
    if ambiguous:
        raise lifecycle_error(
            "source_identity_ambiguous",
            retryable=False,
        )
    return {
        source_identity: states[next(iter(keys))]
        for source_identity, keys in source_keys.items()
    }


def publish_continuity_runtime(
    replayed: PluginRuntimeResolution,
    *,
    inspections: tuple[PluginInspection, ...],
    authority: PluginResolutionAuthority,
    materializer: PackageMaterializer,
    lifecycle_error: _ContinuitySelectionFailure,
) -> PluginRuntimeResolution:
    published = PluginRuntimeResolution(packages=(), plugins=(), bindings=())
    try:
        if inspections:
            published = authority.publish_runtime(
                inspections,
                binding_store=materializer,
            )
        packages = (*replayed.packages, *published.packages)
        bindings = {
            item.plugin_id: item for item in (*replayed.bindings, *published.bindings)
        }
        plugins = {
            item.manifest.name: item for item in (*replayed.plugins, *published.plugins)
        }
        if len(packages) != len(bindings) or len(packages) != len(plugins):
            raise lifecycle_error(
                "plugin_identity_ambiguous",
                retryable=False,
            )
        ordered = tuple(sorted(packages, key=lambda item: item.manifest.name))
        return PluginRuntimeResolution(
            packages=ordered,
            plugins=tuple(plugins[item.manifest.name] for item in ordered),
            bindings=tuple(bindings[item.manifest.name] for item in ordered),
        )
    except BaseException:
        replayed.close()
        published.close()
        raise


def reconcile_enabled_continuity_instances(
    runtime: PluginRuntimeResolution,
    lifecycle: _InstalledContinuityLifecycle,
    *,
    activation_id_prefix: str,
    direct_host_reference: str,
    lifecycle_error: _ContinuitySelectionFailure,
    legacy_disabled_plugin_ids: frozenset[str],
) -> tuple[PluginInstanceRevisionRef, ...]:
    desired_state = lifecycle.desired
    instances = lifecycle.instances
    refs: list[PluginInstanceRevisionRef] = []
    bindings = {item.plugin_id: item for item in runtime.bindings}
    for package in sorted(runtime.packages, key=lambda item: item.manifest.name):
        plugin_id = package.manifest.name
        binding = bindings[plugin_id]
        key = lifecycle.installation_key(plugin_id)
        package_revision = PluginPackageRevisionRefV1.from_published_package(
            package, source_identity=binding.source_identity
        )
        snapshot = desired_state.snapshot()
        state = snapshot.installation(key)
        unseen = not any(
            item.installation_key == key for item in snapshot.installations
        )
        legacy_disabled = plugin_id in legacy_disabled_plugin_ids
        manifest_default = package.manifest.enabled
        if (
            unseen
            or lifecycle.enablement_migrations.journal.snapshot(key) is None
        ):
            _migrate_managed_plugin_enablement(
                lifecycle, key, package_revision,
                legacy_disabled=legacy_disabled,
                manifest_enabled_default=manifest_default,
            )
            state = desired_state.snapshot().installation(key)
        if state.selection.desired_state == "absent":
            continue
        current_package = state.selection.package_revision
        if current_package != package_revision:
            raise lifecycle_error(
                "plugin_revision_not_selected",
                retryable=False,
            )
        if state.selection.desired_state != "installed_enabled":
            continue
        ref = state.selection.instance_revision_ref
        if ref is None:
            raise lifecycle_error(
                "plugin_not_enabled"
            )
        instance = instances.snapshot().instance(ref)
        if instance is None:
            activation_id = (
                f"{activation_id_prefix}:{ref.instance_id}:{ref.revision}"
            )
            instance = instances.activate_current(
                key,
                operation_id=activation_id,
                idempotency_key=activation_id,
                direct_host_reference=direct_host_reference,
            )
        if instance.state != "ACTIVE" or instance.instance_revision_ref != ref:
            raise lifecycle_error(
                "plugin_instance_not_active"
            )
        refs.append(ref)
    return tuple(sorted(refs, key=lambda item: (item.plugin_id, item.instance_id)))


def retain_enabled_continuity_runtime(
    runtime: PluginRuntimeResolution,
    *,
    enabled_plugin_ids: frozenset[str],
) -> PluginRuntimeResolution:
    for package in runtime.packages:
        if package.manifest.name not in enabled_plugin_ids:
            package.revision_handle.close()
    return PluginRuntimeResolution(
        packages=tuple(
            item
            for item in runtime.packages
            if item.manifest.name in enabled_plugin_ids
        ),
        plugins=tuple(
            item for item in runtime.plugins if item.manifest.name in enabled_plugin_ids
        ),
        bindings=tuple(
            item for item in runtime.bindings if item.plugin_id in enabled_plugin_ids
        ),
    )
