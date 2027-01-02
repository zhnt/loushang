"""Read old Coding desired intent from the authenticated first-B snapshot."""

from loushang.harness.sdk_surface import _restore_module_identities


class CodingLegacyDesiredError(ValueError):
    """Old desired intent cannot be projected without guessing."""


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_legacy_desired_evidence"
)
