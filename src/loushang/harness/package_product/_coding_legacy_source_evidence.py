"""Compatibility exports for migration.coding.source_evidence."""

from .migration.coding import source_evidence as _impl
from .migration.coding.source_evidence import __all__ as __all__

CodingLegacySourceEvidenceError = _impl.CodingLegacySourceEvidenceError
CodingLegacySourceEvidenceV1 = _impl.CodingLegacySourceEvidenceV1
_DATA_ADMISSION = _impl._DATA_ADMISSION
_MAX_PROJECTION_BYTES = _impl._MAX_PROJECTION_BYTES
_legacy_snapshot_review = _impl._legacy_snapshot_review
_source_evidence = _impl._source_evidence
admit_coding_single_legacy_skill_snapshot = _impl.admit_coding_single_legacy_skill_snapshot
parse_coding_legacy_source_evidence = _impl.parse_coding_legacy_source_evidence
read_coding_legacy_source_evidence = _impl.read_coding_legacy_source_evidence
