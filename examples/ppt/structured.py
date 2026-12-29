"""Create an editable pilot proposal using a selected point layout and theme."""

from argparse import ArgumentParser
from pathlib import Path

from loushang.ppt.document import Section
from loushang.ppt.document.structured import Comparison, Document, Metric, Metrics
from loushang.ppt.layout import PointLayout
from loushang.ppt.presentation import render_document
from loushang.ppt.presentation.theme import Theme

PILOT = Document(
    "社区图书馆夜读计划",
    (
        Metrics(
            "四个周五，先试行一个月",
            (
                Metric("每晚上限", "30 人"),
                Metric("每晚延长", "2 小时"),
                Metric("可预约总量", "120 席"),
            ),
        ),
        Comparison(
            "周五晚间，哪些服务会延长？",
            Section("日常开放", ("十九点闭馆", "全部阅览区开放", "现场自由入座")),
            Section(
                "夜读试行",
                ("二十一点闭馆", "仅开放一楼阅览室", "预约优先，余位现场开放"),
            ),
        ),
        Section(
            "首场夜读前，完成四件事",
            (
                "馆员排好值班表",
                "检查通道和照明",
                "发布预约和候补规则",
                "在入口张贴活动时间表",
            ),
        ),
        Metrics(
            "满足两项条件，再考虑常态开放",
            (Metric("平均入座率至少", "75%"), Metric("读者满意度至少", "90%")),
        ),
    ),
)


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument(
        "--theme", choices=[t.name.lower() for t in Theme], default="lagoon"
    )
    parser.add_argument(
        "--layout", choices=[p.value for p in PointLayout], default="list"
    )
    args = parser.parse_args()
    data = render_document(
        PILOT, theme=Theme[args.theme.upper()], point_layout=PointLayout(args.layout)
    )
    with args.destination.open("xb") as output:
        output.write(data)


if __name__ == "__main__":
    main()
