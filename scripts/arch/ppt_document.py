"""Manual Phase 8 Product checks. Use a fresh interpreter for each isolation probe."""

import io
import sys
from unittest.mock import patch
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest

from loushang.ppt.document import parse_outline
from loushang.ppt.document.layout import paginate
from loushang.ppt.presentation import render

SOURCE = "Night reading\n\nChecklist\nOne\nTwo\nOne\nFour\nFive\n\n开放时间\n周五晚间"


def test_without_extra(monkeypatch):
    monkeypatch.setitem(sys.modules, "pptx", None)
    assert len(paginate(parse_outline(SOURCE), repair=True)) == 3
    with pytest.raises(ValueError, match="dense"):
        render(parse_outline(SOURCE))
    with pytest.raises(RuntimeError, match="Install"):
        render(parse_outline(SOURCE), repair=True)
    assert not any(
        m.startswith(("loushang.coding", "loushang.harness", "loushang.apphost"))
        for m in sys.modules
    )


def test_editable():
    assert "pptx" not in sys.modules
    doc = parse_outline(SOURCE)
    with pytest.raises(ValueError, match="dense"):
        render(doc)
    data = render(doc, repair=True)
    with ZipFile(io.BytesIO(data)) as archive:
        assert archive.testzip() is None
        manifest = ElementTree.fromstring(archive.read("ppt/presentation.xml"))
        rels = ElementTree.fromstring(archive.read("ppt/_rels/presentation.xml.rels"))
        targets = {r.attrib["Id"]: r.attrib["Target"] for r in rels}
        relation = (
            "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
        )
        slides = []
        for ref in manifest.findall("./{*}sldIdLst/{*}sldId"):
            page = ElementTree.fromstring(
                archive.read("ppt/" + targets[ref.attrib[relation]])
            )
            slides.append(
                [node.text for node in page.findall(".//{*}sp/{*}txBody//{*}t")]
            )
            assert not page.findall(".//{*}pic")
        assert slides == [
            ["Night reading", "01   /   04"],
            [
                "01",
                "Checklist",
                "One",
                "Two",
                "One",
                "Four",
                "Night reading",
                "02   /   04",
            ],
            ["01", "Checklist", "Five", "Night reading", "03   /   04"],
            ["02", "开放时间", "周五晚间", "Night reading", "04   /   04"],
        ]
    assert not any(
        m.startswith(("loushang.coding", "loushang.harness", "loushang.apphost"))
        for m in sys.modules
    )


@pytest.mark.parametrize(
    "invalid",
    ["", "A", "B\nC", "A\n\nB", "A\n\nB\n\x01", "X" * 17000, "A\n\nB\n" + "X" * 100],
)
def test_reject(invalid):
    with pytest.raises(ValueError):
        render(parse_outline(invalid), repair=True)


@pytest.mark.parametrize("fault", ["omit", "extra", "order", "folio"])
def test_independent_readback(fault):
    from loushang.ppt.presentation import native

    doc = parse_outline(SOURCE)
    encode = native._encode

    def faulty(title, pages):
        first, continuation, last = pages
        if fault == "omit":
            return encode(title, (first, last))
        if fault == "extra":
            return encode(title, (*pages, last))
        if fault == "order":
            return encode(title, (continuation, first, last))
        with patch.object(native, "_folio", lambda i, n: f"{i:02d}  /  {n:02d}"):
            return encode(title, pages)

    with patch.object(native, "_encode", faulty):
        with pytest.raises(ValueError, match="Slide (count|content) changed"):
            render(doc, repair=True)
    assert render(doc, repair=True)


@pytest.mark.parametrize("fault", ["outside", "overlap"])
def test_bad_geometry(fault):
    from loushang.ppt.presentation import native

    label = native._label

    def displaced(slide, text, x, y, *args, **kwargs):
        if text == "Five":
            x, y = (-1, y) if fault == "outside" else (0.76, 0.95)
        label(slide, text, x, y, *args, **kwargs)

    with patch.object(native, "_label", displaced):
        with pytest.raises(ValueError, match="Text outside|Overlapping"):
            render(parse_outline(SOURCE), repair=True)


@pytest.mark.parametrize("failure", ["encode", "read", None])
def test_one_pass(failure):
    from loushang.ppt import presentation
    from loushang.ppt.presentation import _verification, native

    doc = parse_outline(SOURCE)
    with (
        patch.object(presentation, "paginate", wraps=paginate) as plan,
        patch.object(native, "_encode", wraps=native._encode) as encode,
        patch.object(
            _verification, "Presentation", wraps=_verification.Presentation
        ) as read,
    ):
        if failure:
            operation = encode if failure == "encode" else read
            operation.side_effect = OSError(failure)
            with pytest.raises(OSError, match=failure):
                render(doc, repair=True)
        else:
            assert render(doc, repair=True)
        assert (plan.call_count, encode.call_count, read.call_count) == (
            1,
            1,
            0 if failure == "encode" else 1,
        )
    if failure:
        assert render(doc, repair=True)
