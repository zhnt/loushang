"""Plugin Session revision checks and cleanup using its original lease."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Generic, Literal, Protocol, TypeVar

from loushang.harness.diagnostics.types import DiagnosticDraft
from loushang.harness.plugin_management import (
    PluginDesiredSelectionV1,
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
)
from ._owner_lease import _SessionOwnerLease

LeaseT = TypeVar("LeaseT", bound=_SessionOwnerLease)


class _CloseState(Protocol):
    _closed: bool


class _ManagementChange(Protocol):
    @property
    def disposition(self) -> Literal["no_change", "restart_required"]: ...

    def diagnostic_details(self) -> dict[str, object]: ...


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


class _PluginSessionLease(Generic[RootsT, EventT, FamilyT, LeaseT]):
    __slots__ = ()
    lifecycle: _PluginSessionLifecycle[RootsT, EventT, FamilyT, LeaseT]
    family: PluginInstanceLeaseFamilyV1
    installation_key: PluginInstallationKeyV1
    package_revision: PluginPackageRevisionRefV1
    instance_revision_ref: PluginInstanceRevisionRef
    _session_owner_lease: LeaseT
    _closed: bool
    _membership_policy: _MembershipPolicy

    def _read_management_change(
        self,
    ) -> tuple[int, PluginDesiredSelectionV1, Literal["no_change", "restart_required"], str]:
        """Compare the pinned lease with one current Desired State snapshot."""
        snapshot = self.lifecycle.desired.snapshot()
        selection = snapshot.installation(self.installation_key).selection
        if (
            selection.desired_state == "installed_enabled"
            and selection.instance_revision_ref == self.instance_revision_ref
            and selection.package_revision == self.package_revision
        ):
            return snapshot.inventory_revision, selection, "no_change", "selected_revision_unchanged"
        return snapshot.inventory_revision, selection, "restart_required", {
            "absent": "plugin_removed",
            "installed_disabled": "plugin_disabled",
            "installed_enabled": "plugin_updated",
        }[selection.desired_state]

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
            else self._session_owner_lease._policy.normalize_identifier(
                runtime_claim_id, "Session runtime claim id"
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
        self.lifecycle.retire_session_owner_generations(self.family, receipts)

    def close(self) -> None:
        policy = self._membership_policy
        if self._closed:
            return
        evidence = self.lifecycle.owner_evidence.family(self.family.family_id)
        if evidence is not None and not evidence.retired:
            raise policy.make_error(
                f"{policy.product_label} Session owner generation cleanup remains pending",
                f"{policy.error_code_prefix}_owner_generation_cleanup_pending",
            )
        self.lifecycle.release_session_family_and_reconcile(self.family)
        self._session_owner_lease.__exit__(None, None, None)
        state: _CloseState = self
        state._closed = True
