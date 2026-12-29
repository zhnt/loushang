"""Body positions in inches. Yield native-independent items in reading order."""

from collections.abc import Iterator
from dataclasses import dataclass
from enum import Enum, auto

from loushang.ppt.document.layout import Page
from loushang.ppt.document.structured import Comparison

from .planning import GroupPage, PointLayout


class Role(Enum):
    POINT = auto()
    SHORT_POINT = auto()
    SIDE = auto()
    VALUE = auto()
    LABEL = auto()


@dataclass(frozen=True, slots=True)
class Rule:
    x: float
    y: float
    width: float
    height: float


@dataclass(frozen=True, slots=True)
class Text:
    x: float
    y: float
    width: float
    height: float
    text: str
    role: Role


def positions(page: Page | GroupPage, flow: PointLayout) -> Iterator[Rule | Text]:
    if isinstance(page, Page):
        for j, point in enumerate(page.points):
            if flow is PointLayout.LIST:
                y = 2.33 + 1.01 * j
                yield Rule(0.86, y + 0.29, 0.13, 0.13)
                yield Text(1.3, y, 11.24, 0.71, point, Role.POINT)
            else:
                x, y = 0.8 + 6.05 * (j % 2), 2.8 + 1.83 * (j // 2)
                yield Rule(x, y, 0.48, 0.065)
                yield Text(x, y + 0.18, 5.6, 0.87, point, Role.SHORT_POINT)
        return

    group = page.group
    if isinstance(group, Comparison):
        yield Rule(6.62, 2.59, 0.025, 3.45)
        for i, side in enumerate((group.left, group.right)):
            x = 0.8 + i * 6.26
            yield Text(x, 2.55, 5.34, 0.71, side.heading, Role.SIDE)
            for j, point in enumerate(side.points):
                yield Text(x, 3.53 + 0.89 * j, 5.34, 0.64, point, Role.SHORT_POINT)
        return

    stride = 11.76 / len(group.items)
    for i, metric in enumerate(group.items):
        x = 0.8 + stride * i
        yield Text(x, 3.05, stride - 0.22, 1.15, metric.value, Role.VALUE)
        yield Rule(x, 4.42, 0.58, 0.05)
        yield Text(x, 4.67, stride - 0.22, 0.62, metric.label, Role.LABEL)
