# 11B 消费方契约评审

- Authority: descriptive — independent review evidence
- Design status: accepted
- Implementation status: not-applicable
- Owner: Loushang architecture

2026-12-30，Codex 作为受委托的跨域架构负责人和作者，收齐三份隔离评审后，接受 [ARD-039](../decisions/accepted/ARD-039-harness-consumer-contracts.md) 首版整体、组件及 C1–C4 详细设计。基线 995eaac8d，方法 master 干净，版本 `e3eee9793c5eb572191bbf88a777b464b7eeb649`。评审对象为提交 `22b6ae3a9253b85e0449b5757b1443b574b2ac24` 的不可变 tree `b0d20ca08625f6261d58ed653ff035746c9b50be`。三方均支持接受，无阻塞，无语义修订。接受仅更新状态与阅读路径，不替换 ARD-038 或既有专项合同。

| 独立评审者 | 核查与结论 | 作者采纳的实施复核项 |
| --- | --- | --- |
| hb_owner · 职责与生命周期 | 核对 canonical catalog 构造异常、session_control 移交、工具注册和动态根。清理实例和授权归属不变 | 保留原构造 close 可能抛错和恢复失败附注的区别。激活后使用活动权限上下文，休眠 LSP 不读取运行时 |
| hb_edges · 内聚与依赖 | 核对原异常 getter、Transcript 查询和工具代次模板。受限操作与具体身份各有用途 | 进入受保护操作前绑定清理函数。保留 retained 原对象比较、Root 权限设置和精确工具顺序 |
| hb_recovery · 兼容与恢复 | 核对离线投影、审批回执、取消和失败重试。撤回时先结算在途工作 | 覆盖摘要冲突、未知与异常传播、重复 changeId、保存失败及导入时无租约 |

评审为静态核查。后续若要变更命令发布时机、远端能力或既有失败语义，需重新审议。
