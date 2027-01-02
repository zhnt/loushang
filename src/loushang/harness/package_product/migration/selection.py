"""Shared values for the ordered legacy settings selection."""

from typing import Literal

LegacySourceScope = Literal["global", "project"]
LegacySourceSelection = tuple[tuple[tuple[LegacySourceScope, str], ...], tuple[str, ...]]

# Original pre-B builtin identities used by inventory, review and Source reservation.
CODING_LEGACY_BUILTIN_IDS = frozenset(
    {"coding.base", "coding.lsp.default", "coding.arch.default"}
)
