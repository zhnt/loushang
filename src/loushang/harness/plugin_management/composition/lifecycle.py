"""Legacy lifecycle policy, default enablement and direct-host retirement."""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import (
    ClassVar,
    Generic,
    Literal,
    Protocol,
    Self,
    TypeVar,
)

from loushang.harness.journal import journal_file_lock
from loushang.harness.plugin_management._instance.records import (
    PluginInstanceLeaseFamilyReleaseV1,
    PluginInstanceLeaseFamilyV1,
    PluginInstanceRetirementCompletionV1,
)
from loushang.harness.plugin_management._instance.runtime import (
    PluginInstanceRuntimeLedger,
)
from loushang.harness.plugin_management._instance.security import (
    PluginInstanceSecurityRetirementJournal,
)
from loushang.harness.plugin_management.execution.migration import (
    PluginEnablementMigrationCoordinator,
    PluginEnablementMigrationRequestV1,
    PluginEnablementMigrationSnapshotV1,
)
from loushang.harness.plugin_management.execution.service import PluginManagementService
from loushang.harness.plugin_management.gc.reservation import (
    PluginPackageGcReservationJournal,
)
from loushang.harness.plugin_management.model.operations import (
    PluginManagementCommandV1,
)
from loushang.harness.plugin_management.model.records import (
    PluginDesiredStateMutationV1,
    PluginInstallationKeyV1,
    PluginPackageRevisionRefV1,
)
from loushang.harness.plugin_management.packages.lifecycle import (
    PluginPackageLifecycleLedger,
)
from loushang.harness.plugin_management.packages.records import PluginCleanupAttemptV1
from loushang.harness.plugin_management.state.ledger import (
    PluginDesiredStateLedger,
)
from loushang.harness.plugin_management.state.retirement import (
    PluginRetirementIntentV1,
)
from loushang.harness.plugin_management.state.retirement_sets import (
    PluginRetirementSetLedger,
)
from loushang.harness.sdk_surface import _restore_module_identities

from .binding import LegacyPluginLifecycleBindings


@dataclass(frozen=True, slots=True)
class _SettledHostRetirementPolicy:
    """Product assertion that this direct-host route requires no further shutdown."""

    cleanup_kind: str
    handoff_namespace: str
    cleanup_reference_namespace: str
    attempt_namespace: str
    success_result_code: str
    outcome_namespace: str
    completion_namespace: str
    completion_reference_namespace: str
    family_release: Callable[
        [PluginInstanceLeaseFamilyV1], PluginInstanceLeaseFamilyReleaseV1
    ]


def _complete_settled_host_retirement(
    intent: PluginRetirementIntentV1,
    *,
    retirement_sets: PluginRetirementSetLedger,
    instances: PluginInstanceRuntimeLedger,
    packages: PluginPackageLifecycleLedger,
    scope_id: str,
    policy: _SettledHostRetirementPolicy,
) -> None:
    retirement_set = retirement_sets.snapshot().retirement_set(intent.retirement_id)
    if retirement_set is None or retirement_set.state != "succeeded":
        return
    instance = instances.instance_snapshot(intent.instance_revision_ref)
    if instance is None or instance.state == "RETIRED":
        return
    direct_family = instance.activation.direct_host_family
    open_family_ids = set(instance.open_family_ids)
    if open_family_ids not in ({direct_family.family_id}, set()):
        return
    identity = intent.retirement_id
    # The cleanup handoff is write-ahead: after it appends the durable task
    # it releases the direct-host family.  Therefore an empty family set is
    # a valid interrupted state, and replaying the same operation must
    # resume the task rather than wait forever for a family already handed
    # off.
    task = packages.handoff_cleanup_and_release(
        direct_family.family_id,
        retirement_target_id=None,
        cleanup_kind=policy.cleanup_kind,
        operation_id=f"{policy.handoff_namespace}:{identity}",
        idempotency_key=f"{policy.handoff_namespace}:{identity}",
        cleanup_reference=f"{policy.cleanup_reference_namespace}:{scope_id}",
        family_release=policy.family_release(direct_family),
    )
    packages.record_cleanup_attempt(
        PluginCleanupAttemptV1(
            cleanup_id=task.cleanup_id,
            operation_id=f"{policy.attempt_namespace}:{identity}",
            idempotency_key=f"{policy.attempt_namespace}:{identity}",
            attempt=1,
            disposition="succeeded",
            result_code=policy.success_result_code,
            retry_not_before_epoch_ms=None,
            outcome_reference=f"{policy.outcome_namespace}:{scope_id}",
        )
    )
    instances.complete_retirement(
        PluginInstanceRetirementCompletionV1.create(
            completion_kind="graceful",
            coordination_id=intent.retirement_id,
            installation_key=instance.installation_key,
            instance_revision_ref=instance.instance_revision_ref,
            operation_id=f"{policy.completion_namespace}:{identity}",
            idempotency_key=f"{policy.completion_namespace}:{identity}",
            completion_reference=f"{policy.completion_reference_namespace}:{scope_id}",
        )
    )


@dataclass(frozen=True, slots=True)
class _LegacyPluginManagementPolicy:
    product_id: str
    product_label: str
    actor_id: str
    policy_revision: str
    approval_reference: str
    operation_id_prefix: str
    error_code_prefix: str
    make_error: Callable[[str, str], Exception]


class _LegacyPluginLifecycleScope(Protocol):
    @property
    def scope_id(self) -> str: ...
    @property
    def coordination_lock(self) -> Path: ...


_LegacyLifecycleLayoutT = TypeVar("_LegacyLifecycleLayoutT", bound=_LegacyPluginLifecycleScope)
_LegacyOwnerEvidenceT = TypeVar("_LegacyOwnerEvidenceT")


@dataclass(slots=True, repr=False, eq=False)
class _LegacyPluginManagementLifecycle(Generic[_LegacyLifecycleLayoutT, _LegacyOwnerEvidenceT]):
    """Retain the original management ledgers and their startup ownership."""

    layout: _LegacyLifecycleLayoutT
    startup_id: str
    desired: PluginDesiredStateLedger = field(repr=False)
    management: PluginManagementService = field(repr=False)
    enablement_migrations: PluginEnablementMigrationCoordinator = field(repr=False)
    instances: PluginInstanceRuntimeLedger = field(repr=False)
    retirement_sets: PluginRetirementSetLedger = field(repr=False)
    packages: PluginPackageLifecycleLedger = field(repr=False)
    _gc_reservations: PluginPackageGcReservationJournal = field(repr=False)
    security: PluginInstanceSecurityRetirementJournal = field(repr=False)
    owner_evidence: _LegacyOwnerEvidenceT = field(repr=False)
    _owns_process_startup_lease: bool = field(repr=False)
    _owns_retirement_coordination: bool = field(init=False, default=False, repr=False)
    _legacy_management_policy: ClassVar[_LegacyPluginManagementPolicy]

    @staticmethod
    def _open_owner_evidence(layout: _LegacyLifecycleLayoutT) -> _LegacyOwnerEvidenceT:
        raise NotImplementedError

    @classmethod
    def _from_startup(
        cls, layout: _LegacyLifecycleLayoutT, startup_id: str, bindings: LegacyPluginLifecycleBindings,
    ) -> Self:
        """Construct the state from the ledgers assembled under the existing lease."""
        return cls(
            layout=layout, startup_id=startup_id,
            owner_evidence=cls._open_owner_evidence(layout), **bindings,
        )

    def _matches_workspace_installation(self, key: PluginInstallationKeyV1) -> bool:
        return (
            key.product_id == self._legacy_management_policy.product_id
            and key.installation_scope == "workspace"
            and key.scope_id == self.layout.scope_id
        )

    def prepare_gc_writer_epoch(self) -> None:
        coordination_lock = self.layout.coordination_lock
        packages, reservations = self.packages, self._gc_reservations
        desired, instances = self.desired, self.instances
        with journal_file_lock(coordination_lock, "exclusive"):
            if (
                not packages.gc_reservation_graph_bound_to(reservations)
                or reservations.snapshot().active
            ):
                policy = self._legacy_management_policy
                raise policy.make_error(
                    f"{policy.product_label} Plugin GC writer graph is not quiescent and bound",
                    f"{policy.error_code_prefix}_gc_writer_epoch_unavailable",
                )
            packages.gc_candidates()
            desired.seal_gc_writer_epoch()
            instances.seal_gc_writer_epoch()
            packages.seal_gc_writer_epoch()

    def gc_writer_epoch_ready(self) -> bool:
        packages, reservations = self.packages, self._gc_reservations
        desired, instances = self.desired, self.instances
        return (
            packages.gc_reservation_graph_bound_to(reservations)
            and desired.gc_writer_epoch_sealed()
            and instances.gc_writer_epoch_sealed()
            and packages.gc_writer_epoch_sealed()
        )

    def migrate_legacy_enablement(
        self,
        key: PluginInstallationKeyV1,
        package_revision: PluginPackageRevisionRefV1 | None,
        *,
        legacy_disabled: bool,
        manifest_enabled_default: bool,
        legacy_input_fingerprint: str,
    ) -> PluginEnablementMigrationSnapshotV1:
        """Import an immutable legacy snapshot once through canonical commands."""
        policy = self._legacy_management_policy
        if not self._matches_workspace_installation(key):
            raise policy.make_error(
                f"Enablement migration Installation is outside this {policy.product_label} scope",
                f"{policy.error_code_prefix}_enablement_migration_scope_mismatch",
            )
        return self.enablement_migrations.migrate(
            PluginEnablementMigrationRequestV1(
                installation_key=key,
                package_revision=package_revision,
                legacy_disabled=legacy_disabled,
                manifest_enabled_default=manifest_enabled_default,
                legacy_input_fingerprint=legacy_input_fingerprint,
            )
        )

    def bootstrap_first_party_default(
        self,
        key: PluginInstallationKeyV1,
        package_revision: PluginPackageRevisionRefV1,
    ) -> None:
        """Install+enable only a truly unseen first-party Installation.

        An absent record retained after remove is deliberately *seen* and is
        therefore never resurrected by Product composition.
        """

        policy = self._legacy_management_policy
        if not isinstance(key, PluginInstallationKeyV1) or not self._matches_workspace_installation(key):
            raise policy.make_error(
                f"First-party default Installation is outside this {policy.product_label} scope",
                f"{policy.error_code_prefix}_default_bootstrap_scope_mismatch",
            )
        if (
            not isinstance(package_revision, PluginPackageRevisionRefV1)
            or package_revision.plugin_id != key.plugin_id
        ):
            raise policy.make_error(
                "First-party default Package Revision changed Plugin identity",
                f"{policy.error_code_prefix}_default_bootstrap_revision_mismatch",
            )
        # The two management commands are individually durable.  This loop is
        # the Product transaction coordinator: it resumes only its own exact
        # default install, stops at any operator-authored state, and retries a
        # CAS race with a fresh operation identity.
        for _attempt in range(32):
            snapshot = self.desired.snapshot()
            state = snapshot.installation(key)
            seen = any(item.installation_key == key for item in snapshot.installations)
            if not seen:
                error = self._submit_default(
                    key,
                    action="install",
                    desired_state="installed_disabled",
                    package_revision=package_revision,
                    expected_inventory_revision=snapshot.inventory_revision,
                )
                if error == "plugin_inventory_revision_conflict":
                    continue
                if error is not None:
                    raise policy.make_error(
                        "First-party Plugin bootstrap install failed",
                        error,
                    )
                continue
            if state.selection.desired_state == "installed_enabled":
                return
            if not self._is_own_default_install(
                key,
                package_revision=package_revision,
            ):
                return
            error = self._submit_default(
                key,
                action="enable",
                desired_state="installed_enabled",
                package_revision=None,
                expected_inventory_revision=snapshot.inventory_revision,
            )
            if error == "plugin_inventory_revision_conflict":
                continue
            if error is not None:
                raise policy.make_error(
                    "First-party Plugin bootstrap enable failed",
                    error,
                )
            return
        raise policy.make_error(
            "First-party Plugin bootstrap could not linearize",
            f"{policy.error_code_prefix}_default_bootstrap_busy",
        )

    def _is_own_default_install(
        self,
        key: PluginInstallationKeyV1,
        *,
        package_revision: PluginPackageRevisionRefV1,
    ) -> bool:
        policy = self._legacy_management_policy
        matching = tuple(
            transition
            for transition in self.desired.transitions()
            if transition.mutation.installation_key == key
        )
        if not matching:
            return False
        mutation = matching[-1].mutation
        return (
            isinstance(mutation, PluginDesiredStateMutationV1)
            and mutation.desired_state == "installed_disabled"
            and mutation.package_revision == package_revision
            and mutation.actor_id == policy.actor_id
            and mutation.policy_revision == policy.policy_revision
            and mutation.approval_reference == policy.approval_reference
        )

    def _submit_default(
        self,
        key: PluginInstallationKeyV1,
        *,
        action: Literal["install", "enable"],
        desired_state: Literal["installed_disabled", "installed_enabled"],
        package_revision: PluginPackageRevisionRefV1 | None,
        expected_inventory_revision: int,
    ) -> str | None:
        policy = self._legacy_management_policy
        identity = hashlib.sha256(
            repr((key, action, package_revision, expected_inventory_revision)).encode(
                "utf-8"
            )
        ).hexdigest()
        event = self.management.submit(
            PluginManagementCommandV1(
                action=action,
                mutation=PluginDesiredStateMutationV1(
                    operation_id=f"{policy.operation_id_prefix}{identity}",
                    idempotency_key=f"{policy.operation_id_prefix}{identity}",
                    expected_inventory_revision=expected_inventory_revision,
                    installation_key=key,
                    desired_state=desired_state,
                    package_revision=package_revision,
                    actor_id=policy.actor_id,
                    policy_revision=policy.policy_revision,
                    approval_reference=policy.approval_reference,
                ),
            )
        )
        result = getattr(event, "result", None)
        if result is None:
            return f"{policy.error_code_prefix}_default_management_failed"
        if result.disposition != "succeeded":
            return (
                result.error_code
                or f"{policy.error_code_prefix}_default_management_failed"
            )
        return None


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management.assembly"
)
