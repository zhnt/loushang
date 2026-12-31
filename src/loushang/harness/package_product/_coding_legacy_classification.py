"""Compatibility exports for migration.coding.classification."""

from .migration.coding.classification import _CLASSIFIER as _CLASSIFIER
from .migration.coding.classification import (
    CodingLegacySourceConfigurationV1 as CodingLegacySourceConfigurationV1,
)
from .migration.coding.classification import (
    CodingLegacyWorkspaceClassificationV1 as CodingLegacyWorkspaceClassificationV1,
)
from .migration.coding.classification import (
    CodingLegacyWorkspaceKindV1 as CodingLegacyWorkspaceKindV1,
)
from .migration.coding.classification import (
    CodingScopedLegacyDisableV1 as CodingScopedLegacyDisableV1,
)
from .migration.coding.classification import CodingSourceScopeV1 as CodingSourceScopeV1
from .migration.coding.classification import (
    _bind_legacy_workspace_classification as _bind_legacy_workspace_classification,
)
from .migration.coding.classification import (
    classify_coding_legacy_source_configuration as classify_coding_legacy_source_configuration,
)
from .migration.coding.classification import (
    classify_coding_legacy_workspace as classify_coding_legacy_workspace,
)

__all__ = [
    "CodingLegacySourceConfigurationV1",
    "CodingLegacyWorkspaceClassificationV1",
    "CodingLegacyWorkspaceKindV1",
    "CodingScopedLegacyDisableV1",
    "classify_coding_legacy_source_configuration",
    "classify_coding_legacy_workspace",
]
