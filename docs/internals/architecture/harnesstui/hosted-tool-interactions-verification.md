# 11J2d · 工具与交互实现证据

- Authority: descriptive — Current
- Design status: not-applicable
- Implementation status: 本地 `a45ceb433`，2027-01-02，Linux
- Owner: AppHost、HarnessTUI

[生效设计](hosted-tool-interactions.md) · [三轮独立评审](hosted-tool-interactions-review.md) · [用户操作](../../../zh-CN/user-guide/lmux.md)

## 从任务到结果

使用隔离目录和固定模型意图。先在基线复核 [11F 样本](../../../../tests/coding/probe_harness_consumers.py)的工作区工具与审批重连，5 项通过。其后[受管会话与终端联测](../../../../tests/coding/probe_lmux_tool_journey.py)使用真实工具、受管应用、控制作用域与 Hosted shell，模型传输为离线脚本，每条路径独立运行。

| 检查点 | 实测 |
| --- | --- |
| 同一成员连续操作 | 读 pyproject.toml 中的入口、grep 搜索定义、edit 将 sample.py 的返回值从 1 改为 2，核对工具定义、结果和最终字节 |
| 请求检查 | 显式指定 bash 需审批。命令先检查修改，再追加一行。两条路径均在执行前看到审批内容，检查文件尚未出现 |
| F2 逐页审阅与决定 | 批准时只生成一行 checked，拒绝时文件不存在且工具报告错误。用户决定之前已发生的编辑保持原样 |
| ask_user | 两条路径均收到业务提问。`/choice` 展示当前问题，不产生输入或审批凭据。Esc 后输入普通回复，最终回复一次。每条路径共有 5 次工具调用、2 次用户提交 |
| 恢复 | [真实本地连接突发](../../../../tests/coding/probe_lmux_event_delivery.py)普通路径 516 条、带工具 518 条，增量为开始与返回两条实时提示，逐段游标一致。重挂不补发提示，读文件仍仅执行一次 |

[窗口交互](../../../../tests/harnesstui/probe_lmux_interactions.py)用可控端口验证同一成员多请求、跨窗口、乱序撤销、同标识再出现、拒绝草稿失效、队列超限冻结和刷新、问题晚到及模态失效。首次探针误以为补全不会追加空格，按既有编辑器的 `/deny ` 行为修正，保留未发出错误决定的断言。撤权、失步、未知回执及中断另用既有回归核对。

[历史成本](../../../../tests/coding/probe_hosted_tool_notices.py)准备 128 条持久记录，在同一执行适配器投递受控事件。16 条通知和 1 条省略提示引入的 project_snapshot 调用为零，两个信封所携内容逐项相同。切点前进 17，历史与内容版本不变，回合结束仍刷新投影，文件字节未变。结果只适用于新增通知，原文本增量、普通快照读取等成本另计。

## 规模及依赖

按物理行统计，从 `6a999a80b` 对比实现。G11 旧组 1336 → 1312（上限 1328），其中非命令组 698（上限 699）。G16 旧组 1291 → 1158（上限 1175），shell 763 → 649，屏幕 318 → 299。两项检查在初版实现和独立基线上均失败，按第三版设计分工后原断言通过。未调整清单、阈值或测试路由。

固定文件组不含新子包。完整 mux 根层 3317 → 3160 行，递归 3317 → 3523 行，净增 206 行。用 `scripts/arch/analyze_import_graph.py` 对 mux 运行 module、eager 口径。节点 14 → 19，边 28 → 34，shell 入度 2 → 2，出度 10 → 12。两版均有同一组 launch ↔ shell 导入环，涉及既有工厂重导出与注解解析。未改变兼容入口。

| interaction 文件 | 行数 | 包内模块入度 | 包内模块出度 |
| --- | ---: | ---: | ---: |
| __init__.py | 1 | 0 | 0 |
| approvals.py | 111 | 2 | 0 |
| commands.py | 108 | 1 | 2 |
| help.py | 61 | 1 | 0 |
| user_choice.py | 82 | 1 | 0 |

对这五个文件另做本地 AST 核对，逐项应用 G16 的原生连接、进程、环境及导入边界。commands 运行时依赖已有命令 UI 和 approvals，交互模块引用 Shell 类型仅用于类型检查。没有增加 AppClient 读取者。

## 证据范围

- 受管非 live 测试沿用 `--skip-host-runtime`。Coding 组 91 通过、1 跳过，含工具、历史、提问、执行中断与恢复。重组后的组合回归 359 通过、1 跳过，覆盖 Hosted TUI、AppHost 集成、客户端作用域、执行服务、连接、G11/G14/G16 与 AppHost 架构、上述本地专项。两组有交集，不相加。
- 离线构建并安装 wheel，复跑[安装版终端](../../../../tests/coding/probe_lmux_first_use.py)首发与故障注入两项，均通过。实际 PTY 覆盖首条消息、刷新、分离与重挂。工具与提问联测使用同进程受管端口，未在 PTY 启动真实模型。
- Ruff 和 13 个变更源文件的 mypy 通过。验证为开发机本地证据。
- [Rust 内容校验](../../../../gui/app-client/src/app_client/projection.rs)与[桌面客户端](../../../../gui/src/client/nativeLiveClient.ts)支持现有 status 类型。没有运行 GUI 桌面端，也未修改 GUI 布局。GUI 的会话消息由快照记录构造，不能据此声称已经展示所有实时通知。V1 仍无法可靠配对同名并发调用，分段进度和重连后的工具卡片仍需版本化合同。
