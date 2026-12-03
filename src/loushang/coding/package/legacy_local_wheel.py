"""Reacquire one exact legacy local Plugin tree as a Product Wheel candidate."""

from __future__ import annotations

from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)
from loushang.harness.resources.packages.product_legacy_source_wheel import (
    _LegacyLocalWheelFields,
)


@compatibility_record
class CodingLegacyLocalWheelCandidateV1(_LegacyLocalWheelFields):
    """Inert bytes; only a later Product policy can authorize publication."""


__all__ = ["CodingLegacyLocalWheelCandidateV1"]
