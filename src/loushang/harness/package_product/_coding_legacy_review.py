"""Compatibility exports for migration.coding.review."""

from .migration.coding.review import _BUILTINS as _BUILTINS
from .migration.coding.review import _LOCAL_REVIEWS as _LOCAL_REVIEWS
from .migration.coding.review import (
    CodingLegacyBuiltinIntentV1 as CodingLegacyBuiltinIntentV1,
)
from .migration.coding.review import (
    CodingLegacyInstalledState as CodingLegacyInstalledState,
)
from .migration.coding.review import (
    CodingLegacyInventoryError as CodingLegacyInventoryError,
)
from .migration.coding.review import (
    CodingLegacyLocalAdoptionReviewV1 as CodingLegacyLocalAdoptionReviewV1,
)
from .migration.coding.review import (
    CodingScopedLegacyDisableV1 as CodingScopedLegacyDisableV1,
)
from .migration.coding.review import (
    classify_coding_legacy_source_configuration as classify_coding_legacy_source_configuration,
)
from .migration.coding.review import (
    match_coding_legacy_local_skill_configured_source as match_coding_legacy_local_skill_configured_source,
)
from .migration.coding.review import (
    review_coding_legacy_installed_local_source as review_coding_legacy_installed_local_source,
)
from .migration.coding.review import (
    shared_coding_legacy_builtin_removal_operation_id as shared_coding_legacy_builtin_removal_operation_id,
)

__all__ = [
    "CodingLegacyLocalAdoptionReviewV1",
    "review_coding_legacy_installed_local_source",
]
