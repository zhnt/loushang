"""Compatibility exports for migration.local_review."""

from .migration import local_review as _impl
from .migration.local_review import _LayoutT as _LayoutT
from .migration.local_review import _LocalReviewT as _LocalReviewT

LegacyLocalReviewEvidence = _impl.LegacyLocalReviewEvidence
LegacyLocalReviewIdentity = _impl.LegacyLocalReviewIdentity
LegacyLocalReviewRecord = _impl.LegacyLocalReviewRecord
LegacyLocalReviewSelections = _impl.LegacyLocalReviewSelections
LegacyLocalReviews = _impl.LegacyLocalReviews
_LOCAL_REVIEW_DIGEST_FIELDS = _impl._LOCAL_REVIEW_DIGEST_FIELDS
_LegacyLocalLayout = _impl._LegacyLocalLayout
_OPTIONAL_LOCAL_REVIEW_WIRE_KEYS = _impl._OPTIONAL_LOCAL_REVIEW_WIRE_KEYS
_read_evidence = _impl._read_evidence
