"""Compatibility exports for recovery.rollback."""

from .recovery import rollback as _impl

PosixPackagePluginRootReadOnlyStore = _impl.PosixPackagePluginRootReadOnlyStore
RecoveryReport = _impl.RecoveryReport
RetainedRevision = _impl.RetainedRevision
_LIMIT = _impl._LIMIT
_check_tree = _impl._check_tree
_release = _impl._release
observe = _impl.observe
