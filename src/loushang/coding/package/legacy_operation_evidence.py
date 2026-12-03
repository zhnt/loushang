"""Read-only cross-check of frozen old management operations and Desired state."""


class CodingLegacyOperationEvidenceError(ValueError):
    """The old operation journal cannot prove settled Desired history."""
