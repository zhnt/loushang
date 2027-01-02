# Harness 整体设计的证据与独立目标

[11J1 · Harness 跨产品复审与依赖度量](cross-product-assessment.md) · [独立评审与技术接受](cross-product-assessment-review.md)

[11I4 · ARD-046 服务端授权与只读观察](../decisions/accepted/ARD-046-service-observation.md) · [三视角评审](../appservice/service-observation-review.md) · [11I5 本地验证](../appservice/service-observation-verification.md)，[11I6 客户端验证](../coding/service-client-verification.md)。

[11I · ARD-042 进程内多客户端观察](../decisions/accepted/ARD-042-mux-observation.md) · [详细设计](../appservice/mux-observation-design.md) · [独立评审](../appservice/mux-observation-review.md)

- Authority: descriptive — Phase 11A evidence and delivery options
- Design status: accepted for planning only
- [整体架构](../decisions/accepted/ARD-038-harness-overall-architecture.md) · [评审与接受](overall-review.md)
- Implementation status: partial
- Owner: Harness architecture

## Baseline

基线为 2026-12-30 本地 main 的 `142c71612222dd0e60e7485e7a046ef27b234945`。本页记录设计依据和候选工作，不授权后续实施。职责以[当前地图](current-owner-map.md)和已接受的专项合同为准。

### 结构证据

从仓库根运行以下[分析器](../../../../scripts/arch/analyze_import_graph.py)，确认输出未截断。

```sh
.venv/bin/python scripts/arch/analyze_import_graph.py src/loushang \
  --package-prefix loushang --granularity module --imports all --query edges --limit 200000
```

仅取两端同在 loushang.harness 的 eager、deferred 有向模块对，去重。去掉包名前缀后按第一段聚合，根模块各自计数，包自身单列，排除同节点边。以不同邻居计入出度。模块级强连通分量按至少两个节点统计。1,244 个 Python 文件共 469,465 物理行（含空行），32 个一级子包及 15 个根文件。227 条跨一级边无环，6,222 条模块边中有 18 组内部循环涉及 93 个模块。仅直接导入时无模块环。此图无法推断动态调用、重复扫描或死锁。

| 区域 | 入 / 出 | 内部循环组 | 对设计有影响的观测 |
| --- | --- | --- | --- |
| session | 2 / 34 | 2 | [构造](../../../../src/loushang/harness/session/bootstrap_construction.py) 与 [装配](../../../../src/loushang/harness/session/product_composition_assembly.py) 双向读取。五个下属模块延迟回引装配。最近 100 个涉及 Harness 的非合并提交中 50 个涉及此包 |
| resources | 17 / 6 | 3 | [绑定](../../../../src/loushang/harness/resources/packages/plugin_bindings.py) 反向读取物化模块的元数据与身份计算 |
| package_product | 3 / 12 | 5 | [来源目录](../../../../src/loushang/harness/package_product/_local_source_catalog.py) 与旧迁移模块互引，另有平台执行与兼容代码 |
| plugin_management / worker | 6 / 7、4 / 11 | 各 0 | 复用现有接口，保留 10G 分工 |
| cli / transcript | 0 / 23、7 / 13 | 1、3 | CLI 有 19 模块互达。Transcript 涉及写入、模型输入和存储准入，优先保护恢复 |
| 其余 | — | 4 | sandbox、workspace、journal、host 各一组。没有独立证据前不进行批量改动 |

用[私有导入检查](../../../../tests/architecture/test_coding_private_harness_imports.py)相同的文件、模块、私有模块标志和符号组合统计，Coding 35 条，AppHost 52 条，HarnessTUI 和 HarnessWork 各 4 条，PPT 0 条。包含类型引用和 AppHost 的 8 条身份恢复记录。只有 Coding 使用该检查的原基线。其他数字用于定位调用点。优先核查 [AppHost 清理与恢复](../../../../src/loushang/apphost/integrations/session_control.py) 和 [Coding 工具绑定](../../../../src/loushang/coding/composition/base_owners.py)。

### 用户路径证据

- [受管终端测试](../../../../tests/coding/test_lmux_terminal_process.py) 覆盖安装入口、Tab 与跨目录重连。[命令目录](../hosted-session-commands.md) 区分 Session 操作、Product 命令和本地界面。可列出工具不能证明模型已获得或执行。用户反馈尚未定位到单一根因。
- [受管 Goal 样本](../../../../tests/coding/test_hosted_interactive_goal.py) 在原文件工具发布前拒绝 Goal，经准备对话后验证写入与策略拒绝。它注入模型适配器和审批呈现器。这只说明该路径的准备时序，不能据此要求用户先发无关消息，也不能推断所有 Session 均如此。
- [作用域检查](../../../../tests/appservice/test_client_scope.py) 和 [GUI 连接约定](../../../../gui/contracts/connection-plan.md) 区分同应用不同 Mux 与同 Mux 第二控制方。[受管命令](../../../zh-CN/user-guide/lmux.md) 的命名入口、默认应用服务和显式连接需分别验证。

## 后续独立目标

下表是建议顺序。每行单独授权、设计、三视角评审、验证和交付。下一行依赖的是已验证的合同，序号不触发自动连续执行。发现具体故障可先在原负责人范围单独修复并复验。

| 阶段与责任方 | 核心问题 | 完成证据及边界 |
| --- | --- | --- |
| 11B · Harness 与各消费方 | 哪些私有引用确实泄露了职责 | 分类并优先处理构造清理、工具贡献和恢复读取。证明旧导入、取消、精确身份和错误不变。同时冻结下述 lmux 样本供后续对照 |
| [11C · Session](session-consolidation-verification.md) | 装配、启动和运行期如何各守其责 | 在 11B 确认的调用面内移除 assembly 回引。验证冷启动、恢复、失败移交、逆序清理和禁用路径。必要时按三项职责再拆独立目标 |
| 11D · Resources | 如何只执行必要的发现与物化 | 验证绑定、物化及目录依赖方向，比较同输入重复查询、失效与跨根拒绝 |
| [11E · PackageProduct](package-product-design.md) · [本地验收](package-product-verification.md) | 如何隔离来源、平台执行和恢复 | 使用 11D 物理边界，验证既有工作区、旧身份、锁顺序、撤销、回执丢失和 GC 拒绝 |
| [11F · Coding、AppHost 与客户端](hosted-tools-design.md) | 普通开发任务在 lmux 哪一步失败 | 按下面的对照旅程验证工具与审批。入口故障无需等待 11D、11E，依赖其变动的包行为单独复验 |
| [11G · 产品与专业适配器](product-adapters-design.md) | 现有插件、Skill、Arch、LSP 各能否独立使用 | 逐项验证禁用、启用、拒绝、释放与刷新。需要新权限或远端操作时另立决定 |
| [11H · Product、AppService、HarnessWork](hosted-execution-overview-r2.md) | 无观察者时长期任务如何结算 | 验证受理、预算、取消、进度、重连和最终事实，不承诺崩溃续跑 |
| 11I · 应用架构 | 同一 Mux 如何支持多个客户端 | 11I1–3 已有本地验证。11I4 接受服务端授权的活动观察设计。11I5–6 已有服务与客户接入的本地验证。[11I7](../appservice/web-activity-verification.md) 采用前台 Web 单页授权。[11I8](../appservice/control-handoff-verification.md) 验证双确认移交。跨机和多写仍未开放 |
| 11J · 跨产品 | 变更能否在不同消费路径共存 | 对照 Embedded、lmux、GUI、PPT 可选路径和旧工作区，列明未验证部署与剩余差异 |

## 可复验的任务与退出条件

1. 在隔离工作区准备已知内容、可编辑文件和确定性检查。记录安装版本、服务实例、产品配置、策略、可选能力与模型条件。分开使用等价副本。先验证无编程能力的 PPT 文档输出，再按需编辑、检查，确认无 Coding 或 LSP 隐式依赖。
2. 分别从 Embedded 及安装的 lmux new -s dev、/new cwd Work 进入。在首轮前和首轮后观察 /tools、有效工具声明和模型实际可见定义。在相同授权条件下读取、搜索、编辑、执行检查。核对实际字节、退出结果、会话记录、用户显示。对照拒绝写入、不可用命令及缺失模型，定位最早差异。禁止只用模型自述作证。
3. 对可确定次数的效果，在受理后断开、跨目录重连、查原执行。核对真实效果次数、终态和历史，验证旧客户端被拒。另测未决审批、首次准备失败、提交后失联和关闭未完成。GUI 依已有路由验证，单独列出未提供的能力。保留一个旧版本工作区副本对照升级和回退。
4. 区分组件替身、脚本模型加真实工具、安装入口及获授权真实模型四种证据。记录每次操作的解析、索引构建、扫描根、启动进程、资源持有与释放次数，并区分冷路径、同代读取和失效后重建。对同一环境比较耗时分布与样本量。解释必要的重新验证，不新增性能阈值或 PR 门禁。
5. 任一步发生额外授权、效果重复、丢失历史或无法清理时停止该切换。按原协议结算在途工作，保留证据，撤回相应绑定和调用方变更，验证旧入口。若持久事实已变化，只能沿相容恢复流程处理，不回写旧副本覆盖新工作。更新 Current 与差距，改变 Target 需重审。
