"""Review a fixed offline proposal. Supply a new path to optionally export it."""

import asyncio
import json
from argparse import ArgumentParser
from pathlib import Path
from pprint import pprint

from loushang.ppt.authoring import draft

BRIEF = (
    "请给社区图书馆馆长写一份夜读试行提案。计划连续四个周五，"
    "从十九点闭馆改为二十一点闭馆。夜间仅开放一楼，限三十人。"
    "先安排值班，检查照明，发布预约规则。试行后评估到馆人数和读者意见。"
)
REPLY = """{
  "version":"ppt.draft.v1", "title":"周五夜读试行提案",
  "sections":[
    {"kind":"metrics","heading":"试行四周，每晚限三十人","items":[
      {"label":"连续试行","value":"4 周"},{"label":"每晚上限","value":"30 人"}]},
    {"kind":"comparison","heading":"周五延长开放两小时",
      "left":{"heading":"目前","points":["十九点闭馆"]},
      "right":{"heading":"试行期间","points":["二十一点闭馆","夜间仅开放一楼"]}},
    {"kind":"points","heading":"首场夜读前的准备","points":[
      "安排值班","检查照明","发布预约规则"]},
    {"kind":"points","heading":"四周后评估试行效果","points":[
      "统计实际到馆人数","整理读者意见"]}
  ]
}"""


class OfflineSource:
    """A deterministic example for this one brief, with no provider or tools."""

    async def complete(self, prompt: str, /) -> str:
        if not prompt.endswith(json.dumps(BRIEF, ensure_ascii=False)):
            raise ValueError("This example only covers the library pilot")
        return REPLY


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("destination", nargs="?", type=Path)
    destination = parser.parse_args().destination
    proposal = asyncio.run(draft(BRIEF, source=OfflineSource()))
    print("Brief", BRIEF)
    pprint(proposal)
    if (
        destination is None
        or input("Type yes to export the reviewed draft > ") != "yes"
    ):
        return

    from loushang.ppt.presentation import render_document

    data = render_document(proposal)
    with destination.open("xb") as output:
        output.write(data)


if __name__ == "__main__":
    main()
