"""Compatibility exports for gc.dependency_review."""

from .gc import dependency_review as _owner

Literal = _owner.Literal
PackageDependencyGcRepairReviewJournal = _owner.PackageDependencyGcRepairReviewJournal
PackageDependencyGcRepairReviewV1 = _owner.PackageDependencyGcRepairReviewV1
__all__ = _owner.__all__
_review_id = _owner._review_id
