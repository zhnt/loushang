# GUI、Embedded TUI 与 Hosted TUI 的会话能力

[11J2b · ARD-049 单控制端的 Hosted 能力复用](decisions/accepted/ARD-049-hosted-client-parity.md) · [公共合同盘点](harnesstui/hosted-contract-inventory.md) · [独立评审](harnesstui/hosted-parity-review.md) · [验证范围](harnesstui/hosted-parity-verification.md)

[ARD-041 · Session plugin activation](decisions/accepted/ARD-041-session-plugin-activation.md) · [Review](harness/plugin-activation-review.md)

[ARD-040 · Product Composition Selection](decisions/accepted/ARD-040-product-composition-selection.md) · [Components](harness/product-selection-design.md) · [Review](harness/product-selection-review.md)

| 能力 | Embedded TUI | Hosted TUI | GUI | 后端拥有者与本轮处理 |
| --- | --- | --- | --- | --- |
| 命令发现 | 斜杠命令补全 | 会话命令目录与补全 | 输入 `/` 查看可用命令，Tab 补全，Enter 保留已输入的参数 | GUI 读取 Hosted 命令目录，未识别的命令不发送给模型 |
| 输入历史 | ↑、↓ | 终端输入 | 首个可视行按 ↑ 回看输入，↓ 返回原草稿 | 恢复时从会话消息初始化，窗口内按会话保留最近 100 条输入及斜杠命令，连续去重，不重发附件 |
| 模型与推理档位 | `/model`、`/models` | `/model`、`/models`，包括 `--thinking` | 输入框的 ModelPicker | Hosted 与 GUI 均走 `session/models`、`session/model/select`，由当前 Session 的模型选择能力生效 |
| 会话搜索 | 历史选择器 | F3 后用 `/` 筛选当前页标题 | 侧栏搜索会话名、项目和历史正文 | GUI 从当前 Host 的目录分批查询，选择时按原身份打开 |
| 复制与分支 | `/fork`、`/clone`、`/branch`、`/tree` | 同名命令，按记录 ID 操作 | 选择分支点或切换消息路径 | 新副本有独立身份，通过 Mux 打开。切换路径保留原记录。若目标早于本次恢复的首条输入，另开副本以保留原会话的恢复凭据 |
| 导入导出 | `/export`、`/import` | 参数指定客户端文件 | 使用本机文件选择器 | 通过会话内分块传输，校验 SHA-256。HTML 仅供查看，JSONL 适用于无附件记录，附件随 ZIP 携带 |
| 旁路提问 | `/btw` | `/btw 问题` | `/btw 问题` | 同一个 Session 的独立提问入口，回答不写入主对话 |
| 直接执行 | `!`、`!!` | 同左 | 输入命令并确认 | 共用 Session 命令执行与权限检查。`!` 排除模型上下文，`!!` 保留 |
| 新建 | `--composition-set` 或原有推断 | `/new <scope>` 或 `/new-with <scope> <set> [title]` | 新会话草稿中选组合，首次发送时提交 | AppService 和 Coding 生命周期管理当前实例。GUI 还处理已注册工作区和临时会话 |
| 删除 | `/delete` | `/close --yes` 关闭 Mux 成员 | 侧栏会话菜单「删除会话」 | GUI 走工作区会话删除，包含记录清理。Hosted 的关闭成员具有独立语义 |
| 重命名 | `/rename` 或直接给名称 | `/rename [name]`，写入会话元数据 | 「＋ → 工具 → 会话信息 → 重命名」，保存后回读 Host 确认的名称 | 通过 `session/command_submit` 提交 `rename`，由 Coding Session 写入元数据 |
| 插件与 Skill 发现 | 本地 `/plugins` 预览和管理 | `/plugins` 会话列表与空格激活 | 同一列表，确认后提交激活 | [会话摘要](harness/product-adapters-design.md)只报告当前持有、有效 Skill 和工具状态。工作区安装及启用状态须在本地核对 |
| 工具管理 | `/tools` 及其子操作 | `/tools` 读取，变更走受控提交 | 「＋ → 工具 → 管理工具」 | 标准工具命令、Session ToolController 和 ToolActivation。GUI 展示已注册、允许与活动状态，并支持开关和恢复默认 |
| 审批与权限 | 审批卡片与 `/permissions` | F2 查看，`/approve`、`/deny`、`/interrupt` 处理 | 对话内审批，工作面板「执行 → 权限」查看待审批项、设置模式和撤销授权 | Harness 决定审批选项与保留范围，AppHost 公开当前会话的审批编号 |
| 手动压缩 | `/compact [instructions]` | `/compact [instructions]` | 「＋ → 工具 → 会话信息 → 压缩上下文」 | 同一 Session Compaction。GUI 可从 `/compact [instructions]` 或会话信息填写压缩要求，复用 Hosted 的 Execution Guard、Registry、中断及对账 |
| 会话信息 | `/session` | `/session` | 「＋ → 工具 → 会话信息」 | Session 检查能力提供名称、身份、上下文 Token 和活动工具数。模型仍在 ModelPicker 显示 |
| Goal | Coding `/goal` | 当前 Hosted Slash 清单无 `/goal` | 输入框「模式 → 目标」与工作面板 | GUI 使用现有 Coding Interactive Goal 接口 |
| Prompt、Skill | 资源命令及 Prompt preflight | 可发现当前描述，专用命令执行入口暂不可用 | 规划中的动态入口 | 保持 ResourceBundle、Skill 目录和正文授权归属 |
| Extension | 已注册命令及 Extension Runtime | `/extensions` 查询已加载扩展。动态命令可发现 | 「＋ → 工具」或 `/extensions [id]` 查看扩展与诊断 | 共用 Hosted 只读查询，动态命令的执行仍需 Host 侧准入 |
| LSP | `/lsp` | `/lsp`、`/lsp status`、受控 `/lsp stop` | 「＋ → 工具」或 `/lsp` 查看状态、按工作目录停止指定服务 | Coding Session LSP supervisor，变更走 Hosted 受控提交 |

Hosted 命令清单与特殊路由详见 [Hosted Session Commands](hosted-session-commands.md)。

## 会话恢复和运行中的输入

重启后，可直接用 `/session` 查看会话信息，用 `/tree` 分页查看历史。尚未启动运行时的会话没有活动工具和后台命令。读取历史不会写入用户消息、启动模型或创建 Execution。切换分支、改名、压缩和工具配置需要运行时。可主动执行 `/restore` 恢复，也可发送首条消息。

Enter 追加的本轮要求在工具准备前、启动前和工作区审批后生效。检查只看队列是否有待处理消息，正常交付仍由 Agent 消费。跳过的调用按原 ID 返回未执行结果，先前批准的事实仍保留。已经启动的工具继续返回实际结果。立即停止使用中断。Alt+Enter 的下一轮输入不影响当前工具。

GUI 和 Hosted TUI 在追加请求等待回执时，按 Host 和会话阻止重复发送。切换会话不会解除保护。中断可以更新执行状态，迟到的成功回执只能清理原来的草稿。

两端用 Alt+↑ 取回待处理的文本，通过同一个 `queue` 控制命令读取并校验队列版本。客户端在取回前保留原文。若 `take VERSION NONCE` 的回执丢失，客户端使用同一标识查询 `receipt VERSION NONCE`，确认取回后才合并到草稿。查询不会取走新消息。每个活动会话绑定只保留最近 128 个操作的标识和结果，不保存正文。关闭绑定、重启 Host 或回执被淘汰后无法保证恢复。旧客户端仍可按版本取回，回执恢复需要客户端和 Host 都支持新参数。

GUI 从历史记录恢复长草稿时，校验原始记录 ID、字节数和摘要，按 Unicode 码点计算 262,144 个字符的上限。Hosted TUI 保留终端编辑器的独立字节限制。

明确拒绝只在同一轮、同一授权上下文内对相同操作复用。仅在比对拒绝记录时，忽略简单命令的超时差异，识别单个文件的等价相对路径和简单删除命令的等价写法。复杂命令仍按原始指纹比对。策略和有效授权先行检查。超时、关闭及取消不记作用户拒绝。

当前会话最近一次执行因模型响应失败时，GUI 和 Hosted TUI 通过 `/recovery` 查询本轮已完成、跳过、出错的工具结果数。统计随运行时保留，不推断文件变更。继续操作仅在空输入框内提供可编辑建议，确认发送才开始新一轮。

## 恢复与审批决策

基线为 `5e8783536`。Codex 作为此次 Coding、Harness、AppService、AppHost 及客户端的受托实现者，接受[评审版本 1](hosted-recovery-v1.md)（Git blob `97a4176fe05299d3dbd7fe147e84a5ab2a66c383`）。三个独立审查均未发现设计阻塞，以下约束已采纳。

- responsibility 复查 ARD-006、execution_service 和 session_control。提交管理命令须绑定控制者及提交 ID。沿用原 Guard 与同一绑定，在原发布检查后一次性消费，完成结算并释放首个控制者，不发送模型请求或触发自动命名。
- cohesion 复查 Coding 适配器、命令契约和授权网关。只向历史态开放无参数的恢复操作。当前模型失败才提供工具结果汇总及继续建议，继续使用正常新输入。复用拒绝只影响是否再次询问，不修改原始授权及审计指纹。
- compatibility 复查 ARD-005/008、Transcript 和发布失败路径。以版本化元数据区分用户主动执行的管理命令与普通文字，保留原始回执并排除模型上下文。失败关闭、未知结果不重放。已结束工具的统计不证明文件是否落盘。

不改变既有进程、生命周期图和线协议。内嵌 TUI 沿用自身恢复入口。Hosted TUI 和 GUI 均使用当前会话命令通道。

## 历史搜索的 G11 边界复核

本次由实现者按 AppServer 协议和 AppService 成员准入职责复核，基线为 `f18985847`。普通 `mux/list` 的空请求和目录响应不变。搜索请求带 `query` 和 `sessionIds`，每页最多 8 个会话，查询最长 128 个字符。AppService 在目录锁内核对成员。AppHost 从当前分支的用户和助手正文中匹配，每会话从最新记录起最多检查 8,192 条、200 万字符。返回值仅含命中 ID 和是否搜完。超限或不可用时显示结果不完整。搜索不会附加到会话或创建索引。

G11 继续统计原有全部文件。AppServer 的请求、响应校验增加 24 行，编解码增加 17 行，客户端接口增加 1 行，合计从 2,783 行增至 2,825 行。AppService 的运行时增加 35 行，进程内客户端增加 1 行，合计从 2,159 行增至 2,195 行。两组只计入这次实增，保留现有导入和生命周期约束。

## 审批与权限的控制边界

已有会话可从「＋ → 模式 → 权限」或输入 `/permissions` 打开「执行 → 权限」。命令在本地处理，保留附件草稿，不创建会话或提交模型请求。菜单和工作面板共享当前会话的权限快照。执行期间仍可核对和处理待审批请求，模式和授权只读。

聚焦展开的权限标题后，数字键和方向键选择模式，S、P、U 分别选择本次会话、项目默认和用户默认。Enter 应用，确认时 Y 或 Enter 继续，N 或 Esc 取消。Tab 跳到可操作的待审批项或授权，方向键可在各范围间移动。方向键可连续跨页，Home 和 End 定位整个列表的首尾，Page Up 和 Page Down 每次移动 10 条并循环。授权每页最多 10 条，面板展开且窗口可见时定期刷新当前页，窗口重新获得焦点时立即核对。摘要被缩短时，展开「完整授权详情」可按范围和授权编号查询脱敏后的请求方、能力和完整摘要。其他会话已撤销同一授权时，Host 标明该授权已失效。

待审批请求和模式使用轻量快照，读取时不加载持久授权文件。权限修改与执行提交互斥，当前会话在核对期间暂停发送。Host 仅保留本次会话实例最近一次权限修改的编号和结果。回执丢失时，GUI 只读查询快照，按编号核对，避免重复修改。若实例已更换或编号已被后续修改覆盖，界面不宣称原修改成功。

在「执行 → 权限」中选择待审批项会定位到原卡片。卡片获得焦点后，Y 允许一次，N 拒绝并继续，Esc 中断。展开更多授权范围后，S、P、U 只对实际提供的会话、项目、用户选项生效。模式标题显示后端已生效的值。保存项目或用户默认值和开启完全访问仍需确认。

审批决定沿用当前连接的交互响应。回执不确定时，「重新核对」通过 `session/command_control` 只读查询当前会话。只有原编号仍在等待时才能再次选择。查询失败保持禁用，查询成功且原编号已失效时移除旧卡片。切换控制代际后丢弃旧响应。

审批卡片需先取得当前控制连接下的操作详情。长操作与参数分段显示，完整展示前保留拒绝和中断，禁用允许。切换请求、内容变化或断连会清除展示记录。方向键、Home、End 和数字键按允许一次、可用授权范围、拒绝的顺序选择。

原生窗口短暂重载时，Rust 客户端可在已有租约内保持同一控制连接。恢复时读取待审批列表，缺少事件的请求用 `inspect:<公开编号>:<页号>` 分页取回原展示内容，每页最多 2048 字符，最多 128 页，与实时事件的 262144 字符上限一致。审批事件还受传输帧大小限制。较长的审批详情和授权详情通过同一控制连接分段读取，每段都要通过权限检查。请求中途失效或内容版本变化时丢弃不完整内容。控制连接丢失后按 G16 拒绝未答复的请求，新控制方不能接管。断连期间不重发决定。

### 实现审查记录

Codex 以 GUI 与 Hosted 集成实现者身份审查了 `64e40fa51`、`f1bf06cf0` 和 `d0f3e2d2a`，接受以下边界。AppHost 的 `integrations/_session_permissions.py` 只从 AppServer 引入 `SessionCommandResultV1`。Harness 的内部动作编号留在 Host。AppService 在异步调用前后检查控制权，执行期间只开放读取。权限操作复用已有命令通道，无需创建执行。

按 `64e40fa51` 的差异核对代码规模。协议枚举增加 3 行，分别表示会话、项目、用户授权。远端命令探测增加 2 行，在查询前限定命令名。AppService 增加 10 行异步权限分派和控制权复查。验证覆盖 Hosted 命令、审批结果映射、原生 GUI 并行审批、策略写入失败后核对及中断后继续对话。

## GUI 调用链与执行状态

React 提供具体业务操作和会话作用域。Native 的 Tauri invoke 和 Rust Web 的 live action 分别核对连接 epoch 与 Host 实例，再交给同一 Rust AppClient。AppClient 从当前 Attachment 的成员映射生成控制请求，AppServer 和 AppService 在访问 Coding Session 前复核成员、控制代际和实例。

- 会话信息和工具清单使用 `session/command_read`。裸 `tools` 是只读形式，活动集合变更仍由标准工具命令处理。工具说明使用现有 ToolDefinition 说明的有界投影。执行许可仍由运行时策略与审批决定。
- 重命名、工具变更和压缩使用 `session/command_submit`。GUI 生成一次 Submission ID，并在当前窗口内按 Host、Mux 与会话保存未收敛提交。查询使用 `execution/find_submission` 和 `session/command_result`。会话或连接切换后，旧响应随原面板失效。同一 Host 重连后，重新打开面板可以沿原 ID 查询。查询失败时保留原编号，只允许继续核对。Host 明确返回未找到记录时解除操作锁，用户手动重试同一命令及参数时沿用原编号。不同输入使用新编号，重连不会自动重发。
- 压缩停止使用 `execution/interrupt` 并指向已对账的 Execution ID。终态以 Registry 为准。GUI 随后读最新会话或工具状态，失败反馈保留结果或执行错误码。
- 入口依赖带 Hosted Session Command 的 AppHost。Hosted 会话运行时随普通会话输入启动或恢复。尚未启动的会话，以及未提供对应能力的会话，会收到后端的不可用反馈。未确认提交的窗口内状态随窗口关闭结束。

### Web 会话重命名

在已连接的视图中，向 `POST /api/loushang` 发送以下请求。示例中的工作空间、视图、服务实例、连接代次和会话 ID 须来自当前连接，每次新提交使用唯一的 `submissionId`。

```json
{
  "operation": "live",
  "action": "session-operation",
  "workspace": "<workspace>",
  "viewId": "<viewId>",
  "input": {
    "serviceInstanceId": "<serviceInstanceId>",
    "connectionEpoch": "<connectionEpoch>",
    "sessionId": "<sessionId>",
    "operation": { "action": "rename", "submissionId": "<submissionId>", "name": "项目进度" }
  }
}
```

请求头包含 `Content-Type: application/json` 和 `X-Loushang-Client: 1`。名称去除首尾空白后须为 1 至 256 个字符，不能包含控制字符。收到 `executionId` 表示已受理。将 `input.operation` 换为 `{"action":"lookup","submissionId":"<submissionId>"}` 查询终态。成功后用 `{"action":"info"}` 回读 `result.data.session.session_name`。标题变化不会替换会话或使当前连接失效。

## 动态命令入口

GUI 和 Hosted TUI 通过当前会话的 `session/command_catalog` 获取命令、别名和参数候选。GUI 仅查询不超过 512 字节的单行参数前缀，重命名、压缩和本地快捷操作的参数不参与补全。目录加载期间按下回车，GUI 在精确匹配后执行一次。修改输入、切换连接、失焦或按 Esc 都会取消等待。

已有面板负责各自的展示。对没有专用面板的命令，GUI 和 Hosted TUI 都按完整参数查询访问模式，读取走 `session/command_read`，变更走 `session/command_submit`。GUI 在提交变更前显示确认。Host 在执行时复核命令归属、访问模式和会话权限。

## 后续动态入口

1. Prompt 模板与 Skill 属于普通输入的资源解析。选择条目后保留用户可编辑的参数，最终由其普通 turn 路由和 Prompt preflight 解析。先验证 Hosted 输入路径对模板展开、Skill 正文授权及恢复会话的资源代际行为，再开放条目。Skill 正文由授权的 Host 目录加载。
2. Extension 命令描述来自已加载的 Extension Runtime。开放某一命令的执行前，核对 Host 是否有对应的命令上下文、权限、参数补全和阻塞交互能力，以及 Execution 生命周期能否完整接管其结果。继续将只有 Embedded UI 上下文的操作标为当前不可用。

## 技术验收记录

实现代理 Codex 审查了 `lane/gui` 基线 `e5a76e4e0` 与 `feature/gui-session-capabilities` 的交付差异，范围为 GUI 展示、Native 与 Rust Web 桥、Hosted Session Command 投影及执行归属。接受复用现有只读查询与受控执行的设计。工具业务与压缩仍由 Coding Session 和 Harness 处理，会话信息从后台直接投影。Native 与 Rust Web 共用 AppClient 请求构造和对账，实现没有新增 AppServer 操作、业务 Registry 或直接调用 Python Runtime 的路径。

Linux Native 使用真实 Tauri WebView 和隔离测试 AppHost 验证了菜单入口、工具关闭与恢复默认、会话身份和压缩终态。Rust Web 进程验证了工具状态回读、成员隔离、旧 epoch 与 Host 拒绝、运行中的压缩准入。共享 Hosted 测试验证了压缩成功、失败、中断和按原 Submission ID 恢复。

基线记录。扩大 Coding 检查中，`tests/coding/test_hosted_interactive_goal.py` 的八个用例超时，停止该轮时已有 1,440 项通过。八项超时在未修改的 `e5a76e4e0` 全部重现。原 Rust Web 测试首次回查提交偶尔返回结果未知，本轮在测试中按原 ID 限时等待实际回执。

## PR 1136

基于 2eab96d1d，Codex 作为受托集成方接受[共享回执与恢复规则](hosted-session-commands.md#pr-1136-recovery-rules)。
独立评审 pr1136_ownership、pr1136_cohesion、pr1136_recovery 分别核对职责、依赖和异常恢复。
首轮指出隐藏消息取文和临时卸载后重复提问的风险。修订版统一历史可见性检查，由 App 持有用户提问，
先保存导航回执再释放在途状态，使用原会话读取并确认目标会话绑定后回填。三方复核 V2
（SHA-256 `6d3236001d7e2d57a53f9ad3543454f17bdbf424aaa64b613a86bb637d3fd705`）均通过。

### 本轮追加的有效期

GUI 和 Hosted TUI 在用户提交时取当前会话的事件游标，以 `observedCursor` 随 `turn/steer` 传递。它是正整数，仅追加操作可携带。AppService 复核连接、控制代际和成员后，执行型 AppHost 只接受当前 Execution 下从 TURN_STARTED 到最新事件之间的游标。缺失、过期、超前、已中断或已结束时拒绝，客户端保留草稿。无 Execution 的旧会话接口保持原样。

确认表示本轮已接收。代理结束、出错或中断时，Host 取消未消费的本轮追加，连同待投递项和对应证据一并清理。下一轮输入、系统消息和历史记录保持原样。旧客户端缺少游标时需同步升级。不涉及存储迁移或新依赖。

基于 `bf618a38a` 的 S1 方案（SHA-256 `c6b13d92b8bdf6fc8090bd76a0cbff7402b96de8778fe2fa8acab386342919ae`）由 steer_ownership、steer_cohesion、steer_recovery 分别独立评审职责、依赖、兼容与恢复，均无阻断。Codex 以 Hosted 集成实现者身份接受。按评审意见在重试前清理，异常退出兜底，旧中断入口同步关闭追加，客户端保留游标精度。复验覆盖延迟到达、失败、中断以及后续输入隔离。
