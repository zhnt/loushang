# Phase 11A 整体设计评审与接受

- Authority: descriptive — review and acceptance evidence
- Design status: accepted
- Implementation status: not-applicable
- Owner: Loushang architecture

## 接受范围

2026-12-30，Codex 作为受委托的 Loushang 跨域架构负责人和本版作者，在收齐三位独立评审者的结论后接受 [ARD-038](../decisions/accepted/ARD-038-harness-overall-architecture.md) 第 1 至 5 节。接受范围为 Harness 职责、依赖、执行生命周期及跨入口验证约束。三项评审均无阻塞。[路线图](overall-roadmap.md) 是经过评审的建议顺序，各阶段未启动。未替代既有决定、变更运行合同或批准新客户端权限。

- 原始基线 `142c71612222dd0e60e7485e7a046ef27b234945`。本地方法 master 干净，版本 `e3eee9793c5eb572191bbf88a777b464b7eeb649`，与[治理画像](../governance-profile.md)一致。
- 首版提交 `da10ddb3a042830c3570b95252d4cdc82f6c0dc6`，不可变 Git tree `999ce2f7ac3c83c6c48efc18d93a1f9f9c8211f1`。三位非作者评审者在隔离上下文读取同一树中的 decisions/proposed/ARD-038-harness-overall-architecture.md 和 harness/overall-roadmap.md。接受时仅移动记录、更新状态、证据和阅读路径，设计正文未修订。

## 独立结论与处置

### ha11_ownership · 职责与生命周期

通过。核对 [Session 装配](../../../../src/loushang/harness/session/product_composition_assembly.py) 的完成后移交和异常清理、[托管控制](../../../../src/loushang/apphost/integrations/session_control.py) 的原对象重试、[客户端作用域](../../../../src/loushang/appservice/client_scope.py) 的连接与执行分离。

1. 采纳为 11F 对照建议。确定性适配器固定操作参数、模型输入条件和审批结论后比较效果。真实模型按同一操作对比准入与结算，不要求不同生成产生相同调用。
2. 采纳为 11H 验证建议。按 [Goal 职责](../harnesswork/goal/README.md) 与 [AppService Goal 端口](../../../../src/loushang/appservice/execution_goal.py) 分别核对普通长命令、可选托管执行和 GoalController 协调的 Goal/Work，普通 Shell 无需创建 Work。

### ha11_edges · 内聚与依赖

通过。对照构造与装配、来源与迁移的互引，以及 [工具所有者绑定](../../../../src/loushang/harness/session/tool_owner_binding.py)、[原始代次凭据](../../../../src/loushang/harness/_owner_generation_authority.py) 和 PPT 现有消费路径。窄行为接口不取代原身份和精确校验。

3. 采纳为 11B、11C 的分析建议。保留含函数内导入的分析结果。[现有架构断言](../../../../tests/architecture/test_harness_internal_boundaries.py) 的默认导入图不足以单独证明目标。按路线图口径复核现有输出，不改门禁。
4. 采纳为 11D 失败样本。[当前绑定实现](../../../../src/loushang/harness/resources/packages/plugin_bindings.py) 向物化方借用可变状态。核实写盘失败及重试时现值、历史和锁错误共同提交或恢复。缩小元数据查询依赖仍要保留原写入事务。

### ha11_recovery · 兼容与恢复

通过。对照 [工作区兼容用例](../../../../tests/coding/test_workspace_storage_compatibility.py)、[控制权与审批](../../../../tests/appservice/test_client_scope.py)、安装入口及受管 Goal 样本，确认当前拒绝和清理语义继续有效。

5. 采纳为 11E、11J 的分组验证。区分普通旧工作区续用、已发布存储标记损坏时禁止退回旧写入者，以及 [lmux 预览登记库](../../../../src/loushang/apphost/managed/_database.py) 格式非 14 时保留状态并拒绝打开。第三种情况沿用既有预览限制。
6. 采纳为 11F、11H 的断连样本。审批拒绝结算失败时仍隔离下一控制方，成功清理后才可重接。无法核实的回执保持未知。

以上均属原合同的验证细化。三位评审者只读核对源码、文档及测试定义。作者另行复核，未把受控样本当作真实模型验证。

## 现状复核

作者在 11A 专用工作树通过仓库托管测试入口运行以下现有非联网用例，合计 30 通过。保留跳过宿主运行时、live 和终端渲染合同的选择条件。

- [工作区升级与恢复](../../../../tests/coding/test_workspace_storage_compatibility.py)
- [断连审批清理失败及重试](../../../../tests/appservice/test_client_scope.py) 中的 `test_G16_APPROVAL_failed_denial_retains_controller_until_cleanup_retry`
- [插件包绑定](../../../../tests/harness/resources/packages/test_plugin_bindings.py)

以上验证原合同，未实施 11B 以后的改动，未验证新增接口、真实模型首轮工具调用或多端共享控制。
