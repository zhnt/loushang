# 11J1 · Harness 跨产品架构复审

- Authority: descriptive — Current 与 Target 对照，后续候选工作
- Design status: not-applicable
- Implementation status: main `fe9354d08d8ed37938835e37448c57131c911db2`，2027-01-02
- Owner: Harness architecture

后续 [11J2b 公共合同盘点](../harnesstui/hosted-contract-inventory.md)与 [ARD-049](../decisions/accepted/ARD-049-hosted-client-parity.md) 补充入口对照及差距归属，保留本文的原有范围。

**优先验证一项实际编辑任务能否跨入口完成并只生效一次。** Harness 的一级依赖方向稳定。剩余循环集中在包内，风险各异。建议先取得工具执行、审批、断线和恢复的同一条证据链，再确定需要调整的组件。本次只核对代码、测试内容、依赖与历史证据，未执行新的产品旅程。

## Current 与 Target

[当前职责地图](current-owner-map.md)继续维护 Harness 组件定义。[ARD-038](../decisions/accepted/ARD-038-harness-overall-architecture.md) 选择按操作组合。其在 11A 阶段留待另案的本机观察和控制移交，按下表后续决定解读。原图的调用箭头表示委托，不能按 Python 导入方向解读。此次未改变合同、目标、图或默认入口。

| 用户动作 | 当前决定权与调用方 | 目标和证据边界 |
| --- | --- | --- |
| 本地编程或委托 | Coding 选择工具、提示和产品策略。Embedded 使用本地装配，受管路径由 AppHost 装配产品。Harness Session 负责复用运行机制。[工具实测](hosted-tools-verification.md)覆盖脚本模型、实际文件与审批 | [消费者合同](../decisions/accepted/ARD-039-harness-consumer-contracts.md)保留身份与关闭权。[安装版终端](entry-acceptance-verification.md)验证固定模型重连，尚缺相同任务在安装入口和原生窗口的对照 |
| 选择、激活与撤回能力 | [组合选择](product-selection-design.md)和[会话激活](plugin-activation-review.md)分开。产品决定采用什么，[资源绑定](resource-binding-verification.md)与[包执行](package-product-verification.md)分别负责发现与物化、来源与平台执行 | [11G 样本](product-adapters-verification.md)和[11H5 计次](entry-acceptance-verification.md)范围有限。后者打开成员的文件集解析和贡献索引各由 8 次降至 1 次，不能外推所有入口 |
| 断线后查询 | [受管执行](hosted-execution-lifetime-verification.md)保留已受理工作的事实，客户端按[原操作标识核对](lmux-reconnect-verification.md)。[Goal](hosted-goal-lifecycle-verification.md)另有寿命与预算 | 客户端断线、服务重启和回执丢失分开判断。不能由重连推断进程崩溃后续跑，也不能靠重交输入恢复 |
| 观察与接管 | 旧[进程内](../appservice/mux-observation-verification.md)、[私有管道](../appserver/mux-observation-verification.md)、[直连配对](../coding/local-client-pairing-verification.md)各保留边界。[ARD-046](../decisions/accepted/ARD-046-service-observation.md) 路径由 AppServer 验证连接，AppService 持有控制槽、授予观察并撤销，AppHost 装配。[终端](../../../../src/loushang/coding/cli/lmux_command.py)注入操作，[桌面](../../../../gui/src-tauri/Cargo.toml)和[前台 Web](../../../../gui/web/Cargo.toml)依赖 Rust AppClient | [ARD-047](../decisions/accepted/ARD-047-web-activity.md) 限定前台单页。[ARD-048](../decisions/accepted/ARD-048-control-handoff.md) 限定同机 Linux、同账户、同应用、显式双确认。每个 Mux 至多一名控制者。[六向移交](../appservice/control-handoff-verification.md)用真实 Chromium、Rust 后端与终端，未在该旅程提交模型任务或走查 Tauri 原生窗口 |
| 仅生成 PPT 或显式检查 | [PPT](../ppt/verification.md) 自有文档、布局和输出。[编辑](../../../../src/loushang/ppt/programming/edit.py)和[检查](../../../../src/loushang/ppt/programming/check.py)使用独立授权，委托走注入的客户端 | 保持无 Coding 装配的纯文档路径。旧样本和[结构化文档验收](../ppt/structured-verification.md)可作对照，未在此版重跑 |

## 从同一份图复算

按 [11A 命令](overall-roadmap.md#结构证据)运行一次，Python 全仓 2,381 节点、12,336 条分类记录，truncated 为 false。筛两端均在指定包内的不同模块，包含包本身，按有向模块对去重。运行时口径取 eager 和 deferred，描述源码可能发生的导入。全分类另含 typing 与 lazy_export。按去前缀后首段折叠，根文件各自计，包本身单列，排除折叠自环。入度、出度均按 Harness 内不同一级邻居计。用[强连通分量](../../../../src/loushang/foundation/graph.py)统计至少两个节点的组。

| Harness 口径 | 模块边 | 模块循环组 / 涉及模块 | 一级边 | 一级循环组 |
| --- | ---: | ---: | ---: | ---: |
| 直接 | 6,575 | 0 / 0 | 221 | 0 |
| 直接和延迟 | 6,833 | 10 / 46 | 227 | 0 |
| 全分类 | 7,329 | 20 / 109 | 230 | 0 |

全分类包含[根包](../../../../src/loushang/harness/__init__.py)到 sdk_surface 的一条 lazy_export。复算时应同时匹配包全名及带点前缀的子模块。对照 11A，运行时一级边数仍为 227，模块边从 6,222 增加 611，循环从 18 组 93 个模块降至 10 组 46 个模块。Session、PackageProduct 分别从 2、5 组降至 0，Resources 从 3 组降至 2。与 [11E](package-product-verification.md) 相比，运行时循环组数和涉及模块总数持平。边数相同不能证明边集相同。

Harness 共 1,421 个 Python 源文件，475,411 物理行，含注释和空行。32 个一级子包，另有根目录 15 文件共 3,065 行。下表按目录递归计 .py，最后三列采用运行时口径。

| 子包 | 文件 | 行数 | 入度 | 出度 | 循环组 |
| --- | ---: | ---: | ---: | ---: | ---: |
| resources | 173 | 84527 | 17 | 6 | 2 |
| session | 143 | 63709 | 2 | 34 | 0 |
| package_product | 285 | 55703 | 3 | 12 | 0 |
| plugin_management | 142 | 41690 | 6 | 7 | 0 |
| worker | 81 | 35925 | 4 | 11 | 0 |
| transcript | 66 | 35783 | 7 | 13 | 3 |
| cli | 62 | 18969 | 0 | 23 | 1 |
| capabilities | 42 | 18748 | 10 | 10 | 0 |
| tools | 50 | 16938 | 10 | 15 | 0 |
| workspace | 53 | 12141 | 13 | 8 | 1 |
| extensions | 35 | 9315 | 2 | 11 | 0 |
| approval | 15 | 7695 | 10 | 6 | 0 |
| host | 37 | 7364 | 1 | 11 | 1 |
| continuity | 14 | 6884 | 3 | 6 | 0 |
| runtime | 24 | 6449 | 13 | 4 | 0 |
| conversation | 16 | 6117 | 4 | 2 | 0 |
| resource_catalog | 13 | 6021 | 1 | 7 | 0 |
| config | 17 | 5601 | 4 | 4 | 0 |
| journal | 16 | 5513 | 14 | 1 | 1 |
| plugin_authoring | 20 | 4114 | 2 | 4 | 0 |
| policy | 10 | 3598 | 9 | 1 | 0 |
| multiagent | 10 | 3173 | 3 | 3 | 0 |
| diagnostics | 10 | 2803 | 14 | 1 | 0 |
| sandbox | 13 | 2511 | 2 | 5 | 1 |
| context | 11 | 2484 | 3 | 0 | 0 |
| artifacts | 7 | 2415 | 8 | 1 | 0 |
| e2etesting | 9 | 1916 | 1 | 1 | 0 |
| maintenance | 9 | 1545 | 1 | 4 | 0 |
| commands | 5 | 1080 | 5 | 1 | 0 |
| events | 11 | 1038 | 5 | 1 | 0 |
| authorization | 2 | 308 | 6 | 2 | 0 |
| coding | 5 | 269 | 0 | 2 | 0 |

按 loushang 的直接子包折叠，全分类无跨包循环。Harness 静态出边指向 agent、ai、foundation、hosting、plugin，未见回引产品。AppService 指向 AppServer 与 foundation，AppServer 指向 foundation。Python 图不覆盖动态绑定或 Rust 与前端代码。

| 相关区域 | 运行时模块边 | 循环组 / 模块 | 全分类模块边 | 全分类循环组 / 模块 |
| --- | ---: | ---: | ---: | ---: |
| AppHost | 310 | 2 / 15 | 332 | 4 / 25 |
| AppServer | 190 | 1 / 2 | 192 | 2 / 4 |
| AppService | 65 | 1 / 5 | 80 | 1 / 8 |
| Coding CLI | 26 | 1 / 3 | 28 | 1 / 3 |
| PPT | 32 | 0 / 0 | 32 | 0 / 0 |

按[11B 口径](consumer-inventory.md)逐个切换[静态检查](../../../../tests/architecture/test_coding_private_harness_imports.py)的扫描根，统计含类型的私有导入记录。原五个消费方从 11A 的 95 条、11B 的 75 条降至 71 条，分布为 AppHost 36、Coding 31、HarnessWork 3、HarnessTUI 1、PPT 0。另核 AppService、AppServer 均为 0。保留记录包括精确身份、回执与关闭责任。没有据此认定全部违规或调整现有检查。

## 影响与取舍

1. **先验证控制和效果归属。** [client_scope](../../../../src/loushang/appservice/client_scope.py) 共 933 行，控制槽、观察撤销、移交接线与关闭相邻。[连接协议](../../../../src/loushang/appserver/handoff/authority.py)只暴露发起、加入与意向操作。[恢复入口](../../../../src/loushang/appservice/resume_ports.py)在计算主体摘要时延迟导入并检查原生作用域的精确类型，形成 AppService 五模块循环中的回边。不能把能提供同名方法的对象当作原控制方。优先保护原子切换，避免为减少文件行数增加第二份控制状态。
2. **最明确的局部依赖改进候选在 Harness CLI。** 19 个模块互达，含发现、展示、包修复。[插件命令](../../../../src/loushang/harness/cli/plugin_management.py)装配包修复操作，[修复命令](../../../../src/loushang/harness/cli/package_lifecycle.py)反向取标识校验函数。可先验证该纯规则能否由两端共同引用，比较修复、列表、拒绝及禁用路径。在图的副本中仅去掉 package_lifecycle → plugin_management，CLI 内部运行时边从 137 变为 136，同一组 19 个模块仍互达。修复所在模块还延迟引用 _plugin_center，后续需一起检查替代路径。CLI 和 plugin_management 子包分开计，后者自身运行时无环。
3. **按后果处理其余循环。** Transcript 涉及模型输入、写入和存储准入，Resources 涉及事务和 Windows 隔离。优先对照旧工作区与失败恢复。Host、Journal、Sandbox、Workspace 各一组，未发现仅凭静态图就应改写的依据。高出度的 Session 负责装配，不能单靠出度认定职责泄漏。

## 后续建议与判据

下列各项按[原路线](overall-roadmap.md#可复验的任务与退出条件)独立取证。它们不增加 PR 检查，不授权联网、跨机、多写或改动协议。

| 顺序 | 要回答的问题 | 能判定结果的最小证据 |
| --- | --- | --- |
| 11J2 | 同一任务从 Embedded、安装版 lmux、GUI、前台 Web 各入口能做到哪一步 | 隔离等价副本，固定模型驱动真实工具。读、搜、改、执行本地检查，分别允许和拒绝。比对模型实际可见定义、文件字节、退出结果和历史。区分入口未提供、准备失败、策略拒绝和执行失败。原生窗口及需另行授权的真实模型单列 |
| 11J3 | 换端是否造成重复效果 | 复用[六向旅程](../../../../tests/coding/probe_control_clients.py)与[在途执行](../../../../tests/coding/probe_hosted_execution_lifetime.py)样本，覆盖审批未决、拒绝、确认丢失和断线。核对原执行、旧代失效、无授权继承、第二 Mux 独立和最终效果次数。结果不明先核对，禁止重放 |
| 11J4 | 能力能否单独装配与恢复 | 对照纯 PPT、可选编辑检查、Coding 插件、Skill、Arch 和 LSP 的禁用、按需启用、撤回与释放。用旧工作区副本核对选择、历史、锁和恢复身份。分开验证[普通旧工作区续用](../../../../tests/coding/test_workspace_storage_compatibility.py)、已发布存储标记损坏时禁止回退旧写入者，以及[既有 lmux 预览登记库](../../../../src/loushang/apphost/managed/_database.py)版本非 14 时保留原状态并拒绝打开 |
| 11J5 | 是否重复解析、订阅或持有资源 | 复用[计次探针](../../../../tests/coding/probe_entry_cost.py)，分别观察冷启、同代重复读取、失效重建和关闭。另核对观察订阅、游标、子进程和文件描述符，记录样本量与耗时分布 |
| 11J6 | 哪个组件需要改动 | 按首个偏差定位责任方，优先修复授权、重复执行、历史与清理问题。无业务偏差时单独评估 CLI 反向引用。任何新设计或实质修订先独立三审，接受后实施 |

出现越权、重复效果、历史丢失或清理责任不明时停止该路径，保留原操作与工作区证据，按原合同结算并复核旧入口。[既有工作区升级约束](../decisions/accepted/ARD-008-workspace-upgrade-compatibility.md)继续有效。
