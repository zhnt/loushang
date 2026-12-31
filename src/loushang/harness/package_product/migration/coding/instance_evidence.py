"""Read-only proof that an old Instance journal has no live references."""

from loushang.harness.sdk_surface import _restore_module_identities


class CodingLegacyInstanceEvidenceError(ValueError):
    """Frozen old Instance references are not safe for first-B adoption."""


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_legacy_instance_evidence"
)
