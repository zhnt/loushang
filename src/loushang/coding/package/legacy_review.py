"""Build an inert, snapshot-bound review record for one old local Installation."""

from __future__ import annotations

from dataclasses import field
from functools import partial
from typing import TYPE_CHECKING

from loushang.harness.package_product._legacy_inventory import (
    legacy_fence_removal_operation_id,
    legacy_review_scalar_schema,
)
from loushang.harness.package_product._legacy_local_review import (
    LegacyLocalReviewRecord,
    LegacyLocalReviews,
)
from loushang.harness.package_product._plugin_bootstrap import ReviewedPluginChoices
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)
from loushang.harness.resources.packages.product_legacy_source_wheel import (
    LEGACY_SOURCE_WHEEL_FILENAME as _WHEEL_NAME,
)

from .legacy_classification import (
    CodingScopedLegacyDisableV1,
)
from .legacy_classification import (
    classify_coding_legacy_source_configuration as classify_coding_legacy_source_configuration,
)
from .legacy_configured_source import (
    match_coding_legacy_local_skill_configured_source as match_coding_legacy_local_skill_configured_source,
)
from .legacy_installation_inventory import (
    _BUILTINS as _BUILTINS,
)
from .legacy_installation_inventory import (
    CodingLegacyBuiltinIntentV1,
    CodingLegacyInstalledState,
    _legacy_inventory_reader,
)
from .legacy_installation_inventory import (
    CodingLegacyInventoryError as CodingLegacyInventoryError,
)
from .legacy_snapshot_member import _snapshot_reader
from .source_snapshot import _PROJECTION_NAME, _source_projection

if TYPE_CHECKING:
    from .legacy_builtin_review import CodingLegacyBuiltinOnlyReviewV1


def shared_coding_legacy_builtin_removal_operation_id(
    first_fence_id: str, plugin_id: str
) -> str:
    """Use one tombstone across separately reviewed active local Installations."""
    return legacy_fence_removal_operation_id(
        first_fence_id,
        plugin_id,
        builtin_ids=_BUILTINS,
        prefix="coding-legacy-builtin-remove:",
        domain="loushang.coding-legacy-builtin-removal/v1",
        invalid_identity="Coding legacy builtin removal identity is invalid",
    )


@compatibility_record
class CodingLegacyLocalAdoptionReviewV1(LegacyLocalReviewRecord):
    """Exact inputs to show an operator; this grants no publication authority."""

    desired_state: CodingLegacyInstalledState
    disabled_plugins: tuple[CodingScopedLegacyDisableV1, ...] = ()
    builtin_intent: tuple[CodingLegacyBuiltinIntentV1, ...] = ()
    removed_builtin_ids: tuple[str, ...] = ()
    configured_plugin_source_scope: str | None = None
    review_id: str = field(init=False)

    _review_label = "Coding legacy review"
    _wheel_name = _WHEEL_NAME
    _builtin_ids = _BUILTINS
    _disable_type = CodingScopedLegacyDisableV1
    _builtin_intent_type = CodingLegacyBuiltinIntentV1

    _fence_removal_operation = staticmethod(shared_coding_legacy_builtin_removal_operation_id)


CodingLegacyLocalAdoptionReviewV1._schema = legacy_review_scalar_schema(
    CodingLegacyLocalAdoptionReviewV1,
    "disabled_plugins",
    "builtin_intent",
    "removed_builtin_ids",
    "configured_plugin_source_scope",
    "review_id",
)


def _reviewed_local_builtin_choices(
    review: CodingLegacyLocalAdoptionReviewV1 | CodingLegacyBuiltinOnlyReviewV1,
) -> ReviewedPluginChoices:
    return ReviewedPluginChoices.from_review(
        review,
        operation_id_for=review.removed_builtin_operation_id,
    )


_LOCAL_REVIEWS = LegacyLocalReviews(
    open_snapshot=partial(_snapshot_reader, require_current=True),
    inventory_reader=_legacy_inventory_reader,
    source_member=_PROJECTION_NAME,
    inventory_error=CodingLegacyInventoryError,
    label="Coding",
    review_type=CodingLegacyLocalAdoptionReviewV1,
    source_projection=_source_projection,
)
review_coding_legacy_installed_local_source = _LOCAL_REVIEWS.read_live


__all__ = [
    "CodingLegacyLocalAdoptionReviewV1",
    "review_coding_legacy_installed_local_source",
]
