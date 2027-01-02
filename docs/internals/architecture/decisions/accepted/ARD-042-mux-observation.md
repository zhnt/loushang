# ARD-042 · 同一 Mux 的多客户端并发

[11I4 · ARD-046](ARD-046-service-observation.md) 单独定义服务端授权的活动观察目标。本文原部署、控制与审批规则继续有效。

[11I2 · ARD-043 私有进程观察](../../decisions/accepted/ARD-043-local-mux-observation.md) · [详细设计](../../appserver/mux-observation-design.md) · [三视角评审](../../appserver/mux-observation-review.md)

11I2 仅扩展专用私有管道的投影交付，原端口不出进程，其余约束继续有效。

- Authority: normative — cross-scope target
- Design status: accepted
- Implementation status: [local — trusted in-process observation only](../../appservice/mux-observation-verification.md)
- Owner: Application architecture · AppService, AppServer, AppHost and clients

## 目标与依据

一个人在终端操作时，希望另一个界面能看出哪条会话仍有活动。控制、观察和产品运行各有独立寿命。一次效果只能有一个决策者，断开观察不应打断执行。一次阅读可以错过中间变化，不能消耗控制端事件，也不能获得审批材料。先满足可信进程内两个使用方并行工作的最小需求。活动只表示服务见过的游标有变化，不能据此声称任务仍运行、已经完成或可以重试。

[ARD-038](../accepted/ARD-038-harness-overall-architecture.md) 要求多观察另案处理。[G16](../../appserver/detachable-local-workspace-g16.md) 的独占控制、失联处理、8 个作用域、默认入口和传输边界全部保留。[11H](../../harness/hosted-execution-overview-r2.md) 规定的执行和恢复责任不变。当前不同 Mux 可各自有控制者，同一 Mux 的第二个 scoped attach 返回 ALREADY_ATTACHED。底层非 scoped attach 可推进代次，不能作为旁观手段。这里的并发与同一 Mux 运行几个 Product 是两个问题。

## 取舍与责任

| 方案 | 用户效果 | 成本与决定 |
| --- | --- | --- |
| 保持独占 | 第二端等原端退出再挂接 | 现有客户端、未授权环境的默认行为 |
| 一个控制者加显式只读观察 | 多端同时看成员活动，只有控制端能操作 | 选择。独立、可撤回的最小投影，无历史、事件分发和第二套执行状态 |
| 显式移交 | 另一端接管 | 暂缓。须原端确认目标、停止旧代准入、结清审批与在途交付、原子切代后重新取快照。失败不可双写或重放。保持现有 detach 后竞争新 attach 的语义，无保留席位 |
| 多写 | 两端同时提交 | 不能用到达顺序表达同一用户的授权与意图，暂不支持 |

    可信应用装配 ── 指定当前控制作用域和挂接，逐次批准、收回观察
      │
      ├─ 控制客户端 → 原 scoped port → AppService 控制与审批 → 原 Product
      └─ 观察客户端 → 只读 Protocol → 同一控制代次校验 → 原成员活动游标

AppService 负责身份关系、撤权和投影，应用装配负责选定可信接收方、保留并关闭每份授权。观察者没有控制端口。AppServer 保持既有版本与操作集合。AppHost、GUI、lmux 不启用新路由。Harness 与 Product 无须识别观察者。一次成员变更、刷新、失联或关闭使原观察失效，不能自动升级、继承或重连。多个观察端各自拉取，慢读无积压。

## 实施边界与退出条件

第一步只按[进程内详细设计](../../appservice/mux-observation-design.md)实现和验证，基线先查撤权、慢读、审批和版本拒绝。远端启用前另行设计接收者身份、明确同意、逐连接限流、撤权与排队帧屏障、版本协商和客户端显示。旧端缺能力时保持原路径，显式要求观察则拒绝，绝不回退为控制。事件流须另证可撤销、隔离慢读和脱敏。本决定不允许经本地传输共享原端口或将本机认证当成观察许可。原生 GUI 与 lmux 同时观看同一 Mux 尚非本轮运行承诺。

停用时关闭全部发出的观察句柄并停止签发，控制端按原行为继续。无新持久化、命令、依赖服务或门禁。
