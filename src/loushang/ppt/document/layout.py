"""Pagination that never drops a source point."""

from dataclasses import dataclass
from unicodedata import east_asian_width

from . import Outline

CAPACITY = 4


@dataclass(frozen=True, slots=True)
class Page:
    heading: str
    points: tuple[str, ...]
    section: int


def _fit(text: str, limit: int) -> None:
    if (
        sum(2 if east_asian_width(c) in "WFA" or c in "WM@" else 1 for c in text)
        > limit
    ):
        raise ValueError(f"Shorten the line to fit {limit} display units")


def paginate(outline: Outline, *, repair: bool = False) -> tuple[Page, ...]:
    _fit(outline.title, 28)
    pages = []
    for index, section in enumerate(outline.sections, 1):
        _fit(section.heading, 38)
        for point in section.points:
            _fit(point, 58)
        if not repair and len(section.points) > CAPACITY:
            raise ValueError(
                f"Section {index} is too dense. Use repair=True to paginate"
            )
        for start in range(0, len(section.points), CAPACITY):
            pages.append(
                Page(section.heading, section.points[start : start + CAPACITY], index)
            )
    return tuple(pages)
