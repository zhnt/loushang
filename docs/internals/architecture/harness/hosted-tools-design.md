# 11F · Hosted Coding 首轮工具发现与执行

- Authority: scope design under [ARD-038](../decisions/accepted/ARD-038-harness-overall-architecture.md) and [ARD-039](../decisions/accepted/ARD-039-harness-consumer-contracts.md)
- Owner: Harness Session、Coding Hosted、AppHost Session commands、GUI
- Design status: accepted
- Implementation status: local — [verification](hosted-tools-verification.md)
- 依据为 [11B 基线](consumer-verification.md)、[任务与退出规则](overall-roadmap.md) 和 11E9 的 `4d347c206`。本页同时给出整体设计和组件详细设计。

## 11F1 · 最早差异和边界

用户要在发出请求前知道当前工具，执行时能看到审批，断开后可查原执行。Embedded 在 agent_product_runtime.prepare_session 中准备图。安装版 lmux 创建工作区后 /tools 不可用，Managed 首轮模型却能调用七个工作区工具。Hosted 的会话已有活动工具，标准命令注册随能力代发布。提前准备会触及 Worker、插件和恢复生命周期。沿用惰性发布，将缺口限定为一次只读观察。客户端不推断首轮模型将收到的工具，也不把定义可见当成可执行。

```text
Embedded → Session 生命周期 → 已发布 Command 和 Tool
lmux、GUI → 原 catalog / command_read → AppService 附件、控制代、成员和实例复核
                                     → AppHost 产品绑定和会话命令准入
                                     → Coding 选择的冷态工具观察 或 已发布命令
                                     → Harness 标准只读投影
原 submit → 执行归属 → 首次准备与代发布 → 模型请求 → 工具策略与审批 → 结果与记录
重连 → 新控制代 → 查原执行和历史
```

不改变 Embedded、通用 Agent 行为、插件管理入口或多控制者规则。保持旧工作区、会话格式、包配置、协议版本和持久化顺序。11G 处理 /plugins，11I 处理并发产品。无新扫描、解析、索引、后台进程、缓存或门禁。

## 11F2 · 冷态读取的组件详细设计

1. Harness session 的 StandardCommandPackOwner 完成精确准入身份校验并成功绑定后，在该 Session 独有的 SessionCommandGenerationRegistry 留一项只读事实，表示含 tools 的标准包已选择、尚未开始注册。默认无此状态。首次进入注册阶段即永久撤下观察资格，包括注册失败、回滚和卸载。已发布、其他代或关闭后没有冷态回退。不保存工具、授权凭证、第二份命令表或 owner 引用。选择只允许解释当前已可见的状态，不替代发布时对当前权限的再验证。
2. SessionCommandController 默认不提供观察。标准实现仅在上述状态及标准端口俱全时提供零参数读操作，执行时复核。SessionCompositionBinding 给冷态单独接入 SessionToolController.get_available_tool_infos，直接读已注册定义。复用原活动名和 allowed 查询，限定为只读端口，复用标准 tools 空参处理和投影。不得调用热态 _get_command_tool_infos 或休眠描述工厂。热态继续使用原端口。不得进入通用命令执行、接受可变参数、主动加载 dormant 实现或授予 mutation。用窄 Callable 或现有 Protocol 传递，只依赖 Session 的控制器端口。Session 的 builtin 匹配、注册表 list 和普通执行保持原状。
3. Coding 在 hosted/execution 的既有 factory 显式选择该观察。AppHost 的 HostedSessionCommands 默认关闭。对 live 且执行可用的会话，仅当产品动作扩展完成后的最终目录无 tools 主名或别名冲突且端口可用，补一个内部唯一身份的只读描述符。该描述符仅在 Hosted 目录内使用，无别名、无参数补全。目录仍受原长度和裁剪限制。遇扩展占用按原冲突和拒绝规则处理。标准命令出现后完全沿用原路径。history、detached、未选择标准包的产品保持原响应。
4. catalog 对带非空参数的观察条目标不可用。服务端在实际读取时以当前目录重新解析一次，在缩为命令名之前按内部描述符对象身份分流，保持控制代、Session、扩展遮蔽、execution_admission 和可用性校验。只接受无参数或纯空白。提交准入和执行复检拒绝该观察描述符，即使参数为空。不得依赖客户端 readOnly、来源字符串或旧目录结果授权。冷转热按实际请求当前代处理。重连后旧附件不获访问权。权限、准备或关闭失败时保留原拒绝与清理，绝不借失败绕行。
5. 复用 SessionCommandResultV1 的有界数据和 AppHost 白名单。沿用 active_tools、available_tools、status，冷态加 toolsPending=true 和固定 message，解释只读且首次执行可能改变工具。禁止附带来源路径、未注册工具名或模型配置。lmux 原样展示结构化结果。GUI 通过现有 Rust SessionOperation::Tools 和 Web、Native 公共 SessionControls 显示本地化说明，禁用切换及重置，允许刷新。缺少字段按旧服务处理，旧客户端即使发提交也由服务端拒绝。超限时沿用 truncated 错误，缺少清单时 GUI 禁止操作。正常冷态的确认按钮也禁用。GUI 通用命令面板沿用同一准入。无需新 RPC。

## 11F3 · 执行、审批和恢复

AppService 按 attachment、generation、member、service instance 接纳请求，在读取前后复核。首次准备和工具定义仍归 Session。工具策略和审批归现有执行端，客户端只回答有效的待决项。检查 allow_once、手动拒绝、策略拒绝及无模型。确认正文、工具结果、文件字节与退出结果。受理后和待审批时断开，取新控制代，查同一 execution 或 submission 和原历史。不得重提工作以探测结果。原未决审批在断开时拒绝，无控制者也拒绝，重连只处理新的请求。旧代回答应被拒绝。重启只承诺原持久历史。准备失败和关闭中断仍由原 owner 持有至结算，重试只推进清理。发现效果重复、授权扩大、丢历史或失去清理者即停止切换并重审。

## 11F4 · 验证与退出

- 显式离线 probe 对照冷、同代重复、首轮和热态，核对拒绝、冲突、禁用、销毁、失败后无回退。核对 on_demand LSP 休眠时描述工厂调用为零、未注册名称不可见、热态原状、已注册但禁用项的 allowed=false，以及超限和带参确认。统计解析、索引、扫描、启动、持有和释放，分离启动与额外工作。用相同环境记录样本量和耗时，无新阈值。
- 隔离安装用空配置分别启动 loushang 和 lmux new -s dev，后者 /new cwd Work。核对 /commands、/tools、无模型与退出。用脚本模型加真实工具验证 Managed 的读写、搜索、编辑与执行，分开报告安装入口、脚本、组件和授权真实模型的证据。GUI 只核对已有路由与交互，明确未覆盖部分。
- 复用 Hosted 执行、审批、恢复、终端、GUI 回归与旧工作区副本。重复进入不产生额外效果，已接受任务的结果可查，关闭后资源可释放。保留版本对照。撤回时先关闭 Coding 选择，按原控制代和记录结算在途工作，再撤下观察和 UI。无磁盘迁移，禁止用旧副本覆盖新工作。
