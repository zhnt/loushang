"""Durable Product acceptance of one reviewed old local Installation.

Acceptance records the operator's exact review choice. It does not authorize
Source publication, mutate Desired State, or run a Package transaction.
"""

from __future__ import annotations

from typing import Literal

from loushang.harness.package_product._legacy_local_migration import (
    LegacyLocalAcceptance,
    LegacyLocalAcceptanceRecord,
    _FirstAcceptanceEnvelope,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)

from .epoch_layout import (
    resolve_coding_package_epoch_layout as resolve_coding_package_epoch_layout,
)
from .legacy_review import (
    _BUILTINS as _BUILTINS,
)
from .legacy_review import (
    _LOCAL_REVIEWS,
    CodingLegacyLocalAdoptionReviewV1,
)
from .legacy_review import (
    review_coding_legacy_installed_local_source as review_coding_legacy_installed_local_source,
)

_MAX_ACCEPTANCE_BYTES = 1024 * 1024
_MAX_DESIRED_BYTES = 32 * 1024 * 1024


_PRODUCT_ID = "coding"
_ACCEPTANCE_LABEL = "Coding legacy local"
_ACCEPTANCE_CODEC_ERROR_CODE = "coding_legacy_local_acceptance_invalid"


class CodingLegacyLocalAcceptanceError(RuntimeError):
    """An operator review choice or its Product receipt is inconsistent."""


@compatibility_record
class CodingLegacyLocalAcceptanceV1(
    LegacyLocalAcceptanceRecord[CodingLegacyLocalAdoptionReviewV1]
):
    review: CodingLegacyLocalAdoptionReviewV1
    resource_kind: Literal["skill", "prompt", "theme"] = "skill"

    _label = _ACCEPTANCE_LABEL
    _review_type = CodingLegacyLocalAdoptionReviewV1
    _review_required = f"{_ACCEPTANCE_LABEL} review is required"
    _envelope = _FirstAcceptanceEnvelope(
        invalid_message=f"Invalid {_ACCEPTANCE_LABEL} acceptance",
        invalid_code=_ACCEPTANCE_CODEC_ERROR_CODE,
        version_error=f"Unsupported {_ACCEPTANCE_LABEL} acceptance version",
        identity_error=f"{_ACCEPTANCE_LABEL} acceptance identity changed",
    )

    @classmethod
    def _check_review(cls, review: CodingLegacyLocalAdoptionReviewV1) -> None:
        if any(item.plugin_id not in _BUILTINS for item in review.disabled_plugins):
            raise ValueError("Legacy local adoption supports built-in disables only")


_acceptance = LegacyLocalAcceptance(
    error_type=CodingLegacyLocalAcceptanceError,
    label=_ACCEPTANCE_LABEL,
    max_acceptance_bytes=_MAX_ACCEPTANCE_BYTES,
    max_desired_bytes=_MAX_DESIRED_BYTES,
    product_id=_PRODUCT_ID,
    record_type=CodingLegacyLocalAcceptanceV1,
    resolve_epoch=resolve_coding_package_epoch_layout,
    reviews=_LOCAL_REVIEWS,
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
