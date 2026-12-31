"""Compatibility exports for migration.removed_review."""

from .migration import removed_review as _impl
from .migration.removed_review import _RemovalReviewT as _RemovalReviewT

LEGACY_REMOVAL_STORE_ROOTS = _impl.LEGACY_REMOVAL_STORE_ROOTS
LegacyRemovalEntryRecord = _impl.LegacyRemovalEntryRecord
LegacyRemovalFacts = _impl.LegacyRemovalFacts
LegacyRemovalReviewRecord = _impl.LegacyRemovalReviewRecord
LegacyRemovalSnapshot = _impl.LegacyRemovalSnapshot
_DOMAINS = _impl._DOMAINS
_ENTRY_SCHEMA = _impl._ENTRY_SCHEMA
_JOURNAL_DOMAINS = _impl._JOURNAL_DOMAINS
_REVIEW_SCHEMA = _impl._REVIEW_SCHEMA
_RemovalEntryEvidence = _impl._RemovalEntryEvidence
_SHAPE_CHANGED = _impl._SHAPE_CHANGED
_scalar_review_schema = _impl._scalar_review_schema
admit_legacy_removed_snapshot = _impl.admit_legacy_removed_snapshot
review_legacy_removed_snapshot = _impl.review_legacy_removed_snapshot
