"""Lifecycle binding for the established Coding Plugin store and Session lease."""

from __future__ import annotations

from collections.abc import Callable as Callable  # Cleanup constructor annotation.
from collections.abc import Mapping
from dataclasses import dataclass, field
from functools import partial
from typing import cast

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    _lifecycle_error,
    resolve_coding_plugin_lifecycle_state_layout,
    resolve_ephemeral_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.plugin_management import (
    PluginInstallationKeyV1,
    PluginManagementApplicationPorts,
    PluginPackageRevisionRefV1,
    PluginSourceProjectionSourcePort,
)
from loushang.harness.plugin_management.assembly import _LegacyPluginManagementPolicy
from loushang.harness.plugin_management.security_acceptance import (
    PluginInstanceSecurityRetirementJournal,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)
from loushang.harness.resources.plugins.authority import PluginRuntimeResolution
from loushang.harness.sdk_surface import _restore_identity

from ._coding_owner_generations import (
    _MANAGEMENT_STARTUP,
    _MEMBERSHIP_POLICY,
    _SETTLED_HOST_POLICY,
    CodingOwnerGenerationEvidenceEventV1,
    CodingOwnerGenerationEvidenceLedger,
    CodingOwnerGenerationFamilyEvidence,
    _ProcessSessionOwnerLease,
)
from ._composition_cleanup import _PreparationFailureCleanup
from ._membership import _PluginSessionLifecycle
from ._session_lease import _PluginManagementChangeFields, _PluginSessionLease

_PRODUCT_POLICY_REVISION = "coding-plugin-lifecycle-v1"
_DEFAULT_APPROVAL_REFERENCE = "coding-first-party-default"

_LAYOUT_REQUIRED = "Coding Plugin lifecycle layout is required"


@dataclass(slots=True)
class CodingPluginLifecycle(
    _PluginSessionLifecycle[
        CodingPluginLifecycleStateLayout,
        CodingOwnerGenerationEvidenceEventV1,
        CodingOwnerGenerationFamilyEvidence,
        _ProcessSessionOwnerLease,
    ],
):
    """Installed common Harness authorities bound to Coding Product policy."""

    layout: CodingPluginLifecycleStateLayout
    owner_evidence: CodingOwnerGenerationEvidenceLedger = field(repr=False)

    _open_owner_evidence = staticmethod(
        lambda layout: CodingOwnerGenerationEvidenceLedger(layout.owner_generation_evidence)
    )

    _legacy_management_policy = _LegacyPluginManagementPolicy(
        product_id="coding",
        product_label="Coding",
        actor_id="product:coding",
        policy_revision=_PRODUCT_POLICY_REVISION,
        approval_reference=_DEFAULT_APPROVAL_REFERENCE,
        operation_id_prefix="coding-default:",
        error_code_prefix="coding_plugin",
        make_error=_lifecycle_error,
    )

    _owner_lease_type = _ProcessSessionOwnerLease
    _membership_policy = _MEMBERSHIP_POLICY
    _settled_host_policy = _SETTLED_HOST_POLICY

    def acquire_session(
        self,
        key: PluginInstallationKeyV1,
        *,
        session_id: str,
        lease_attempt_id: str,
        owner_contributions: tuple[tuple[str, tuple[str, ...]], ...],
        session_owner_id: str | None = None,
    ) -> CodingPluginSessionLease:
        return self._open_session_membership(
            key,
            session_id=session_id,
            lease_attempt_id=lease_attempt_id,
            owner_contributions=owner_contributions,
            session_owner_id=session_owner_id,
            build_lease=CodingPluginSessionLease,
        )


@dataclass(slots=True)
class CodingPluginSessionLease(
    _PluginSessionLease[
        CodingPluginLifecycleStateLayout,
        CodingOwnerGenerationEvidenceEventV1,
        CodingOwnerGenerationFamilyEvidence,
        _ProcessSessionOwnerLease,
    ]
):
    """One exact Plugin Instance family pinned by a Coding Session."""

    lifecycle: CodingPluginLifecycle = field(repr=False)
    _session_owner_lease: _ProcessSessionOwnerLease = field(repr=False)

    _membership_policy = CodingPluginLifecycle._membership_policy

    def evaluate_management_change(self) -> CodingPluginManagementChange:
        return self._project_management_change(CodingPluginManagementChange)


@compatibility_record
class CodingPluginManagementChange(_PluginManagementChangeFields):
    pass


def build_coding_plugin_lifecycle(
    layout: CodingPluginLifecycleStateLayout,
    *,
    startup_id: str | None = None,
    security_acceptances: PluginInstanceSecurityRetirementJournal | None = None,
) -> CodingPluginLifecycle:
    if not isinstance(layout, CodingPluginLifecycleStateLayout):
        raise TypeError(_LAYOUT_REQUIRED)
    return cast(
        CodingPluginLifecycle,
        _MANAGEMENT_STARTUP.assemble(
            layout, startup_id=startup_id, security_acceptances=security_acceptances,
            build_lifecycle=CodingPluginLifecycle._from_startup,
        ),
    )


def bind_coding_managed_plugin_startup(
    *, read_materializer_type, prepare_primary, primary_error, compile_capability,
    make_deferred_request, independent_providers=frozenset(),
):
    """Use the original Session startup lease and Coding's installed layout."""
    from loushang.harness.session.bootstrap_construction import (
        prepare_managed_plugin_startup,
    )

    return partial(
        prepare_managed_plugin_startup,
        resolve_persistent_layout=resolve_coding_plugin_lifecycle_state_layout,
        resolve_ephemeral_layout=resolve_ephemeral_coding_plugin_lifecycle_state_layout,
        build_lifecycle=build_coding_plugin_lifecycle,
        read_materializer_type=read_materializer_type,
        ephemeral_prefix="loushang-coding-plugin-",
        primary_plugin_id="coding.base",
        independent_providers=independent_providers,
        prepare_primary=prepare_primary,
        session_owner_attribute="_loushang_coding_plugin_owner_id",
        invalid_session_owner="Coding SessionManager Plugin owner id is invalid",
        authority_mismatch=partial(
            primary_error,
            "Durable Coding base package storage must use the canonical workspace authority",
            code="coding_base_package_authority_mismatch",
        ),
        read_failure_code=lambda error: error.code if isinstance(error, primary_error) else None,
        failure_check="coding_base_exact_replay",
        compile_capability=compile_capability,
        make_deferred_request=make_deferred_request,
    )


def build_coding_plugin_management_application(
    layout: CodingPluginLifecycleStateLayout,
    *,
    source: PluginSourceProjectionSourcePort | None = None,
    read_only: bool = False,
) -> PluginManagementApplicationPorts:
    """Bind management ports with pre-fence startup admission on write routes."""

    if not isinstance(layout, CodingPluginLifecycleStateLayout):
        raise TypeError(_LAYOUT_REQUIRED)
    return cast(
        PluginManagementApplicationPorts,
        _MANAGEMENT_STARTUP.assemble(layout, read_only=bool(read_only), source=source),
    )


def package_revision_ref(
    *,
    plugin_id: str,
    plugin_version: str | None,
    package_content_digest: str,
    dependency_lock_digest: str,
    package_source_identity: str,
) -> PluginPackageRevisionRefV1:
    return PluginPackageRevisionRefV1(
        plugin_id=plugin_id,
        plugin_version=plugin_version,
        package_content_digest=package_content_digest,
        dependency_lock_digest=dependency_lock_digest,
        package_source_identity=package_source_identity,
    )


@dataclass(slots=True)
class CodingCapabilityPluginCleanupCustodian(_PreparationFailureCleanup):
    """Retryable owner for a preparation that failed after acquiring evidence."""

    _cleanup_label = "Coding Capability"
    _failure_attribute = "_coding_capability_plugin_cleanup_custodian"

    runtime: PluginRuntimeResolution = field(repr=False)
    management_leases: Mapping[str, CodingPluginSessionLease] = field(repr=False)


def coding_capability_plugin_failure_custodian(
    error: BaseException,
) -> CodingCapabilityPluginCleanupCustodian | None:
    """Recover a retryable preparation cleanup owner from an exception chain."""

    return CodingCapabilityPluginCleanupCustodian.retained_on(error)


for _export in (
    CodingCapabilityPluginCleanupCustodian, coding_capability_plugin_failure_custodian,
):
    _restore_identity(_export, __name__, "loushang.coding._capability_plugin_composition", set())
