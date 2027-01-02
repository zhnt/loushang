# 11J2b · 独立评审与技术接受

[ARD-049](../decisions/accepted/ARD-049-hosted-client-parity.md) · [公共合同盘点](hosted-contract-inventory.md) · [验证与局限](hosted-parity-verification.md)

2027-01-02。设计基线 `9ffbcbf45`。本地架构方法 master 干净，采用 `e3eee9793c5eb572191bbf88a777b464b7eeb649`。三位非作者 Agent 分别在独立上下文对照源码、合同、测试和已接受决定。每轮均以同一不可变 tree 为输入，独立提交意见，评审者未执行测试。

| 版本 | 证据 | 结论 |
| --- | --- | --- |
| 候选一 | `be150277e`，tree `fac9585d221ab8bfada707e0aae40f7f76cec90a` | 三方无阻塞。收录补充意见后整体复审 |
| 候选二 | `b50c6d64c`，tree `3ee11cbb4bbfe01ee9cb7ba77dd95dd83a3545f9` | 三方接受，含本地验证说明 |

| 视角 | 首轮发现与复审依据 | 处置 |
| --- | --- | --- |
| 职责 · j1_owner | [执行投递](../../../../src/loushang/appservice/execution_service.py)和 [Rust 审批补读](../../../../gui/app-client/src/app_client/attachment.rs)支持单一消费责任。需核对不同窗口同时待审与迟到决策 | 验收增加两项待处理交互时切换成员、旧代批准迟到。复审接受 |
| 内聚与依赖 · j1_edges | 独立复算 20/14、13/19 两组客户端引用及六区依赖。核对[分派](../../../../src/loushang/appserver/execution/dispatch.py)和[复合快照](../../../../src/loushang/appserver/execution/model.py)，确认启动端口不能代表进度能力 | 拆开核验启动与进度，未证明无副作用读取能力信息时保持关闭。复审接受 |
| 兼容恢复 · j1_compat | [GUI 查询](../../../../gui/app-client/src/app_client/attachment.rs)先查提交号再按执行号取命令结果。对照[终端](../../../../src/loushang/harnesstui/mux/controller.py)与 [ARD-048](../decisions/accepted/ARD-048-control-handoff.md) 的授权范围 | 明确同附件快照更新与换代重挂差异，补充标识使用次序、未决审批及证据范围。复审接受 |

主 Agent Codex 以本次委托的 Loushang 跨组件架构维护角色，接受候选二的复用策略、职责边界、验证口径与差距归属。接受发布仅移动决定到 accepted、更新状态、索引及跟踪链接。保留 [11J1](../harness/cross-product-assessment.md) 的现状和未验证任务，[11J2a](../coding/lmux-first-use.md) 的既有交互继续有效。没有替换先前 ARD、授予额外执行权限或接受新协议格式。未决演进见[差距清单](../current-target-gap-ledger.md)。
