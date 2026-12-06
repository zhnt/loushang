"""Strictly classify current pre-B Package binding heads from snapshot bytes."""

from loushang.harness.sdk_surface import _restore_identity


class CodingLegacyLockError(ValueError):
    """Old Package lock evidence is ambiguous or unsupported for migration."""


_restore_identity(CodingLegacyLockError, __name__, "loushang.coding.package_legacy_lock_evidence", set())
