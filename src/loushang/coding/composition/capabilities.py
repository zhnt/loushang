"""Public Coding Product capability identities."""

from loushang.coding import _CODING_ARCH_CAPABILITY as CODING_ARCH_CAPABILITY
from loushang.coding import _CODING_LSP_CAPABILITY as CODING_LSP_CAPABILITY
from loushang.coding.composition.sets import resolve_coding_composition_set

coding_capability_mount_mode = resolve_coding_composition_set("coding-architecture").read_mount_mode

__all__ = ["CODING_ARCH_CAPABILITY", "CODING_LSP_CAPABILITY", "coding_capability_mount_mode"]
