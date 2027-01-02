"""PLC9B2 safe wheel inspection and rooted quarantine extraction."""

from __future__ import annotations

import os
import re
import time
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from hashlib import sha256
from typing import BinaryIO

from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    RecordField,
    RecordSchema,
)
from loushang.harness.resources.packages.plugin_lifecycle.acquisition import (
    AcquiredPackageCandidate,
    AuthenticatedSourceEnvelopeV1,
    BoundedAcquisitionReceiptV1,
    PackageQuarantineCleanupTargetV1,
)
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    _exact_dict as _exact_dict,
)
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    _nonempty_string as _wire_string,
)
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    _wire_int as _wire_int,
)
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    canonical_json_bytes,
)
from loushang.harness.resources.packages.plugin_lifecycle.tree_transfer import (
    PackageVerifiedTreeEntryV1,
    PackageVerifiedTreeManifestV1,
    verified_tree_digest,
)
from loushang.plugin.artifacts.wheels.inspection import (
    PACKAGE_INSPECTION_BUDGET_VERSION as PACKAGE_INSPECTION_BUDGET_VERSION,
)
from loushang.plugin.artifacts.wheels.inspection import (
    ArchiveEntry,
    ContentEvidence,
    InspectionLimits,
    check_time,
    inspect_archive_stream,
    parse_wheel_filename,
    reject_limit,
    require_positive,
)
from loushang.plugin.artifacts.wheels.inspection import (
    InspectedWheelSourceV1 as InspectedWheelSourceV1,
)
from loushang.plugin.artifacts.wheels.inspection import (
    InspectionStage as InspectionStage,
)
from loushang.plugin.artifacts.wheels.inspection import (
    PackageWheelVerificationError as PackageWheelVerificationError,
)
from loushang.plugin.artifacts.wheels.inspection import (
    inspect_package_wheel_bytes as inspect_bytes,
)

VERIFIED_WHEEL_ARTIFACT_VERSION = 1


@dataclass(frozen=True, slots=True)
class PackageInspectionBudgetV1(InspectionLimits):
    def to_dict(self) -> dict[str, int]:
        return {
            "budgetVersion": self.budget_version,
            "maxEntries": self.max_entries,
            "maxEntryExpandedBytes": self.max_entry_expanded_bytes,
            "maxMetadataBytes": self.max_metadata_bytes,
            "maxPathComponentLength": self.max_path_component_length,
            "maxPathComponents": self.max_path_components,
            "maxPathLength": self.max_path_length,
            "maxTotalExpandedBytes": self.max_total_expanded_bytes,
            "maxWallTimeMs": self.max_wall_time_ms,
        }

    @classmethod
    def from_dict(cls, value: object) -> PackageInspectionBudgetV1:
        document = _exact_dict(
            value,
            fields=_INSPECTION_BUDGET_V1_SCHEMA.keys,
            name="Package inspection budget",
        )
        return _INSPECTION_BUDGET_V1_SCHEMA.decode(cls, document)


@dataclass(frozen=True, slots=True)
class VerifiedWheelArtifactV1:
    operation_id: str
    attempt_epoch: int
    node_id: str
    distribution: str
    version: str
    wheel_filename: str
    compatible_tags: tuple[str, ...]
    artifact_digest: str
    artifact_size: int
    wheel_metadata_digest: str
    package_metadata_digest: str
    record_digest: str
    record_verified: bool
    entry_count: int
    expanded_byte_count: int
    extraction_tree_digest: str
    evidence_version: int = VERIFIED_WHEEL_ARTIFACT_VERSION

    def __post_init__(self) -> None:
        for value, name in (
            (self.operation_id, "operation id"),
            (self.node_id, "node id"),
            (self.distribution, "distribution"),
            (self.version, "version"),
            (self.wheel_filename, "wheel filename"),
        ):
            if not isinstance(value, str) or not value:
                raise ValueError(f"{name} must be a non-empty string")
        require_positive(self.attempt_epoch, name="attempt epoch")
        _require_nonnegative(self.artifact_size, name="artifact size")
        require_positive(self.entry_count, name="entry count")
        _require_nonnegative(self.expanded_byte_count, name="expanded byte count")
        for value, name in (
            (self.artifact_digest, "artifact digest"),
            (self.wheel_metadata_digest, "WHEEL digest"),
            (self.package_metadata_digest, "METADATA digest"),
            (self.record_digest, "RECORD digest"),
            (self.extraction_tree_digest, "extraction tree digest"),
        ):
            _require_sha256(value, name=name)
        if (
            not self.compatible_tags
            or tuple(sorted(set(self.compatible_tags))) != self.compatible_tags
        ):
            raise ValueError("Compatible wheel tags must be sorted and unique")
        if self.record_verified is not True:
            raise ValueError("Verified wheel evidence requires complete RECORD proof")
        if self.evidence_version != VERIFIED_WHEEL_ARTIFACT_VERSION:
            raise ValueError("Unsupported verified wheel evidence")

    @property
    def fingerprint(self) -> str:
        return sha256(canonical_json_bytes(self.to_dict())).hexdigest()

    def to_dict(self) -> dict[str, object]:
        return {
            "artifactDigest": self.artifact_digest,
            "artifactSize": self.artifact_size,
            "attemptEpoch": self.attempt_epoch,
            "compatibleTags": list(self.compatible_tags),
            "distribution": self.distribution,
            "entryCount": self.entry_count,
            "evidenceVersion": self.evidence_version,
            "expandedByteCount": self.expanded_byte_count,
            "extractionTreeDigest": self.extraction_tree_digest,
            "nodeId": self.node_id,
            "operationId": self.operation_id,
            "packageMetadataDigest": self.package_metadata_digest,
            "recordDigest": self.record_digest,
            "recordVerified": self.record_verified,
            "version": self.version,
            "wheelFilename": self.wheel_filename,
            "wheelMetadataDigest": self.wheel_metadata_digest,
        }

    @classmethod
    def from_dict(cls, value: object) -> VerifiedWheelArtifactV1:
        document = _exact_dict(
            value,
            fields={
                "artifactDigest",
                "artifactSize",
                "attemptEpoch",
                "compatibleTags",
                "distribution",
                "entryCount",
                "evidenceVersion",
                "expandedByteCount",
                "extractionTreeDigest",
                "nodeId",
                "operationId",
                "packageMetadataDigest",
                "recordDigest",
                "recordVerified",
                "version",
                "wheelFilename",
                "wheelMetadataDigest",
            },
            name="verified wheel artifact",
        )
        tags = document["compatibleTags"]
        if not isinstance(tags, list) or not all(isinstance(tag, str) for tag in tags):
            raise TypeError("compatible tags must be a string list")
        record_verified = document["recordVerified"]
        if not isinstance(record_verified, bool):
            raise TypeError("RECORD verification must be a boolean")
        return cls(
            operation_id=_wire_string(document["operationId"], name="operation id"),
            attempt_epoch=_wire_int(document["attemptEpoch"], name="attempt epoch"),
            node_id=_wire_string(document["nodeId"], name="node id"),
            distribution=_wire_string(document["distribution"], name="distribution"),
            version=_wire_string(document["version"], name="version"),
            wheel_filename=_wire_string(
                document["wheelFilename"], name="wheel filename"
            ),
            compatible_tags=tuple(tags),
            artifact_digest=_wire_string(
                document["artifactDigest"], name="artifact digest"
            ),
            artifact_size=_wire_int(document["artifactSize"], name="artifact size"),
            wheel_metadata_digest=_wire_string(
                document["wheelMetadataDigest"], name="WHEEL digest"
            ),
            package_metadata_digest=_wire_string(
                document["packageMetadataDigest"], name="METADATA digest"
            ),
            record_digest=_wire_string(document["recordDigest"], name="RECORD digest"),
            record_verified=record_verified,
            entry_count=_wire_int(document["entryCount"], name="entry count"),
            expanded_byte_count=_wire_int(
                document["expandedByteCount"], name="expanded byte count"
            ),
            extraction_tree_digest=_wire_string(
                document["extractionTreeDigest"], name="extraction tree digest"
            ),
            evidence_version=_wire_int(
                document["evidenceVersion"], name="evidence version"
            ),
        )


class VerifiedWheelCandidate:
    """Opaque verified-tree capability; no quarantine pathname is exposed."""

    def __init__(
        self,
        *,
        acquired: AcquiredPackageCandidate,
        evidence: VerifiedWheelArtifactV1,
        transfer_manifest: PackageVerifiedTreeManifestV1,
        requires_dist: tuple[str, ...],
        requires_python: str | None,
        provides_extra: tuple[str, ...],
        has_non_document_entries: bool = False,
    ) -> None:
        if not isinstance(transfer_manifest, PackageVerifiedTreeManifestV1):
            raise TypeError("Verified-tree transfer manifest is required")
        transfer_manifest.validate_evidence(evidence)
        self._acquired = acquired
        self.evidence = evidence
        self._transfer_manifest = transfer_manifest
        self.requires_dist = requires_dist
        self.requires_python = requires_python
        self.provides_extra = provides_extra
        self.has_non_document_entries = has_non_document_entries
        self._closed = False

    def __repr__(self) -> str:
        return (
            "VerifiedWheelCandidate("
            f"operation_id={self.evidence.operation_id!r}, "
            f"node_id={self.evidence.node_id!r}, "
            f"fingerprint={self.evidence.fingerprint!r})"
        )

    @property
    def authenticated_envelope(self) -> AuthenticatedSourceEnvelopeV1 | None:
        return self._acquired.authenticated_envelope

    @property
    def acquisition_receipt(self) -> BoundedAcquisitionReceiptV1:
        return self._acquired.receipt

    @property
    def transfer_manifest(self) -> PackageVerifiedTreeManifestV1:
        """Return verified logical files only, never a quarantine pathname."""

        return self._transfer_manifest

    def _open_verified_tree_file(
        self,
        entry: PackageVerifiedTreeEntryV1,
    ) -> BinaryIO:
        if self._closed:
            raise RuntimeError("Verified Wheel candidate is closed")
        if entry not in self._transfer_manifest.entries:
            raise ValueError("Verified-tree entry is outside the candidate manifest")
        return self._acquired._open_verified_tree_file(entry.logical_path)

    def open_verified_tree_file(
        self,
        entry: PackageVerifiedTreeEntryV1,
    ) -> BinaryIO:
        """Read one manifest-bound verified file without exposing quarantine paths."""

        return self._open_verified_tree_file(entry)

    def cleanup(self) -> None:
        if self._closed:
            return
        self._acquired.cleanup()
        self._closed = True

    def cleanup_target(self) -> PackageQuarantineCleanupTargetV1:
        """Return only the durable cleanup identity, never a quarantine path."""

        if self._closed:
            raise RuntimeError("Verified Wheel candidate is closed")
        return self._acquired.cleanup_target()

    def defer_cleanup(self) -> PackageQuarantineCleanupTargetV1:
        """Release process handles after cleanup ownership is durable."""

        if self._closed:
            raise RuntimeError("Verified Wheel candidate is closed")
        target = self._acquired.defer_cleanup()
        self._closed = True
        return target

    def suspend_for_recovery(self) -> None:
        """Release process-local handles while preserving verified local state."""

        if self._closed:
            return
        self._acquired.suspend_for_recovery()
        self._closed = True


def inspect_package_wheel_bytes(
    body: bytes,
    *,
    wheel_filename: str,
    budgets: PackageInspectionBudgetV1,
    max_artifact_bytes: int,
) -> InspectedWheelSourceV1:
    """Verify a bounded immutable Wheel without acquisition or extraction.

    Source custody does not decide whether the Wheel's tags are compatible
    with a later Product runtime. Transaction admission makes that decision.
    """

    if not isinstance(budgets, PackageInspectionBudgetV1):
        raise TypeError("Package inspection budgets are required")
    return inspect_bytes(
        body,
        wheel_filename=wheel_filename,
        budgets=budgets,
        max_artifact_bytes=max_artifact_bytes,
    )


class PackageWheelVerifier:
    """Verify inert wheel bytes completely, then extract through a rooted writer."""

    def __init__(self, *, clock: Callable[[], float] | None = None) -> None:
        self._clock = clock or time.monotonic

    def verify(
        self,
        candidate: AcquiredPackageCandidate,
        *,
        wheel_filename: str,
        supported_tags: frozenset[str],
        budgets: PackageInspectionBudgetV1,
    ) -> VerifiedWheelCandidate:
        if not isinstance(candidate, AcquiredPackageCandidate):
            raise TypeError("Acquired Package candidate is required")
        if not isinstance(budgets, PackageInspectionBudgetV1):
            raise TypeError("Package inspection budgets are required")
        if not isinstance(supported_tags, frozenset) or not all(
            isinstance(tag, str) and tag for tag in supported_tags
        ):
            raise TypeError("Supported wheel tags must be a non-empty frozen set")
        if not supported_tags:
            raise ValueError("Supported wheel tags must not be empty")
        started_at = self._clock()
        try:
            identity = parse_wheel_filename(wheel_filename, supported_tags)
            with candidate.open_for_verifier() as artifact:
                entries, required, content, metadata_claims = inspect_archive_stream(
                    artifact,
                    identity=identity,
                    artifact_size=candidate.receipt.actual_byte_count,
                    budgets=budgets,
                    started_at=started_at,
                    clock=self._clock,
                )
                _revalidate_artifact_identity(
                    artifact,
                    expected_digest=candidate.receipt.actual_byte_digest,
                    expected_size=candidate.receipt.actual_byte_count,
                    budgets=budgets,
                    started_at=started_at,
                    clock=self._clock,
                )
                tree_entries = _extract_verified_tree(
                    candidate,
                    artifact,
                    entries=entries,
                    content=content,
                    budgets=budgets,
                    started_at=started_at,
                    clock=self._clock,
                )
                tree_digest = verified_tree_digest(tree_entries)
            evidence = VerifiedWheelArtifactV1(
                operation_id=candidate.receipt.operation_id,
                attempt_epoch=candidate.receipt.attempt_epoch,
                node_id=candidate.receipt.node_id,
                distribution=identity.distribution,
                version=identity.version,
                wheel_filename=wheel_filename,
                compatible_tags=tuple(sorted(identity.filename_tags & supported_tags)),
                artifact_digest=candidate.receipt.actual_byte_digest,
                artifact_size=candidate.receipt.actual_byte_count,
                wheel_metadata_digest=sha256(content.metadata[required[0]]).hexdigest(),
                package_metadata_digest=sha256(
                    content.metadata[required[1]]
                ).hexdigest(),
                record_digest=sha256(content.metadata[required[2]]).hexdigest(),
                record_verified=True,
                entry_count=len(entries),
                expanded_byte_count=content.expanded_bytes,
                extraction_tree_digest=tree_digest,
            )
            transfer_manifest = PackageVerifiedTreeManifestV1.create(
                evidence,
                entries=tree_entries,
            )
            return VerifiedWheelCandidate(
                acquired=candidate,
                evidence=evidence,
                transfer_manifest=transfer_manifest,
                requires_dist=metadata_claims.requires_dist,
                requires_python=metadata_claims.requires_python,
                provides_extra=metadata_claims.provides_extra,
                has_non_document_entries=any(entry.executable or entry.is_directory for entry in entries),
            )
        except PackageWheelVerificationError as rejection:
            _cleanup_rejected(candidate, rejection=rejection)
            raise
        except Exception:
            malformed_rejection = PackageWheelVerificationError(
                "Package archive structure is malformed",
                code="package_archive_malformed",
                stage="inspecting",
            )
            _cleanup_rejected(candidate, rejection=malformed_rejection)
            raise malformed_rejection from None


def _extract_verified_tree(
    candidate: AcquiredPackageCandidate,
    artifact: BinaryIO,
    *,
    entries: tuple[ArchiveEntry, ...],
    content: ContentEvidence,
    budgets: PackageInspectionBudgetV1,
    started_at: float,
    clock: Callable[[], float],
) -> tuple[PackageVerifiedTreeEntryV1, ...]:
    writer = candidate._attempt._begin_extraction()
    tree_entries: list[PackageVerifiedTreeEntryV1] = []
    try:
        artifact.seek(0)
        with zipfile.ZipFile(artifact, "r") as archive:
            infos = {info.filename: info for info in archive.infolist()}
            for entry in sorted(entries, key=lambda value: value.canonical_parts):
                check_time(started_at, budgets, clock)
                if entry.is_directory:
                    writer._ensure_directory(entry.canonical_parts)
                    continue
                handle = writer._open_file(entry.canonical_parts)
                digest = sha256()
                byte_count = 0
                try:
                    with archive.open(infos[entry.name], "r") as source:
                        while chunk := source.read(64 * 1024):
                            check_time(started_at, budgets, clock)
                            byte_count += len(chunk)
                            if byte_count > entry.expanded_size:
                                reject_limit(stage="extracted")
                            handle.write(chunk)
                            digest.update(chunk)
                    handle.flush()
                    os.fsync(handle.fileno())
                finally:
                    handle.close()
                if (
                    byte_count != content.sizes[entry.name]
                    or digest.digest() != content.digests[entry.name]["sha256"]
                ):
                    raise PackageWheelVerificationError(
                        "Verified archive content changed during extraction",
                        code="package_artifact_identity_changed",
                        stage="extracted",
                        consumed_bytes=byte_count,
                    )
                tree_entries.append(
                    PackageVerifiedTreeEntryV1(
                        logical_path="/".join(entry.canonical_parts),
                        content_digest=digest.hexdigest(),
                        byte_count=byte_count,
                    )
                )
        writer._finish()
    except Exception:
        writer._abort()
        raise
    return tuple(tree_entries)


def _revalidate_artifact_identity(
    artifact: BinaryIO,
    *,
    expected_digest: str,
    expected_size: int,
    budgets: PackageInspectionBudgetV1,
    started_at: float,
    clock: Callable[[], float],
) -> None:
    artifact.seek(0)
    digest = sha256()
    byte_count = 0
    while chunk := artifact.read(64 * 1024):
        check_time(started_at, budgets, clock)
        byte_count += len(chunk)
        digest.update(chunk)
    if byte_count != expected_size or digest.hexdigest() != expected_digest:
        raise PackageWheelVerificationError(
            "Acquired artifact identity changed during verification",
            code="package_artifact_identity_changed",
            stage="inspecting",
            consumed_bytes=byte_count,
        )


def _cleanup_rejected(
    candidate: AcquiredPackageCandidate,
    *,
    rejection: PackageWheelVerificationError,
) -> None:
    try:
        candidate.cleanup()
    except OSError:
        raise PackageWheelVerificationError(
            "Rejected Package quarantine requires bounded owner cleanup",
            code="package_quarantine_cleanup_retryable",
            stage=rejection.stage,
            rejection_code=rejection.code,
            rejection_stage=rejection.stage,
        ) from None


def _require_nonnegative(value: int, *, name: str) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")


def _require_sha256(value: str, *, name: str) -> None:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError(f"{name} must be a lowercase SHA-256 digest")


_INSPECTION_BUDGET_V1_SCHEMA = RecordSchema(
    text_decoder=_wire_string,
    fields=(
        RecordField("max_entries", "entry budget", _wire_int),
        RecordField("max_total_expanded_bytes", "total expansion budget", _wire_int),
        RecordField("max_entry_expanded_bytes", "entry expansion budget", _wire_int),
        RecordField("max_path_length", "path length budget", _wire_int),
        RecordField(
            "max_path_component_length", "path component length budget", _wire_int
        ),
        RecordField("max_path_components", "path component budget", _wire_int),
        RecordField("max_metadata_bytes", "metadata budget", _wire_int),
        RecordField("max_wall_time_ms", "wall-clock budget", _wire_int),
        RecordField("budget_version", "budget version", _wire_int),
    ),
)
