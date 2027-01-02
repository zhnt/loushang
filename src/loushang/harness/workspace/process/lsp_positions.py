"""Language Server Protocol coordinate validation and UTF-16 conversion."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Protocol


class _DocumentPosition(Protocol):
    @property
    def line(self) -> int: ...

    @property
    def character(self) -> int: ...


def to_lsp_position(
    content: str, position: _DocumentPosition, *, error_type: type[ValueError]
) -> dict[str, int]:
    lines = content.split("\n")
    if position.line > len(lines):
        raise error_type("line is outside the current document")
    line = lines[position.line - 1]
    if line.endswith("\r"):
        line = line[:-1]
    offset = position.character - 1
    if offset > len(line):
        raise error_type("character is outside the current line")
    utf16_character = len(line[:offset].encode("utf-16-le")) // 2
    return {"line": position.line - 1, "character": utf16_character}


def parse_lsp_range(
    raw_range: Mapping[str, object], *, error_type: type[Exception],
) -> tuple[tuple[int, int], tuple[int, int]]:
    def position(name: str) -> tuple[int, int]:
        raw = raw_range.get(name)
        if not isinstance(raw, Mapping):
            raise error_type(f"LSP range {name!r} must be an object")
        line = raw.get("line")
        character = raw.get("character")
        if (
            not isinstance(line, int)
            or isinstance(line, bool)
            or line < 0
            or not isinstance(character, int)
            or isinstance(character, bool)
            or character < 0
        ):
            raise error_type("LSP positions must be non-negative integers")
        return line, character

    start = position("start")
    end = position("end")
    if end < start:
        raise error_type("LSP range end precedes its start")
    return start, end


def from_lsp_position(
    content: str, value: tuple[int, int], *, error_type: type[Exception]
) -> tuple[int, int]:
    line_number, utf16_character = value
    lines = content.split("\n")
    if line_number >= len(lines):
        raise error_type("LSP result line is outside the target document")
    line = lines[line_number]
    if line.endswith("\r"):
        line = line[:-1]
    consumed = 0
    code_points = 0
    for character in line:
        if consumed == utf16_character:
            break
        width = len(character.encode("utf-16-le")) // 2
        if consumed + width > utf16_character:
            raise error_type("LSP position splits a UTF-16 surrogate pair")
        consumed += width
        code_points += 1
    if consumed != utf16_character:
        raise error_type("LSP result character is outside the target line")
    return line_number + 1, code_points + 1
