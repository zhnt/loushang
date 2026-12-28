"""A widescreen theme with native text, rules and a stepped cover motif."""

from io import BytesIO

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.presentation import Presentation as Deck
from pptx.slide import Slide
from pptx.util import Inches, Pt

from loushang.ppt.document.layout import Page

INK = "102D34"
TEAL = "00695F"
MINT = "9AEACE"
PAPER = "F5F6F1"


def _block(slide: Slide, x: float, y: float, w: float, h: float, color: str) -> None:
    shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor.from_string(color)
    shape.line.fill.background()
    shape.shadow.inherit = False


def _label(
    slide: Slide,
    text: str,
    x: float,
    y: float,
    w: float,
    h: float,
    size: int,
    color: str,
    *,
    bold: bool = False,
) -> None:
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.auto_size = MSO_AUTO_SIZE.NONE
    frame.word_wrap = False
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = (
        Inches(0)
    )
    run = frame.paragraphs[0].add_run()
    run.text = text
    run.font.name = "Aptos"
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)


def _slide(deck: Deck, color: str) -> Slide:
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = RGBColor.from_string(color)
    return slide


def _folio(index: int, total: int) -> str:
    return f"{index:02d}   /   {total:02d}"


def _verify(data: bytes, expected: list[list[str]]) -> None:
    deck = Presentation(BytesIO(data))
    if deck.slide_width is None or deck.slide_height is None:
        raise ValueError("Missing page dimensions")
    for slide, texts in zip(deck.slides, expected, strict=True):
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
        if actual != texts:
            raise ValueError("Slide content changed during serialization")


def build(title: str, pages: tuple[Page, ...]) -> bytes:
    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(40 / 3), Inches(7.5)
    deck.core_properties.title = title
    deck.core_properties.author = "Loushang PPT"
    deck.core_properties.comments = ""
    cover = _slide(deck, INK)
    total = len(pages) + 1
    _block(cover, 0.8, 0.82, 0.5, 0.07, MINT)
    _label(cover, title, 0.76, 2.08, 11.8, 1.25, 43, PAPER, bold=True)
    _label(cover, _folio(1, total), 0.8, 6.52, 2, 0.35, 14, MINT)
    for n, color in enumerate(("16535A", "19786E", "39AB93", MINT)):
        _block(cover, 6.6 + n * 1.71, 6.95 - n * 0.78, 1.57, 0.55 + n * 0.78, color)
    expected = [[title, _folio(1, total)]]
    for i, page in enumerate(pages, 2):
        slide = _slide(deck, PAPER)
        section = f"{page.section:02d}"
        _label(slide, section, 0.8, 0.45, 0.75, 0.42, 16, TEAL, bold=True)
        _label(slide, page.heading, 0.76, 0.95, 11.9, 0.87, 32, INK, bold=True)
        _block(slide, 0.8, 2.04, 11.7, 0.025, TEAL)
        for j, point in enumerate(page.points):
            y = 2.33 + 1.01 * j
            _block(slide, 0.86, y + 0.29, 0.13, 0.13, TEAL)
            _label(slide, point, 1.3, y, 11.24, 0.71, 20, INK)
        _label(slide, title, 0.8, 6.72, 9.2, 0.35, 12, TEAL)
        _label(slide, _folio(i, total), 11.35, 6.72, 1.36, 0.35, 12, TEAL)
        expected.append([section, page.heading, *page.points, title, _folio(i, total)])
    stream = BytesIO()
    deck.save(stream)
    data = stream.getvalue()
    _verify(data, expected)
    return data
