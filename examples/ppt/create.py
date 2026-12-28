"""Run with the ppt extra and one new destination, e.g. report.pptx."""

from argparse import ArgumentParser
from pathlib import Path

from loushang.ppt.document import parse_outline
from loushang.ppt.presentation import render

EXAMPLE = """社区图书馆夜读计划

先试行四个周五
每周五延长开放至晚上九点
一楼阅览室预留三十个座位
当班馆员负责借还和咨询

开馆前的五项准备
确认值班安排和紧急联系人
测试自助借还设备
核对无障碍通道和照明
发布预约入口和候补规则
在入口张贴当晚活动时间表

如何决定是否继续
每小时记录实际到馆人数
比较预约人数和实际入座人数
收集读者对开放时间的建议
试行结束后公开下一季度安排"""


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    data = render(parse_outline(EXAMPLE), repair=True)
    with args.destination.open("xb") as output:
        output.write(data)


if __name__ == "__main__":
    main()
