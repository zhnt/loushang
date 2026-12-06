"""Read-only proof that an old Instance journal has no live references."""

from loushang.harness.sdk_surface import _restore_identity


class CodingLegacyInstanceEvidenceError(ValueError):
    """Frozen old Instance references are not safe for first-B adoption."""


_restore_identity(CodingLegacyInstanceEvidenceError, __name__, "loushang.coding.package_legacy_instance_evidence", set())
