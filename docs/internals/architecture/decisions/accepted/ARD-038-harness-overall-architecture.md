# ARD-038 — Harness 整体架构与跨产品执行边界

后续决定只在 [ARD-047](ARD-047-web-activity.md) 的前台 Web 和 [ARD-048](ARD-048-control-handoff.md) 的同机双确认移交范围内扩展接入。见[验收](../../appservice/control-handoff-verification.md)。

[11I4 · ARD-046](ARD-046-service-observation.md) 单独定义服务端授权的活动观察目标。本文原部署、控制与审批规则继续有效。

[11I · ARD-042 进程内多客户端观察](../../decisions/accepted/ARD-042-mux-observation.md) · [详细设计](../../appservice/mux-observation-design.md) · [独立评审](../../appservice/mux-observation-review.md)

[ARD-040 · Product Composition Selection](../../decisions/accepted/ARD-040-product-composition-selection.md) · [Components](../../harness/product-selection-design.md) · [Review](../../harness/product-selection-review.md)

- Authority: normative — cross-scope target
- Design status: accepted
- [评审与接受](../../harness/overall-review.md)
- Implementation status: partial
- Owner: Loushang architecture · Harness, Products, AppHost, AppService, AppServer and clients
- Scope: Phase 11A · [基线与后续独立目标](../../harness/overall-roadmap.md)

## 1. 要解决什么问题

用户在本地修改项目，换终端后继续观察已提交工作，或在 PPT 中只使用编辑和检查。这三件事需要不同的接入方式，却都要求执行权限、工作区身份、结果和清理责任明确。一个组件值得存在的理由是它守住独有的不变量、管理独立寿命的资源，或隔离会独立变化的外部约束。仅转发调用、重新组装同一事实、为每个界面复制运行时都增加验证成本。

首要约束是原工作区可恢复、权限不扩大、每项效果可归责。其次是调用方能按需组合、局部改动不迫使所有产品同步修改。再比较路径长度、扫描和加载成本。以[当前职责图](../../harness/current-owner-map.md)、[系统原则](../../loushang-architecture-principles.md)和[现状证据](../../harness/overall-roadmap.md#baseline)为起点。

| 选择 | 小产品接入与故障隔离 | 维护和运行成本 |
| --- | --- | --- |
| 保留全部现有内部接线，逐个补客户端命令 | 最快恢复个别操作，兼容风险低。调用方仍需理解私有启动和恢复细节 | 每个入口都可能重做选择、诊断和失败清理 |
| 所有产品统一走完整 Session 和托管服务 | 远端路径统一，文档生成和离线调用也背上会话、服务和授权上下文 | 改变现有可选性，服务故障波及无关操作 |
| 保留多种入口，按操作复用同一职责组件 | 调用方按需绑定，执行规则可独立验证，现有入口可逐个回退 | 要维护协议转换、精确身份与多部署对照样本 |

**选择第三项。** 本决定约束组件职责、依赖、复用和验证边界。现行接口、物理部署、权限与数据格式继续有效。未决定文件移动清单、协议字段或一次性目录迁移。

## 2. 系统环境与依赖

下图的箭头表示一次请求沿途的调用或委托。部署可以同进程，实际源码依赖通过装配和注入维持单向。

```text
PPT 文档 ── 可选编辑、检查 ─────────────────────► Workspace 受限操作
          └ 显式委托 ──► 已注入的应用客户端
Embedded UI / SDK ─► Product 本地装配 ──────┐
                                            ▼
                                     Product Session 适配
                                            │
lmux / Hosted TUI / GUI                     │
   └► AppServer ► AppService ► 已绑定产品端口 ─┘
                    ▲                       │
             AppHost 装配和托管              ▼
                              Harness Session（可选 Agent 配置）
                                ├► 单一 Agent 循环 ► AI
                                ├► 能力、资源、工具、工作区
                                └► 会话历史、维护、执行与释放
```

- Product 决定语言、提示、风险默认值、内嵌插件、启用条件和产品操作。Harness 可给出可覆盖的通用默认值。Agent 推进模型与工具循环，AI 负责模型传输。Method 定义工作要求，HarnessWork 保存履行事实，Product 绑定，Harness 不回调导入这些上层包。
- 本地路径不需要 AppHost。托管路径由 AppHost 装配产品和管理应用、运行实例与关闭顺序。AppServer 管传输和协议边界，AppService 管应用语义、Mux 成员、连接作用域、控制权与已接纳执行。调用已注入的产品端口，不能经网络取得 Python 对象或原始授权后端。Hosting 只在已有明确选择的路径提供进程机制。
- lmux 是 Coding 的命名工作区服务管理和终端入口，管理操作走 AppHost 管理接口。会话交互复用 HarnessTUI、应用客户端和已协商的执行能力。GUI 是另一客户端。图中共用抽象路径不保证同一服务地址、同一 Mux 或所有部署都支持同一命令。
- PPT 普通文档路径可完全绕开 Harness。可选编程路径和新建 Coding 会话的显式委托分别遵守 [ARD-036](../accepted/ARD-036-programming-selection.md) 与 [ARD-037](../accepted/ARD-037-ppt-product.md)。客户端接入不把 PPT 升格为已安装的 Hosted Product。

## 3. Harness 内部职责图

以下按变化原因分组，沿用现有包和[精确所有权](../../harness/current-owner-map.md)。分组用于定位变更，不能据此推断组内可任意互引。根包保留窄入口、现有共享值与兼容路径。新增实现跟随责任组件。

| 协作范围 | 各自掌握的事实或动作 | 依赖约束 |
| --- | --- | --- |
| 接入 | host 管运行入口和投影，cli 管命令行适配，commands 管命令契约，events 管运行事件 | 入口转换后调用已绑定操作。命令执行不反向导入界面，CLI 子命令间的共享校验归声明者 |
| 装配与协调 | session 管可选 Agent 会话、回合衔接和释放，multiagent 管技术子运行树与路由 | 由装配入口组合下层组件。子会话创建适配留在 Session，角色与任务策略留在产品 |
| 能力 | capabilities 管图计划、绑定、发布和投影，extensions 管扩展代次和注册退出，coding 管可选专业机制 | 产品选定能力，使用方只取声明过的接口，不能拿整张运行图做查找 |
| 资源 | resources 管发现、优先级及物理包操作，resource_catalog 编排目录，maintenance 管机器资源维护，plugin_authoring 管内部创作适配 | 目录使用已有发现结果。离线 SDK 保持独立，查询不隐式激活或清理 |
| 管理与执行 | plugin_management 管意图、操作与实例，package_product 协调包任务，worker 管尝试、代次与回执机制 | 管理事实、执行证明、物理安装分属原组件。下层只返回证据，不替上层判定成功 |
| 工具与权限 | tools 执行已选工具，authorization 描述执行授权边界，policy 评估，approval 管交互结算，sandbox 提供隔离，workspace 管受限文件和进程操作 | 选择、授权、审批和效果分开。调用方不能从路径、界面状态或历史许可推导当前授权 |
| 会话数据 | conversation 管通用身份与仓储契约，transcript 管 Agent 历史、模型输入与恢复证明，context 管预算和裁剪，continuity 管连续性能力组合 | 投影与历史不取得当前写权。AppService 协调记录、Work 事件和 Transcript 各保留原语义 |
| 基础支持 | runtime 管取消、注册及配置生命周期，config 管分层设置，journal 管字节与文件写入机制，artifacts 管运行产物，diagnostics 管诊断，e2etesting 提供验证支撑 | 复用方传入领域值与策略。日志工具不裁决领域事务，生产逻辑不依靠测试装配 |

### 3.1 Session

保留 AgentProductSession 高出度装配点和现有 Foundation、Maintenance、Product bindings 三阶段。把同一条启动路径拆成可分别验证的责任，保持原有准入前置条件和构造顺序。

1. Product 适配选择工作区、策略和可选配置。构造入口检查参数并传递原始选择证据。参数定义和验证靠同一契约，准入组件无需回读构造模块的类型注解。
2. Product composition 中的 catalog、基础插件、数据、计划和工作区各完成自己的一步。共同数据归最小共同契约，跨步骤组合回到原装配点。切断子模块回查 assembly，保留原 Seed、声明、见证和所有者分组的精确校验。
3. 沿用 [Capability 图](../../harness/capability-dependency-and-mount-lifecycle.md) 的 Planner、Binder、Runtime、Projector。原根构造资源候选，发现后按准入结果完善并移交一次。发布前不可见，失败按原事务回滚。图快照、注册清单和扩展代次保持独立，查询只读已发布事实。
4. 运行期由现有回合、命令、维护、恢复及关停组件执行各自操作。检查状态不能触发重建。依赖下层的组件先停止使用它；移交前由创建方收尾，移交后由接收方负责。部分失败保留原对象及未结算责任，不能创建另一套协调器接管。

### 3.2 Resources、PackageProduct 与插件

| 任务 | 目标协作和边界 | 拒绝与恢复 |
| --- | --- | --- |
| 查找与挂载 | 使用既有 Loader、候选及工作区根选择，目录只编排。沿用 [Skill 范围](../accepted/ARD-021-bounded-skill-discovery.md) | 无授权根时按原路径拒绝或限制。禁用路径不加载可选适配器 |
| 物化与绑定 | 物化方持记录和落盘事务，BindingRegistry 计算绑定约束。共享身份、历史键和元数据规则归包内单一实现，绑定只取必要记录或读取接口 | 沿用原锁、摘要验证、物理代次与冲突处理，不凭缓存省略重新验证 |
| 安装、回收和恢复 | [插件管理](../../harness/plugin/management-consolidation.md) 保持账本权威。PackageProduct 按来源准入与迁移、执行协调、证明与恢复区分责任。Worker 返回尝试证明，资源层执行物理切换 | 旧收据、代次失配或中断沿原状态机复查，不能从目录存在推导提交或回收许可 |

先区分历史类型锚点、平台机制和产品选择，再决定移动范围。旧 pickle、wire、异常类型及公开导入要求同一身份时保留原锚点。不得凭文件名前缀移至 Coding。保持 [ARD-008](../accepted/ARD-008-workspace-upgrade-compatibility.md) 与现有升级、私有数据、GC 和锁顺序约束。

### 3.3 依赖和协议选择

Harness 一级静态依赖保持无环，检查直接及函数内导入。重点移除装配反向引用，局部延迟导入要区分平台可选性与职责反转。运行时回调通过注入表达，不引入服务定位器。

| 消费方需要 | 最小交付物 | 不随调用转移 |
| --- | --- | --- |
| Coding 贡献工具与命令 | 现有声明、受限注册操作和准入结果 | 精确所有者、撤销权与代次校验 |
| AppHost 构造失败清理、查询可恢复性 | 分离的结算操作和只读证据，沿用原取消及不确定状态 | Writer、恢复提交和准备队列 |
| HarnessTUI、GUI 展示活动能力 | 原 Session 目录、受限快照和可操作原因，按已协商版本投影 | 注册表、审批许可和可写 Session |
| PPT 编辑或检查 | 已授权的编辑操作或有界进程租约 | 原始文件系统、进程宿主、整个 Session |

优先复用现有操作。仅当调用方有独立行为需求时采用最小 Protocol，单个函数可直接注入。跨进程传已有版本化值。身份检查、权限凭据、持久类型和必须原样归还的租约继续用原具体值。结构相似不能代替签发与身份校验。私有引用按调用意图分类，逐处迁移并退出旧引用，避免批量公开内部类。

## 4. 从接入到恢复

**同一意图的等价条件。** 在产品、版本、工作区授权、策略、插件版本、模型能力和操作阶段相同且两端均支持该操作时，本地和托管绑定应调用相同领域规则，得到等价的许可判断、实际效果和终态。连接、呈现、审批交互和部署限制可以不同。缺少路由应明确不可用，禁止回退到客户端自行执行。不同入口不共享进程对象，也不应各自打开同一 Session 的写入者。

| 场景 | 谁推进，谁确认 | 失败边界 |
| --- | --- | --- |
| 创建与恢复 | Hosted 由 AppHost 绑定目标运行实例，Product 验证可写条件，Harness 按既有存储协议维护写入与恢复证据。本地保留原构造者 | 显示历史不代表可写。冲突拒绝，旧绑定失效，恢复按原记录核对。遵守 [恢复合同](../../appservice/README.md#accepted-resume-contract) 和 ARD-004 至 007 |
| 调用工具 | Product 选择与绑定，Session 发布工具，Agent 选择调用，工具执行端应用策略、必要审批和工作区限制，原执行方记录结果 | 分清未注册、未允许、未激活、模型未收到、调用被拒、执行失败和结果未显示。权限不足时不产生受保护效果，诊断不可泄露提示、凭据和正文 |
| 断开与重连 | 当前 G16 每个 Mux 一个控制方。释放连接所属权限，服务寿命内已接纳的工作由执行方负责。新连接重新校验实例、成员、代次并取快照，处理事件缺口 | 第二控制方冲突，旧连接不得读写新绑定。审批按现行规则结算，不能继承呈现凭据。丢回执按原标识查询，不自动重放提交、审批或工具 |
| 长任务 | Product 决定目标与预算，AppService 记录应用执行，Harness 持有执行范围，HarnessWork 记录履行事实。客户端展示可以裁剪 | 取消等待不等于进程退出。失去观察者后按原预算、授权、审批和终止策略收尾。进度不代表当前验收。遵守 [ARD-020](../accepted/ARD-020-hosted-goal-budget-and-observation.md) 和 [ARD-022](../accepted/ARD-022-command-execution-lifetime.md) |
| 关闭与再启动 | 区分 detach、关闭 Mux 成员、停止服务和显式删除历史。由原宿主按部署关闭协议停止准入、结算工作并释放资源 | 关闭未确认时保留原隔离与清理责任。服务重启仅恢复受支持的持久事实，不推断中断效果未发生或自动恢复执行 |

**成本约束。** 同一操作、同一准入上下文和有效代次内复用已准备的解析、索引与能力快照。分页、查看、打开第二个视图和重连不应各自重新发现工作区。授权、输入、实例或代次变化时按原所有者的失效规则重新验证，不能跨根或跨产品复用未经验证的选择。禁止为读操作引入无关扫描、后台预热或第二份事实缓存。保留原生存期内必要的独立验证和不同用途的索引。

## 5. 决策边界与复核

本记录补充上述依赖与跨入口验证约束。原 [AppHost](../../apphost/README.md)、[AppService](../../appservice/README.md)、[AppServer](../../appserver/README.md)、[Hosted 命令](../../hosted-session-commands.md) 和 Harness 组件合同继续负责具体语义。没有替换现有图、协议、默认激活、兼容条款或已接受的组件放置。实现前发现冲突须由共同上层重新裁决。

同 Mux 多观察者、控制权移交、并发写入、跨进程任务恢复、新的远端插件管理及新增 wire 均需另案决定。即使未来允许多观察者，仍需独立授权、可撤销的事件读取、慢消费者隔离和唯一效果归属。不能简单删除独占校验。

主要代价是维护多个入口与版本的对照。按[验证路线](../../harness/overall-roadmap.md)逐项检查。遇到无法保持原身份、必须改变存储格式、重复执行无法排除，或复用导致权限混用时，停止相应切换，回到最后兼容路径并重审。性能下降先区分必要验证和重复工作。单次耗时、行数或环数不足以决定拆包。
