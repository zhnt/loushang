"""One-way Product acceptance of a frozen builtin-only migration review."""

from __future__ import annotations

from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_package_epoch_layout,
)
from loushang.harness.package_product.migration.coding.builtin_review import (
    review_coding_first_b_builtin_only,
)
from loushang.harness.package_product.migration.coding.records import (
    CodingLegacyBuiltinOnlyAcceptanceError as CodingLegacyBuiltinOnlyAcceptanceError,
)
from loushang.harness.package_product.migration.coding.records import (
    CodingLegacyBuiltinOnlyAcceptanceV1 as CodingLegacyBuiltinOnlyAcceptanceV1,
)
from loushang.harness.package_product.migration.coding.records import (
    CodingLegacyBuiltinOnlyReviewV1 as CodingLegacyBuiltinOnlyReviewV1,
)
from loushang.harness.package_product.migration.coding.records import (
    bind_coding_legacy_builtin_acceptance,
)
from loushang.harness.resources.packages.plugin_lifecycle._windows_product_receipt import (
    _receipt_io,
)

_acceptance_journal = bind_coding_legacy_builtin_acceptance(
    review_coding_first_b_builtin_only, resolve_coding_package_epoch_layout, _receipt_io,
)


accept_coding_first_b_builtin_only = _acceptance_journal.accept_review
read_coding_first_b_builtin_only_acceptance = _acceptance_journal.read_acceptance


__all__ = [
    "CodingLegacyBuiltinOnlyAcceptanceError",
    "CodingLegacyBuiltinOnlyAcceptanceV1",
    "accept_coding_first_b_builtin_only",
    "read_coding_first_b_builtin_only_acceptance",
]
