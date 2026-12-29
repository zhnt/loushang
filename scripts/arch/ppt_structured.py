"""Manual 9B probes. Run the missing-extra case separately in a clean process."""

import asyncio
import sys
from dataclasses import FrozenInstanceError, replace
from io import BytesIO
from unittest.mock import AsyncMock, patch
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest

from loushang.ppt import presentation
from loushang.ppt.document import Outline, Section, parse_outline
from loushang.ppt.document.structured import Comparison, Document, Metric, Metrics
from loushang.ppt.layout import PointLayout, plan
from loushang.ppt.presentation import render, render_document
from loushang.ppt.presentation.theme import Theme

A = Section("First", ("A", "B", "C"))
B = Section("Second", ("D", "E", "F"))
MEASURES = (Metric("Seats", "30"), Metric("Time", "2 h"), Metric("Days", "4"))
DOC = Document(
    "Pilot",
    (
        Comparison("Hours", A, B),
        Metrics("Capacity", MEASURES),
        Section("Actions", ("One", "Two", "One", "Four", "Five")),
        Metrics("Targets", MEASURES[:2]),
    ),
)


def test_without_extra():
    assert "pptx" not in sys.modules
    for invalid in ({"theme": "lagoon"}, {"point_layout": "columns"}, {"repair": 1}):
        with pytest.raises(ValueError):
            render_document(Document("Pilot", (A,)), **invalid)
    with pytest.raises(ValueError, match="dense"):
        render_document(DOC)
    with pytest.raises(ValueError, match="Outline"):
        render(Document("Pilot", (A,)))
    with pytest.raises(ValueError, match="Document"):
        render_document(Outline("Pilot", (A,)))
    assert "pptx" not in sys.modules
    with pytest.raises(RuntimeError, match="Install"):
        render_document(DOC, repair=True)


def test_input_boundaries():
    with pytest.raises(FrozenInstanceError):
        DOC.title = "Changed"
    full = Section("x", ("x" * 160,) * 12)
    # 8 * 1,921 + 1,015 + 1 = 16 KiB including repeated occurrences.
    tail = Section("x", ("x" * 160,) * 6 + ("x" * 54,))
    Document("x", (full,) * 8 + (tail,))
    with pytest.raises(ValueError, match="16 KiB"):
        Document("xx", (full,) * 8 + (tail,))
    for sections in ((), [A], (A,) * 13, (MEASURES[0],)):
        with pytest.raises(ValueError):
            Document("Pilot", sections)
    with pytest.raises(ValueError):
        Comparison("Hours", A, full)
    with pytest.raises(ValueError):
        Metric("Seats", "30\n31")
    for items in (MEASURES[:1], MEASURES * 2, (A, B), list(MEASURES)):
        with pytest.raises(ValueError):
            Metrics("Bad", items)


def test_fit_and_repair():
    assert (
        len(
            plan(
                Document("Pilot", (Section("A", ("x",) * 12),) * 12), repair=True
            ).pages
        )
        == 36
    )
    short = Section("标题", ("字" * 13,))
    plan(Document("Pilot", (short,)), point_layout=PointLayout.COLUMNS)
    longer = Document("Pilot", (Section("标题", ("字" * 14,)),))
    plan(longer)
    with pytest.raises(ValueError, match="26"):
        plan(longer, point_layout=PointLayout.COLUMNS, repair=True)
    for group in (
        Comparison("A", A, replace(B, heading="a" * 23)),
        Comparison("A", A, replace(B, points=("a" * 27,))),
        Metrics("A", (Metric("B", "1" * 10), MEASURES[0])),
        Metrics("A", (Metric("x" * 19, "1"), MEASURES[0])),
    ):
        with pytest.raises(ValueError, match="Shorten"):
            plan(Document("Pilot", (group,)), repair=True)


def _slides(data):
    with ZipFile(BytesIO(data)) as archive:
        assert archive.testzip() is None
        rels = ElementTree.fromstring(archive.read("ppt/_rels/presentation.xml.rels"))
        targets = {r.attrib["Id"]: r.attrib["Target"] for r in rels}
        order = ElementTree.fromstring(archive.read("ppt/presentation.xml"))
        relation = (
            "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
        )
        return [
            archive.read("ppt/" + targets[r.attrib[relation]])
            for r in order.findall("./{*}sldIdLst/{*}sldId")
        ]


@pytest.mark.parametrize("flow", list(PointLayout))
@pytest.mark.parametrize("theme", list(Theme))
def test_mixed(flow, theme):
    data = render_document(DOC, repair=True, point_layout=flow, theme=theme)
    slides = [ElementTree.fromstring(raw) for raw in _slides(data)]
    assert [[t.text for t in s.findall(".//{*}t")] for s in slides] == [
        ["Pilot", "01   /   06"],
        [
            "01",
            "Hours",
            "First",
            "A",
            "B",
            "C",
            "Second",
            "D",
            "E",
            "F",
            "Pilot",
            "02   /   06",
        ],
        [
            "02",
            "Capacity",
            "30",
            "Seats",
            "2 h",
            "Time",
            "4",
            "Days",
            "Pilot",
            "03   /   06",
        ],
        ["03", "Actions", "One", "Two", "One", "Four", "Pilot", "04   /   06"],
        ["03", "Actions", "Five", "Pilot", "05   /   06"],
        ["04", "Targets", "30", "Seats", "2 h", "Time", "Pilot", "06   /   06"],
    ]
    font, ink = ("Georgia", "201D49") if theme is Theme.INDIGO else ("Aptos", "102D34")
    assert slides[0].find(".//{*}bg//{*}srgbClr").get("val") == ink
    assert slides[0].find(".//{*}rPr/{*}latin").get("typeface") == font
    points = [
        sp.find(".//{*}off")
        for sp in slides[3].findall(".//{*}sp")
        if sp.find(".//{*}t") is not None
    ][2:6]
    x, y = ([int(p.get(axis)) for p in points] for axis in ("x", "y"))
    if flow is PointLayout.LIST:
        assert len(set(x)) == 1 and len(set(y)) == 4
    else:
        assert x[0] == x[2] < x[1] == x[3]
        assert y[0] == y[1] < y[2] == y[3]
    assert not any(
        m.startswith(
            (
                "loushang.harness",
                "loushang.apphost",
                "loushang.appserver",
                "loushang.coding",
            )
        )
        for m in sys.modules
    )


def test_legacy():
    class OldOutline(Outline):
        pass

    class OldSection(Section):
        pass

    outline = parse_outline("Pilot\n\nLegacy\nYes")
    old = OldOutline("Pilot", (OldSection("Legacy", ("Yes",)),))
    document = Document(outline.title, outline.sections)
    assert (
        _slides(render(old))
        == _slides(render(outline))
        == _slides(render_document(document))
    )
    with pytest.raises(ValueError):
        Document(old.title, old.sections)


@pytest.mark.parametrize("failure", ["encode", "read", None])
def test_passes(failure):
    from loushang.ppt.presentation import _verification, native

    with (
        patch.object(presentation, "plan", wraps=plan) as planning,
        patch.object(native, "_encode", wraps=native._encode) as encode,
        patch.object(
            _verification, "Presentation", wraps=_verification.Presentation
        ) as read,
    ):
        if failure:
            operation = encode if failure == "encode" else read
            operation.side_effect = OSError(failure)
            with pytest.raises(OSError, match=failure):
                render_document(DOC, repair=True)
        else:
            assert render_document(DOC, repair=True)
        assert (planning.call_count, encode.call_count, read.call_count) == (
            1,
            1,
            int(failure != "encode"),
        )
    if failure:
        assert render_document(DOC, repair=True, theme=Theme.INDIGO)


def test_corrupt_group():
    from loushang.ppt.presentation import native

    encode = native._encode

    def swapped(title, pages, flow, theme):
        wrong = replace(pages[0], group=Comparison("Hours", B, A))
        return encode(title, (wrong, *pages[1:]), flow, theme)

    with patch.object(native, "_encode", swapped):
        with pytest.raises(ValueError, match="content changed"):
            render_document(DOC, repair=True)
    assert render_document(DOC, repair=True)


def test_wrong_preflight_input(tmp_path):
    from loushang.ppt.programming.check import check_pages

    launcher = AsyncMock()
    with pytest.raises(ValueError, match="Outline"):
        asyncio.run(check_pages(Document("Pilot", (A,)), tmp_path, launcher))
    launcher.start.assert_not_called()
