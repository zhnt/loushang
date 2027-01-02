# 11J2d · Hosted 工具进展、审批与用户提问

- Authority: prescriptive — Target
- Design status: Accepted。见[评审记录](hosted-tool-interactions-review.md)
- Implementation status: 本地已实现，见[验证范围与差距](hosted-tool-interactions-verification.md)
- Owner: AppHost 投影、HarnessTUI 托管交互

## 适用性与范围

沿用 [ARD-049](../decisions/accepted/ARD-049-hosted-client-parity.md)、[11F 工具治理](../harness/hosted-tools-design.md)和 [11J2c 有界读取](lmux-event-delivery.md)。用户需要知道工具有没有活动、当前批准的是哪件事、模型在问什么。执行和策略留给现有产品与 Harness，展示不授予权限。先复核既有工作区工具、实际文件效果、拒绝和重连。AppServer V1 已有 STATUS、交互请求和撤销、普通会话快照的 user_choice。保留旧入口、消息格式、Rust 单读和 Python 批读。无需改动服务操作、工作区或 PR 门禁。

`Session runtime → AppHost live projection → AppService → AppServer V1 → 当前 AppClient 读取者 → UI`。图中仅 AppHost 的会话投影与 lmux 本地展示改变；[应用合同图](../decisions/accepted/ARD-049-hosted-client-parity.md)的依赖方向和执行所有者不变。GUI 既有执行内容流可收到同样的状态事件，GUI 布局和快照刷新节奏由该入口维护。

### 工具事实与表达

- 在 AppHost `integrations` 内提取工具反馈的纯判定，与 [执行反馈](../../../../src/loushang/apphost/integrations/session_control.py)复用已有工具名白名单和结果分类。其他名称统一为 tool，允许单独识别内置 ask_user 的结果提示。禁止输出调用 ID、路径、参数、模型分析、工具正文或错误详情。不得扩大已有执行反馈的可见范围。
- 在[现有会话投影](../../../../src/loushang/apphost/integrations/_session_projection.py)中，tool_execution_start 只表示开始处理请求，可能仍需审批。只有 message_end 的 ToolResultMessage 才表示返回结果，区分返回、错误、被替代。可能有无开始的结果。执行器 end、分段 update、审批决定和 agent_end 均不推断工具成功或文件效果。使用现有非空 STATUS，按到达顺序，每次 agent_start 重置计数，至多 16 条工具通知及一次省略提示。无额外订阅、逐调用缓存、历史扫描或重放。
- AppHost 的内部事件投影以可选布尔标记区分工具通知，仅限带正文 STATUS，默认关闭，标记不进入线协议。执行适配器在 _observe_projection 对这类通知仍按原路径分配内容游标并投递两个既有信封，复用最近的权威快照投影及草稿，不调用 project_snapshot。快照中的 cursor 仍取当前投递切点，revision 表示上次内容投影版本，通知不构造历史版本。内置提问沿用既有回合结束切点刷新。其他事件、显式普通快照、执行结算与私有 Goal 隔离不变。终端 reducer 可将提示写入本地有界显示记录。
- 这些是给人阅读的临时提示，不能供客户端解析、匹配同名调用、推导未见结果、充当审批依据或写入会话历史。重挂后沿用已有快照，未见终态即未知。精确关联并发调用、进度更新、跨重连恢复仍是[合同缺口](hosted-contract-inventory.md)，须另立版本化设计，涵盖调用与回合 ID、截断、顺序、协商与切点。此次不引入隐藏文本协议。

### 审批与中断

- [服务端](../../../../src/loushang/appservice/_scope_interactions.py)每会话最多 16 项，按授权和 ID 结算。终端沿用 HarnessWindowState 头项和 F2、/question、/approve、/deny。其余按到达顺序排队，显示数量。收到撤销只移除对应 ID，头项撤销才提升下一项。不得因 Ack、切窗、普通消息、工具提示或中断请求自行结算。相同 ID 同文忽略，在队 ID 异文、超过 16 项或同一附件额外排队正文合计超过 1 MiB UTF-8 时停止消费、标记 snapshot_required，显式刷新。头项仍受原 V1 约束。
- 头项更替必须使旧展示凭据失效，包括同一帧中的撤销再出现。展示绑定附件、代次、成员、会话、头项代次、ID 和原文。审批须完整查看当前内容；拒绝保留无需查看的路径。已在编辑的审批命令不能因换项或重挂改投新目标，须清除旧命令重新输入。已提交的动作只携带原目标，迟到失败不得污染新目标。审批范围缺少可信选项合同，不扩展长期授权。旧代重挂不复制队列或展示凭据。
- 中断仍依次由已有命令执行、会话执行或旧回合路径按既有目标分派。中断请求本身不等于完成。失步冻结、切窗隔离、未知不重试和显式恢复沿用原约束。

### 用户提问与回答

- user_choice 属于业务输入。附件快照有问题时提示；新用户消息或新回合清掉旧提示。活动期间内置提问可见工具结果提示，终端帮助列出 `/choice` 和 `Ctrl+B q`。不通过状态文本判断是否有问题。仅在用户主动查看时使用现有 AppClient `snapshot_session` 读取当前空闲成员的一次普通快照，不请求复合执行快照、不移动游标、不替换记录。冷态、旧服务无问题时明确提示，不新增空闲或每轮读取。
- 复用 ShellActions 普通槽，同一 shell 至多一个提问读取在途。绑定视图序号、状态对象、附件、代次、成员、完整身份、游标和空闲状态。切窗往返、关闭、成员变化、已有其他弹层、失步、游标变化或快照不匹配不得展示过期问题、覆盖新操作或改动草稿。用现有 TextPager 安全展示问题、选项 ID、标签和说明，失效即关闭或提示过期。与 F2 展示凭据分离。Esc 返回后用户自行输入普通回复，走现有提交、去重与回执。不自动填入或执行来自选项的文本，不将查看、数字按键或 Enter 解释为授权。V1 的普通回复不具备服务端按 question_id 条件提交的保证。

## 组件分工与规模复核

在 `6a999a80b` 独立复测，G11 计入的 mux 文件合计 1336 行（上限 1328），G16 的四个终端文件合计 1291 行（上限 1175）。此次按交互职责收拢，不提高额度、不改现有检查。增加内部子包 `harnesstui.mux.interaction`，根入口不导出业务实现。

- `commands` 统一局部命令名称和路由，保留 shell._command 入口与延迟清稿约定。成员生命周期仍由 shell/controller 执行，产品命令仍走既有 _session_commands。`help` 只格式化帮助文本。屏幕保留绘制、模态和完整展示凭据。
- `approvals` 处理有界待审队列与原有显式决定提交，保持纯状态变更和异步提交函数独立。`user_choice` 负责主动查看问题。共享的成员视图绑定由 shell 提供，避免提问依赖产品命令 UI。重用现有借用端口，内部协作者对 shell 的类型引用仅用于类型检查，不持有进程、连接或另一份状态。各子模块按需直接导入，不经子包入口反向聚合。
- reducer 复用 select_window 处理前后切换和已读，保持空集合和边界语义。复核旧 G11/G16 文件组及每个上限，另在本地逐文件核对新增交互子包清单、行数、G16 禁止依赖和导入方向。报告总量变化，防止拆包掩盖复杂度。迁移部分和新增代码均适用原有边界约束，不新增 PR 路由。先完成本轮三视角复审再调整组织。

## 验收与回退

用固定模型和隔离工作区核对读、搜索、修改、执行检查、审批允许和拒绝、断开、工具失败及连续追问。在长历史样本上计数新增通知的 project_snapshot 调用应为零，检查执行信封、快照切点、持久历史和重挂不回放。核对提示顺序和上限、无正文泄漏、两个待审与跨成员切换、旧代迟到、超限刷新拒绝旧审批、换项时旧拒绝草稿、重连后用户选择题、显式恢复、受限中断和资源回收。验证 V1 及旧端，分开记录真实服务与 UI 驱动证据。回退可分别撤去临时提示和终端交互，不迁移数据、不代答、不自动重试。
