"""Application records, validation, command correlation and query ports."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol

from loushang.harness.plugin_management._instance.runtime import (
    PluginInstanceRuntimeInventorySnapshotV1,
)
from loushang.harness.plugin_management.model.journal_codecs import (
    PluginManagementCommand as PluginManagementCommand,
)
from loushang.harness.plugin_management.model.journal_codecs import (
    PluginManagementOperationEvent,
)
from loushang.harness.plugin_management.model.records import (
    PluginInstallationKeyV1,
    PluginPackageRevisionRefV1,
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

PLUGIN_MANAGEMENT_APPLICATION_COMMAND_VERSION = 1
PLUGIN_MANAGEMENT_APPLICATION_RESULT_VERSION = 1
PLUGIN_MANAGEMENT_PROJECTION_VERSION = 1
PLUGIN_MANAGEMENT_QUERY_VERSION = 1
PLUGIN_MANAGEMENT_MIGRATION_SNAPSHOT_VERSION = 1
PLUGIN_MANAGEMENT_SOURCE_SNAPSHOT_VERSION = 1
PLUGIN_BACKUP_RETENTION_SNAPSHOT_VERSION = 1

PluginManagementSourceKind = Literal["local", "remote", "builtin", "unknown"]
PluginManagementSourceAvailability = Literal[
    "available",
    "unavailable",
    "unknown",
]
PluginManagementMigrationPhase = Literal[
    "accepted",
    "desired_committed",
    "compatibility_window",
    "finalized",
]
PluginManagementConvergence = Literal[
    "active",
    "inactive",
    "retirement_pending",
    "draining",
    "revoking",
    "cleanup_debt",
    "stale",
    "unknown",
]
PluginManagementSkewDisposition = Literal[
    "expected_refresh",
    "transitional_retirement",
    "invariant_violation",
    "unclassified",
]


class PluginManagementCommandServicePort(Protocol):
    def submit(
        self,
        command: PluginManagementCommand,
    ) -> PluginManagementOperationEvent: ...

    def operation(
        self,
        operation_id: str,
    ) -> PluginManagementOperationEvent | None: ...

    def operations(self) -> tuple[PluginManagementOperationEvent, ...]: ...


class PluginDesiredStateProjectionSourcePort(Protocol):
    def snapshot(self) -> PluginDesiredStateSnapshotV1: ...


class PluginInstanceProjectionSourcePort(Protocol):
    def snapshot(self) -> PluginInstanceRuntimeInventorySnapshotV1: ...


class PluginPackageProjectionSourcePort(Protocol):
    def snapshot(self) -> PluginPackageLifecycleSnapshotV1: ...


class PluginRetirementProjectionSourcePort(Protocol):
    def snapshot(self) -> PluginRetirementSetInventorySnapshotV1: ...


@dataclass(frozen=True, slots=True)
class PluginManagementApplicationCommandV1:
    correlation_id: str
    command: PluginManagementCommand
    command_version: int = PLUGIN_MANAGEMENT_APPLICATION_COMMAND_VERSION

    def __post_init__(self) -> None:
        _require_nonempty(self.correlation_id, name="correlation id")
        if self.command_version != PLUGIN_MANAGEMENT_APPLICATION_COMMAND_VERSION:
            raise ValueError("Unsupported Plugin management application command")


@dataclass(frozen=True, slots=True)
class PluginManagementApplicationResultV1:
    correlation_id: str
    operation: PluginManagementOperationEvent
    result_version: int = PLUGIN_MANAGEMENT_APPLICATION_RESULT_VERSION

    def __post_init__(self) -> None:
        _require_nonempty(self.correlation_id, name="correlation id")
        if self.result_version != PLUGIN_MANAGEMENT_APPLICATION_RESULT_VERSION:
            raise ValueError("Unsupported Plugin management application result")

    def to_dict(self) -> dict[str, object]:
        return {
            "correlationId": self.correlation_id,
            "operation": self.operation.to_dict(),
            "resultVersion": self.result_version,
        }


class PluginManagementCommandPort(Protocol):
    def submit(
        self,
        request: PluginManagementApplicationCommandV1,
    ) -> PluginManagementApplicationResultV1: ...

    def operation(
        self,
        operation_id: str,
        *,
        correlation_id: str,
    ) -> PluginManagementApplicationResultV1 | None: ...


class PluginManagementCommandApplication:
    """Correlation-preserving adapter over the sole durable command owner."""

    def __init__(self, service: PluginManagementCommandServicePort) -> None:
        if not all(
            callable(getattr(service, name, None))
            for name in ("submit", "operation", "operations")
        ):
            raise TypeError("Plugin management command service is required")
        self._service = service

    def submit(
        self,
        request: PluginManagementApplicationCommandV1,
    ) -> PluginManagementApplicationResultV1:
        if not isinstance(request, PluginManagementApplicationCommandV1):
            raise TypeError("Plugin management application command is required")
        return PluginManagementApplicationResultV1(
            correlation_id=request.correlation_id,
            operation=self._service.submit(request.command),
        )

    def operation(
        self,
        operation_id: str,
        *,
        correlation_id: str,
    ) -> PluginManagementApplicationResultV1 | None:
        _require_nonempty(operation_id, name="operation id")
        _require_nonempty(correlation_id, name="correlation id")
        event = self._service.operation(operation_id)
        if event is None:
            return None
        return PluginManagementApplicationResultV1(
            correlation_id=correlation_id,
            operation=event,
        )


@dataclass(frozen=True, slots=True)
class PluginManagementSourceRecordV1:
    installation_key: PluginInstallationKeyV1
    source_identity: str
    source_kind: PluginManagementSourceKind
    availability: PluginManagementSourceAvailability
    source_location: str | None = None
    plugin_version: str | None = None
    manifest_enabled_default: bool | None = None

    def __post_init__(self) -> None:
        _require_nonempty(self.source_identity, name="source identity")
        if self.source_kind not in {"local", "remote", "builtin", "unknown"}:
            raise ValueError("Unsupported Plugin management source kind")
        if self.availability not in {"available", "unavailable", "unknown"}:
            raise ValueError("Unsupported Plugin source availability")
        if self.source_location is not None:
            _require_nonempty(self.source_location, name="source location")
        if self.plugin_version is not None:
            _require_nonempty(self.plugin_version, name="Plugin version")
        if self.manifest_enabled_default is not None and not isinstance(
            self.manifest_enabled_default, bool
        ):
            raise TypeError("Plugin manifest enabled default must be boolean")

    def to_dict(self) -> dict[str, object]:
        return {
            "availability": self.availability,
            "installationKey": self.installation_key.to_dict(),
            "manifestEnabledDefault": self.manifest_enabled_default,
            "pluginVersion": self.plugin_version,
            "sourceIdentity": self.source_identity,
            "sourceKind": self.source_kind,
            "sourceLocation": self.source_location,
        }


@dataclass(frozen=True, slots=True)
class PluginManagementSourceSnapshotV1:
    owner_revision: str
    records: tuple[PluginManagementSourceRecordV1, ...]
    snapshot_version: int = PLUGIN_MANAGEMENT_SOURCE_SNAPSHOT_VERSION

    def __post_init__(self) -> None:
        _require_nonempty(self.owner_revision, name="source owner revision")
        if self.snapshot_version != PLUGIN_MANAGEMENT_SOURCE_SNAPSHOT_VERSION:
            raise ValueError("Unsupported Plugin source snapshot")
        if self.records != tuple(
            sorted(self.records, key=lambda item: item.installation_key)
        ):
            raise ValueError("Plugin source records must be sorted")
        keys = tuple(item.installation_key for item in self.records)
        if len(keys) != len(set(keys)):
            raise ValueError("Plugin source records must be unique by Installation")


class PluginSourceProjectionSourcePort(Protocol):
    def snapshot(self) -> PluginManagementSourceSnapshotV1: ...


PluginBackupRetentionStatus = Literal[
    "retained", "expiry_pending", "expired", "unknown"
]


@dataclass(frozen=True, order=True, slots=True)
class PluginBackupRetentionRecordV1:
    """An observation from the backup owner, never inferred from Package GC."""

    installation_key: PluginInstallationKeyV1
    status: PluginBackupRetentionStatus
    expiry_receipt_id: str | None = None

    def __post_init__(self) -> None:
        if self.status not in {"retained", "expiry_pending", "expired", "unknown"}:
            raise ValueError("Unsupported backup-retention status")
        if self.status == "expired":
            if self.expiry_receipt_id is None:
                raise ValueError("Expired backup requires an expiry receipt")
            _require_nonempty(self.expiry_receipt_id, name="backup expiry receipt")
        elif self.expiry_receipt_id is not None:
            raise ValueError("Backup expiry receipt requires expired status")

    def to_dict(self) -> dict[str, object]:
        return {
            "installationKey": self.installation_key.to_dict(),
            "status": self.status,
            "expiryReceiptId": self.expiry_receipt_id,
        }


@dataclass(frozen=True, slots=True)
class PluginBackupRetentionSnapshotV1:
    owner_revision: str
    records: tuple[PluginBackupRetentionRecordV1, ...]
    snapshot_version: int = PLUGIN_BACKUP_RETENTION_SNAPSHOT_VERSION

    def __post_init__(self) -> None:
        _require_nonempty(self.owner_revision, name="backup owner revision")
        if self.snapshot_version != PLUGIN_BACKUP_RETENTION_SNAPSHOT_VERSION:
            raise ValueError("Unsupported backup-retention snapshot")
        keys = tuple(item.installation_key for item in self.records)
        if keys != tuple(sorted(set(keys))):
            raise ValueError("Backup records must be sorted and unique by Installation")


    def require_only_installation(
        self, installation_key: PluginInstallationKeyV1, *, foreign: str
    ) -> PluginBackupRetentionRecordV1:
        [record] = self.records
        if record.installation_key != installation_key:
            raise ValueError(foreign)
        return record


class PluginBackupRetentionProjectionSourcePort(Protocol):
    def snapshot(self) -> PluginBackupRetentionSnapshotV1: ...


@dataclass(frozen=True, order=True, slots=True)
class PluginManagementMigrationRecordV1:
    installation_key: PluginInstallationKeyV1
    phase: PluginManagementMigrationPhase
    journal_revision: int

    def __post_init__(self) -> None:
        if self.phase not in {
            "accepted",
            "desired_committed",
            "compatibility_window",
            "finalized",
        }:
            raise ValueError("Unsupported Plugin management migration phase")
        _require_nonnegative(self.journal_revision, name="migration journal revision")


@dataclass(frozen=True, slots=True)
class PluginManagementMigrationSnapshotV1:
    journal_revision: int
    records: tuple[PluginManagementMigrationRecordV1, ...]
    snapshot_version: int = PLUGIN_MANAGEMENT_MIGRATION_SNAPSHOT_VERSION

    def __post_init__(self) -> None:
        _require_nonnegative(self.journal_revision, name="migration journal revision")
        if self.snapshot_version != PLUGIN_MANAGEMENT_MIGRATION_SNAPSHOT_VERSION:
            raise ValueError("Unsupported Plugin management migration snapshot")
        if self.records != tuple(
            sorted(self.records, key=lambda item: item.installation_key)
        ):
            raise ValueError("Plugin migration records must be sorted")
        keys = tuple(item.installation_key for item in self.records)
        if len(keys) != len(set(keys)):
            raise ValueError("Plugin migration records must be unique by Installation")


class PluginMigrationProjectionSourcePort(Protocol):
    def management_snapshot(self) -> PluginManagementMigrationSnapshotV1: ...


@dataclass(frozen=True, slots=True)
class PluginManagementQueryV1:
    correlation_id: str
    product_id: str
    installation_scope: Literal["process", "tenant", "workspace"]
    scope_id: str
    plugin_ids: tuple[str, ...] = ()
    query_version: int = PLUGIN_MANAGEMENT_QUERY_VERSION

    def __post_init__(self) -> None:
        for value, name in (
            (self.correlation_id, "correlation id"),
            (self.product_id, "Product id"),
            (self.scope_id, "scope id"),
        ):
            _require_nonempty(value, name=name)
        if self.installation_scope not in {"process", "tenant", "workspace"}:
            raise ValueError("Unsupported Plugin Installation scope")
        if self.query_version != PLUGIN_MANAGEMENT_QUERY_VERSION:
            raise ValueError("Unsupported Plugin management query")
        if self.plugin_ids != tuple(sorted(set(self.plugin_ids))):
            raise ValueError("Plugin query ids must be sorted and unique")
        for plugin_id in self.plugin_ids:
            _require_nonempty(plugin_id, name="Plugin query id")

    def matches(self, key: PluginInstallationKeyV1) -> bool:
        return (
            key.product_id == self.product_id
            and key.installation_scope == self.installation_scope
            and key.scope_id == self.scope_id
            and (not self.plugin_ids or key.plugin_id in self.plugin_ids)
        )


@dataclass(frozen=True, slots=True)
class PluginManagementOwnerRevisionsV1:
    desired_state: int
    operations: int
    enablement_migration: int | None
    source: str | None
    instances: int | None
    packages: int | None
    retirement: int | None
    unsupported_dimensions: tuple[str, ...]
    backup_retention: str | None = None

    def __post_init__(self) -> None:
        for required_value, name in (
            (self.desired_state, "desired-state revision"),
            (self.operations, "operation revision"),
        ):
            _require_nonnegative(required_value, name=name)
        for optional_value, name in (
            (self.enablement_migration, "enablement migration revision"),
            (self.instances, "Instance revision"),
            (self.packages, "Package revision"),
            (self.retirement, "retirement revision"),
        ):
            if optional_value is not None:
                _require_nonnegative(optional_value, name=name)
        if self.unsupported_dimensions != tuple(
            sorted(set(self.unsupported_dimensions))
        ):
            raise ValueError("Unsupported dimensions must be sorted and unique")
        if self.backup_retention is not None:
            _require_nonempty(self.backup_retention, name="backup owner revision")

    def to_dict(self) -> dict[str, object]:
        result: dict[str, object] = {
            "desiredState": self.desired_state,
            "enablementMigration": self.enablement_migration,
            "instances": self.instances,
            "operations": self.operations,
            "packages": self.packages,
            "retirement": self.retirement,
            "source": self.source,
            "unsupportedDimensions": list(self.unsupported_dimensions),
        }
        if self.backup_retention is not None:
            result["backupRetention"] = self.backup_retention
        return result


@dataclass(frozen=True, slots=True)
class PluginManagementSkewV1:
    code: str
    disposition: PluginManagementSkewDisposition
    installation_key: PluginInstallationKeyV1 | None
    left_owner: str
    left_value: str
    right_owner: str
    right_value: str

    def __post_init__(self) -> None:
        for value, name in (
            (self.code, "skew code"),
            (self.left_owner, "left owner"),
            (self.left_value, "left value"),
            (self.right_owner, "right owner"),
            (self.right_value, "right value"),
        ):
            _require_nonempty(value, name=name)
        if self.disposition not in {
            "expected_refresh",
            "transitional_retirement",
            "invariant_violation",
            "unclassified",
        }:
            raise ValueError("Unsupported Plugin management skew disposition")

    def to_dict(self) -> dict[str, object]:
        return {
            "code": self.code,
            "disposition": self.disposition,
            "installationKey": (
                None
                if self.installation_key is None
                else self.installation_key.to_dict()
            ),
            "leftOwner": self.left_owner,
            "leftValue": self.left_value,
            "rightOwner": self.right_owner,
            "rightValue": self.right_value,
        }


@dataclass(frozen=True, order=True, slots=True)
class PluginManagementOperationSummaryV1:
    operation_id: str
    idempotency_key: str
    status: str
    progress_code: str
    disposition: str | None
    error_code: str | None
    journal_revision: int
    actor_id: str

    def to_dict(self) -> dict[str, object]:
        return {
            "disposition": self.disposition,
            "errorCode": self.error_code,
            "idempotencyKey": self.idempotency_key,
            "journalRevision": self.journal_revision,
            "actorId": self.actor_id,
            "operationId": self.operation_id,
            "progressCode": self.progress_code,
            "status": self.status,
        }


@dataclass(frozen=True, order=True, slots=True)
class PluginManagementInstanceSummaryV1:
    instance_revision_ref: PluginInstanceRevisionRef
    package_revision: PluginPackageRevisionRefV1
    state: str
    open_lease_count: int

    def to_dict(self) -> dict[str, object]:
        return {
            "instanceRevisionRef": self.instance_revision_ref.to_dict(),
            "openLeaseCount": self.open_lease_count,
            "packageRevision": self.package_revision.to_dict(),
            "state": self.state,
        }


@dataclass(frozen=True, slots=True)
class PluginManagementInstallationViewV1:
    installation_key: PluginInstallationKeyV1
    source: PluginManagementSourceRecordV1 | None
    desired_state: str
    enablement_migration_phase: PluginManagementMigrationPhase | None
    selected_package_revision: PluginPackageRevisionRefV1 | None
    selected_instance_revision_ref: PluginInstanceRevisionRef | None
    operations: tuple[PluginManagementOperationSummaryV1, ...]
    instances: tuple[PluginManagementInstanceSummaryV1, ...]
    retirement_states: tuple[str, ...]
    cleanup_debt_ids: tuple[str, ...]
    convergence: PluginManagementConvergence
    unknown_dimensions: tuple[str, ...]
    backup_retention: PluginBackupRetentionRecordV1 | None = None

    def __post_init__(self) -> None:
        if self.operations != tuple(
            sorted(self.operations, key=lambda item: item.operation_id)
        ):
            raise ValueError("Plugin management operation summaries must be sorted")
        if self.instances != tuple(
            sorted(
                self.instances,
                key=lambda item: (
                    item.instance_revision_ref.plugin_id,
                    item.instance_revision_ref.instance_id,
                    item.instance_revision_ref.revision,
                ),
            )
        ):
            raise ValueError("Plugin Instance summaries must be sorted")
        for values, name in (
            (self.retirement_states, "retirement states"),
            (self.cleanup_debt_ids, "cleanup debt ids"),
            (self.unknown_dimensions, "unknown dimensions"),
        ):
            if values != tuple(sorted(set(values))):
                raise ValueError(f"Plugin management {name} must be sorted and unique")

    def to_dict(self) -> dict[str, object]:
        result: dict[str, object] = {
            "cleanupDebtIds": list(self.cleanup_debt_ids),
            "convergence": self.convergence,
            "desiredState": self.desired_state,
            "enablementMigrationPhase": self.enablement_migration_phase,
            "installationKey": self.installation_key.to_dict(),
            "instances": [item.to_dict() for item in self.instances],
            "operations": [item.to_dict() for item in self.operations],
            "retirementStates": list(self.retirement_states),
            "selectedInstanceRevisionRef": (
                None
                if self.selected_instance_revision_ref is None
                else self.selected_instance_revision_ref.to_dict()
            ),
            "selectedPackageRevision": (
                None
                if self.selected_package_revision is None
                else self.selected_package_revision.to_dict()
            ),
            "source": None if self.source is None else self.source.to_dict(),
            "unknownDimensions": list(self.unknown_dimensions),
        }
        if self.backup_retention is not None:
            result["backupRetention"] = self.backup_retention.to_dict()
        return result


@dataclass(frozen=True, slots=True)
class PluginManagementProjectionV1:
    correlation_id: str
    owner_revisions: PluginManagementOwnerRevisionsV1
    installations: tuple[PluginManagementInstallationViewV1, ...]
    skew: tuple[PluginManagementSkewV1, ...]
    projection_version: int = PLUGIN_MANAGEMENT_PROJECTION_VERSION

    def __post_init__(self) -> None:
        _require_nonempty(self.correlation_id, name="correlation id")
        if self.projection_version != PLUGIN_MANAGEMENT_PROJECTION_VERSION:
            raise ValueError("Unsupported Plugin management projection")
        if self.installations != tuple(
            sorted(self.installations, key=lambda item: item.installation_key)
        ):
            raise ValueError("Plugin management Installations must be sorted")
        if self.skew != tuple(sorted(self.skew, key=_skew_sort_key)):
            raise ValueError("Plugin management skew must be sorted")

    def to_dict(self) -> dict[str, object]:
        return {
            "correlationId": self.correlation_id,
            "installations": [item.to_dict() for item in self.installations],
            "ownerRevisions": self.owner_revisions.to_dict(),
            "projectionVersion": self.projection_version,
            "skew": [item.to_dict() for item in self.skew],
        }


class PluginManagementQueryPort(Protocol):
    def snapshot(
        self,
        query: PluginManagementQueryV1,
    ) -> PluginManagementProjectionV1: ...


@dataclass(frozen=True, slots=True)
class PluginManagementApplicationPorts:
    commands: PluginManagementCommandPort
    queries: PluginManagementQueryPort

    def __post_init__(self) -> None:
        if not all(
            callable(getattr(self.commands, name, None))
            for name in ("submit", "operation")
        ):
            raise TypeError("Plugin management command port is required")
        if not callable(getattr(self.queries, "snapshot", None)):
            raise TypeError("Plugin management query port is required")


def _skew_sort_key(
    item: PluginManagementSkewV1,
) -> tuple[str, ...]:
    key = item.installation_key
    return (
        item.code,
        item.disposition,
        "" if key is None else key.product_id,
        "" if key is None else key.installation_scope,
        "" if key is None else key.scope_id,
        "" if key is None else key.plugin_id,
        item.left_owner,
        item.left_value,
        item.right_owner,
        item.right_value,
    )


def _require_nonempty(value: object, *, name: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be non-empty")


def _require_nonnegative(value: object, *, name: str) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"{name} must be non-negative")


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management.application"
)
