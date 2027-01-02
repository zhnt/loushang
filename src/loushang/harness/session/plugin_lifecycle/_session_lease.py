"""Plugin Session revision checks and cleanup using its original lease."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, ClassVar, Generic, Literal, Protocol, TypeVar, cast

from loushang.harness.diagnostics.types import (
    DiagnosticDraft,
    DiagnosticLevel,
    DiagnosticSource,
)
from loushang.harness.plugin_management import (
    PluginInstallationKeyV1,
    PluginInstanceLeaseFamilyV1,
    PluginPackageRevisionRefV1,
)
from loushang.harness.resources.plugins import PluginInstanceRevisionRef
from loushang.harness.runtime.registration import OwnerGenerationRetirementReceipt

from ._membership import (
    EventT,
    FamilyT,
    RootsT,
    _MembershipPolicy,
    _PluginSessionLifecycle,
    normalize_owner_contributions,
)
from ._owner_evidence import _validate_receipts
from ._owner_lease import _require_session_identifier, _SessionOwnerLease
from ._publication import _ResourceEvidenceTarget

if TYPE_CHECKING:
    from loushang.harness.package_product._selected_plugin_revisions import (
        SelectionError,
        SelectionPhase,
    )
    from loushang.harness.package_product.product_local_wheel_runtime import (
        PackageProductSelectedPluginManifestV1,
    )


LeaseT = TypeVar("LeaseT", bound=_SessionOwnerLease)


class _ManagementChange(Protocol):
    @property
    def disposition(self) -> Literal["no_change", "restart_required"]: ...

    def diagnostic_details(self) -> dict[str, object]: ...


_ChangeT = TypeVar("_ChangeT", bound=_ManagementChange, covariant=True)


class _ManagementChangeReader(Protocol[_ChangeT]):
    def evaluate_management_change(self) -> _ChangeT: ...


def read_plugin_management_changes(
    leases: Mapping[str, _ManagementChangeReader[_ChangeT]],
) -> dict[str, _ChangeT]:
    """Read every pinned capability lease before selecting a restart diagnostic."""
    return {plugin_id: lease.evaluate_management_change() for plugin_id, lease in leases.items()}


def plugin_management_restart_diagnostic(
    *,
    capability_changes: Mapping[str, _ManagementChange],
    read_base_change: Callable[[], _ManagementChange | None] | None,
    base_plugin_id: str,
    capability_code: str,
    base_code: str,
) -> DiagnosticDraft | None:
    """Report the first changed pinned generation before resources are refreshed."""
    for plugin_id, change in capability_changes.items():
        if change.disposition == "restart_required":
            code = capability_code
            details = {"pluginId": plugin_id, **change.diagnostic_details()}
            break
    else:
        base_change = read_base_change() if read_base_change is not None else None
        if base_change is None or base_change.disposition != "restart_required":
            return None
        plugin_id = base_plugin_id
        code = base_code
        details = base_change.diagnostic_details()
    return DiagnosticDraft(
        code=code,
        message=(
            f"{plugin_id} management state changed; the active "
            "Session retains its pinned generation and must restart."
        ),
        details=details,
    )


class _ManagedCapabilitySelection(Protocol):
    def evaluate_management_changes(self) -> Mapping[str, _ManagementChange]: ...


class _ManagedBaseSelection(Protocol):
    def evaluate_management_change(self) -> _ManagementChange | None: ...


class _RuntimeClaimingBaseLease(_ResourceEvidenceTarget, Protocol):
    def claim_runtime(self, runtime_claim_id: str | None = None) -> None: ...


class _ManagedBaseRuntime(_ManagedBaseSelection, Protocol):
    @property
    def management_lease(self) -> _RuntimeClaimingBaseLease | None: ...

    def close(self) -> None: ...


class _RuntimeClaimingCapability(Protocol):
    def claim_runtime(self, runtime_claim_id: str) -> None: ...


def claim_prepared_session_owners(
    *,
    runtime_claim_id: str,
    capabilities: _RuntimeClaimingCapability | None,
    read_legacy_base: Callable[[], _ManagedBaseRuntime | None],
    has_deferred_capability: Callable[[], bool],
) -> None:
    """Claim eager capability owners before the retained base Session lease."""
    if capabilities is not None:
        capabilities.claim_runtime(runtime_claim_id)
    legacy_base = read_legacy_base()
    lease = legacy_base.management_lease if legacy_base is not None else None
    if lease is not None:
        lease.claim_runtime(
            runtime_claim_id if capabilities is not None or has_deferred_capability() else None
        )


class _RestartError(Protocol):
    def __call__(self, message: str, *, code: str) -> BaseException: ...


class _RecordRestartDiagnostic(Protocol):
    def __call__(self, draft: DiagnosticDraft, /, *, source: DiagnosticSource, level: DiagnosticLevel) -> None: ...


@dataclass(frozen=True, slots=True)
class SessionPluginRestartPolicy:
    """Report stale pinned Plugin selections at the existing Session preflight."""

    product_label: str
    code_prefix: str
    base_plugin_id: str
    deferred_label: str
    base_error: _RestartError
    capability_error: _RestartError

    def require_management_current(
        self,
        capabilities: _ManagedCapabilitySelection | None,
        base: _ManagedBaseSelection | None,
        *,
        record: _RecordRestartDiagnostic,
    ) -> None:
        capability_code = f"{self.code_prefix}_capability_management_restart_required"
        restart = plugin_management_restart_diagnostic(
            capability_changes=(
                capabilities.evaluate_management_changes()
                if capabilities is not None else {}
            ),
            read_base_change=base.evaluate_management_change if base is not None else None,
            base_plugin_id=self.base_plugin_id,
            capability_code=capability_code,
            base_code=f"{self.code_prefix}_base_management_restart_required",
        )
        if restart is None:
            return
        record(restart, source="session", level="error")
        if restart.code == capability_code:
            raise self.capability_error(
                f"Active {self.product_label} Session requires restart after Capability Plugin management change",
                code=restart.code,
            )
        raise self.base_error(
            f"Active {self.product_label} Session requires restart after {self.base_plugin_id} change",
            code=restart.code,
        )

    def selection_failure(
        self,
        phase: SelectionPhase,
        error: SelectionError,
        selected: PackageProductSelectedPluginManifestV1 | None,
        *,
        record: _RecordRestartDiagnostic,
    ) -> BaseException:
        label = self.product_label
        prefix = f"Active {label} Session requires restart after "
        if phase == "worker":
            return ValueError(f"{label} Worker selection changed before Session preparation")
        if phase == "desired":
            return self.capability_error(
                f"{prefix}Product Desired State change",
                code=f"{self.code_prefix}_product_desired_restart_required",
            )
        if phase == "base":
            code = f"{self.code_prefix}_base_product_restart_required"
            record(
                DiagnosticDraft(
                    code=code,
                    message=f"{self.base_plugin_id} Product selection changed; the active Session must restart.",
                    details={"causeCode": error.code},
                ),
                source="session",
                level="error",
            )
            return self.base_error(f"{prefix}Product selection change", code=code)

        code = f"{self.code_prefix}_capability_product_restart_required"
        if phase == "capability":
            assert selected is not None
            record(
                DiagnosticDraft(
                    code=code,
                    message=f"{selected.manifest.name} Product selection changed; the active Session must restart.",
                    details={"pluginId": selected.manifest.name, "causeCode": error.code},
                ),
                source="session",
                level="error",
            )
            changed = "Product Capability selection change"
        elif phase == "deferred":
            changed = f"deferred {self.deferred_label} Product selection change"
        else:
            changed = "Product selection change"
        return self.capability_error(prefix + changed, code=code)


@dataclass(frozen=True, init=False, repr=False, eq=False)
class _PluginManagementChangeFields:
    __slots__ = ()

    disposition: Literal["no_change", "restart_required"]
    reason: str
    inventory_revision: int
    desired_state: Literal["absent", "installed_disabled", "installed_enabled"]
    pinned_instance_revision_ref: PluginInstanceRevisionRef
    current_instance_revision_ref: PluginInstanceRevisionRef | None
    pinned_package_revision: PluginPackageRevisionRefV1
    current_package_revision: PluginPackageRevisionRefV1 | None

    def diagnostic_details(self) -> dict[str, object]:
        return {
            "currentInstanceRevisionRef": (
                self.current_instance_revision_ref.to_dict()
                if self.current_instance_revision_ref is not None else None
            ),
            "currentPackageRevision": (
                self.current_package_revision.to_dict()
                if self.current_package_revision is not None else None
            ),
            "desiredState": self.desired_state,
            "inventoryRevision": self.inventory_revision,
            "pinnedInstanceRevisionRef": self.pinned_instance_revision_ref.to_dict(),
            "pinnedPackageRevision": self.pinned_package_revision.to_dict(),
            "reason": self.reason,
            "restartRequired": self.disposition == "restart_required",
        }



_ManagementChangeT = TypeVar("_ManagementChangeT", bound=_PluginManagementChangeFields)


@dataclass(slots=True)
class _LocalRegistrations:
    """One graph's exact cleanup obligations, only alive with this process."""

    contributions: frozenset[str]
    receipts: tuple[OwnerGenerationRetirementReceipt, ...] = ()
    retired: bool = False

    def pending(self) -> bool:
        return bool(self.receipts) and not self.retired

    def prepare(self, receipts: tuple[OwnerGenerationRetirementReceipt, ...]) -> None:
        _validate_receipts(receipts, label="Session")
        if any(
            item not in self.contributions
            for receipt in receipts for item in receipt.contribution_ids
        ):
            raise RuntimeError("Unexpected local Session contribution")
        if self.retired or (self.receipts and self.receipts != receipts):
            raise RuntimeError("Conflicting local Session registration")
        self.receipts = receipts

    def require_prepared(
        self, receipts: tuple[OwnerGenerationRetirementReceipt, ...]
    ) -> None:
        if not self.receipts or self.receipts != receipts:
            raise RuntimeError("Local Session registration does not match preparation")


@dataclass(slots=True, repr=False, eq=False)
class _PluginSessionLease(Generic[RootsT, EventT, FamilyT, LeaseT]):
    lifecycle: _PluginSessionLifecycle[RootsT, EventT, FamilyT, LeaseT] = field(repr=False)
    installation_key: PluginInstallationKeyV1
    family: PluginInstanceLeaseFamilyV1
    package_revision: PluginPackageRevisionRefV1
    instance_revision_ref: PluginInstanceRevisionRef
    owner_contributions: tuple[tuple[str, tuple[str, ...]], ...]
    _session_owner_lease: LeaseT = field(repr=False)
    _closed: bool = field(default=False, init=False, repr=False)
    _local_registrations: _LocalRegistrations | None = field(
        default=None, init=False, repr=False, compare=False
    )
    _membership_policy: ClassVar[_MembershipPolicy]

    def _bind_local_registrations(
        self, owners: tuple[tuple[str, tuple[str, ...]], ...],
    ) -> None:
        # Only the trusted base compiler opts in, before handing out the lease.
        if self._closed or self.owner_contributions or self._local_registrations is not None:
            raise RuntimeError("Session owner scope already bound")
        self.owner_contributions = normalize_owner_contributions(
            owners, product_label=self._membership_policy.product_label
        )
        self._local_registrations = _LocalRegistrations(
            frozenset(item for _, ids in self.owner_contributions for item in ids)
        )

    def evaluate_management_change(self) -> _PluginManagementChangeFields:
        return self._project_management_change(_PluginManagementChangeFields)

    def _project_management_change(
        self, result_type: type[_ManagementChangeT],
    ) -> _ManagementChangeT:
        """Compare the lease with one current Desired State and project its evidence."""
        snapshot = self.lifecycle.desired.session_selection((self.installation_key,))
        selection = snapshot.installation(self.installation_key).selection
        unchanged = (
            selection.desired_state == "installed_enabled"
            and selection.instance_revision_ref == self.instance_revision_ref
            and selection.package_revision == self.package_revision
        )
        reason = "selected_revision_unchanged" if unchanged else {
            "absent": "plugin_removed",
            "installed_disabled": "plugin_disabled",
            "installed_enabled": "plugin_updated",
        }[selection.desired_state]
        return cast(Callable[..., _ManagementChangeT], result_type)(
            disposition="no_change" if unchanged else "restart_required",
            reason=reason,
            inventory_revision=snapshot.inventory_revision,
            desired_state=selection.desired_state,
            pinned_instance_revision_ref=self.instance_revision_ref,
            current_instance_revision_ref=selection.instance_revision_ref,
            pinned_package_revision=self.package_revision,
            current_package_revision=selection.package_revision,
        )

    def claim_runtime(self, runtime_claim_id: str | None = None) -> None:
        policy = self._membership_policy
        if self._closed:
            raise policy.make_error(
                f"Closed {policy.product_label} Session cannot claim a runtime",
                f"{policy.error_code_prefix}_session_lease_closed",
            )
        self._session_owner_lease.claim_runtime(
            self.family.family_id
            if runtime_claim_id is None
            else _require_session_identifier(
                runtime_claim_id, name="Session runtime claim id"
            )
        )

    def prepare_owner_generations(
        self,
        receipts: tuple[OwnerGenerationRetirementReceipt, ...],
    ) -> None:
        policy = self._membership_policy
        if self._closed:
            raise policy.make_error(
                f"Closed {policy.product_label} Session cannot prepare owner generations",
                f"{policy.error_code_prefix}_session_lease_closed",
            )
        if self._local_registrations is not None:
            with self.lifecycle.instances.session_publication(self.family):
                self._local_registrations.prepare(receipts)
            return
        self.lifecycle.prepare_session_owner_generations(self.family, receipts)

    def publish_owner_generations(
        self,
        receipts: tuple[OwnerGenerationRetirementReceipt, ...],
    ) -> None:
        policy = self._membership_policy
        if self._closed:
            raise policy.make_error(
                f"Closed {policy.product_label} Session cannot publish owner generations",
                f"{policy.error_code_prefix}_session_lease_closed",
            )
        if self._local_registrations is not None:
            with self.lifecycle.instances.session_publication(self.family):
                self._local_registrations.require_prepared(receipts)
                if self._local_registrations.retired:
                    raise RuntimeError("Local Session registration already retired")
            return
        self.lifecycle.publish_session_owner_generations(self.family, receipts)

    def retire_owner_generations(
        self,
        receipts: tuple[OwnerGenerationRetirementReceipt, ...],
    ) -> None:
        policy = self._membership_policy
        if self._closed:
            raise policy.make_error(
                f"Closed {policy.product_label} Session cannot retire owner generations",
                f"{policy.error_code_prefix}_session_lease_closed",
            )
        if self._local_registrations is not None:
            self._local_registrations.require_prepared(receipts)
            self._local_registrations.retired = True
            return
        self.lifecycle.retire_session_owner_generations(self.family, receipts)

    def close(self) -> None:
        if self._closed:
            return
        local = self._local_registrations
        self.lifecycle.release_session_family_and_reconcile(
            self.family, local_cleanup_pending=local.pending if local is not None else None,
            _fresh_owner_source=(
                self._session_owner_lease._fresh_owner_source if local is not None else None
            ),
        )
        self._session_owner_lease.__exit__(None, None, None)
        self._closed = True
