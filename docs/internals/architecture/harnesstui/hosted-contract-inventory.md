# 11J2b · 单客户端公共合同盘点

- Authority: descriptive — Current
- Design status: not-applicable
- Implementation status: 源码基线 `9ffbcbf4592cce0fbf70937edffdc11b1258efec`，含 11J2a 本地成果
- Owner: HarnessTUI 与 GUI 客户端，AppServer、AppService、AppHost 和 Coding 各自维护所提供的合同

回答一个问题：同一用户、同一工作区策略、同一产品组合下，换一个入口完成同一件事，还缺哪一层？以下分别考察单个前台 Embedded TUI、安装版受管 lmux、GUI 的 live 路径。各次使用隔离的等价副本，不争用同一控制槽。WebUI 仅核对对 Rust 公共边界的影响。未用 fixture 的功能代替 live 能力，也未假设不同 profile 共用同一个服务进程。

本文为 [ARD-049](../decisions/accepted/ARD-049-hosted-client-parity.md) 的现状依据。[独立评审](hosted-parity-review.md) · [验证范围](hosted-parity-verification.md)

后续见 [11J2c 事件读取](lmux-event-delivery.md)及 [11J2d 工具进展、审批和业务提问](hosted-tool-interactions-verification.md)。以下保留盘点时的基线。

## 先分清四层事实

1. **业务能力**。[Coding 本地绑定](../../../../src/loushang/coding/ui/product_binding.py)直接组合产品端口。[托管 Coding](../../../../src/loushang/coding/hosted/session.py)经 AppHost 绑定 Session。Embedded 提供任务对照，既不要求联网，也不获得托管执行寿命。
2. **公共合同**。[App V1](../../../../src/loushang/appserver/protocol/model.py) 管 Mux、成员、模型、输入、交互与内容。[Execution V1](../../../../src/loushang/appserver/execution/operation.py) 增加提交、状态、命令、资源、Goal 等操作。[服务分派](../../../../src/loushang/appserver/execution/dispatch.py)仍按当前作用域与可选端口决定是否可用。操作名可编码，不代表产品已启用。
3. **客户端实现**。Python [连接租约](../../../../src/loushang/apphost/managed/connection.py)向 [终端绑定](../../../../src/loushang/harnesstui/mux/launch.py)借出基础、发现、执行端口。GUI [Rust AppClient](../../../../gui/app-client/src/lib.rs) 持有连接和挂接，按前端桥的类型转换。存在远程方法，不代表界面有入口。
4. **交互与实效**。[会话能力表](../gui-session-capabilities.md)与[命令目录](../hosted-session-commands.md)保留命令语法、可用范围和界面细节。本表补充数据路径、差异原因与验证责任。收到回复、模型确实调用工具、操作已产生效果、客户端完整显示是四项独立证据。

## 用户旅程与差距

| 任务 | Embedded TUI 对照 | lmux | GUI live | 合同判断与最小后续动作 |
| --- | --- | --- | --- | --- |
| 创建、首条、恢复 | 本地启动和恢复 | [11J2a](../coding/lmux-first-use.md) 新建空 Mux 首条建会话，已有 Mux 按原身份挂接 | 工作区草稿首次提交，可指定组合 | 复用成员与挂接合同。维持显式空模式、注册工作区及旧会话身份。关闭标签、删除会话和停止应用有不同后果 |
| 查找历史 | 本地历史 | F3、作用域、分页及页内过滤 | [Rust search_sessions](../../../../gui/app-client/src/app_client/mod.rs) 按已列会话 ID 分批请求 `mux/list` | `sessions/list` 的发现页与 GUI 的检索语义不同。不能靠客户端全库扫描补齐，未覆盖范围要可见 |
| 普通对话、流式回复 | [本地事件投影](../../../../src/loushang/harnesstui/conversation/projection.py) | [按快照选择提交模式](../../../../src/loushang/harnesstui/mux/conversation_binding.py)，仍由 [Controller](../../../../src/loushang/harnesstui/mux/controller.py) 读附件事件 | [Rust Attachment](../../../../gui/app-client/src/app_client/attachment.rs) 在执行路径读取复合快照及执行事件 | 普通对话具备路径。两种读取的快照切点、缺口及终态证据不同，优先查失步 |
| 插话、追加、队列、停止 | 本地运行中输入 | Enter、Alt+Enter、Alt+Up、`/interrupt`，区分执行和回合 | [客户端操作](../../../../gui/app-client/src/app_client/mod.rs) 有 Steer、FollowUp、Queue、TakeQueue、QueueReceipt、Interrupt | 复用 turn、execution、command_control。插话沿用所见游标，取回队列按版本与回执，执行中断不得扩大目标 |
| 模型、任务、命令 | 产品命令与本地操作 | [命令 UI](../../../../src/loushang/harnesstui/mux/_session_commands.py) 按需发现，模型切换、jobs、导入导出、命令查询 | 模型选择、命令面板和受控操作 | 复用 `session/models`、`session/model/select`、目录、读、提交、结果和控制。会话导入导出不等于普通输入带图 |
| 工具可用性与执行 | 本地工具注册、策略、运行及效果 | `/tools` 和命令查询，受管 Session 执行 | [SessionControls](../../../../gui/src/SessionControls.tsx) 选择工具并回读 | [已有工具证据](../harness/hosted-tools-verification.md)区分冷启动待就绪、允许、激活和真实调用。读、搜、改和检查的业务能力先沿既有路径验证，无需每端实现文件工具 |
| 工具调用过程 | 有工具开始、更新、结束及结果投影 | 内容流和审批可见，通用调用过程不完整 | 可管理工具、展示审批和执行状态，缺同等的通用调用过程数据 | **公共信息缺口**。工具目录、`/jobs`、运行状态、审批文本均不能证明某次工具调用已完成。见下方投影边界 |
| 工具审批与权限 | 本地审批及授权管理 | F2 完整展示后 `/approve`，另有 `/deny`。每窗口保存一个待处理交互 | [ToolApproval](../../../../gui/src/ToolApproval.tsx) 按可选范围展示同意、拒绝、取消，Rust 保存待处理列表 | V1 已有六种结果。先核产品实际提供的选项与多请求处置，终端缺少范围交互。不得仅凭枚举开放长期授权 |
| 用户选项提问 | 以产品实际提供的提问能力为准 | [Reducer](../../../../src/loushang/harnesstui/mux/reducer.py) 没有从快照映射 `user_choice` | [Rust 投影](../../../../gui/app-client/src/app_client/projection.rs)校验选项，[App](../../../../gui/src/App.tsx) 关联问题后提交回答 | 已有可选快照字段。需核启用条件、何时获得新快照和去重。回答属于用户输入，与审批有不同语义 |
| 带图输入 | 本地附件能力受模型限制 | 当前投影将图像粘贴标为不可用，动作适配拒绝附件 | 客户端上传后提交资源引用 | 已有 [资源交换](../../../../src/loushang/appserver/execution/resources.py) 和 `resource_refs`。先验证该 profile 下的资源、模型、额度及清理，无能力时禁止丢附件后只发文字 |
| 插件、Arch、LSP、Skill | 本地管理、显式激活与命令 | `/plugins` 列表、选择激活及 `/lsp` 等受控命令 | [SessionPlugins](../../../../gui/src/SessionPlugins.tsx) 读取和请求激活 | [ARD-041](../decisions/accepted/ARD-041-session-plugin-activation.md) 限定会话激活。安装管理、目录可发现、实际调用分别验证。不得为显示状态启动 LSP、重建索引或装载全部插件 |
| Goal（11J2b 基线，现状见 [11J2e](hosted-goal-verification.md)） | Coding 的 `/goal` 绑定 | 没有交互式 Goal 入口，Python 远程实现缺少相应方法 | [交互 Goal](../../../../gui/src/InteractiveGoal.tsx)、复审、恢复和进度 | **传输适配与入口缺口**。[可选端口](../../../../src/loushang/appserver/execution/goal_client.py)、[分派](../../../../src/loushang/appserver/execution/goal_dispatch.py)与[执行型](../../../../src/loushang/appservice/goal.py)、[交互型](../../../../src/loushang/appservice/execution_goal.py)服务已有。独立核对执行型与交互型 Goal 的支持位和生命周期 |
| 断开、重连、未知结果 | 宿主退出与历史恢复 | `/command-result`、显式刷新、重新挂接。原提交号不保证跨窗口留存 | 在原服务实例和会话按提交号找执行，有终态时再按执行号读取可用的命令结果 | 仅可在有稳定标识和授权的范围核对。旧式回合无同等查询保证，不能从断线推断失败。审批、草稿及提交模式遵循[重连约束](../harness/lmux-reconnect-design.md) |

## 跨语言静态核对

对上述基线逐个读取 `AppOperationV1` 与 `ExecutionOperationV1` 的字符串枚举值。在 [Python App](../../../../src/loushang/appserver/remote_client.py) 与 [Python Execution](../../../../src/loushang/appserver/execution/remote.py) 分别匹配完整枚举成员引用，在 `gui/app-client/src/app_client/**/*.rs` 匹配带引号的同名操作字面量，再查分派、实际调用与上述表格。此数值用于定位差异，包含条件编译等源码，不是覆盖率，也不包括 managed 管理、活动分享或移交合同。

| 合同 | 枚举 | Python 引用 | Rust 字面量 | 差集 |
| --- | ---: | ---: | ---: | --- |
| App V1 | 20 | 20 | 14 | Rust 未匹配 `mux/create`、`mux/close`、`session/snapshot`、`sessions/list`、`turn/start`、`turn/interrupt` |
| Execution V1 | 21 | 13 | 19 | Rust 未匹配 `execution/get`、`session/lookup_resume_input`。Python 未匹配 `execution/goal_start`、`execution/goal_progress` 和六项 `session/interactive_goal_*` |

例如 GUI 可以经执行提交和中断实现同一意图，不能仅据 `turn/start` 的差异要求 Rust 补方法。Goal 的八项差异经远程类方法、Rust 调用与终端绑定交叉核对，不能只加一条斜杠命令。`find_submission` 与 `interrupt` 仍是共享操作，服务按绑定分派。

## 三个决定性的边界

**可选 Goal。** `ExecutionGoalControlPortV1` 声明启动、查找和中断。分派单独探测 `goal_progress`，复合快照分别声明 `supports_goal_start` 与 `supports_goal_progress`。交互式创建和状态、控制、恢复另有能力位，复审仍需核对具体服务端口。普通附件快照没有这些执行能力位。

**事件所有权。** [AppService](../../../../src/loushang/appservice/execution_service.py) 的 `snapshot_execution_session` 替换同一附件成员的既有执行流，`_consume_legacy_copy` 会消费已覆盖的附件副本，快照时为交互留例外。Rust 的 `poll` 在当前附件内可更新执行快照并重设读取位置，lmux 的显式刷新则通过重挂取得新代。Rust 的 `fill_approval_gaps` 在受控顺序中处理这些交互。此时若另设附件轮询，可能出现缺口。当前 lmux 没有并行使用这两个内容读取循环，不能据此解释实际故障。历史现场只能证实失步后界面仍显示旧值。[恢复试验](../coding/lmux-first-use-verification.md)注入了游标跳号，未证明实际触发条件。

**工具展示。** [AppHost 投影](../../../../src/loushang/apphost/integrations/_session_projection.py) 的 `_HostedConversationProjection.project_event` 投影文字、回合与交互，`_transcript_record` 仅处理用户和助手记录，纯工具调用可无文本记录。`SessionEventV1` 只有会话、游标、事件种类、文本、交互 ID。[ExecutionContentEventV1](../../../../src/loushang/appserver/execution/model.py) 包装同一事件并可带执行 ID，`ExecutionUpdateV1` 表达执行元数据。两者都不能稳定关联并发工具调用的开始、分段更新、结果和重连截断。增加 GUI 卡片或更换 Python 客户端不能恢复从未传输的信息。

## 结构基线

按 [11A 命令](../harness/overall-roadmap.md#结构证据)一次生成全仓图，2,381 节点、12,336 分类记录、truncated=false。取 eager、deferred 的不同有向模块对，含包本身及其点前缀，区内排除自边。入、出按区外直接调用方模块和被依赖模块各自去重。按 [SCC](../../../../src/loushang/foundation/graph.py) 计至少两模块的组。行数为递归 .py 物理行，含空行与注释。

| Python 区域 | 文件 | 行数 | 入 / 出 | 区内边 | 循环组 / 模块 |
| --- | ---: | ---: | ---: | ---: | ---: |
| harnesstui.mux | 14 | 3,292 | 3 / 35 | 29 | 1 / 3 |
| harnesstui.conversation | 56 | 18,674 | 32 / 81 | 133 | 1 / 2 |
| appserver | 61 | 10,377 | 76 / 1 | 190 | 1 / 2 |
| appservice | 30 | 7,845 | 20 / 15 | 65 | 1 / 5 |
| apphost | 84 | 37,118 | 29 / 146 | 310 | 2 / 15 |
| coding.cli | 27 | 1,996 | 2 / 81 | 26 | 1 / 3 |

mux 的区外运行时依赖仅到 appserver、harnesstui 其他组件和 tui。现有 launch、shell、terminal 形成包含重导出和延迟导入的组，后续不将业务适配塞进这组。区内循环不等价于包间循环，静态图不证明动态行为或涵盖 Rust。AppHost 的高出度含装配职责，不能仅凭数字下移至公共协议。
