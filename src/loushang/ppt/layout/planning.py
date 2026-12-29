"""Resolve groups and point flow before any native dependencies are loaded."""

from dataclasses import dataclass
from enum import Enum

from loushang.ppt.document import Section
from loushang.ppt.document.layout import Page, paginate_section, require_fit
from loushang.ppt.document.structured import Comparison, Document, Metrics


class PointLayout(Enum):
    LIST = "list"
    COLUMNS = "columns"


@dataclass(frozen=True, slots=True)
class GroupPage:
    section: int
    group: Comparison | Metrics

    @property
    def heading(self) -> str:
        return self.group.heading


@dataclass(frozen=True, slots=True)
class Plan:
    title: str
    pages: tuple[Page | GroupPage, ...]
    point_layout: PointLayout


def plan(
    document: Document,
    *,
    point_layout: PointLayout = PointLayout.LIST,
    repair: bool = False,
) -> Plan:
    if type(document) is not Document:
        raise ValueError("Expected a Document")
    if not isinstance(point_layout, PointLayout) or type(repair) is not bool:
        raise ValueError("Expected a PointLayout and a boolean repair flag")
    require_fit(document.title, 28)
    pages: list[Page | GroupPage] = []
    for index, section in enumerate(document.sections, 1):
        if isinstance(section, Section):
            limit = 26 if point_layout is PointLayout.COLUMNS else 58
            pages.extend(
                paginate_section(section, index, repair=repair, point_limit=limit)
            )
            continue
        require_fit(section.heading, 38)
        if isinstance(section, Comparison):
            for side in (section.left, section.right):
                require_fit(side.heading, 22)
                for point in side.points:
                    require_fit(point, 26)
        else:
            for metric in section.items:
                require_fit(metric.value, 9)
                require_fit(metric.label, 18)
        pages.append(GroupPage(index, section))
    return Plan(document.title, tuple(pages), point_layout)
