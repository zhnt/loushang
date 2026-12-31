"""Compatibility exports for migration.coding.configured_source."""

from .migration.coding import configured_source as _impl
from .migration.coding.configured_source import __all__ as __all__

CodingLegacyLocalConfiguredSourceV1 = _impl.CodingLegacyLocalConfiguredSourceV1
CodingLegacySourceScope = _impl.CodingLegacySourceScope
match_coding_legacy_local_skill_configured_source = _impl.match_coding_legacy_local_skill_configured_source
