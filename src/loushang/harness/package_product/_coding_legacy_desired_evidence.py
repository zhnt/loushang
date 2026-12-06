"""Read old Coding desired intent from the authenticated first-B snapshot."""

from loushang.harness.sdk_surface import _restore_identity


class CodingLegacyDesiredError(ValueError):
    """Old desired intent cannot be projected without guessing."""


_restore_identity(CodingLegacyDesiredError, __name__, "loushang.coding.package_legacy_desired_evidence", set())
