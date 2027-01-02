# 11J2e · 托管 Goal 验证记录

- Authority: descriptive — Current
- Design status: not-applicable
- Implementation status: 本地 `acf83876d`，2027-01-02，Linux
- Owner: AppServer、AppHost、HarnessTUI、Coding

[设计](hosted-goal.md) · [技术接受](hosted-goal-review.md) · [用户操作](../../../zh-CN/user-guide/lmux.md)

## 客户端与服务的分工

Coding 的 managed lmux 在已有会话中提供 `/goal`。AppClient 与 GUI 复用同一 Execution V1 语义和精确回显。状态、命令、复审和历史各由原服务准入。普通 Local、stdio 及其他产品默认入口保持原有路由。创建只能核对当前目标，命令可用原命令号核对服务仍保留的最后一条。核对相符仍须看运行状态。未开放仅凭附件推断的预绑定 Goal 启动与批次观察。

| 场景 | 核对 |
| --- | --- |
| [协商](../../../../tests/apphost/probe_goal_negotiation.py) | Remote 分辨初始 EOF、扩展回显 EOF 和错帧。Managed 协调器使用原日志、模拟连接，旧端成功降级及再次断开均仅两次认证尝试，错帧与超时各一次 |
| [传输](../../../../tests/appserver/probe_remote_goals.py) | 旧能力不发送，已有 Goal 的启动、查找、带批次进度与恢复复用原 codec，提交号、执行号、命令号错配不报成功 |
| [成员隔离](../../../../tests/harnesstui/probe_lmux_goal_binding.py) | 空闲不查 Goal。状态查询在途仍按原事件读取器推进审批游标。切出再切回、重挂或新输入使旧查询失效，未向其他成员创建 |
| [受管会话](../../../../tests/coding/probe_lmux_goal.py) | 使用真实 Coding 绑定、离线模型适配器、内存双向帧和 AppServer。冷创建前后没有聊天或模型执行。运行时故意丢弃响应，分离后在同一连接重新附着，原命令只发送一次。核对最后命令，未完整展示的决定被拒。完整展示后接受一次，重复决定被拒，覆盖后旧状态为未知。未建立复合快照流 |

专项 14 项通过。复现了 11J2d 基线 `f823c335d` 对 `integrations/_tool_feedback.py` 的清单遗漏，`5462d5920` 将其纳入原精确集合。未改变检查选择、阈值、平台或工作流。新探针仅手工选择。

## 插件与命令成本

复用 [11H5 成本探针](../../../../tests/coding/probe_entry_cost.py)，每组读取命令目录、tools、plugins 和 Goal 状态。打开成员时文件集解析和贡献索引各一次，七次证据复核保留。首次执行准备一次、绑定一次。冷读两组、热读十组、重挂后十组，均未再次解析文件集、生成贡献索引、触发模型、列举文件夹或创建进程。直接复用同一份插件描述十次没有重算，改变输入后重新解析和生成索引各一次。

与 [11H5 口径](../harness/entry-acceptance-verification.md) 一致，用于当前命令判定的 CommandCatalog 仍按组构造六次。以上零重建仅指插件清单与贡献索引，不涵盖命令目录对象。没有缓存跨请求的准入结果。

## 本地验证范围

- 大组覆盖 AppServer、managed 连接与协调器、架构基线、lmux 命令、交互 Goal 及插件样本，1184 通过、11 跳过。最终收尾后另跑 284 项，全部通过，含专项、执行服务与协议、Hosted 终端、禁用 Arch/LSP 的解析拒绝、模型、LSP 操作、路径与文本资源、成本和预算。各组有交集，不能累加。
- [安装版 PTY](../../../../tests/coding/probe_lmux_first_use.py) 使用隔离的本地 wheel 和全新临时工作区。并行回归时第一次等待首屏超时，未执行 Goal。原 30 秒单步等待不变，单独复跑通过。真实进程创建空 Mux、显式新建成员、显示冷态 Goal not_ready、退出详情并分离。运行及复审覆盖来自内存帧联测，未接入在线模型。
- 受管测试均保留 `not live` 与 `--skip-host-runtime`，临时目录隔离。Ruff、13 个变更源文件的 mypy 和全项目包依赖文档校验通过。

## 规模和依赖

使用 `scripts/arch/analyze_import_graph.py`，根为 `loushang.harnesstui.mux`，按模块统计 eager 导入。对比 11J2d，模块由 19 到 22，内部边由 34 到 36，Python 总行数由 3523 到 3820。原有 launch 与 shell 的互相导入保留，无新增环。Shell 入度 2，出度 12 到 13。G16 四文件共 1173/1175 行，远程执行适配 218/220 行。

| Goal 模块 | 行数 | 包内入度 | 包内出度 |
| --- | ---: | ---: | ---: |
| __init__ | 1 | 0 | 0 |
| commands | 186 | 1 | 1 |
| views | 92 | 1 | 0 |

新增子包另做本地 AST 核对。仅依赖终端展示、AppServer 协议和既有 Goal 端口及值类型，运行期没有导入 Shell、产品实现、原生连接或事件读取器。没有改动 GUI、Web 或持久化格式。尚未做 11J2f 的跨入口实机比较。
