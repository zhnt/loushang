"""Compatibility exports for migration.coding.source_evidence."""

from .migration.coding.source_evidence import _DATA_ADMISSION as _DATA_ADMISSION
from .migration.coding.source_evidence import (
    _MAX_PROJECTION_BYTES as _MAX_PROJECTION_BYTES,
)
from .migration.coding.source_evidence import (
    CodingLegacySourceEvidenceError as CodingLegacySourceEvidenceError,
)
from .migration.coding.source_evidence import (
    CodingLegacySourceEvidenceV1 as CodingLegacySourceEvidenceV1,
)
from .migration.coding.source_evidence import (
    _legacy_snapshot_review as _legacy_snapshot_review,
)
from .migration.coding.source_evidence import _source_evidence as _source_evidence
from .migration.coding.source_evidence import (
    admit_coding_single_legacy_skill_snapshot as admit_coding_single_legacy_skill_snapshot,
)
from .migration.coding.source_evidence import (
    parse_coding_legacy_source_evidence as parse_coding_legacy_source_evidence,
)
from .migration.coding.source_evidence import (
    read_coding_legacy_source_evidence as read_coding_legacy_source_evidence,
)

__all__ = [
    "CodingLegacySourceEvidenceError",
    "CodingLegacySourceEvidenceV1",
    "parse_coding_legacy_source_evidence",
    "read_coding_legacy_source_evidence",
]
