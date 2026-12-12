"""Coding Product authority for exact Plugin-owned Tool identities."""

from __future__ import annotations

from loushang.coding.arch._plugin_tool_owner import CodingArchToolOwner
from loushang.coding.lsp._plugin_tool_owner import CodingLspToolOwner
from loushang.coding.package.worker_tool_identity import (
    CODING_WORKER_QUERY_TOOL_NAME,
)
from loushang.coding.resources.tool_pack import CODING_RESERVED_BASE_TOOL_NAMES

CODING_LSP_EXACT_OWNER_TOOL_NAMES = CodingLspToolOwner._tool_names
CODING_ARCH_EXACT_OWNER_TOOL_NAMES = CodingArchToolOwner._tool_names
CODING_EXACT_OWNER_TOOL_NAMES: tuple[str, ...] = (
    *CODING_RESERVED_BASE_TOOL_NAMES,
    *CODING_LSP_EXACT_OWNER_TOOL_NAMES,
    *CODING_ARCH_EXACT_OWNER_TOOL_NAMES,
    CODING_WORKER_QUERY_TOOL_NAME,
)


__all__ = [
    "CODING_EXACT_OWNER_TOOL_NAMES",
    "CODING_ARCH_EXACT_OWNER_TOOL_NAMES",
    "CODING_LSP_EXACT_OWNER_TOOL_NAMES",
]
