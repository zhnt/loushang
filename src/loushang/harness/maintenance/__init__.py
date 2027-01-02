"""Harness-owned machine resource maintenance: inventory, cleanup, and migration."""

from loushang.harness.maintenance.clean import clean_machine_resources
from loushang.harness.maintenance.inspect import inspect_machine_resources
from loushang.harness.maintenance.layout import resolve_machine_resource_layout
from loushang.harness.maintenance.migrate import (
    migrate_machine_resources,
    plan_machine_resource_migration,
)
from loushang.harness.maintenance.private_chain import prepare_private_directory_chain
from loushang.harness.maintenance.types import (
    DEFAULT_MACHINE_RESOURCE_MIGRATION_BLOB_BYTES,
    DEFAULT_MACHINE_RESOURCE_MIGRATION_TRANSCRIPT_BYTES,
    DEFAULT_MACHINE_RESOURCE_SCAN_DEPTH,
    DEFAULT_MACHINE_RESOURCE_SCAN_ENTRIES,
    MACHINE_RESOURCE_SCHEMA_VERSION,
    MachineResourceCleanReport,
    MachineResourceCleanRequest,
    MachineResourceCleanResult,
    MachineResourceCleanTarget,
    MachineResourceLayout,
    MachineResourceLifetime,
    MachineResourceMigrationCandidate,
    MachineResourceMigrationDiagnostic,
    MachineResourceMigrationDiagnosticCode,
    MachineResourceMigrationDisposition,
    MachineResourceMigrationPlan,
    MachineResourceMigrationResult,
    MachineResourceMode,
    MachineResourcePath,
    MachineResourceState,
    MachineResourceStatus,
    MachineResourceStatusSnapshot,
)

__all__ = [
    "DEFAULT_MACHINE_RESOURCE_MIGRATION_BLOB_BYTES",
    "DEFAULT_MACHINE_RESOURCE_MIGRATION_TRANSCRIPT_BYTES",
    "DEFAULT_MACHINE_RESOURCE_SCAN_DEPTH",
    "DEFAULT_MACHINE_RESOURCE_SCAN_ENTRIES",
    "MACHINE_RESOURCE_SCHEMA_VERSION",
    "MachineResourceCleanReport",
    "MachineResourceCleanRequest",
    "MachineResourceCleanResult",
    "MachineResourceCleanTarget",
    "MachineResourceLayout",
    "MachineResourceLifetime",
    "MachineResourceMigrationCandidate",
    "MachineResourceMigrationDiagnostic",
    "MachineResourceMigrationDiagnosticCode",
    "MachineResourceMigrationDisposition",
    "MachineResourceMigrationPlan",
    "MachineResourceMigrationResult",
    "MachineResourceMode",
    "MachineResourcePath",
    "MachineResourceState",
    "MachineResourceStatus",
    "MachineResourceStatusSnapshot",
    "clean_machine_resources",
    "inspect_machine_resources",
    "migrate_machine_resources",
    "plan_machine_resource_migration",
    "prepare_private_directory_chain",
    "resolve_machine_resource_layout",
]
