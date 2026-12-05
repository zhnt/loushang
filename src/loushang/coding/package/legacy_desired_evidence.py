"""Read old Coding desired intent from the authenticated first-B snapshot."""


class CodingLegacyDesiredError(ValueError):
    """Old desired intent cannot be projected without guessing."""
