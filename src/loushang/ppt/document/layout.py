"""Pagination that never drops a source point."""

from dataclasses import dataclass
from unicodedata import east_asian_width

from . import Outline, Section

CAPACITY = 4


@dataclass(frozen=True, slots=True)
class Page:
    heading: str
    points: tuple[str, ...]
    section: int


def require_fit(text: str, limit: int) -> None:
    if (
        sum(2 if east_asian_width(c) in "WFA" or c in "WM@" else 1 for c in text)
        > limit
    ):
        raise ValueError(f"Shorten the line to fit {limit} display units")


def paginate_section(
    section: Section, index: int, *, repair: bool, point_limit: int = 58
) -> tuple[Page, ...]:
    require_fit(section.heading, 38)
    for point in section.points:
        require_fit(point, point_limit)
    if not repair and len(section.points) > CAPACITY:
        raise ValueError(f"Section {index} is too dense. Use repair=True to paginate")
    return tuple(
        Page(section.heading, section.points[start : start + CAPACITY], index)
        for start in range(0, len(section.points), CAPACITY)
    )


def paginate(outline: Outline, *, repair: bool = False) -> tuple[Page, ...]:
    if not isinstance(outline, Outline):
        raise ValueError("Expected an Outline")
    require_fit(outline.title, 28)
    return tuple(
        page
        for index, section in enumerate(outline.sections, 1)
        for page in paginate_section(section, index, repair=repair)
    )
