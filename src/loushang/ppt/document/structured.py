"""Immutable author content without layout, style or file references."""

from dataclasses import dataclass

from . import MAX_BYTES, Section, _line


@dataclass(frozen=True, slots=True)
class Comparison:
    heading: str
    left: Section
    right: Section

    def __post_init__(self) -> None:
        _line(self.heading)
        for side in (self.left, self.right):
            if type(side) is not Section or len(side.points) > 3:
                raise ValueError(
                    "Each comparison side needs a Section of 1 to 3 points"
                )


@dataclass(frozen=True, slots=True)
class Metric:
    label: str
    value: str

    def __post_init__(self) -> None:
        _line(self.label)
        _line(self.value)


@dataclass(frozen=True, slots=True)
class Metrics:
    heading: str
    items: tuple[Metric, ...]

    def __post_init__(self) -> None:
        _line(self.heading)
        if (
            type(self.items) is not tuple
            or not 2 <= len(self.items) <= 3
            or any(type(item) is not Metric for item in self.items)
        ):
            raise ValueError("Expected two or three Metric values")


def _lines(section: Section | Comparison | Metrics) -> tuple[str, ...]:
    if type(section) is Section:
        return (section.heading, *section.points)
    if type(section) is Comparison:
        return (section.heading, *_lines(section.left), *_lines(section.right))
    if type(section) is Metrics:
        return (
            section.heading,
            *(s for m in section.items for s in (m.label, m.value)),
        )
    raise ValueError("Unsupported document section")


@dataclass(frozen=True, slots=True)
class Document:
    title: str
    sections: tuple[Section | Comparison | Metrics, ...]

    def __post_init__(self) -> None:
        _line(self.title)
        if type(self.sections) is not tuple or not 1 <= len(self.sections) <= 12:
            raise ValueError("Expected a tuple of 1 to 12 sections")
        size = len(self.title.encode())
        for section in self.sections:
            size += sum(len(text.encode()) for text in _lines(section))
        if size > MAX_BYTES:
            raise ValueError("Document exceeds 16 KiB of text")
