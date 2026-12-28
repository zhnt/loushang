"""Bounded, plain-text outline interchange."""

from dataclasses import dataclass
from unicodedata import category

MAX_BYTES = 16 * 1024


def _line(text: str) -> None:
    if not isinstance(text, str) or not 1 <= len(text) <= 160 or text != text.strip():
        raise ValueError("Expected a trimmed line of 1 to 160 characters")
    if any(
        category(c) in {"Cc", "Cf", "Cs", "Zl", "Zp"} or c in "\ufffe\uffff"
        for c in text
    ):
        raise ValueError("Invalid outline character")


@dataclass(frozen=True, slots=True)
class Section:
    heading: str
    points: tuple[str, ...]

    def __post_init__(self) -> None:
        _line(self.heading)
        if type(self.points) is not tuple or not 1 <= len(self.points) <= 12:
            raise ValueError("A section needs 1 to 12 points")
        for point in self.points:
            _line(point)


@dataclass(frozen=True, slots=True)
class Outline:
    title: str
    sections: tuple[Section, ...]

    def __post_init__(self) -> None:
        _line(self.title)
        if (
            type(self.sections) is not tuple
            or not 1 <= len(self.sections) <= 12
            or not all(isinstance(s, Section) for s in self.sections)
        ):
            raise ValueError("Expected 1 to 12 sections")
        if len(self.text().encode()) > MAX_BYTES:
            raise ValueError("Outline exceeds 16 KiB")

    def text(self) -> str:
        return "\n\n".join(
            [self.title, *("\n".join((s.heading, *s.points)) for s in self.sections)]
        )


def parse_outline(source: str) -> Outline:
    """A title line, then blank-separated blocks of heading and points."""
    if (
        not isinstance(source, str)
        or len(source) > MAX_BYTES
        or len(source.encode()) > MAX_BYTES
    ):
        raise ValueError("Expected at most 16 KiB of UTF-8 text")
    lines = source.replace("\r\n", "\n").replace("\r", "\n").strip(" \n").split("\n")
    blocks: list[list[str]] = [[]]
    for line in lines:
        if line.strip(" "):
            blocks[-1].append(line.strip(" "))
        elif blocks[-1]:
            blocks.append([])
    if len(blocks[0]) != 1:
        raise ValueError("Separate the title from the first section with a blank line")
    return Outline(blocks[0][0], tuple(Section(b[0], tuple(b[1:])) for b in blocks[1:]))
