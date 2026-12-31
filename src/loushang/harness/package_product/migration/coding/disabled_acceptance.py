"""One-way Product acceptance of a reviewed disabled-only first-B snapshot."""

from __future__ import annotations

from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_package_epoch_layout,
)
from loushang.harness.package_product.migration.coding.disabled_review import (
    review_coding_first_b_disabled_only,
)
from loushang.harness.package_product.migration.coding.records import (
    _POSIX_DIAGNOSTICS as _POSIX_DIAGNOSTICS,
)
from loushang.harness.package_product.migration.coding.records import (
    CodingLegacyDisabledOnlyAcceptanceError as CodingLegacyDisabledOnlyAcceptanceError,
)
from loushang.harness.package_product.migration.coding.records import (
    CodingLegacyDisabledOnlyAcceptanceV1 as CodingLegacyDisabledOnlyAcceptanceV1,
)
from loushang.harness.package_product.migration.coding.records import (
    CodingLegacyDisabledOnlyReviewV1 as CodingLegacyDisabledOnlyReviewV1,
)
from loushang.harness.package_product.migration.coding.records import (
    bind_coding_legacy_disabled_acceptance,
)

_acceptance_journal = bind_coding_legacy_disabled_acceptance(
    review_coding_first_b_disabled_only, resolve_coding_package_epoch_layout,
)


accept_coding_first_b_disabled_only = _acceptance_journal.accept_review
read_coding_first_b_disabled_only_acceptance = _acceptance_journal.read_acceptance


__all__ = [
    "CodingLegacyDisabledOnlyAcceptanceError",
    "CodingLegacyDisabledOnlyAcceptanceV1",
    "accept_coding_first_b_disabled_only",
    "read_coding_first_b_disabled_only_acceptance",
]
