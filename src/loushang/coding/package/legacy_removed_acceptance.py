"""Durable Product acceptance of one frozen old local removal review."""

from __future__ import annotations

from loushang.harness.package_product._legacy_local_migration import (
    _FirstAcceptanceEnvelope,
    _FirstAcceptanceJournal,
    _FirstAcceptanceRecord,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)

from .epoch_layout import (
    resolve_coding_package_epoch_layout,
)
from .legacy_disabled_acceptance import _POSIX_DIAGNOSTICS
from .legacy_removed_review import (
    CodingLegacyRemovedReviewV1,
    review_coding_first_b_removed_local,
)


class CodingLegacyRemovedAcceptanceError(RuntimeError):
    """The accepted old removal does not match the frozen Product input."""


_envelope = _FirstAcceptanceEnvelope(
    invalid_message="Invalid Coding old removal acceptance",
    invalid_code="coding_removed_acceptance_invalid",
    version_error="Unsupported old removal acceptance version",
    identity_error="Old removal acceptance identity changed",
)


@compatibility_record
class CodingLegacyRemovedAcceptanceV1(
    _FirstAcceptanceRecord[CodingLegacyRemovedReviewV1]
):
    review: CodingLegacyRemovedReviewV1

    _envelope = _envelope
    _review_type = CodingLegacyRemovedReviewV1
    _review_required = "Old local removal review is required"


_acceptance_journal = _FirstAcceptanceJournal(
    review=review_coding_first_b_removed_local,
    resolve_epoch=resolve_coding_package_epoch_layout,
    filename="legacy-removed-acceptance.jsonl",
    record_type=CodingLegacyRemovedAcceptanceV1,
    error_type=CodingLegacyRemovedAcceptanceError,
    directory_label="Old removal Product state directory",
    posix=_POSIX_DIAGNOSTICS,
    changed_review="Old removal review ID changed",
    accept_conflict="Old removal acceptance conflicts with prior review",
    read_conflict="Old removal acceptance conflicts with first-B review",
    postcheck="combined",
)


accept_coding_first_b_removed_local = _acceptance_journal.accept_review
read_coding_first_b_removed_local_acceptance = _acceptance_journal.read_acceptance


__all__ = [
    "CodingLegacyRemovedAcceptanceError",
    "CodingLegacyRemovedAcceptanceV1",
    "accept_coding_first_b_removed_local",
    "read_coding_first_b_removed_local_acceptance",
]
