"""Compatibility exports for migration.data_admission."""

from .migration import data_admission as _impl
from .migration.data_admission import _LayoutT as _LayoutT

LegacyDataSnapshotAdmission = _impl.LegacyDataSnapshotAdmission
_verify_legacy_data_wheels = _impl._verify_legacy_data_wheels
