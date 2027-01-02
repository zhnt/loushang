"""Manual PPT-003 exchange and caller review probes. Run apart from the host."""

import asyncio
import json
import sys
from dataclasses import replace
from io import BytesIO
from unittest.mock import AsyncMock, patch
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest

from loushang.ppt.authoring import draft
from loushang.ppt.document import Section
from loushang.ppt.document.structured import Comparison, Document, Metric, Metrics

ANSWER = """{"version":"ppt.draft.v1","title":"夜读计划","sections":[
{"kind":"points","heading":"准备","points":["排班","检查","排班"]},
{"kind":"comparison","heading":"时间","left":{"heading":"原定","points":["19:00"]},
"right":{"heading":"试行","points":["21:00"]}},
{"kind":"metrics","heading":"规模","items":[{"label":"人数","value":"30"},
{"label":"周五","value":"4"}]}]}"""


def test_isolated_turn():
    brief = '/skill:test "quoted"\n保持输入原样'
    source = AsyncMock()
    source.complete.return_value = ANSWER
    with patch("os.scandir", side_effect=AssertionError("unexpected scan")):
        doc = asyncio.run(draft(brief, source=source))
    source.complete.assert_awaited_once()
    (prompt,) = source.complete.await_args.args
    assert not prompt.startswith("/")
    assert json.loads(prompt.split("Brief:\n", 1)[1]) == brief
    assert doc == Document(
        "夜读计划",
        (
            Section("准备", ("排班", "检查", "排班")),
            Comparison(
                "时间", Section("原定", ("19:00",)), Section("试行", ("21:00",))
            ),
            Metrics("规模", (Metric("人数", "30"), Metric("周五", "4"))),
        ),
    )
    assert not any(
        name.startswith(
            (
                "loushang.ppt.layout",
                "loushang.ppt.presentation",
                "loushang.ppt.delegation",
                "loushang.ppt.programming",
                "loushang.apphost",
                "loushang.appserver",
                "loushang.coding",
                "loushang.harness",
                "pptx",
            )
        )
        for name in sys.modules
    )


@pytest.mark.parametrize(
    "invalid",
    [
        None,
        5,
        "",
        " ",
        " text",
        "end\n",
        "a\ttext",
        "x\x00",
        "a\u200b",
        "\ud800",
        "字" * 1366,
    ],
)
def test_bad_brief(invalid):
    source = AsyncMock()
    with pytest.raises(ValueError, match="brief"):
        asyncio.run(draft(invalid, source=source))
    source.complete.assert_not_awaited()


def test_limits():
    source = AsyncMock()
    exact = ANSWER + " " * (32768 - len(ANSWER.encode()))
    source.complete.return_value = exact
    assert asyncio.run(draft("字" * 1365 + "x", source=source)).title == "夜读计划"
    source.complete.return_value = exact + " "
    with pytest.raises(ValueError, match="response"):
        asyncio.run(draft("x", source=source))
    large = json.loads(ANSWER)
    large["sections"] = [
        {"kind": "points", "heading": "A", "points": ["字" * 160] * 12}
    ] * 3
    source.complete.return_value = json.dumps(large, ensure_ascii=False)
    assert len(source.complete.return_value.encode()) < 32768
    with pytest.raises(ValueError, match="response"):
        asyncio.run(draft("x", source=source))


@pytest.mark.parametrize(
    "bad",
    [
        None,
        b"{}",
        "",
        "secret",
        ANSWER[:-1],
        ANSWER + "x",
        ANSWER + ANSWER,
        "[" * 2400 + "]" * 2400,
        ANSWER.replace("ppt.draft.v1", "ppt.draft.v2"),
        ANSWER.replace('"title"', '"title":"x","title"'),
        ANSWER.replace('"title"', '"extra":"secret","title"'),
        ANSWER.replace('"label"', '"la\\u0062el":"x","label"'),
        ANSWER.replace('"value"', '"hidden":"x","value"'),
        ANSWER.replace('"right":{', '"right":{"more":"x",'),
        ANSWER.replace('"right"', '"absent"'),
        ANSWER.replace('["19:00"]', '"19:00"'),
        ANSWER.replace("夜读计划", "\\udcff"),
        ANSWER.replace("准备", "\\n"),
        ANSWER.replace("comparison", "slide"),
        ANSWER.replace('"sections":', '"sections":true,"s":'),
        ANSWER.replace('["排班","检查","排班"]', '[["nested"]]'),
        *(
            ANSWER.replace('"30"', value)
            for value in ("1", "1.2", "null", "false", "NaN", "Infinity", "-Infinity")
        ),
    ],
)
def test_bad_reply_is_local(bad):
    source = AsyncMock()
    source.complete.side_effect = [bad, ANSWER]
    with pytest.raises(ValueError) as failure:
        asyncio.run(draft("x", source=source))
    assert str(failure.value) == "Invalid PPT draft response"
    assert failure.value.__context__ is None
    source.complete.assert_awaited_once()
    assert asyncio.run(draft("new request", source=source)).title == "夜读计划"


@pytest.mark.parametrize(
    "failure",
    [
        PermissionError(),
        TimeoutError(),
        RuntimeError(),
        asyncio.CancelledError(),
        ValueError("host"),
    ],
)
def test_host_failure(failure):
    source = AsyncMock()
    source.complete.side_effect = failure
    with pytest.raises(type(failure)) as caught:
        asyncio.run(draft("x", source=source))
    assert caught.value is failure
    source.complete.assert_awaited_once()


def test_review_and_render():
    from loushang.ppt.presentation import render_document

    source = AsyncMock()
    source.complete.return_value = ANSWER.replace("夜读计划", "长" * 15)
    proposal = asyncio.run(draft("x", source=source))
    with pytest.raises(ValueError, match="Shorten"):
        render_document(proposal)
    reviewed = replace(proposal, title="夜读")
    data = render_document(reviewed)
    assert proposal.title == "长" * 15
    source.complete.assert_awaited_once()
    with ZipFile(BytesIO(data)) as z:
        rels = ElementTree.fromstring(z.read("ppt/_rels/presentation.xml.rels"))
        targets = {r.attrib["Id"]: r.attrib["Target"] for r in rels}
        order = ElementTree.fromstring(z.read("ppt/presentation.xml"))
        key = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
        pages = [
            ElementTree.fromstring(z.read("ppt/" + targets[s.attrib[key]]))
            for s in order.findall("./{*}sldIdLst/{*}sldId")
        ]
    assert [[node.text for node in slide.findall(".//{*}t")] for slide in pages] == [
        ["夜读", "01   /   04"],
        ["01", "准备", "排班", "检查", "排班", "夜读", "02   /   04"],
        ["02", "时间", "原定", "19:00", "试行", "21:00", "夜读", "03   /   04"],
        ["03", "规模", "30", "人数", "4", "周五", "夜读", "04   /   04"],
    ]
