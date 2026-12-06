"""First-B review of scoped legacy disables without adoption authority."""

from __future__ import annotations

from typing import Literal as Literal

from loushang.harness.config.agent import SettingsManager
from loushang.harness.package_product._coding_legacy_records import (
    CodingLegacyDisabledOnlyReviewError,
    CodingLegacyDisabledOnlyReviewV1,
)
from loushang.harness.package_product._coding_legacy_records import (
    CodingScopedLegacyDisableV1 as CodingScopedLegacyDisableV1,
)
from loushang.harness.package_product._coding_legacy_source_evidence import (
    _legacy_snapshot_review,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.sdk_surface import _restore_identity


def review_coding_first_b_disabled_only(
    lifecycle: CodingPluginLifecycleStateLayout,
    epoch_runtime: PackageProductPosixFencedRuntimeOwner,
    *,
    settings_manager: SettingsManager,
) -> CodingLegacyDisabledOnlyReviewV1:
    """Review only the immutable first-fence snapshot, never live settings."""

    if not isinstance(settings_manager, SettingsManager):
        raise TypeError("Coding legacy settings owner is required")
    return _legacy_snapshot_review(lifecycle, epoch_runtime, settings_manager).disabled_only(
        review_error=CodingLegacyDisabledOnlyReviewError,
        review_type=CodingLegacyDisabledOnlyReviewV1,
    )


__all__ = [
    "CodingLegacyDisabledOnlyReviewError",
    "CodingLegacyDisabledOnlyReviewV1",
    "review_coding_first_b_disabled_only",
]


_restore_identity(review_coding_first_b_disabled_only, __name__, "loushang.coding.package_legacy_disabled_review", set())
