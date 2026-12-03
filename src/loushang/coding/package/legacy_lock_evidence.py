"""Strictly classify current pre-B Package binding heads from snapshot bytes."""


class CodingLegacyLockError(ValueError):
    """Old Package lock evidence is ambiguous or unsupported for migration."""
