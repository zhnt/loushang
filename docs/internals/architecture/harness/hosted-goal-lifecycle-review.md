# 11H4 · 托管 Goal 生命周期设计评审

2027-01-01，基线 `309f119f2`，方法版本 `e3eee9793c5eb572191bbf88a777b464b7eeb649`。三个独立上下文分别审阅 D1（`918672fa1`，blob `e427aee2d901bc6d34148d5747d77f2922c54144`）和 D2（`60626b573`，blob `ef030dcbdf4fcb35812793816941d08ffaa333b7`）。

| 审阅者 | D1 源码依据、结论与处置 | D2 复审 |
| --- | --- | --- |
| h4owner · 职责与寿命 | 阻塞。execution_goal 未检查已受理的普通请求，session_control 模型切换只看运行指令。创建使用注册表活动检查，已有附着锁覆盖模型与权限写入 | 通过。验证两个方向的并发 |
| h4deps · 内聚与依赖 | 通过并提醒。Coding 通过既有装配注入窄判定，AppHost 不依赖 Coding。保留 pending_tool_reader 缺失时的拒绝和异常 progress 的 unknown | 通过。无需新增跨层协议 |
| h4compat · 兼容与恢复 | 阻塞。_resume_continuation 在记录前发布工具，直接准备失败可误报就绪。改用 prepare_execution 封禁失败会话并通过 settle_execution 结清 | 通过。覆盖取消、失败及关停重试 |

D1 暂缓。三方复核均指出候选预留还无操作 ID，沿用 require_operation=False。Codex 作为本轮设计负责人，在实施前核对并技术接受 [D2](hosted-goal-lifecycle-design.md)。本次只覆盖原交互创建端口及现有生命周期验收，客户端入口、授权、日志及检查路线不变。
