# 11H4 · 托管 Goal 首次创建与验收证据

- Authority: descriptive — Linux local evidence
- Design status: not-applicable
- Implementation status: verified locally for the paths below
- Owner: Harness 与 AppHost
- 2027-01-01。基线 `309f119f2`，[设计 D2](hosted-goal-lifecycle-design.md) `60626b573`，[技术接受](hosted-goal-lifecycle-review.md) `f4553b1da`，实现 `ae4a139c3`。[11H1 路线](hosted-execution-overview-r2.md) · [专用 Goal 预算](../decisions/accepted/ARD-020-hosted-goal-budget-and-observation.md)

## 哪些入口可以首用

[交互式 Goal 客户端](../../../../src/loushang/appserver/execution/goal_client.py)在已建立的 Managed Coding 持久会话上，通过当前控制地址、服务实例和明确目标调用 `create_interactive_goal`。调用者可以在首条消息前尝试创建。服务会复核授权和准备条件。只读 `interactive_goal_status` 返回的 `not_ready` 仍可能表示模型、工作区或工具不可用，不能据此自动提交。请求失联时先查原目标状态。

| 消费者 | 本轮边界 |
| --- | --- |
| Managed 执行客户端 | 确认原会话可以直接创建。创建后须另行 step 或 run。工具准备可以产生 Session 启动记录，不产生占位对话 |
| [GUI 交互面板](../../../../gui/src/InteractiveGoal.tsx) | 仍按 ready 显示创建表单。尚未建成员的草稿与工具待发布的成员有不同约束。未改变 GUI，也未做真实窗口验收 |
| [lmux](../hosted-session-commands.md) | 没有交互式 Goal 命令。执行提交 ID 不能当作 Goal 命令 ID。接入需要分别识别创建、控制、评审及冷恢复能力，核对实例、成员和目标身份，不能把读历史变成激活 |
| 专用 Hosted Goal | 保留原有有限任务、预算和观察接口。没有复用交互式首用准备分支 |

## 从原会话开始

基线中，原会话已有模型但未发布 read、edit、write，状态与创建均返回 not_ready。单独准备原运行图后状态变为 ready，会话记录数从 1 变为 2，普通消息为零。[显式探针](../../../../tests/coding/probe_hosted_goal_first_use.py)通过真实 Managed 绑定、固定离线适配器、临时工作区及已有审批夹具复核下列行为。

- 查询不准备工具、不写记录。第一次创建只调用一次原 prepare_execution，重复创建返回同一目标。创建耗用模型请求为零，未新建 Session 或更改工具选择。
- 两次 step 分别执行规划和修复，单步命令 finished 时目标仍 active。同编号重复控制返回原回执。允许写入时 note.txt 内容为一行 hello，禁用写入时无文件且产生策略拒绝记录。
- 已受理但未进入产品的普通提交阻止创建。准备期间重复请求返回 creating，冲突消息不登记，模型切换及权限写入被拒。反方向用共享模型和权限锁验证。释放控制后旧调用不能发布目标，新控制方仍可使用健康会话。手动移除 write 后创建不补选。
- 工具激活后注入启动记录写入失败或取消。原 Session 被封禁，未发布目标。注入第一次结清失败时对外显示 cleanup_pending，原持有者重试结清后保持 not_ready，不能重新执行失败准备。

## 生命周期与验收

[交互式生命周期回归](../../../../tests/coding/test_hosted_interactive_goal.py)覆盖断连期间继续推进、控制代失效、暂停先进入 settling、拒绝过早恢复和显式恢复。暂停与取消均须等待原执行结清。评审后修改文件会使旧凭据失效，拒绝后目标回到 active，当前候选通过评审才进入 completed。冷恢复读取原 Goal 和 Work 记录，缺失、截断、损坏或来源变化时保留不确定性，不改写历史、不激活运行时。

[预算与观察回归](../../../../tests/coding/test_hosted_goal_budget_progress.py)对照轻量 progress 与完整 query/wait。完成后改变工作区，progress 仍为 not_checked，完整查询不再认为证据有效。批次证据异常时进度可为 unknown。模型阶段截止的样本只发生一次模型调用，原批次取消或失败，重复结清没有增加调用。迟到修复不启动下一次验证，收尾不顺延总截止时间。

## 本地复验范围

通过仓库虚拟环境和受管 scripts/dev/run_pytest.py 运行，使用工作树 src、指定磁盘运行目录和 `-m "not live" --skip-host-runtime`。各组包含重叠用例，不相加。

- 初始对照 93 项通过，覆盖交互、专用、仓库任务、预算、当前会话寿命和入口等价性。
- 实施后组合 82 项通过，含首用探针、交互式 Goal、专用 Goal 预算观察、模型与权限写入、执行注册表、AppHost A03/A04 和两组 Hosted 架构基线。保留原命令运行属性、单独暴露内部忙碌判定后，再次独立运行首用探针 7 项全部通过。
- 5 个改动产品文件按仓库口径 mypy --follow-imports=silent 通过，产品与探针 Ruff 通过，文档脚本 9 项通过。

这些结果限于本机 Linux 离线验证。未做真实在线模型、独立 GUI 窗口、全仓 CI 或跨平台验收。工具准备次数取自原会话调用观察，本轮未测量全仓扫描和索引次数。没有改变公共协议、历史格式、授权或 PR 门禁。
