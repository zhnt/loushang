# CMD-REV-001：命令生命周期三视角设计评审

## Status

- Authority: descriptive — 跨域技术评审与接受证据
- Design status: accepted
- Implementation status: not-applicable
- Owner: Loushang architecture
- 日期与评审者：2026-12-15，Codex 以本任务架构设计与评审代理身份完成三视角自审，没有独立评审人或用户签署。
- 范围：[ARD-022 D1](decisions/accepted/ARD-022-command-execution-lifetime.md) 与 [CMD-GOAL-001 G1](harness/command-execution-goal.md)。源码基线 b44488a0b94c336aaaefbc9fc6dd307cea01d112，本地 archmethod 0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e。

C0–C5 实现后的三视角复审及平台验证见[实施记录](harness/command-execution-progress.md)。

## 评审输入

用户报告了无路径搜索长时间等待、静默性能分析与回合计时混淆，并明确要求兼顾进程内与托管执行。其余故障由评审推演。未取得历史子进程栈、生产负载分布或独立操作员反馈，不能锁定第一次现场后端或据此确定统一超时。审阅依据为 [治理画像](governance-profile.md)、决定中的源码与既有合同、Goal 中的测试入口。以下关闭指设计已修订，运行验证均待实施。

## 一、架构与职责

沿输入和状态反向追踪。切换托管窗口后，若 UI 同时拥有进程和执行授权，旧窗口的停止请求可能命中新窗口。若 AppHost 代管所有命令，同进程路径又需要额外装配。两者都扩大了部署变化的影响范围。

- A1 高，已关闭。按本地动作和 Session 能力分流，提交捕获目标，只有 Exec 写运行事实，Session 管归属和交付。保留既有进程机制和服务边界。对照 [ARD-003](decisions/ARD-003-apphost-top-level-placement.md) 及[托管目录](../../../src/loushang/harnesstui/mux/_session_commands.py)。复核 T8、T10。
- A2 中，已关闭。通用后台任务框架会要求短命令和全部工具改合同。限定在命令执行路径，旧完成式接口保留，其他工具按原批次规则。复核 T3、T4。

## 二、契约、权限与兼容性

从客户端、工具调用方和模型历史三个方向检查。上层 Execution、工具调用、子进程执行有不同基数。复用一个 ID 会使重连重试和模型工具配对相互干扰。

- B1 高，已关闭。确认[用户 Bash](../../../src/loushang/harness/session/bash.py)保留单在途限制及钩子短路。独立子命令标识、作用域和去重键，拒绝缺失能力与异参重试。托管观察不授予启动权限。复核 T3、T8、T9。
- B2 高，已关闭。[Agent](../../../src/loushang/agent/agent_loop.py)原有工具配对及邮箱顺序必须保持。让出已经完成原调用。终态经新等待或邮箱单方认领，追加成功后提交游标。排除上下文的用户命令不走模型通知。复核 T4、T6。

## 三、运行、部署与故障

分别走查同进程事件循环、前台退出、可分离断开和重连。以迟到启动、过量输出、权限换代、Steer 与退出同刻检验收尾。

- C1 高，已关闭。仅修正本地 stdin 无法证明所有路径。[执行服务](../../../src/loushang/harness/workspace/exec/service.py)两后端都要验证 EOF、阻塞写中止和独立排空。超时与静默分开。复核 T1、T2、T5。
- C2 高，已关闭。按[代次绑定](../../../src/loushang/harness/workspace/generation_bindings.py)与 [G17](apphost/hosted-session-workflow-g17.md)区分观察撤回、执行权限撤销、回合中断和应用停止。迟到句柄由原所有者清理，失联保留清理责任。复核 T7、T9。
- C3 高，已关闭。让出后立即释放写约束会导致并发修改。延长冲突保护至结清，同时预留独立控制容量，保证停止不会等待被停止的写操作。复核 T8。

## 决定与保留项

Codex 依[项目接受职责](governance-profile.md#acceptance-responsibilities-and-user-confirmation)，在共同父级接受上述 D1 边界与 G1 交付标准。三视角复核后无未解决的阻断性设计问题。接受限于设计。具体工具和协议编码、支持组合、默认数值、资源预算、原生平台证据及启用决定留给 C0–C5。若拟改变权限、跨回合运行或重启接管，须重新评审。
