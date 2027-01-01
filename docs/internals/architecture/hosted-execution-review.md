# 11H1 · 托管长任务整体规划复审与技术接受

- Authority: descriptive — cross-scope planning review
- Design status: accepted for planning only
- Implementation status: not started for 11H
- Owner: Loushang architecture
- 日期 2027-01-01。基线 `5c762ea856f6401323a602a323f83bd4402bacdc`，方法 `e3eee9793c5eb572191bbf88a777b464b7eeb649`。

Codex 以本次跨域设计负责人的身份，核对三个独立上下文的意见后，技术接受 [11H1 R2](harness/hosted-execution-overview-r2.md) 作为后续分阶段规划的依据。评审对象为提交 `8d7e353ccc902855eede16abe8ceb300327532b1` 中的 Git blob `8acd49d4fe8dc430f389a5e9bc2de601c0fff8b0`。接受后只调整状态、链接和索引。[首轮意见](harness/hosted-execution-overview-review.md) 均已闭环。

R2 细化 [ARD-038](decisions/accepted/ARD-038-harness-overall-architecture.md) 的长任务分工。保留 ARD-008、019、020、022、039 与原组件合同。此次接受限于场景、职责和验证顺序，不授权新增运行入口、协议、审批等待、进程接管或 PR 门禁。

| 独立复审 | 复核与处置 |
| --- | --- |
| h1r2_owner · 职责与寿命 | 无阻塞。R2 更正 Session 与 Workspace Exec 的分工，区分观察断开和撤销执行能力。对照 [SessionCommands](../../../src/loushang/harness/session/command_execution.py) 和[进程后端](../../../src/loushang/harness/workspace/exec/service.py)。11H2 需独立核实实际退出和清理失败后的排他性。 |
| h1r2_deps · 内聚、依赖与协议 | 无阻塞。产品端口身份、运行调用与源码导入、双流快照与新绑定水位均已澄清。对照[专用 Goal 端口](../../../src/loushang/appservice/goal.py)、[交互操作](../../../src/loushang/appservice/execution_goal.py)与[快照用例](../../../tests/appservice/test_execution_snapshot.py)。11H4 应按操作核实评审能力，不能从命令标志推断。 |
| h1r2_compat · 兼容与恢复 | 无阻塞。已限定稳定提交标识的适用范围，补入恢复命令失败而目标仍活动、取消后暂停、旧端和回退。对照[提交记录](../../../tests/appservice/test_execution_registry.py)与[托管交互用例](../../../tests/coding/test_hosted_interactive_goal.py)。11H3 和 11H5 保留安装版客户端退出后找回原标识、旧工作区外部切换导致恢复失效、旧端缺能力拒绝且不回落执行的对照。 |

本轮只做设计、静态图分析和文档核对。安装、升级、进程清理和真实工具效果须在后续目标中分别验证。
