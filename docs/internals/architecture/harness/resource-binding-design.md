# 11D · Resources 发现、绑定与物化设计

- Authority: [ARD-038 §3.2](../decisions/accepted/ARD-038-harness-overall-architecture.md) · [ARD-021](../decisions/accepted/ARD-021-bounded-skill-discovery.md) · [ARD-008](../decisions/accepted/ARD-008-workspace-upgrade-compatibility.md)
- Design status: accepted
- Implementation status: pending
- Owner: Harness Resources

## 整体设计

以 b6240e43f 为基线。[11A 路线图](overall-roadmap.md)要求按需要发现和物化。目录需要读取安装状态并验证绑定，绑定需要证据和提交候选的途径，只有物化器能协调记录、锁文件和冲突。当前包目录直接导入物化实现，Registry 以延迟导入回到物化器，还能替换其字典、清除错误和保存整个锁文件。精确版本查询在锁文件已经校验并建好历史映射后又遍历全部历史。

在原 resources.packages 内调整协作，不改变外层组件图。Loader 沿用原根选择、候选与快照，Catalog → 只读端口。PackageMaterializer → PluginBindingRegistry → 内部绑定端口，由原物化器提供。两者单向引用包内身份规则和分发元数据读取函数。绑定不导入物化器，目录只在类型检查时引用原冻结记录。继续按原入口触发操作，禁用或缺少物化器不补建实例。无新增发现器、全局缓存、索引、配置或工作区格式。保持发布、装载、安装、远端移除及恢复的原调用者与权限。独立的 Windows 私有目录及 Wheel 移交依赖不在这条链路中，留待 11E 核对平台、来源和恢复。

## 详细设计

1. 包内 _binding_identity 集中原 _record_key、_plugin_source_value、plugin_source_identity 和 _plugin_binding_history_key。原入口仍可导入。复用 PackageSourceIdentity、本地路径展开与解析、远端判别、原 JSON 编码与历史键域。完整三元组和旧记录分支共用编码，完整查询与完整记录共用一个键函数，缺少内容或依赖摘要时保留旧 manifest 与 revision 字段规则。_distribution_metadata 只持有原 TypedDict、名称规范化和目标目录读取函数，沿用原调用时点、路径、首选分发匹配及排序，不复用过时的安装证据。
2. 收窄 plugin_bindings 的 _PluginBindingStore。只读属性提供当前与历史 Mapping、锁错误、路径及原授权与证据端口。get_record 返回结构化只读视图，限 name、lifecycle、installed_commit、resolved_version、installed_distributions，仍用原记录对象。保留刷新操作，写端仅 _commit_plugin_bindings 接收两份候选字典与显式修复标志。Registry 保留原次序的发布态检查、候选计算、改名约束、批内冲突、历史保留和相等短路。forget 沿用无头即返回，按身份从当前与全部历史排除目标，不修复无效锁。
3. PackageMaterializer 仅在需要提交时接管候选，保存原字典引用和错误，只有原允许改名修复路径可临时清错。调用原 _save_lockfile 一次，保持旧代写守卫、日志排他锁、锁内重读与增量合并、冲突及诊断处理。原异常路径恢复引用与错误并向上传递，成功沿用锁内合并结果。含安装记录的联合移除仍由物化器原事务完成。原并发及恢复契约不变。
4. get_by_revision 沿用非空校验、每次真实刷新与锁错误拒绝。加载阶段仍从原记录计算规范历史键，重复键直接标记无效，保留 v2/v3 单头约束及 v4 头引用、覆盖校验。有效映射中一个完整三元组只可能对应一个键，因此用该键单次 get 取代刷新后的二次线性匹配，复核身份、内容、非空依赖锁及其摘要，未命中返回 None，不回退当前头。歧义仍在加载时拒绝。get_by_identity、旧记录读取及其原错误策略不变。每次刷新成本仍与文件规模相关。
5. catalog 以 PackageCatalogReader Protocol 组合 PluginBindingValidator 与 get_record，沿用 PackageMaterializationRecord，保持可选参数名称、回调与返回值。目录仅编排已有清单、库存和诊断。保留 Loader 快照的同代读取和显式重载、授权根边界、禁用与临时资源处理，禁止用快照代替物化时的重新验证。无根包新导出。

## 验收与回退

同一输入对照基线与候选，核对同代查询及重载的发现次数、跨根拒绝，验证完整与旧历史键、重复和失效、外部改动、授权或证据变化、写失败回滚及并发合并。比较直接、延迟和类型依赖，保留原工作区、命令与架构断言。采用现有检查及本地探针，不增加 PR 门禁。若出现重复效果、旧身份漂移、遗漏拒绝或冲突，停止新写入，待原持有者完成或按原路径恢复后成组回退包内代码，旧版重读同一工作区，无迁移或覆盖。
