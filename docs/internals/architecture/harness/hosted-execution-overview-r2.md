# 11H1 · 托管长任务整体架构R2

[11I · ARD-042 进程内多客户端观察](../decisions/accepted/ARD-042-mux-observation.md) · [详细设计](../appservice/mux-observation-design.md) · [独立评审](../appservice/mux-observation-review.md)

- Authority: descriptive — 11H planning only
- Design status: accepted for planning only · [三视角复审与技术接受](../hosted-execution-review.md)
- Implementation status: not started for 11H
- Owner: Loushang architecture。Harness 牵头，Coding、AppHost、AppServer、AppService、HarnessWork 和客户端协作。
- 基线 `5c762ea856f6401323a602a323f83bd4402bacdc`。[R1 与评审记录](hosted-execution-overview-review.md)。沿用 [ARD-038](../decisions/accepted/ARD-038-harness-overall-architecture.md)、[ARD-020](../decisions/accepted/ARD-020-hosted-goal-budget-and-observation.md) 和 [ARD-022](../decisions/accepted/ARD-022-command-execution-lifetime.md)。不替换现行合同、图或用户入口。

## 从用户回来时的问题开始

用户在 lmux 提交一次修改和检查，看到已受理后离开。服务和原 Session 存活。用户换目录重连，想知道 **原任务在做什么、改动是否发生、接下来能做什么**。若审批被拒、记录不足或仍在清理，要能识别这些限制。重新连接本身不能再次修改文件。

建议保留现有执行路径，统一用户判断结果的规则。客户端离线不撤销已受理工作的责任，也不授予新的权限。显示只使用当前有权核实的事实。例如“已暂停，上一批仍在收尾”比单独显示“已暂停”多回答一个问题，用户知道此时还不能继续。

## 何时用 HarnessWork

沿用 [HarnessWork 边界](../harnesswork/README.md) 和 [ARD-019](../decisions/accepted/ARD-019-work-facts-and-transcript-sharing.md)。两个包并列维护。Harness 提供执行能力，HarnessWork 按需复用这套能力，额外记录业务承诺的履行过程。是否需要独立的业务结果决定是否创建 Work。运行时长和客户端是否在线都不能决定这一点。

| 用户意图 | Product 选择 | 结果依据 |
| --- | --- | --- |
| 运行一次耗时 40 分钟的测试 | 普通会话下的工具或已授权 Shell | 命令退出与清理记录、工具返回、实际报告 |
| 按明确要求完成一次可追溯核验 | 可直接绑定 Work，按操作确定执行与取消能力 | Work 事件、核验材料与业务判断 |
| 按验收条件持续修复并复核 | 按需在 Work 之上启用 Goal，逐批推进 | 当前要求版本、已履行批次和仍有效的验收证据 |

这是装配选择，不新增三种用户模式。把所有慢操作提升为 Work 会重复管理停止与记录。另建独立后台调度器会拆散原 Session 的授权和清理。继续复用原执行方，代价是客户端必须区别对待不同来源的状态。

## 现状与差距

| 路径 | 已有事实 | 尚不能据此断言 |
| --- | --- | --- |
| 普通对话、模型工具与用户 Shell | [AppService](../../../../src/loushang/appservice/execution_registry.py) 对可选 Execution 记录提交与结果。[命令生命周期](command-execution-progress.md) 区分回合和 Session 的子进程归属 | 每条命令都有独立的应用执行记录，或每种客户端都能单独停止命令 |
| 专用 Hosted Goal | [有界任务端口](../../../../src/loushang/appservice/goal.py) 经执行记录关联 Goal。轻量 progress 和完整 query/wait 用途不同 | 所有远端都支持完整验收或能复用这组预算 |
| 交互式 Goal | [作用域端口](../../../../src/loushang/appservice/execution_goal.py) 委托[原会话绑定](../../../../src/loushang/apphost/integrations/_goal_commands.py)。[断连用例](../../../../tests/coding/test_hosted_interactive_goal.py) 已覆盖继续运行、旧控制方失效和暂停收尾 | [GUI 入口](../gui-session-capabilities.md) 不代表安装版 lmux 已提供同样的 Goal 操作。最新命令也不能证明任意旧命令的结果 |

现有 [lmux](../../../zh-CN/user-guide/lmux.md) 支持分离和重新连接。11H 的增量是核对真实入口能否从原记录找回结果，补齐经验证的缺口。当前证据来自源码、既有测试与设计，尚未做本轮安装回放。

## 服务侧运行关系

AppHost 持有应用寿命并装配原产品会话。下图沿运行时请求展开，以 Coding 的会话型执行为例。Embedded 在本进程复用会话能力，退出时按原规则收尾。

```text
lmux 或 GUI（同一 Mux 同时一名控制方）
       ↓
AppServer（传输与协商）→ AppService（授权、路由、应用执行记录）
                              ↓ 注入的产品端口
                       Product 会话绑定
                        ├─ 普通请求 ─────────────────┐
                        └─ 按需 Goal → Work → 会话适配 ┤
                                                    ↓
                                  Harness Session（准入、命令归属、交付）
                                    ├─ 模型回合 → Agent → AI
                                    └─ 经授权的进程操作 → Workspace Exec → 后端
```

- **连接和调用**。AppServer 定义客户端协议。AppService 消费协议、复核服务实例、Mux 成员、控制代和绑定，经[可选产品端口](../../../../src/loushang/appservice/execution_ports.py)调用原对象。专用 Goal 的查询与执行须绑定同一实例，完整 query/wait 限原进程内合同。交互式 Goal 的创建、控制、评审、历史读取按各自能力检查。AppHost 会话适配保留原交互命令任务和回执。
- **业务与履行**。Product 选择能力、许可策略、有效预算与验收依据。通过 [NextWorkPolicy 和 GoalAcceptancePolicy](../../../../src/loushang/harnesswork/goal/contracts.py)提供下一批策略和业务判断。[GoalController](../../../../src/loushang/harnesswork/goal/controller.py) 按要求版本协调批次与提交完成决定。[WorkRuntime](../../../../src/loushang/harnesswork/runtime.py) 管操作受理、事件和取消事实，使用[注入的执行器及可选取消能力](../../../../src/loushang/harnesswork/ports.py)。[会话适配](../../../../src/loushang/harnesswork/integrations/session_goal.py)进入原执行范围并预留准入资格。Work 可独立使用，基础 Work 不要求创建 Goal。保留原记录与 Transcript 的职责，读取证据不重放副作用。
- **物理执行**。Agent 推进模型与工具循环。[Session](../../../../src/loushang/harness/session/command_execution.py) 管命令归属、取消范围和结果交付。模型命令归回合，用户 Shell 归 Session。中止回合不得误停独立的用户 Shell。[Workspace Exec](../../../../src/loushang/harness/workspace/exec/service.py) 经后端掌握进程运行事实、输出、超时和回收。仅有控制请求或取消回执时不能宣称进程已退出。

## 源码依赖核对

运行时调用与源码导入分别核对。基线使用 [analyze_import_graph.py](../../../../scripts/arch/analyze_import_graph.py) 对 src/loushang 执行 `--package-prefix loushang --granularity module --imports all --query edges --limit 200000`。2,353 个模块、12,243 条边，未截断。按完整包前缀匹配、有向模块对去重。

| 直接导入方向 | 模块对数 | 对设计的约束 |
| --- | ---: | --- |
| HarnessWork → Harness | 59 | 来源为 12 个 integrations 模块及 cli、event_log。Goal 子包没有直接导入 Harness |
| Harness → HarnessWork | 0 | 保留基础执行的独立性 |
| Coding → HarnessWork | 42 | 产品通过适配器组合，保留产品决策 |
| AppHost → HarnessWork | 27 | 集中在 6 个 integrations 模块 |
| AppService → HarnessWork | 0 | 通过原端口访问，不解析 Work 日志 |

静态图不能证明未选路径零加载。保持 [ARD-039](../decisions/accepted/ARD-039-harness-consumer-contracts.md) 的窄接口和具体身份校验，避免新增转发层、全局任务表或通用根包。

## 断连前后的关键决定

| 时刻 | 建议的行为与失败边界 |
| --- | --- |
| 接收请求 | 在原准入点检查权限、容量、就绪度与冲突。未受理前失权不得启动。[lmux 普通输入](../../../../src/loushang/harnesstui/mux/conversation_binding.py) 只在 EXECUTION 且有稳定 submission 标识时，按同一服务实例、规范会话和有效提交记录去重，异参拒绝。LEGACY 的 start_turn 无此保证。交互 Goal 创建与后续命令分开，后者按原绑定和命令 ID 验重。创建失联先查状态，不能证明时保持未知。 |
| 无人观察 | 已受理者按原授权、限额与期限继续。查询、断连、重连不续期。专用 Goal 沿用 Product 的调用与收尾预算。交互 [run_goal](../../../../src/loushang/harnesswork/integrations/goal_run.py) 当前每次显式运行有独立时间窗，run 最多 24 步，step 一步，默认 600 秒。步数耗尽可仍为 active，不自动再发 run。 |
| 遇到审批 | [现行交互规则](../../../../src/loushang/appservice/_scope_interactions.py) 拒绝失去控制方的未答请求和无人时的新请求。已受理的回答继续结算。拒绝未能结清时隔离新控制方，重试结算。重连不能接手旧问题。Goal 成果评审另按当前候选和凭据复核，不能代替工具许可。 |
| 回来核对 | 先重新授权。支持执行事件的路径[先订阅再捕获快照](../../../../src/loushang/appservice/execution_service.py)，按内容游标和执行版本分别续读，任一缺口重取。新绑定水位重置，同实例同规范会话的旧提交记录可能仍在。用原 submission 或 execution 核对，未命中不能推断未执行。交互 Goal 核对目标、版本和最新命令，命令不匹配时不能归因。只读历史、记录过期、服务换代或证据不足均不自动重发。 |
| 暂停、取消和关闭 | 只对当前许可对象发控制。停止等待、请求停止、资源已释放分开展示。暂停时在途 Work 可能未结清，不能提前恢复。仅撤销观察权时关闭相应观察并按原规则处理交互。撤销执行能力、关闭会话或停止服务时，原负责人对相应范围封新受理、通知停止、排空并回收。清理失败由原执行方保留责任、隔离冲突操作，只重试清理。 |
| 判断结果 | 交互命令 finished 只说明此次命令结束。取消运行可留下 paused 目标。恢复已写入 active 后启动失败，须同时呈现命令失败，不能据此宣称正在执行。执行未决或无法核实则说明限制。progress 的 not_checked 不算验收。需要当前有效性时仅使用该路径已有的完整核验或明确的成果评审。无此能力只报告已知记录。 |

## 建议的后续验证顺序

1. **11H2** 在隔离目录用可控模型和真实工具做一次可计数的文件追加。分别覆盖受理前失权、受理后丢回执、运行中离开、无人审批、取消与回收失败。验证实际字节、进程退出和原记录，无重复副作用。参考[准入](../../../../tests/appservice/test_execution_registry.py)与[控制权](../../../../tests/appservice/test_client_scope.py)用例。
2. **11H3** 从安装版 lmux 跨目录重连。对照已完成和仍在运行两种结果，含旧控制方、事件缺口、找不到原标识和服务更换。先查清客户端进程退出后还保有什么标识。没有可用标识时不得以最近一条消息猜测原请求。
3. **11H4** 分别核对交互 Goal 的暂停、恢复、成果评审与专用 Goal 的[预算和观察](../../../../tests/coding/test_hosted_goal_budget_progress.py)。对比命令结束但目标未达成、超时收尾、冷恢复只读。核实新会话能否直接使用所需工具，不要求先发无关消息。
4. **11H5** 对照 Embedded、lmux 和 GUI 实际支持的路径，区分组件、安装入口与真实窗口证据。对比冷启动、同一绑定重复读取、失效后的解析、索引、目录扫描和进程次数。热态读取不得重新准备模型或重建插件索引。按 [ARD-008](../decisions/accepted/ARD-008-workspace-upgrade-compatibility.md) 对照[旧工作区用例](../../../../tests/coding/test_workspace_storage_compatibility.py)，保留单一存储权威、设置、插件选择、历史和旧端缺省命令。

新增命令、协议、存储或审批策略需另行设计。回退时停用新增入口并由原负责人结清在途任务，不回写旧历史。多客户端控制留给 11I，进程崩溃续跑、自动重放、扩大远端权限或 PR 门禁均不在本轮。

## 后续决策边界

建议第一条验收路径选普通开发任务，先回答“离开后执行到哪一步”。交互 Goal 沿已有入口验证。如希望 lmux 也能直接发起和控制 Goal，可在 11H4 单独评估入口与能力协商。若希望离线期间保留待审批请求，需要另行决定谁能重新呈现、何时过期、撤权后如何结算。
