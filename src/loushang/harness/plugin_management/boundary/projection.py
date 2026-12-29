"""Read-only join over independently revisioned owner captures."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from loushang.harness.plugin_management._instance.runtime import (
    PluginInstanceRuntimeInventorySnapshotV1,
    PluginInstanceRuntimeSnapshotV1,
)
from loushang.harness.plugin_management.model.journal_codecs import (
    PluginManagementOperationEvent,
)
from loushang.harness.plugin_management.model.operations import (
    PluginManagementCommandV1,
)
from loushang.harness.plugin_management.model.records import (
    PluginInstallationKeyV1,
    PluginInstallationStateV1,
    PluginPackageRevisionRefV1,
)
from loushang.harness.plugin_management.model.updates import (
    PluginManagementUpdateCommandV2,
)
from loushang.harness.plugin_management.packages.lifecycle import (
    PluginPackageLifecycleSnapshotV1,
)
from loushang.harness.plugin_management.state.ledger import PluginDesiredStateSnapshotV1
from loushang.harness.plugin_management.state.retirement_sets import (
    PluginRetirementSetInventorySnapshotV1,
)
from loushang.harness.resources.plugins.selection import PluginInstanceRevisionRef
from loushang.harness.sdk_surface import _restore_module_identities

from .application import (
    PluginBackupRetentionProjectionSourcePort,
    PluginBackupRetentionRecordV1,
    PluginBackupRetentionSnapshotV1,
    PluginDesiredStateProjectionSourcePort,
    PluginInstanceProjectionSourcePort,
    PluginManagementCommandServicePort,
    PluginManagementConvergence,
    PluginManagementInstallationViewV1,
    PluginManagementInstanceSummaryV1,
    PluginManagementMigrationPhase,
    PluginManagementMigrationRecordV1,
    PluginManagementMigrationSnapshotV1,
    PluginManagementOperationSummaryV1,
    PluginManagementOwnerRevisionsV1,
    PluginManagementProjectionV1,
    PluginManagementQueryV1,
    PluginManagementSkewV1,
    PluginManagementSourceRecordV1,
    PluginManagementSourceSnapshotV1,
    PluginMigrationProjectionSourcePort,
    PluginPackageProjectionSourcePort,
    PluginRetirementProjectionSourcePort,
    PluginSourceProjectionSourcePort,
    _skew_sort_key,
)


@dataclass(frozen=True, slots=True)
class _CapturedOwners:
    desired: PluginDesiredStateSnapshotV1
    operations: tuple[PluginManagementOperationEvent, ...]
    migrations: PluginManagementMigrationSnapshotV1 | None
    source: PluginManagementSourceSnapshotV1 | None
    instances: PluginInstanceRuntimeInventorySnapshotV1 | None
    packages: PluginPackageLifecycleSnapshotV1 | None
    retirement: PluginRetirementSetInventorySnapshotV1 | None
    backup_retention: PluginBackupRetentionSnapshotV1 | None


class _OperationHistorySource(Protocol):
    def operations(self) -> tuple[PluginManagementOperationEvent, ...]: ...


class PluginManagementReadModelProjector:
    """Read-only join over independently revisioned lifecycle owners."""

    def __init__(
        self,
        *,
        desired_state: PluginDesiredStateProjectionSourcePort,
        operations: PluginManagementCommandServicePort,
        migrations: PluginMigrationProjectionSourcePort | None = None,
        source: PluginSourceProjectionSourcePort | None = None,
        instances: PluginInstanceProjectionSourcePort | None = None,
        packages: PluginPackageProjectionSourcePort | None = None,
        retirement: PluginRetirementProjectionSourcePort | None = None,
        backup_retention: PluginBackupRetentionProjectionSourcePort | None = None,
    ) -> None:
        self._desired_state = desired_state
        self._operations: _OperationHistorySource = operations
        self._migrations = migrations
        self._source = source
        self._instances = instances
        self._packages = packages
        self._retirement = retirement
        self._backup_retention = backup_retention

    def snapshot(
        self,
        query: PluginManagementQueryV1,
    ) -> PluginManagementProjectionV1:
        if not isinstance(query, PluginManagementQueryV1):
            raise TypeError("Plugin management query is required")
        captured = self._capture()
        desired_by_key = {
            state.installation_key: state
            for state in captured.desired.installations
            if query.matches(state.installation_key)
        }
        source_by_key = {
            record.installation_key: record
            for record in (() if captured.source is None else captured.source.records)
            if query.matches(record.installation_key)
        }
        operation_by_key = _operations_by_key(captured.operations, query=query)
        migration_by_key = {
            record.installation_key: record
            for record in (
                () if captured.migrations is None else captured.migrations.records
            )
            if query.matches(record.installation_key)
        }
        instance_by_key = _instances_by_key(captured.instances, query=query)
        backup_by_key = {
            record.installation_key: record
            for record in (
                ()
                if captured.backup_retention is None
                else captured.backup_retention.records
            )
            if query.matches(record.installation_key)
        }
        keys = tuple(
            sorted(
                set(desired_by_key)
                | set(source_by_key)
                | set(operation_by_key)
                | set(migration_by_key)
                | set(instance_by_key)
                | set(backup_by_key)
            )
        )
        skew = _projection_skew(
            query,
            desired_by_key=desired_by_key,
            instance_by_key=instance_by_key,
            instances_supported=captured.instances is not None,
            packages=captured.packages,
        )
        views = tuple(
            _project_installation(
                key,
                desired=desired_by_key.get(key),
                migration=migration_by_key.get(key),
                source=source_by_key.get(key),
                operations=operation_by_key.get(key, ()),
                instances=instance_by_key.get(key, ()),
                packages=captured.packages,
                retirement=captured.retirement,
                backup_retention=backup_by_key.get(key),
                source_supported=captured.source is not None,
                migration_supported=captured.migrations is not None,
                instances_supported=captured.instances is not None,
                packages_supported=captured.packages is not None,
                retirement_supported=captured.retirement is not None,
                backup_retention_supported=captured.backup_retention is not None,
            )
            for key in keys
        )
        unsupported = ["private_data", "worker_process"]
        for supported, dimension in (
            (captured.source is not None, "source"),
            (captured.migrations is not None, "enablement_migration"),
            (captured.instances is not None, "instances"),
            (captured.packages is not None, "packages"),
            (captured.retirement is not None, "retirement"),
            (captured.backup_retention is not None, "backup_retention"),
        ):
            if not supported:
                unsupported.append(dimension)
        return PluginManagementProjectionV1(
            correlation_id=query.correlation_id,
            owner_revisions=PluginManagementOwnerRevisionsV1(
                desired_state=captured.desired.inventory_revision,
                operations=max(
                    (event.journal_revision for event in captured.operations),
                    default=0,
                ),
                enablement_migration=(
                    None
                    if captured.migrations is None
                    else captured.migrations.journal_revision
                ),
                source=(
                    None if captured.source is None else captured.source.owner_revision
                ),
                instances=(
                    None
                    if captured.instances is None
                    else captured.instances.journal_revision
                ),
                packages=(
                    None
                    if captured.packages is None
                    else captured.packages.journal_revision
                ),
                retirement=(
                    None
                    if captured.retirement is None
                    else captured.retirement.journal_revision
                ),
                unsupported_dimensions=tuple(sorted(unsupported)),
                backup_retention=(
                    None
                    if captured.backup_retention is None
                    else captured.backup_retention.owner_revision
                ),
            ),
            installations=views,
            skew=skew,
        )

    def _capture(self) -> _CapturedOwners:
        return _CapturedOwners(
            desired=self._desired_state.snapshot(),
            operations=self._operations.operations(),
            migrations=(
                None
                if self._migrations is None
                else self._migrations.management_snapshot()
            ),
            source=None if self._source is None else self._source.snapshot(),
            instances=(None if self._instances is None else self._instances.snapshot()),
            packages=None if self._packages is None else self._packages.snapshot(),
            retirement=(
                None if self._retirement is None else self._retirement.snapshot()
            ),
            backup_retention=(
                None
                if self._backup_retention is None
                else self._backup_retention.snapshot()
            ),
        )


def _operations_by_key(
    operations: tuple[PluginManagementOperationEvent, ...],
    *,
    query: PluginManagementQueryV1,
) -> dict[PluginInstallationKeyV1, tuple[PluginManagementOperationEvent, ...]]:
    mutable: dict[PluginInstallationKeyV1, list[PluginManagementOperationEvent]] = {}
    for event in operations:
        key = _operation_installation_key(event)
        if query.matches(key):
            mutable.setdefault(key, []).append(event)
    return {
        key: tuple(sorted(events, key=lambda event: event.command.operation_id))
        for key, events in mutable.items()
    }


def _instances_by_key(
    snapshot: PluginInstanceRuntimeInventorySnapshotV1 | None,
    *,
    query: PluginManagementQueryV1,
) -> dict[
    PluginInstallationKeyV1,
    tuple[PluginInstanceRuntimeSnapshotV1, ...],
]:
    if snapshot is None:
        return {}
    mutable: dict[
        PluginInstallationKeyV1,
        list[PluginInstanceRuntimeSnapshotV1],
    ] = {}
    for instance in snapshot.instances:
        if query.matches(instance.installation_key):
            mutable.setdefault(instance.installation_key, []).append(instance)
    return {
        key: tuple(
            sorted(
                values,
                key=lambda item: (
                    item.instance_revision_ref.plugin_id,
                    item.instance_revision_ref.instance_id,
                    item.instance_revision_ref.revision,
                ),
            )
        )
        for key, values in mutable.items()
    }


def _project_installation(
    key: PluginInstallationKeyV1,
    *,
    desired: PluginInstallationStateV1 | None,
    migration: PluginManagementMigrationRecordV1 | None,
    source: PluginManagementSourceRecordV1 | None,
    operations: tuple[PluginManagementOperationEvent, ...],
    instances: tuple[PluginInstanceRuntimeSnapshotV1, ...],
    packages: PluginPackageLifecycleSnapshotV1 | None,
    retirement: PluginRetirementSetInventorySnapshotV1 | None,
    backup_retention: PluginBackupRetentionRecordV1 | None,
    source_supported: bool,
    migration_supported: bool,
    instances_supported: bool,
    packages_supported: bool,
    retirement_supported: bool,
    backup_retention_supported: bool,
) -> PluginManagementInstallationViewV1:
    selection = None if desired is None else desired.selection
    desired_state = "unknown" if selection is None else selection.desired_state
    selected_package = None if selection is None else selection.package_revision
    selected_instance = None if selection is None else selection.instance_revision_ref
    operation_summaries = tuple(_operation_summary(event) for event in operations)
    instance_summaries = tuple(
        PluginManagementInstanceSummaryV1(
            instance_revision_ref=item.instance_revision_ref,
            package_revision=item.package_revision,
            state=item.state,
            open_lease_count=item.open_lease_count,
        )
        for item in instances
    )
    instance_refs = {item.instance_revision_ref for item in instances}
    retirement_states = tuple(
        sorted(
            {
                item.state
                for item in (() if retirement is None else retirement.sets)
                if item.intent.source_transition.committed_state.installation_key == key
                and (
                    not instances_supported
                    or item.intent.instance_revision_ref in instance_refs
                )
            }
        )
    )
    relevant_packages = {item.package_revision for item in instances}
    if selected_package is not None:
        relevant_packages.add(selected_package)
    retention = tuple(
        item
        for item in (() if packages is None else packages.packages)
        if item.package_revision in relevant_packages
    )
    cleanup_debt = tuple(
        sorted(
            {
                cleanup_id
                for item in retention
                for cleanup_id in item.terminal_failure_cleanup_ids
            }
        )
    )
    unknown = []
    for supported, dimension in (
        (source_supported, "source"),
        (migration_supported, "enablement_migration"),
        (instances_supported, "instances"),
        (packages_supported, "packages"),
        (retirement_supported, "retirement"),
    ):
        if supported:
            continue
        unknown.append(dimension)
    if source_supported and source is None:
        unknown.append("source")
    if migration_supported and migration is None:
        unknown.append("enablement_migration")
    if backup_retention_supported and backup_retention is None:
        unknown.append("backup_retention")
    if backup_retention is not None and backup_retention.status == "unknown":
        unknown.append("backup_retention")
    if (
        instances_supported
        and selected_instance is not None
        and selected_instance not in instance_refs
    ):
        unknown.append("instances")
    if packages_supported and selected_package is not None and not retention:
        unknown.append("packages")
    if (
        packages is not None
        and selected_package is not None
        and not _package_observes_selection(packages, key, selected_package)
    ):
        unknown.append("packages")
    convergence = _convergence(
        desired_state=desired_state,
        enablement_migration_phase=(None if migration is None else migration.phase),
        instances_supported=instances_supported,
        source=source,
        selected_instance=selected_instance,
        instances=instance_summaries,
        cleanup_debt=cleanup_debt,
    )
    return PluginManagementInstallationViewV1(
        installation_key=key,
        source=source,
        desired_state=desired_state,
        enablement_migration_phase=(None if migration is None else migration.phase),
        selected_package_revision=selected_package,
        selected_instance_revision_ref=selected_instance,
        operations=operation_summaries,
        instances=instance_summaries,
        retirement_states=retirement_states,
        cleanup_debt_ids=cleanup_debt,
        convergence=convergence,
        unknown_dimensions=tuple(sorted(set(unknown))),
        backup_retention=backup_retention,
    )


def _operation_summary(
    event: PluginManagementOperationEvent,
) -> PluginManagementOperationSummaryV1:
    result = event.result
    return PluginManagementOperationSummaryV1(
        operation_id=event.command.operation_id,
        idempotency_key=event.command.idempotency_key,
        status=event.status,
        progress_code=event.progress_code,
        disposition=None if result is None else result.disposition,
        error_code=None if result is None else result.error_code,
        journal_revision=event.journal_revision,
        actor_id=(
            event.command.mutation.actor_id
            if isinstance(event.command, PluginManagementCommandV1)
            else event.command.actor_id
        ),
    )


def _convergence(
    *,
    desired_state: str,
    enablement_migration_phase: PluginManagementMigrationPhase | None,
    instances_supported: bool,
    source: PluginManagementSourceRecordV1 | None,
    selected_instance: PluginInstanceRevisionRef | None,
    instances: tuple[PluginManagementInstanceSummaryV1, ...],
    cleanup_debt: tuple[str, ...],
) -> PluginManagementConvergence:
    if enablement_migration_phase in {"accepted", "desired_committed"}:
        return "unknown"
    if cleanup_debt:
        return "cleanup_debt"
    if source is not None and source.availability == "unavailable":
        return "stale"
    if not instances_supported:
        return "unknown"
    states = {item.state for item in instances}
    if "REVOKING" in states:
        return "revoking"
    if "DRAINING" in states:
        return "draining"
    if desired_state == "installed_enabled":
        if any(
            item.instance_revision_ref == selected_instance and item.state == "ACTIVE"
            for item in instances
        ):
            return "active"
        return "inactive"
    if desired_state in {"installed_disabled", "absent"}:
        if any(item.state != "RETIRED" for item in instances):
            return "retirement_pending"
        return "inactive"
    return "unknown"


def _projection_skew(
    query: PluginManagementQueryV1,
    *,
    desired_by_key: dict[PluginInstallationKeyV1, PluginInstallationStateV1],
    instance_by_key: dict[
        PluginInstallationKeyV1,
        tuple[PluginInstanceRuntimeSnapshotV1, ...],
    ],
    instances_supported: bool,
    packages: PluginPackageLifecycleSnapshotV1 | None,
) -> tuple[PluginManagementSkewV1, ...]:
    skew: list[PluginManagementSkewV1] = []
    for key, desired in desired_by_key.items():
        selected_instance = desired.selection.instance_revision_ref
        observed_instances = {
            item.instance_revision_ref for item in instance_by_key.get(key, ())
        }
        if (
            instances_supported
            and selected_instance is not None
            and selected_instance not in observed_instances
        ):
            skew.append(
                PluginManagementSkewV1(
                    code="desired_selected_instance_not_observed",
                    disposition="expected_refresh",
                    installation_key=key,
                    left_owner="desired.instance_revision",
                    left_value=f"{selected_instance.instance_id}:{selected_instance.revision}",
                    right_owner="instances.instance_revision",
                    right_value="missing",
                )
            )
        selected_package = desired.selection.package_revision
        if (
            packages is not None
            and selected_package is not None
            and not _package_observes_selection(packages, key, selected_package)
        ):
            skew.append(
                PluginManagementSkewV1(
                    code="desired_selected_package_not_observed",
                    disposition="expected_refresh",
                    installation_key=key,
                    left_owner="desired.package_revision",
                    left_value=selected_package.package_content_digest,
                    right_owner="packages.package_revision",
                    right_value="missing",
                )
            )
    for key, instances in instance_by_key.items():
        if key not in desired_by_key:
            skew.append(
                PluginManagementSkewV1(
                    code="instance_without_desired_history",
                    disposition="invariant_violation",
                    installation_key=key,
                    left_owner="instances.installation",
                    left_value=key.plugin_id,
                    right_owner="desired.installation",
                    right_value="missing",
                )
            )
    if packages is not None:
        for retention in packages.packages:
            for key in retention.desired_installations:
                if not query.matches(key):
                    continue
                desired_installation = desired_by_key.get(key)
                selected = (
                    None
                    if desired_installation is None
                    else desired_installation.selection.package_revision
                )
                if selected == retention.package_revision:
                    continue
                skew.append(
                    PluginManagementSkewV1(
                        code="package_desired_reference_skew",
                        disposition="expected_refresh",
                        installation_key=key,
                        left_owner="packages.desired_installation",
                        left_value=retention.package_revision.package_content_digest,
                        right_owner="desired.package_revision",
                        right_value=(
                            "missing"
                            if selected is None
                            else selected.package_content_digest
                        ),
                    )
                )
    return tuple(sorted(skew, key=_skew_sort_key))


def _package_observes_selection(
    packages: PluginPackageLifecycleSnapshotV1,
    key: PluginInstallationKeyV1,
    selected_package: PluginPackageRevisionRefV1,
) -> bool:
    return any(
        item.package_revision == selected_package and key in item.desired_installations
        for item in packages.packages
    )


def _operation_installation_key(
    event: PluginManagementOperationEvent,
) -> PluginInstallationKeyV1:
    command = event.command
    if isinstance(command, PluginManagementUpdateCommandV2):
        return command.installation_key
    return command.mutation.installation_key


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management.application"
)
