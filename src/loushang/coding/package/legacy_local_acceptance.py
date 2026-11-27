"""Durable Product acceptance of one reviewed old local Installation.

Acceptance records the operator's exact review choice. It does not authorize
Source publication, mutate Desired State, or run a Package transaction.
"""

from __future__ import annotations

from functools import partial
from typing import Literal

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product._legacy_local_migration import (
    LegacyLocalAcceptanceRecord,
    _FirstAcceptanceEnvelope,
    _LocalAcceptanceProtocol,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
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


def accept_coding_legacy_installed_local_review(
    lifecycle: CodingPluginLifecycleStateLayout,
    epoch_runtime: PackageProductPosixFencedRuntimeOwner,
    *,
    plugin_id: str,
    policy_revision: str,
    accepted_review_id: str,
    resource_kind: Literal["skill", "prompt", "theme"] = "skill",
) -> CodingLegacyLocalAcceptanceV1:
    """Accept one exact current review while that Installation is untouched in B."""

    return _acceptance_protocol(
        lifecycle, epoch_runtime, plugin_id=plugin_id, policy_revision=policy_revision
    ).accept_review(accepted_review_id, resource_kind)


def reopen_coding_legacy_installed_local_acceptance(
    lifecycle: CodingPluginLifecycleStateLayout,
    epoch_runtime: PackageProductPosixFencedRuntimeOwner,
    *,
    plugin_id: str,
    policy_revision: str,
) -> CodingLegacyLocalAcceptanceV1 | None:
    """Reopen a receipt against frozen first-B evidence without live Source."""

    return _acceptance_protocol(
        lifecycle, epoch_runtime, plugin_id=plugin_id, policy_revision=policy_revision
    ).read_acceptance()


def read_coding_legacy_installed_local_acceptance(
    lifecycle: CodingPluginLifecycleStateLayout,
    epoch_runtime: PackageProductPosixFencedRuntimeOwner,
    *,
    plugin_id: str,
    policy_revision: str,
) -> CodingLegacyLocalAcceptanceV1 | None:
    """Additionally require that the original live Source still matches."""

    return _acceptance_protocol(
        lifecycle, epoch_runtime, plugin_id=plugin_id, policy_revision=policy_revision
    ).read_acceptance(check_live=True)


def _acceptance_protocol(
    lifecycle: CodingPluginLifecycleStateLayout,
    epoch_runtime: PackageProductPosixFencedRuntimeOwner,
    *,
    plugin_id: str,
    policy_revision: str,
) -> _LocalAcceptanceProtocol[
    CodingPluginLifecycleStateLayout, CodingLegacyLocalAdoptionReviewV1, CodingLegacyLocalAcceptanceV1
]:
    return _LocalAcceptanceProtocol(
        epoch_runtime,
        CodingLegacyLocalAcceptanceError,
        _ACCEPTANCE_LABEL,
        _MAX_ACCEPTANCE_BYTES,
        _MAX_DESIRED_BYTES,
        product_id=_PRODUCT_ID,
        record_type=CodingLegacyLocalAcceptanceV1,
        resolve_epoch=partial(resolve_coding_package_epoch_layout, lifecycle),
        reviews=_LOCAL_REVIEWS,
        layout=lifecycle,
        plugin_id=plugin_id,
        policy_revision=policy_revision,
    )


__all__ = [
    "CodingLegacyLocalAcceptanceError",
    "CodingLegacyLocalAcceptanceV1",
    "accept_coding_legacy_installed_local_review",
    "read_coding_legacy_installed_local_acceptance",
    "reopen_coding_legacy_installed_local_acceptance",
]
