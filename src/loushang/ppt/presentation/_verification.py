"""Compare self-generated PPTX bytes against the original page plan."""

from io import BytesIO

from pptx import Presentation

from loushang.ppt.document.layout import Page
from loushang.ppt.document.structured import Comparison
from loushang.ppt.layout.planning import GroupPage


def _body_text(page: Page | GroupPage) -> tuple[str, ...]:
    if isinstance(page, Page):
        return page.points
    group = page.group
    if isinstance(group, Comparison):
        return (
            group.left.heading,
            *group.left.points,
            group.right.heading,
            *group.right.points,
        )
    return tuple(text for item in group.items for text in (item.value, item.label))


def verify(data: bytes, title: str, pages: tuple[Page | GroupPage, ...]) -> None:
    deck = Presentation(BytesIO(data))
    if deck.slide_width is None or deck.slide_height is None:
        raise ValueError("Missing page dimensions")
    total = 1 + len(pages)
    if len(deck.slides) != total:
        raise ValueError("Slide count changed during serialization")
    for number, slide in enumerate(deck.slides, 1):
        folio = f"{number:02d}   /   {total:02d}"
        expected = [title, folio]
        if number > 1:
            page = pages[number - 2]
            expected = [
                f"{page.section:02d}",
                page.heading,
                *_body_text(page),
                title,
                folio,
            ]
        boxes: list[tuple[int, int, int, int]] = []
        actual = []
        for shape in slide.shapes:
            if not shape.has_text_frame or not shape.text_frame.text:
                continue
            actual.append(shape.text_frame.text)
            x, y = shape.left, shape.top
            right, bottom = x + shape.width, y + shape.height
            if not (
                0 <= x < right <= deck.slide_width
                and 0 <= y < bottom <= deck.slide_height
            ):
                raise ValueError("Text outside slide")
            if any(
                x < r and left < right and y < b and t < bottom
                for left, t, r, b in boxes
            ):
                raise ValueError("Overlapping text boxes")
            boxes.append((x, y, right, bottom))
        if actual != expected:
            raise ValueError("Slide content changed during serialization")
