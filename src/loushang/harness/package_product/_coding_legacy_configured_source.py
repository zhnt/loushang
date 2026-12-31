"""Compatibility exports for migration.coding.configured_source."""

from .migration.coding.configured_source import (
    CodingLegacyLocalConfiguredSourceV1 as CodingLegacyLocalConfiguredSourceV1,
)
from .migration.coding.configured_source import (
    CodingLegacySourceScope as CodingLegacySourceScope,
)
from .migration.coding.configured_source import (
    match_coding_legacy_local_skill_configured_source as match_coding_legacy_local_skill_configured_source,
)

__all__ = [
    "CodingLegacyLocalConfiguredSourceV1",
    "CodingLegacySourceScope",
    "match_coding_legacy_local_skill_configured_source",
]
