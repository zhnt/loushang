"""Read-only cross-check of frozen old management operations and Desired state."""

from loushang.harness.sdk_surface import _restore_module_identities


class CodingLegacyOperationEvidenceError(ValueError):
    """The old operation journal cannot prove settled Desired history."""


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_legacy_operation_evidence"
)
