"""Read-only proof that an old Instance journal has no live references."""


class CodingLegacyInstanceEvidenceError(ValueError):
    """Frozen old Instance references are not safe for first-B adoption."""
