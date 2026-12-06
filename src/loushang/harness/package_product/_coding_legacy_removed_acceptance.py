"""Durable Product acceptance of one frozen old local removal review."""

from __future__ import annotations

from loushang.harness.package_product._coding_legacy_records import (
    CodingLegacyRemovedAcceptanceError,
    CodingLegacyRemovedAcceptanceV1,
    bind_coding_legacy_removed_acceptance,
)
from loushang.harness.package_product._coding_legacy_records import (
    CodingLegacyRemovedReviewV1 as CodingLegacyRemovedReviewV1,
)
from loushang.harness.package_product._coding_legacy_removed_review import (
    review_coding_first_b_removed_local,
)
from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_package_epoch_layout,
)

_acceptance_journal = bind_coding_legacy_removed_acceptance(
    review_coding_first_b_removed_local, resolve_coding_package_epoch_layout,
)


accept_coding_first_b_removed_local = _acceptance_journal.accept_review
read_coding_first_b_removed_local_acceptance = _acceptance_journal.read_acceptance


__all__ = [
    "CodingLegacyRemovedAcceptanceError",
    "CodingLegacyRemovedAcceptanceV1",
    "accept_coding_first_b_removed_local",
    "read_coding_first_b_removed_local_acceptance",
]
