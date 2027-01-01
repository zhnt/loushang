# 11H2 · 托管执行生命周期与资源回收 D1

- Authority: normative — local component design
- Design status: accepted · [独立评审](hosted-execution-lifetime-review.md)
- Implementation status: [verified locally](hosted-execution-lifetime-verification.md)
- Owner: Harness Workspace Exec，协作方为 Harness Session、Coding Hosted、AppHost、AppService
- 基线 `e95dd8fb5599fadaf9b9012cfec31fa275b76ac3`。[11H1](hosted-execution-overview-r2.md) · [ARD-022](../decisions/accepted/ARD-022-command-execution-lifetime.md)。本轮沿用现有合同和图，验证同一服务实例中的普通执行。安装版重连和 Goal 分别留给 11H3 和 11H4。

## 责任与证据

一次文件追加作用于隔离工作区。只有确切的受理记录、工具结果、文件字节与进程退出证据合在一起，才能判断执行次数与资源释放。模型回复、客户端断开、应用终态各自都不足以证明这些事实。

| 组件 | 边界与决策 | 验证 |
| --- | --- | --- |
| AppService 的[作用域](../../../../src/loushang/appservice/execution_service.py)与[注册表](../../../../src/loushang/appservice/execution_registry.py) | 当前代与服务实例验权，按规范会话、稳定提交标识及内容验重。持续持有登记，Product 清理未确认时保留活动名额。只重试结算 | 受理前旧控制方被拒，原提交无记录。受理后断开并丢弃客户端回执，新控制方按原标识查回唯一执行。同标识同内容复查无重复效果，异参拒绝。另用已有故障夹具验证结算失败保留名额和重试 |
| Coding 与 AppHost 的原产品绑定 | 沿用 HostedExecutionPortV1，客户端只控制原执行。交互回答沿[原作用域](../../../../src/loushang/appservice/_scope_interactions.py)结算 | 在模型发出工具前断开，触发无人审批，工具失败、无文件。对照已有审批后断开和未答时断开 |
| [SessionCommands](../../../../src/loushang/harness/session/command_execution.py) | 持有命令任务和写排他。发出取消后等原任务退出。两次有界排空仍未完成时保留 lost，拒绝冲突写入，迟到结果不能覆盖失联 | 注入不立即返回的执行器。核对冲突写入在未结清时被拒，释放后结束原任务，再次关闭无重放 |
| [Workspace Exec](../../../../src/loushang/harness/workspace/exec/service.py) | 后端持有进程、管道及读写任务，等待退出、有限排空输出、关闭资源。运行期限独立于等待。取消不表示已回收 | Linux 本机子进程记录启动及唯一追加，按信号放行或终止。观察进程原始句柄或事件确认退出。对照超时、中断、正常离线完成。受权后端与捕获路径沿用已有回归 |

## 可能的缺口与最小修复

普通 LocalExecBackend 在 finally 中直接等待 finish_process。若根进程已经退出，输出回调仍在执行，此时取消调用方可中断排空等待。关闭管道不保证回调任务退出。已捕获执行使用受保护的收尾任务，受权后端也有独立清理。先用真实进程和受控输出回调在基线验证，只有复现提前返回才改动产品。

1. 在排空已开始、回调未返回时取消调用方，含重复取消。记录实际回调任务，在执行返回点检查任务是否结束。用事件驱动边界，失败路径也释放夹具并等待进程。对照正常退出、读回调失败与已有原生捕获测试。
2. 若复现，普通本地执行也将原 finish_process 交给现有可信 Task 原语并复用 [_await_cancellation_atomic](../../../../src/loushang/harness/runtime/_owned_tasks.py)。收尾由同一后端持有并等待，不能只 shield 后遗留后台任务。清理失败优先抛出，否则等待结束再传播调用方取消。沿用原排空期限、读写任务创建方式、先后顺序与捕获路径名称。仅每次普通本地启动成功后进入 finally 时多一个短寿命任务，不新建执行器、缓存或轮询。
3. 仅改变上述等待方式。保留原进程启动、退出及终止策略、输出上限、授权、Session 排他和调用方 Protocol。未验证的其他故障如需语义变更，单独提交修订复审。禁止用更宽的超时、提前释放资源或重新执行来掩盖故障。

## 验收与回退

复用 [Managed 离线样本](../../../../tests/coding/probe_harness_consumers.py)、[注册表测试](../../../../tests/appservice/test_execution_registry.py)、[会话测试](../../../../tests/harness/session/test_command_execution.py)与[执行测试](../../../../tests/harness/workspace/test_command_lifetime.py)。新增对照放在显式指定的 probe 文件中，沿用现有非 live 选择和受管目录。区分真实进程、模型替身与故障注入，分别记录局限。受理后丢回执以调用者舍弃返回值模拟，不声称网络中断验证。无新增门禁、持久化、命令或远程操作。回退时先由原进程完成在途清理，再撤回局部改动，不重发已受理输入。
