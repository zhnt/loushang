# 11H2 · 托管执行生命周期与回收验证

- Authority: descriptive — Linux local evidence
- Design status: not-applicable
- Implementation status: verified locally for the paths below
- Owner: Harness Workspace Exec 与 Coding Hosted
- 2027-01-01。基线 `e95dd8fb5`，设计 `75953911d`，[评审与技术接受](hosted-execution-lifetime-review.md) `6d44a8e28`，实现 `f1f99112b`。[设计](hosted-execution-lifetime-design.md) · [整体规划](hosted-execution-overview-r2.md)

## 发现与修复

基线既有相关回归 181 项通过。[显式进程探针](../../../../tests/harness/workspace/probe_execution_lifetime.py) 在普通本地执行路径复现了三个失败。真实 Python 子进程已以 0 退出，stdout 回调仍在等待，此时取消调用方会打断排空。闲置和重复取消后放行两组都观察到执行返回时读任务尚未结束。回调抛错组收到取消而丢失原错误。故障注入的 Session 排他对照在基线已通过。

[LocalExecBackend](../../../../src/loushang/harness/workspace/exec/service.py) 现在也为普通执行原有的 finish_process 使用独立受控任务，复用失败优先的等待，结束后再传播取消。普通启动成功且进入最终收尾时多一个短寿命任务。普通读写任务仍走原任务工厂，捕获路径保留原名，未改变授权后端。修复后同一探针 4 项全通过，核对两个读任务完成、管道关闭、原回调异常身份和原进程退出。若回调不响应取消，排空期限到达只能请求取消，不能保证物理回收时限。

## 托管路径

[Managed 探针](../../../../tests/coding/probe_hosted_execution_lifetime.py) 使用脚本模型和真实 Bash。命令先追加 x，等放行文件出现再追加 y。观察原进程句柄并核对文件原始字节。受理后主动舍弃回执，断开旧控制方，再用同一服务的新作用域按原 submission 找回。以下四项均通过。

| 场景 | 实际效果 | 结论 |
| --- | --- | --- |
| 进程存活时离开，离线放行 | 单次启动，文件为 xy，退出码已知 | 服务在无人观察时完成原调用 |
| 重新连接后中断 | 单次启动，文件为 x，进程退出，应用执行 interrupted | 停止未撤回已发生的写入 |
| 无人时命令超时 | 单次启动，文件为 x，进程退出，工具报告超时 | 模型收到工具错误并完成回复。上层调用成功不证明工具成功 |
| 断开后才提出需审批的操作 | 无命令进程，无文件，工具返回错误 | 原作用域按既有策略拒绝，无审批继承 |

四项均确认旧地址新提交被拒且无记录，同标识同内容返回原结果，异参冲突，历史中仅一条原始用户输入。既有 [G16 用例](../../../../tests/appservice/test_client_scope.py) 对照受理前失权、审批拒绝失败与结算重试。[注册表](../../../../tests/appservice/test_execution_registry.py)与[产品结算用例](../../../../tests/coding/test_hosted_execution.py) 注入结算失败，验证保留名额，重试不重新执行。Session 探针用延迟返回的执行器制造清理未确认，检查 lost 期间拒绝冲突写入、迟到返回不覆盖原结果、再次关闭能收尾。

## 本地复验范围

使用仓库虚拟环境及受管 scripts/dev/run_pytest.py，指定工作树 src、工作区测试运行目录、`-m "not live" --skip-host-runtime`。显式指定 probe 文件，不改变默认收集与 PR 门禁。

- 受管组合回归 115 项通过。覆盖 AppService 的 execution_registry、execution_service、client_scope、execution_guard，Harness Session 的 command_execution，Coding 的 hosted_execution、probe_harness_consumers 和本轮两个显式探针。
- 单独运行 tests/harness/workspace，215 项通过，1 项要求原生 Windows 的用例跳过。包含本机与授权后端、树终止、标准流、捕获与进程管理。
- Ruff 检查执行子包、工作区测试与新增托管探针通过。改动产品文件按仓库口径 mypy --follow-imports=silent 通过。

证据限本机同进程 Managed 服务与离线模型。丢回执是调用方舍弃返回值，未模拟真实网络故障。未验证安装版客户端进程退出后保留提交标识、跨实例恢复、原生 Windows、在线模型或完整仓库 CI。未修改协议、旧工作区格式、命令、插件索引、远程权限或审批规则。
