"""Read frozen pre-B Coding settings without trusting mutable current settings."""

from __future__ import annotations

import json
from dataclasses import dataclass

from loushang.harness.package_product._coding_legacy_classification import (
    CodingLegacySourceConfigurationV1,
    classify_coding_legacy_source_configuration,
)
from loushang.harness.package_product._coding_legacy_installation_inventory import (
    _legacy_inventory_reader,
)
from loushang.harness.package_product._coding_legacy_operation_evidence import (
    CodingLegacyOperationEvidenceError,
)
from loushang.harness.package_product._coding_legacy_snapshot_member import (
    _snapshot_reader,
)
from loushang.harness.package_product._coding_source_snapshot import _source_projection
from loushang.harness.package_product._legacy_local_migration import (
    LegacySourceEvidenceReader,
)
from loushang.harness.sdk_surface import _restore_identity

_MAX_PROJECTION_BYTES = 8 * 1024 * 1024


class CodingLegacySourceEvidenceError(ValueError):
    """The first-B Source settings projection cannot be trusted."""


@dataclass(frozen=True, slots=True)
class CodingLegacySourceEvidenceV1:
    projection_bytes: bytes
    classification: CodingLegacySourceConfigurationV1
    projection_digest: str

    def source_patch(self, scope: str) -> dict[str, object]:
        """Return a detached copy; callers cannot mutate authenticated bytes."""

        if scope not in ("global", "project"):
            raise ValueError("Coding legacy Source scope is invalid")
        projection = json.loads(self.projection_bytes)
        return projection["scopes"][scope]["sourcePatch"]


_source_evidence = LegacySourceEvidenceReader(
    open_snapshot=_snapshot_reader,
    projection=_source_projection,
    classify=classify_coding_legacy_source_configuration,
    record_type=CodingLegacySourceEvidenceV1,
    error_type=CodingLegacySourceEvidenceError,
    maximum_bytes=_MAX_PROJECTION_BYTES,
    inventory_reader=_legacy_inventory_reader,
    operation_error=CodingLegacyOperationEvidenceError,
)
read_coding_legacy_source_evidence = _source_evidence.read
parse_coding_legacy_source_evidence = _source_evidence.parse
_legacy_snapshot_review = _source_evidence.snapshot_review


__all__ = [
    "CodingLegacySourceEvidenceError",
    "CodingLegacySourceEvidenceV1",
    "parse_coding_legacy_source_evidence",
    "read_coding_legacy_source_evidence",
]


_seen_exports: set[int] = set()
for _export in (
    CodingLegacySourceEvidenceError,
    CodingLegacySourceEvidenceV1,
):
    _restore_identity(_export, __name__, "loushang.coding.package_legacy_source_evidence", _seen_exports)
