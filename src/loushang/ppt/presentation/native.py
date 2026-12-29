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
from loushang.ppt.layout.body import Role, Rule, positions
from loushang.ppt.layout.planning import GroupPage, Plan, PointLayout

from ._verification import verify
from .theme import Theme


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
    font: str = "Aptos",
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
    run.font.name = font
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


def build(title: str, pages: tuple[Page, ...]) -> bytes:
    data = _encode(title, pages)
    verify(data, title, pages)
    return data


def build_document(plan: Plan, theme: Theme) -> bytes:
    data = _encode(plan.title, plan.pages, plan.point_layout, theme)
    verify(data, plan.title, plan.pages)
    return data


def _body(
    slide: Slide, page: Page | GroupPage, flow: PointLayout, theme: Theme
) -> None:
    style = theme.value
    sizes = {
        Role.POINT: 20,
        Role.SHORT_POINT: 17,
        Role.SIDE: 22,
        Role.VALUE: 40,
        Role.LABEL: 18,
    }
    for item in positions(page, flow):
        if isinstance(item, Rule):
            _block(slide, item.x, item.y, item.width, item.height, style.accent)
            continue
        emphasis = item.role in (Role.SIDE, Role.VALUE)
        _label(
            slide,
            item.text,
            item.x,
            item.y,
            item.width,
            item.height,
            sizes[item.role],
            style.accent if emphasis else style.ink,
            bold=emphasis,
            font=style.display_font if emphasis else style.body_font,
        )


def _encode(
    title: str,
    pages: tuple[Page | GroupPage, ...],
    flow: PointLayout = PointLayout.LIST,
    theme: Theme = Theme.LAGOON,
) -> bytes:
    style = theme.value
    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(40 / 3), Inches(7.5)
    deck.core_properties.title = title
    deck.core_properties.author = "Loushang PPT"
    deck.core_properties.comments = ""
    cover = _slide(deck, style.ink)
    total = len(pages) + 1
    _block(cover, 0.8, 0.82, 0.5, 0.07, style.highlight)
    _label(
        cover,
        title,
        0.76,
        2.08,
        11.8,
        1.25,
        43,
        style.paper,
        bold=True,
        font=style.display_font,
    )
    _label(cover, _folio(1, total), 0.8, 6.52, 2, 0.35, 14, style.highlight)
    for n, color in enumerate((*style.steps, style.highlight)):
        _block(cover, 6.6 + n * 1.71, 6.95 - n * 0.78, 1.57, 0.55 + n * 0.78, color)
    for i, page in enumerate(pages, 2):
        slide = _slide(deck, style.paper)
        section = f"{page.section:02d}"
        _label(
            slide,
            section,
            0.8,
            0.45,
            0.75,
            0.42,
            16,
            style.accent,
            bold=True,
            font=style.display_font,
        )
        _label(
            slide,
            page.heading,
            0.76,
            0.95,
            11.9,
            0.87,
            32,
            style.ink,
            bold=True,
            font=style.display_font,
        )
        _block(slide, 0.8, 2.04, 11.7, 0.025, style.accent)
        _body(slide, page, flow, theme)
        _label(slide, title, 0.8, 6.72, 9.2, 0.35, 12, style.accent)
        _label(slide, _folio(i, total), 11.35, 6.72, 1.36, 0.35, 12, style.accent)
    stream = BytesIO()
    deck.save(stream)
    return stream.getvalue()
