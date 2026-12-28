"""Generate and verify editable presentations in memory."""

from loushang.ppt.document import Outline
from loushang.ppt.document.layout import paginate


def render(outline: Outline, *, repair: bool = False) -> bytes:
    pages = paginate(outline, repair=repair)
    try:
        from . import native
    except ModuleNotFoundError as exc:
        if exc.name != "pptx":
            raise
        raise RuntimeError("Install loushang[ppt] to render a presentation") from exc
    return native.build(outline.title, pages)
