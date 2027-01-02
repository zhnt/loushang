# 11G · Coding 的插件、Skill 与专业工具发现

[ARD-041](../decisions/accepted/ARD-041-session-plugin-activation.md) 扩展下文 11G 的空参限制。状态只读，显式激活走独占会话命令。

[ARD-040 · Product Composition Selection](../decisions/accepted/ARD-040-product-composition-selection.md) · [Components](../harness/product-selection-design.md) · [Review](../harness/product-selection-review.md)

- Authority: scope design under [ARD-038](../decisions/accepted/ARD-038-harness-overall-architecture.md) and [ARD-039](../decisions/accepted/ARD-039-harness-consumer-contracts.md)
- Owner: Coding Hosted、AppHost Session commands
- Design status: accepted
- Implementation status: local — [verification](product-adapters-verification.md)
- 基线为 [11F](hosted-tools-design.md) 的 b6d1951dd。本文同时定义整体架构、组件详细设计和验收边界。

## 11G1 · 用户任务与整体架构

用户希望在首轮前、执行后及重连后知道这个会话持有哪些插件、可见哪些 Skill、Arch 和 LSP 工具是否活动。各入口权限不同。

| 观察 | Embedded | Hosted lmux、GUI |
| --- | --- | --- |
| /plugins | Coding UI 的 bind_plugins 调用工作区管理与本地选择比较，保留现有写入、确认与重载边界 | 11F 缺少该入口。仅在当前受控 Coding 会话补空参只读摘要 |
| Skill | 本地目录及既有 Skill 选择、加载 | 摘要只列当前目录的有效名称和模型可调用标记，不提供正文或新调用入口 |
| Arch、LSP | 专业包保留选择、工具注册与资源释放，已有 /tools、/lsp | 使用相同会话事实。已有 /tools、/lsp 的可用时机、权限和行为不变 |

```text
Embedded /plugins → Coding UI → 原工作区管理与会话比较
lmux、GUI → V1 目录与 command_read → AppService 实例、成员、附件和控制代校验
                                   → AppHost 当前命令身份和 Session 准入
                                   → Coding Hosted 只读投影
                                   → Session 固定版本、Skill 目录、工具与 LSP 状态
工具执行 → 原策略、审批与专业适配器 → 原资源所有者结算
```

不引入第二套插件管理、远端写操作、持久记录、缓存、通用发现框架或新 RPC。不将管理客户端送入会话，不为观察触发插件更新、重建图或首次模型准备。平台仍允许产品完全不选择此能力。多控制者转交留在 11I。

## 11G2 · 组件详细设计

1. Coding 的 hosted/session_actions 在已有 extend 中合并一个私有且唯一的 builtin 描述符 plugins，无别名。仅当原目录主名与别名均不占用该名且与其他补项无冲突时加入。只合并一次，保留 11F 冷态 tools 的身份和发布切换。不在通用 Session、历史目录或其他产品注册。既有同名命令按原规则处理，不以字符串抢占或赋权。
2. 在 AppHost integrations 的现有动作 Protocol 边界识别产品提供的观察描述符与同步读回调。按对象身份判别。在目录上标 readOnly，非空白参数标不可用，禁止参数补全及状态读取。按原裁剪规则处理。read 重新解析当前胜出项，复用原来源、遮蔽、execution_available 和 execution_admission 校验。仅确切身份接受空参或纯空白。提交准入和执行复检均拒绝此描述符，不能从普通 dispatch、control、补全或模型执行绕行。与 11F 共用只读分流位置。AppService 沿用原前后校验，旧目录、旧附件、已关闭、未恢复历史不授权。
3. Coding hosted/plugin_status 用窄 Protocol 或 Callable 消费已有只读端口。每次同步读取，结果仅描述当时的各项事实，不承诺跨所有者原子快照。observe_plugin_selection 只取 revisions 的插件 ID、可选版本及 complete、excluded_ids 的局限，不请求 diagnostics。沿用 SessionPluginSelection，未提供端口或无选择事实时标 unknown，部分覆盖或排除项显式标 partial。持有版本不能推断当前工作区安装或启用，workspaceInstallation 和 workspaceEnablement 均标 unknown 并指向本地 /plugins。禁用、休眠、无权和未发布不能由缺席互推。
4. list_skill_statuses 只读当前捕获，输出 effective 项的名称、model_invocable 与有效总数。没有可用捕获时标 unknown，不能回退扫描。沿用 Coding 惰性元数据定义的保留工具名，分别以 get_tool_definition 的可见性和 get_active_tool_names 的成员关系表示 Arch、LSP 的工具状态。lspSessionEnabled 仅转述 get_lsp_status().enabled。always 已选但尚未发布时也可为假，on_demand 休眠时可为真。固定说明明确该值不能判断配置选择、进程状态或权限。各端口每次查询最多读一次，工具定义每个保留名最多读一次。工具未显现不等于插件未启用，活动也不保证执行许可。不得调用休眠工具描述工厂、读取配置文件、导入未选择的专业实现、启动服务或遍历工作区。
5. 通过 SessionCommandResultV1 原有界 JSON 传递。只输出上述白名单、固定说明和计数，不转发异常、路径、声明、摘要散列、诊断、Skill 正文或服务器信息。插件与 Skill 各最多 24 条，动态标识与版本各最多 96 个安全 ASCII 字符，限定字母数字起始和点、下划线、加减号，非法名称整条省略，非法版本留空，省略有标记，避免截断冒充别的身份。保持总量在原 16 KiB 内。缺失事实保守显示，版本身份冲突等来源不一致或准入失败返回原不可用错误。lmux 现有详情、GUI 通用命令面板展示原结果，无本地同名兜底，不把未知命令转为提示词。缺少新条目的旧服务维持原行为。
6. 刷新只重新读取当前代。新选择和重载沿原管理、会话重建、重连路径，新请求不保留旧回调或租约。只读不持有资源、激活延迟代或发出清理。失败、停止、释放与重试均归原 owner。

## 11G3 · 证据与退出

- 用隔离安装版对照 Embedded 与 lmux，GUI 按现有公共入口核对。分开记录组件替身、脚本模型与真实工具、安装进程和未覆盖环境。显式离线 probe 检查首轮前后、冲突与别名、参数和提交拒绝、超限与缺失、断开、旧代及重连。新 probe 不接入 PR 门禁。
- 插件核对启用、禁用、选择变更后的原会话持有与新会话重建、身份不一致拒绝、撤销和最终释放。Skill 核对未捕获、有效、禁用、刷新拒绝或发布失败保留原代、成功切换和释放。区分空列表与未知。
- 本地项目验证 Arch、LSP 均关闭、分别开启和组合。对照 LSP always 准备前后、按需休眠与激活。核对真实工具产物、策略或边界拒绝、文件变更刷新、重开、资源回收与失败重试。对照旧工作区复用及回退。
- 比较同代多次读取与失效的解析、索引、扫描、进程、持有释放及耗时，区分既有命令解析和额外发现成本。24 条仅限制输出，既有 Skill 集合及 LSP 状态投影成本单列。查询新增正文加载、激活、资源持有、重复索引构建和无关扫描均须为零。
- 发现授权扩大、重复效果、遗留资源或历史损坏即停止切换。可先撤下 Coding 描述符和回调，再回退 AppHost 分流。沿用原在途工作结算与相容恢复，无磁盘迁移或旧副本回写。结果、限制和遗留差距单独记录。
