"""Build an inert, snapshot-bound review record for one old local Installation."""

from __future__ import annotations

from functools import partial

from loushang.harness.package_product._coding_legacy_classification import (
    classify_coding_legacy_source_configuration as classify_coding_legacy_source_configuration,
)
from loushang.harness.package_product._coding_legacy_configured_source import (
    match_coding_legacy_local_skill_configured_source as match_coding_legacy_local_skill_configured_source,
)
from loushang.harness.package_product._coding_legacy_installation_inventory import (
    _BUILTINS as _BUILTINS,
)
from loushang.harness.package_product._coding_legacy_installation_inventory import (
    CodingLegacyInventoryError as CodingLegacyInventoryError,
)
from loushang.harness.package_product._coding_legacy_installation_inventory import (
    _legacy_inventory_reader,
)
from loushang.harness.package_product._coding_legacy_records import (
    CodingLegacyBuiltinIntentV1 as CodingLegacyBuiltinIntentV1,
)
from loushang.harness.package_product._coding_legacy_records import (
    CodingLegacyInstalledState as CodingLegacyInstalledState,
)
from loushang.harness.package_product._coding_legacy_records import (
    CodingLegacyLocalAdoptionReviewV1,
)
from loushang.harness.package_product._coding_legacy_records import (
    CodingScopedLegacyDisableV1 as CodingScopedLegacyDisableV1,
)
from loushang.harness.package_product._coding_legacy_records import (
    shared_coding_legacy_builtin_removal_operation_id as shared_coding_legacy_builtin_removal_operation_id,
)
from loushang.harness.package_product._coding_legacy_snapshot_member import (
    _snapshot_reader,
)
from loushang.harness.package_product._coding_source_snapshot import (
    _PROJECTION_NAME,
    _source_projection,
)
from loushang.harness.package_product._legacy_local_review import (
    LegacyLocalReviews,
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
