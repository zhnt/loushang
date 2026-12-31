"""Strictly classify current pre-B Package binding heads from snapshot bytes."""

from loushang.harness.sdk_surface import _restore_module_identities


class CodingLegacyLockError(ValueError):
    """Old Package lock evidence is ambiguous or unsupported for migration."""


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_legacy_lock_evidence"
)
