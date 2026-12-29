"""Bind management owners under the Product startup scope."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from pathlib import Path
from typing import (
    Protocol,
    TypedDict,
    TypeVar,
)

from loushang.harness.journal import JournalLoadPolicy
from loushang.harness.plugin_management._instance.runtime import (
    PluginInstanceRuntimeLedger,
)
from loushang.harness.plugin_management._instance.security import (
    PluginInstanceSecurityRetirementJournal,
)
from loushang.harness.plugin_management.boundary.application import (
    PluginManagementApplicationPorts,
    PluginManagementCommandApplication,
    PluginSourceProjectionSourcePort,
)
from loushang.harness.plugin_management.boundary.projection import (
    PluginManagementReadModelProjector,
)
from loushang.harness.plugin_management.execution.migration import (
    PLUGIN_ENABLEMENT_MIGRATION_EPOCH,
    PluginEnablementMigrationCoordinator,
    PluginEnablementMigrationJournal,
)
from loushang.harness.plugin_management.execution.service import PluginManagementService
from loushang.harness.plugin_management.gc.reservation import (
    PluginPackageGcReservationJournal,
)
from loushang.harness.plugin_management.packages.lifecycle import (
    PluginPackageLifecycleLedger,
)
from loushang.harness.plugin_management.state.ledger import (
    PluginDesiredStateLedger,
)
from loushang.harness.plugin_management.state.retirement import (
    PluginRetirementIntentLedger,
)
from loushang.harness.plugin_management.state.retirement_sets import (
    PluginRetirementSetLedger,
)
from loushang.harness.sdk_surface import _restore_module_identities


@dataclass(frozen=True, slots=True)
class PluginDesiredStateBindings:
    gc_reservations: PluginPackageGcReservationJournal
    desired: PluginDesiredStateLedger


def bind_plugin_desired_state(
    gc_path: str | Path,
    desired_state_path: str | Path,
    *,
    load_policy: JournalLoadPolicy | None,
) -> PluginDesiredStateBindings:
    """Bind Desired state to the GC gate that protects its references."""

    gate = PluginPackageGcReservationJournal(gc_path, load_policy=load_policy)
    desired = PluginDesiredStateLedger(
        desired_state_path, gc_gate=gate, load_policy=load_policy
    )
    return PluginDesiredStateBindings(gate, desired)


class _LegacyManagementLayout(Protocol):
    @property
    def package_gc_reservations(self) -> Path: ...
    @property
    def desired_state(self) -> Path: ...
    @property
    def management_operations(self) -> Path: ...
    @property
    def retirement_intents(self) -> Path: ...
    @property
    def retirement_sets(self) -> Path: ...
    @property
    def enablement_migration(self) -> Path: ...
    @property
    def instance_runtime(self) -> Path: ...
    @property
    def package_lifecycle(self) -> Path: ...


class LegacyPluginLifecycleBindings(TypedDict):
    desired: PluginDesiredStateLedger
    management: PluginManagementService
    enablement_migrations: PluginEnablementMigrationCoordinator
    instances: PluginInstanceRuntimeLedger
    retirement_sets: PluginRetirementSetLedger
    packages: PluginPackageLifecycleLedger
    _gc_reservations: PluginPackageGcReservationJournal
    security: PluginInstanceSecurityRetirementJournal
    _owns_process_startup_lease: bool


_LifecycleT = TypeVar("_LifecycleT")


def assemble_legacy_plugin_management(
    layout: _LegacyManagementLayout,
    *,
    startup_id: str,
    startup: Callable[[bool, bool, bool], AbstractContextManager[bool]],
    runtime_version: Callable[[], str],
    read_only: bool,
    source: PluginSourceProjectionSourcePort | None,
    security_acceptances: PluginInstanceSecurityRetirementJournal | None,
    build_lifecycle: Callable[[LegacyPluginLifecycleBindings], _LifecycleT] | None,
    finish_ports: Callable[[PluginManagementApplicationPorts], _LifecycleT] | None = None,
) -> PluginManagementApplicationPorts | _LifecycleT:
    """Assemble and reconcile the legacy ledgers under the existing startup scope."""

    with startup(read_only, build_lifecycle is not None, finish_ports is not None) as owns_startup:
        gc_path = layout.package_gc_reservations
        desired_path = layout.desired_state
        operations_path = layout.management_operations
        intents_path = layout.retirement_intents
        sets_path = layout.retirement_sets
        migration_path = layout.enablement_migration
        load_policy = (
            JournalLoadPolicy(partial_tail="raise", create_lock=False)
            if read_only
            else None
        )
        desired_binding = bind_plugin_desired_state(
            gc_path, desired_path, load_policy=load_policy
        )
        gate, desired = desired_binding.gc_reservations, desired_binding.desired
        intents = PluginRetirementIntentLedger(intents_path, load_policy=load_policy)
        retirement_sets = PluginRetirementSetLedger(
            sets_path, retirement_intents=intents, load_policy=load_policy
        )
        instance_path = layout.instance_runtime
        package_path = layout.package_lifecycle
        security = security_acceptances or (
            PluginInstanceSecurityRetirementJournal.for_instance_runtime(
                instance_path, load_policy=load_policy
            )
        )
        instances = PluginInstanceRuntimeLedger(
            instance_path,
            management_operation_journal_path=operations_path,
            desired_state=desired,
            retirement_intents=intents,
            retirement_sets=retirement_sets,
            security_acceptances=security,
            gc_gate=gate,
            load_policy=load_policy,
        )
        management = PluginManagementService(
            advance_instances=None if read_only else instances._advance_management_append,
            desired_state=desired,
            operation_journal_path=operations_path,
            retirement_intents=intents,
            retirement_sets=retirement_sets,
            load_policy=load_policy,
        )
        migration_journal = PluginEnablementMigrationJournal(
            migration_path, load_policy=load_policy
        )
        migration_journal.assert_runtime_compatible(
            session_start=build_lifecycle is not None and not read_only,
            supported_migration_epoch=PLUGIN_ENABLEMENT_MIGRATION_EPOCH,
            runtime_version=runtime_version(),
        )
        if not read_only:
            management.recover(session_start=build_lifecycle is not None)
        migrations = None
        if build_lifecycle is not None:
            migration_runtime_version = runtime_version()
            migrations = PluginEnablementMigrationCoordinator(
                journal=migration_journal,
                desired_state=desired,
                commands=PluginManagementCommandApplication(management),
                runtime_version=migration_runtime_version,
            )

        packages = PluginPackageLifecycleLedger(
            package_path,
            startup_id=startup_id,
            desired_state=desired,
            instance_runtime=instances,
            retirement_sets=retirement_sets,
            gc_gate=gate,
            load_policy=load_policy,
        )
        if build_lifecycle is not None:
            assert migrations is not None
            return build_lifecycle(
                LegacyPluginLifecycleBindings(
                    desired=desired,
                    management=management,
                    enablement_migrations=migrations,
                    instances=instances,
                    retirement_sets=retirement_sets,
                    packages=packages,
                    _gc_reservations=gate,
                    security=security,
                    _owns_process_startup_lease=owns_startup,
                )
            )
        ports = PluginManagementApplicationPorts(
            commands=PluginManagementCommandApplication(management),
            queries=PluginManagementReadModelProjector(
                desired_state=desired,
                operations=management,
                migrations=migration_journal,
                source=source,
                instances=instances,
                packages=packages,
                retirement=retirement_sets,
            ),
        )
        return ports if finish_ports is None else finish_ports(ports)


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management.assembly"
)
