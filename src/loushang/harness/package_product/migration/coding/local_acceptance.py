"""Durable Product acceptance of one reviewed old local Installation.

Acceptance records the operator's exact review choice. It does not authorize
Source publication, mutate Desired State, or run a Package transaction.
"""

from __future__ import annotations

from typing import Literal as Literal

from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_package_epoch_layout as resolve_coding_package_epoch_layout,
)
from loushang.harness.package_product.migration.coding.records import (
    _ACCEPTANCE_CODEC_ERROR_CODE as _ACCEPTANCE_CODEC_ERROR_CODE,
)
from loushang.harness.package_product.migration.coding.records import (
    _ACCEPTANCE_LABEL as _ACCEPTANCE_LABEL,
)
from loushang.harness.package_product.migration.coding.records import (
    CodingLegacyLocalAcceptanceError as CodingLegacyLocalAcceptanceError,
)
from loushang.harness.package_product.migration.coding.records import (
    CodingLegacyLocalAcceptanceV1 as CodingLegacyLocalAcceptanceV1,
)
from loushang.harness.package_product.migration.coding.records import (
    CodingLegacyLocalAdoptionReviewV1 as CodingLegacyLocalAdoptionReviewV1,
)
from loushang.harness.package_product.migration.coding.records import (
    bind_coding_legacy_local_acceptance,
)
from loushang.harness.package_product.migration.coding.review import (
    _BUILTINS as _BUILTINS,
)
from loushang.harness.package_product.migration.coding.review import _LOCAL_REVIEWS
from loushang.harness.package_product.migration.coding.review import (
    review_coding_legacy_installed_local_source as review_coding_legacy_installed_local_source,
)

_PRODUCT_ID = "coding"


_acceptance = bind_coding_legacy_local_acceptance(
    _LOCAL_REVIEWS, resolve_coding_package_epoch_layout,
)
_acceptance_protocol = _acceptance.bind
accept_coding_legacy_installed_local_review = _acceptance.accept_review
read_coding_legacy_installed_local_acceptance = _acceptance.read_acceptance
reopen_coding_legacy_installed_local_acceptance = _acceptance.reopen_acceptance


__all__ = [
    "CodingLegacyLocalAcceptanceError",
    "CodingLegacyLocalAcceptanceV1",
    "accept_coding_legacy_installed_local_review",
    "read_coding_legacy_installed_local_acceptance",
    "reopen_coding_legacy_installed_local_acceptance",
]
