# 11H4 · 托管 Goal 生命周期、预算与成果验收 D2

- Authority: normative — local component design
- Design status: accepted · [独立评审](hosted-goal-lifecycle-review.md)
- Implementation status: [verified locally](hosted-goal-lifecycle-verification.md)
- Owner: Harness 与 AppHost。协作方为 Coding、HarnessWork 和 AppService。
- 基线 `309f119f23d30f922ce8714d56d5c0e51cd46993`。[11H1](hosted-execution-overview-r2.md) · [ARD-020](../decisions/accepted/ARD-020-hosted-goal-budget-and-observation.md) · [预算与观察](../coding/key-designs/hosted-goal-budget-observation.md) · [11H3](lmux-reconnect-verification.md)。沿用现有图、端口、日志和命令。

## 实测缺口与边界

新建持久 Managed Coding 成员，原会话已选模型，原工具尚待发布。只读状态和带目标的 create 均返回 not_ready。在实验中仅调用原会话 prepare_model_call_runtime，read、edit、write 出现，记录条数从 1 到 2，状态变为 ready，原 create 可用，无对话和模型请求。不能把这个有副作用的准备塞进状态轮询。

本轮在已有的交互式 Goal 创建端口处理首用。支持调用方提交明确目标，无需预发消息。保持原始内部 attach 和只读状态对工具已发布的严格要求。GUI 当前只对 ready 开放，未建成员的草稿、GUI 入口调整与 lmux 新命令不在本轮。lmux 的 /command-result 只认执行提交编号，没有交互 Goal 的命令、评审和恢复界面。若要进一步开放客户端，需要单独处理能力协商及用户意图，不能把所有 not_ready 都当成可创建。

## 组件与调用

1. [AppService](../../../../src/loushang/appservice/execution_goal.py) 继续依据原实例、控制代、会话和执行绑定授权。交互创建沿用 starts_work=True 的注册表检查，普通提交在已受理、尚未进入产品的间隙也占用 binding.active。冲突按 SESSION_UNAVAILABLE 拒绝，查询状态仍独立可用。仅 live 的明确创建通过 [AppHost](../../../../src/loushang/apphost/integrations/session_control.py) 内部 _LiveHostedGoal 协议请求创建前检查。拆出与只读投影共享的内部检查，复用已有历史读取及准入判断。已有目标、正在创建、只读历史、关闭、不可用模型、工作区不符、非持久、执行冲突或冷恢复均沿旧路返回或拒绝。内部检查可让工具待发布的创建继续到原附着锁，绝不将尚未完成准备的状态作为 ready 对外发布。目标内容在准备前通过原 GoalTask 校验。
2. [原附着对象](../../../../src/loushang/apphost/integrations/_goal_commands.py) 在现有创建锁中串行处理。由 [Coding 装配](../../../../src/loushang/coding/hosted/session.py) 注入可选的待发布判定，沿用与 [Session 命令](../../../../src/loushang/apphost/integrations/_session_commands.py) 相同的 pending_tool_reader 存在性信号，不执行读命令，不复制工具清单。只在作用域创建路径且仍待发布时调用同一 Session 的 prepare_execution()，沿用默认不启动扩展的设置。该包装执行上述准备并在异常及取消时封禁复用。复用既有运行图、策略与启动记录，不改工具选择，不开新会话，不手动激活插件，不重建索引。已发布工具、显式移除或缺少能力时沿用原工具校验，不自动补选。普通内部直连不隐式准备。
3. 在准备前后复核 check_current 和原空闲、关闭、标题、预留、会话及工作区条件。使用 Session 原 reserve_candidate 排除未提交预留、队列输入与执行冲突，准备后 validate_reservation，finally 释放临时预留，再进入原附着流程。创建锁已阻止普通提交，模型切换与权限写入还要通过原绑定的忙碌检查感知该锁。反方向由 _model_lock 阻挡创建。权限读取不变。准备后由原 [Goal 执行配置](../../../../src/loushang/harnesswork/integrations/session_goal.py) 复核实际工具、替换钩子与传输，再由原附着及日志发布点完成最终复核。前置准备可留下合法 Session 启动记录。失权、取消、准备失败或工具仍未就绪时不发布目标，不自动重试，沿用检查异常、拒绝和原 owner 清理合同。若准备失败，在原锁内通过 settle_execution(interrupted=True) 结清，沿用原会话关停重试。结清失败保留原会话所有者并向上报告，不能表示为已就绪。禁止吞掉取消、失权或清理未结清。失权发生在准备成功之后时，已准备的健康会话仍可供新控制方使用。只读查询、重复创建、冷恢复不准备图。
4. 命令回执跟随原 owner。同一命令 ID 同参查原回执，异参拒绝。pause/cancel 进入 settling 后等待原执行结清，显式 resume 走原入口。step 一步、run 最多 24 步，独立时间窗沿用 [run_goal](../../../../src/loushang/harnesswork/integrations/goal_run.py)。finished 不推导 completed。成果评审须是当前候选和有效证据，拒绝后仍需工作。冷读无写者、无续跑。
5. 专用 Goal 保留原模型预算、业务截止和收尾预留。progress 使用原轻量状态，正常时 validity 为 not_checked，隔离或批次出错时保留 unknown。完整 query/wait 才复核当前依据。晚到结果、未知结算或超时不能扩大预算、推进下一批或代替验收。无第二控制器、计时器、进度缓存或事实账本。

## 验证与回退

- 显式离线探针用原 Managed 装配和固定适配器，覆盖首个目标直接创建、原文件工具真实写入与策略拒绝、命令结束仍 active、重复调用不重复准备、只读不写、并发创建、已受理未启动的对话、模型切换与权限写入双向冲突、准备中撤权、工具已激活后启动记录写入失败及取消、清理重试、已发布后缺失工具不补选。用原测试对照控制代、暂停结清与恢复、评审重验及冷读日志不变。
- 回归专用 Goal 的预算和观察、截止与中断竞争、迟到回调及结算失败。保留非 live、原检查范围。回退本次内部创建分支即可，无工作区、协议或日志迁移。
