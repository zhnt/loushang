"""Manual Phase 8 Product checks. Use a fresh interpreter for each isolation probe."""

import io
import sys
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest

from loushang.ppt.document import parse_outline
from loushang.ppt.document.layout import paginate
from loushang.ppt.presentation import render

SOURCE = "Night reading\n\nChecklist\nOne\nTwo\nThree\nFour\nFive\n\n开放时间\n周五晚间"


def test_without_extra(monkeypatch):
    monkeypatch.setitem(sys.modules, "pptx", None)
    assert len(paginate(parse_outline(SOURCE), repair=True)) == 3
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
        for i, body in enumerate(
            [
                ["Night reading"],
                ["Checklist", "One", "Two", "Three", "Four"],
                ["Checklist", "Five"],
                ["开放时间", "周五晚间"],
            ],
            1,
        ):
            page = ElementTree.fromstring(archive.read(f"ppt/slides/slide{i}.xml"))
            texts = [node.text for node in page.findall(".//{*}sp/{*}txBody//{*}t")]
            assert texts[int(i > 1) : len(body) + int(i > 1)] == body
            assert not page.findall(".//{*}pic")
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
