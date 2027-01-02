# 11H1 · 托管长任务整体架构草案 R1

- Authority: proposed
- Design status: superseded by [R2](hosted-execution-overview-r2.md)
- Implementation status: not started for 11H
- Owner: Harness architecture 与 Coding、AppHost、AppService、HarnessWork、客户端维护者
- 基线 `5c762ea856f6401323a602a323f83bd4402bacdc`。供讨论，未接受。沿用 [ARD-038](../decisions/accepted/ARD-038-harness-overall-architecture.md)、[ARD-020](../decisions/accepted/ARD-020-hosted-goal-budget-and-observation.md) 和 [ARD-022](../decisions/accepted/ARD-022-command-execution-lifetime.md)。不替换现行合同、图或用户入口。

## 从用户回来时的问题开始

用户在 lmux 提交一次修改和检查，看到已受理后离开。服务和原 Session 存活。用户换目录重连，想知道 **原任务在做什么、改动是否发生、接下来能做什么**。若审批被拒、记录不足或仍在清理，要能识别这些限制。重新连接本身不能再次修改文件。

建议保留现有执行路径，统一用户判断结果的规则。客户端离线不撤销已受理工作的责任，也不授予新的权限。显示只使用当前有权核实的事实。例如“已暂停，上一批仍在收尾”比单独显示“已暂停”多回答一个问题，用户知道此时还不能继续。

## 现状与差距

| 路径 | 已有事实 | 尚不能据此断言 |
| --- | --- | --- |
| 普通对话、模型工具与用户 Shell | [AppService](../../../../src/loushang/appservice/execution_registry.py) 对可选 Execution 记录提交与结果。[命令生命周期](command-execution-progress.md) 区分回合和 Session 的子进程归属 | 每条命令都有独立的应用执行记录，或每种客户端都能单独停止命令 |
| 专用 Hosted Goal | [有界任务端口](../../../../src/loushang/appservice/goal.py) 经执行记录关联 Goal。轻量 progress 和完整 query/wait 用途不同 | 所有远端都支持完整验收或能复用这组预算 |
| 交互式 Goal | [作用域端口](../../../../src/loushang/appservice/execution_goal.py) 委托[原会话绑定](../../../../src/loushang/apphost/integrations/_goal_commands.py)。[断连用例](../../../../tests/coding/test_hosted_interactive_goal.py) 已覆盖继续运行、旧控制方失效和暂停收尾 | [GUI 入口](../gui-session-capabilities.md) 不代表安装版 lmux 已提供同样的 Goal 操作。最新命令也不能证明任意旧命令的结果 |

现有 [lmux](../../../zh-CN/user-guide/lmux.md) 支持分离和重新连接。11H 的增量是核对真实入口能否从原记录找回结果，补齐经验证的缺口。当前证据来自源码、既有测试与设计，尚未做本轮安装回放。

## 建议的职责和调用关系

下图表示运行时协作。AppHost 在服务侧装配产品会话并管理应用寿命。客户端进程可离开。Embedded 在本进程绑定原 Session 作对照，应用退出不享有托管保证。

```text
lmux 或 GUI（每个 Mux 同时一个控制方）
    │  连接、提交、查询、控制
    ▼
AppServer（传输和能力协商）→ AppService（授权、路由、应用执行记录）
                                  │  现有可选 Protocol
                                  ▼
                         Product 会话绑定（策略、装配、验收）
                            │                 │ 仅有目标或工作要求时
                            │                 ▼
                            │          HarnessWork（Goal、Work）
                            │                 │ 按批委托原会话能力
                            ▼                 ▼
                     Harness Session（执行准入、工具、进程与回收）
```

- AppService 复核服务实例、Mux 成员、控制代和绑定。复用 [HostedExecutionPortV1 与独立 Goal 端口](../../../../src/loushang/appservice/execution_ports.py)。AppHost 的会话适配保留交互命令的任务与回执。禁止绕过原绑定再装一个驱动器。
- Product 定义允许的操作、有效预算和验收依据。HarnessWork 的 [GoalController](../../../../src/loushang/harnesswork/goal/controller.py) 协调批次、记录目标决定，Work 保留履行事实。普通命令不创建 Work。Harness 不反向导入上层产品或 HarnessWork。
- Agent 推进模型与工具循环。Harness 保有执行范围，模型命令归回合，用户 Shell 归 Session。AppService 记录的调用结局、Goal 是否达成、命令是否退出分别向原负责人取证。
- 客户端按能力展示，不持有执行任务。将驱动器放到客户端会让离线中断推进，新增统一任务中心又要复制去重、预算与清理状态。保留多条路径的代价是逐项核对证据及缺失情况。

## 断连前后的关键决定

| 时刻 | 建议的行为与失败边界 |
| --- | --- |
| 接收请求 | 在原准入点检查权限、容量、就绪度与冲突。未受理前失权不得启动。普通执行在同一服务和会话有效记录内，按 submission 及内容摘要去重，异参拒绝。交互 Goal 创建与后续命令分开，后者按原绑定和命令 ID 验重。创建失联先查状态，不能证明时保持未知。 |
| 无人观察 | 已受理者按原授权、限额与期限继续。查询、断连、重连不续期。专用 Goal 沿用 Product 的调用与收尾预算。交互 [run_goal](../../../../src/loushang/harnesswork/integrations/goal_run.py) 当前每次显式运行有独立时间窗，run 最多 24 步，step 一步，默认 600 秒。步数耗尽可仍为 active，不自动再发 run。 |
| 遇到审批 | [现行交互规则](../../../../src/loushang/appservice/_scope_interactions.py) 拒绝失去控制方的未答请求和无人时的新请求。已受理的回答继续结算。拒绝未能结清时隔离新控制方，重试结算。重连不能接手旧问题。Goal 成果评审另按当前候选和凭据复核，不能代替工具许可。 |
| 回来核对 | 先重新授权，再取带水位快照，支持事件的路径从水位续读，有缺口重取。已有执行按原 submission 或 execution 查询。交互 Goal 核对目标、版本和最新命令，命令不匹配时不能归因。只读历史、记录过期、服务换代或证据不足均不自动重发。 |
| 暂停、取消和关闭 | 只对当前许可对象发控制。停止等待、请求停止、资源已释放分开展示。暂停时在途 Work 可能未结清，不能提前恢复。显式关闭会话或停止服务须封新受理、停止并回收。清理失败由原执行方保留责任、隔离冲突操作，只重试清理。 |
| 判断结果 | 命令 finished 只说明这次控制结束。执行未决或无法核实则说明限制。progress 的 not_checked 不算验收。需要当前有效性时仅使用该路径已有的完整核验或明确的成果评审。无此能力只报告已知记录。 |

## 建议的后续验证顺序

1. **11H2** 在隔离目录用可控模型和真实工具做一次可计数的文件追加。分别覆盖受理前失权、受理后丢回执、运行中离开、无人审批、取消与回收失败。验证实际字节、进程退出和原记录，无重复副作用。参考[准入](../../../../tests/appservice/test_execution_registry.py)与[控制权](../../../../tests/appservice/test_client_scope.py)用例。
2. **11H3** 从安装版 lmux 跨目录重连。对照已完成和仍在运行两种结果，含旧控制方、事件缺口、找不到原标识和服务更换。先查清客户端进程退出后还保有什么标识。没有可用标识时不得以最近一条消息猜测原请求。
3. **11H4** 分别核对交互 Goal 的暂停、恢复、成果评审与专用 Goal 的[预算和观察](../../../../tests/coding/test_hosted_goal_budget_progress.py)。对比命令结束但目标未达成、超时收尾、冷恢复只读。核实新会话能否直接使用所需工具，不要求先发无关消息。
4. **11H5** 对照 Embedded、lmux 和 GUI 实际支持的路径，区分组件、安装入口与真实窗口证据。对比冷启动、同一绑定重复读取、失效后的解析、索引、目录扫描和进程次数。热态读取不得重新准备模型或重建插件索引。保持旧工作区、旧端与缺省命令兼容。

新增命令、协议、存储或审批策略需另行设计。回退时停用新增入口并由原负责人结清在途任务，不回写旧历史。多客户端控制留给 11I，进程崩溃续跑、自动重放、扩大远端权限或 PR 门禁均不在本轮。

## 请先讨论的取舍

建议第一条验收路径选普通开发任务，先回答“离开后执行到哪一步”。交互 Goal 沿已有入口验证。如希望 lmux 也能直接发起和控制 Goal，可在 11H4 单独评估入口与能力协商。若希望离线期间保留待审批请求，需要另行决定谁能重新呈现、何时过期、撤权后如何结算。
