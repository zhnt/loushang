"""Shared type definitions for the machine-resource maintenance control plane."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from loushang.foundation.platform_paths import PlatformPaths

MachineResourceLifetime = Literal[
    "durable_user_data",
    "durable_machine_state",
    "reproducible_cache",
    "live_process",
    "disposable_scratch",
]
MachineResourceMode = Literal["canonical", "compatibility"]
MachineResourceCleanTarget = Literal[
    "runtime",
    "diagnostics",
    "orphan_session_assets",
]
MachineResourceState = Literal["missing", "available", "partial", "unsafe"]
MachineResourceMigrationDisposition = Literal[
    "migrated",
    "already_present",
    "failed",
]
MachineResourceMigrationDiagnosticCode = Literal[
    "already_present",
    "destination_conflict",
    "duplicate_identity",
    "scan_truncated",
    "source_rejected",
]

MACHINE_RESOURCE_SCHEMA_VERSION = 1
DEFAULT_MACHINE_RESOURCE_SCAN_ENTRIES = 10_000
DEFAULT_MACHINE_RESOURCE_SCAN_DEPTH = 16
DEFAULT_MACHINE_RESOURCE_MIGRATION_TRANSCRIPT_BYTES = 64 * 1024 * 1024
DEFAULT_MACHINE_RESOURCE_MIGRATION_BLOB_BYTES = 64 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class MachineResourcePath:
    resource_id: str
    path: Path
    lifetime: MachineResourceLifetime
    mode: MachineResourceMode
    cleanup: str

    def to_dict(self) -> dict[str, object]:
        return {
            "resourceId": self.resource_id,
            "path": str(self.path),
            "lifetime": self.lifetime,
            "mode": self.mode,
            "cleanup": self.cleanup,
        }


@dataclass(frozen=True, slots=True)
class MachineResourceLayout:
    platform_paths: PlatformPaths
    cwd: Path
    resources: tuple[MachineResourcePath, ...]

    @property
    def sessions(self) -> Path:
        return self.platform_paths.data / "sessions"

    @property
    def session_assets(self) -> Path:
        return self.platform_paths.data / "session-assets"

    @property
    def compatibility_session_dirs(self) -> tuple[Path, ...]:
        return tuple(
            resource.path
            for resource in self.resources
            if resource.resource_id.startswith("sessions.")
            and resource.mode == "compatibility"
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "schemaVersion": MACHINE_RESOURCE_SCHEMA_VERSION,
            "home": str(self.platform_paths.home),
            "cwd": str(self.cwd),
            "resources": [resource.to_dict() for resource in self.resources],
        }


@dataclass(frozen=True, slots=True)
class MachineResourceStatus:
    resource: MachineResourcePath
    state: MachineResourceState
    files: int = 0
    directories: int = 0
    bytes: int = 0
    truncated: bool = False
    errors: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            **self.resource.to_dict(),
            "state": self.state,
            "files": self.files,
            "directories": self.directories,
            "bytes": self.bytes,
            "truncated": self.truncated,
            "errors": list(self.errors),
        }


@dataclass(frozen=True, slots=True)
class MachineResourceStatusSnapshot:
    resources: tuple[MachineResourceStatus, ...]

    @property
    def total_bytes(self) -> int:
        return sum(resource.bytes for resource in self.resources)

    def to_dict(self) -> dict[str, object]:
        return {
            "schemaVersion": MACHINE_RESOURCE_SCHEMA_VERSION,
            "totalBytes": self.total_bytes,
            "resources": [resource.to_dict() for resource in self.resources],
        }


@dataclass(frozen=True, slots=True)
class MachineResourceCleanRequest:
    targets: tuple[MachineResourceCleanTarget, ...] = (
        "runtime",
        "diagnostics",
        "orphan_session_assets",
    )
    apply: bool = False

    def __post_init__(self) -> None:
        targets = tuple(self.targets)
        supported = {"runtime", "diagnostics", "orphan_session_assets"}
        if not targets or any(target not in supported for target in targets):
            raise ValueError("machine resource cleanup target is invalid")
        if len(set(targets)) != len(targets):
            raise ValueError("machine resource cleanup targets must be unique")
        if type(self.apply) is not bool:
            raise TypeError("machine resource cleanup apply must be a boolean")
        object.__setattr__(self, "targets", targets)


@dataclass(frozen=True, slots=True)
class MachineResourceCleanReport:
    target: MachineResourceCleanTarget
    candidates: int = 0
    removed: int = 0
    removed_bytes: int = 0
    active: int = 0
    skipped: int = 0
    failed: int = 0
    detail: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "target": self.target,
            "candidates": self.candidates,
            "removed": self.removed,
            "removedBytes": self.removed_bytes,
            "active": self.active,
            "skipped": self.skipped,
            "failed": self.failed,
            "detail": self.detail,
        }


@dataclass(frozen=True, slots=True)
class MachineResourceCleanResult:
    applied: bool
    reports: tuple[MachineResourceCleanReport, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "schemaVersion": MACHINE_RESOURCE_SCHEMA_VERSION,
            "applied": self.applied,
            "reports": [report.to_dict() for report in self.reports],
        }


@dataclass(frozen=True, slots=True)
class MachineResourceMigrationDiagnostic:
    source: Path
    code: MachineResourceMigrationDiagnosticCode
    detail: str

    def to_dict(self) -> dict[str, object]:
        return {
            "source": str(self.source),
            "code": self.code,
            "detail": self.detail,
        }


@dataclass(frozen=True, slots=True)
class MachineResourceMigrationCandidate:
    source: Path
    destination: Path
    conversation_id: str
    source_sha256: str
    source_size: int
    blob_count: int

    def to_dict(self) -> dict[str, object]:
        return {
            "source": str(self.source),
            "destination": str(self.destination),
            "conversationId": self.conversation_id,
            "sourceSha256": self.source_sha256,
            "sourceSize": self.source_size,
            "blobCount": self.blob_count,
        }


@dataclass(frozen=True, slots=True)
class MachineResourceMigrationPlan:
    candidates: tuple[MachineResourceMigrationCandidate, ...]
    diagnostics: tuple[MachineResourceMigrationDiagnostic, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "schemaVersion": MACHINE_RESOURCE_SCHEMA_VERSION,
            "candidates": [candidate.to_dict() for candidate in self.candidates],
            "diagnostics": [diagnostic.to_dict() for diagnostic in self.diagnostics],
        }


@dataclass(frozen=True, slots=True)
class MachineResourceMigrationResult:
    candidate: MachineResourceMigrationCandidate
    disposition: MachineResourceMigrationDisposition
    detail: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            **self.candidate.to_dict(),
            "disposition": self.disposition,
            "detail": self.detail,
        }


__all__ = [
    "DEFAULT_MACHINE_RESOURCE_SCAN_DEPTH",
    "DEFAULT_MACHINE_RESOURCE_SCAN_ENTRIES",
    "DEFAULT_MACHINE_RESOURCE_MIGRATION_BLOB_BYTES",
    "DEFAULT_MACHINE_RESOURCE_MIGRATION_TRANSCRIPT_BYTES",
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
]
