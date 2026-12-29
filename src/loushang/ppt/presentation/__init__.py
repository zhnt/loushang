"""Generate and verify editable presentations in memory."""

from loushang.ppt.document import Outline
from loushang.ppt.document.layout import paginate
from loushang.ppt.document.structured import Document
from loushang.ppt.layout import PointLayout, plan

from .theme import Theme


def _renderer():
    try:
        from . import native
    except ModuleNotFoundError as exc:
        if exc.name != "pptx":
            raise
        raise RuntimeError("Install loushang[ppt] to render a presentation") from exc
    return native


def render(outline: Outline, *, repair: bool = False) -> bytes:
    pages = paginate(outline, repair=repair)
    return _renderer().build(outline.title, pages)


def render_document(
    document: Document,
    *,
    point_layout: PointLayout = PointLayout.LIST,
    theme: Theme = Theme.LAGOON,
    repair: bool = False,
) -> bytes:
    if not isinstance(theme, Theme):
        raise ValueError("Expected a Theme")
    planned = plan(document, point_layout=point_layout, repair=repair)
    return _renderer().build_document(planned, theme)
