"""Read-only cross-check of frozen old management operations and Desired state."""

from loushang.harness.sdk_surface import _restore_identity


class CodingLegacyOperationEvidenceError(ValueError):
    """The old operation journal cannot prove settled Desired history."""


_restore_identity(CodingLegacyOperationEvidenceError, __name__, "loushang.coding.package_legacy_operation_evidence", set())
