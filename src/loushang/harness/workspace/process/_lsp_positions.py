"""Shared UTF-16/LSP and public code-point position conversion."""

from __future__ import annotations

from collections.abc import Mapping

from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.workspace.process import lsp_positions
from loushang.harness.workspace.process._lsp_model import (
    CodePosition,
    CodeRange,
    LspInvalidInputError,
    LspProtocolError,
)


def to_lsp_position(content: str, position: CodePosition) -> dict[str, int]:
    return lsp_positions.to_lsp_position(content, position, error_type=LspInvalidInputError)


def parse_lsp_range(
    raw_range: Mapping[str, object],
) -> tuple[tuple[int, int], tuple[int, int]]:
    return lsp_positions.parse_lsp_range(raw_range, error_type=LspProtocolError)


def to_public_range(
    content: str,
    value: tuple[tuple[int, int], tuple[int, int]],
) -> CodeRange:
    return CodeRange(
        start=to_public_position(content, value[0]),
        end=to_public_position(content, value[1]),
    )


def to_public_position(content: str, value: tuple[int, int]) -> CodePosition:
    line, character = lsp_positions.from_lsp_position(content, value, error_type=LspProtocolError)
    return CodePosition(line=line, character=character)


def fallback_public_range(
    value: tuple[tuple[int, int], tuple[int, int]],
) -> CodeRange:
    return CodeRange(
        start=CodePosition(line=value[0][0] + 1, character=value[0][1] + 1),
        end=CodePosition(line=value[1][0] + 1, character=value[1][1] + 1),
    )


__all__ = [
    "fallback_public_range",
    "parse_lsp_range",
    "to_lsp_position",
    "to_public_position",
    "to_public_range",
]


_restore_module_identities(globals(), __name__, "loushang.coding.lsp.positions")
