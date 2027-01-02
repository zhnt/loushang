# 11J2c · 事件读取验证

- Authority: descriptive — Current
- Design status: not-applicable
- Implementation status: 本地 `cf9d177c4`，2027-01-02，Linux
- Owner: HarnessTUI、AppServer、AppService

[生效设计](lmux-event-delivery.md) · [技术接受](lmux-event-delivery-review.md) · [合同基线](hosted-contract-inventory.md)

## 样本与结论

同一隔离工作区内新建一个 Coding 成员，使用 Local AppClient、真实服务与 Hosted shell。固定模型生成三轮回复，依次为 12、480、12 个单字增量。中间轮另做一次调用受控工具读取临时 `pyproject.toml` 的对照。每轮提交一次，使用终端相同的读后等待 50 ms。记录游标和数量，比较服务收到的投影、成功入队、出队、reducer 收到的序列及每帧末尾的窗口游标。普通与工具样本均逐轮核对，最后检查助手正文及真实工具结果。

| 条件 | 观测 |
| --- | --- |
| `db252c166`，不带工具 | 第 20 条已应用，入队前已有 256 条，第 277 条无法入队，冻结 |
| 基线只增加客户端单读次数的临时对照 | 第 111 条已应用，第 368 条无法入队，冻结 |
| `cf9d177c4`，不带工具 | 1–516 连续，入队后峰值 58，最大帧 58 条。3 次提交，0 次工具调用 |
| `cf9d177c4`，带工具 | 1–516 连续，入队后峰值 114，最大帧 64 条。3 次提交，1 次工具调用 |

后两行取最终一轮，峰值随调度变化。初版工具夹具未提供必需的 details，虽有调用但仅产生 35 条事件，该轮不作为成功证据。修正夹具后同时断言工具结果、正文和事件数。基线和临时对照为开发时观察，未保留另一套产品实现。

本次证据能解释服务端邮箱溢出导致的一类失步。未读取用户会话、调用真实模型或确定原现场的首个分歧。服务端仍会拒绝过慢的附件，缺失游标时仍需显式刷新并核对历史。已运行的服务进程不会随客户端更换而获得合批能力。

## 本地复核

沿用受管测试入口 `scripts/dev/run_pytest.py`、`-m "not live" --skip-host-runtime` 和独立磁盘运行目录。下列实验显式点名运行，不增加 PR 路由。

- 1473 通过、12 跳过。`tests/appserver`、`tests/appservice`、`tests/harnesstui/test_hosted*.py`、既有 `probe_lmux_first_use.py` 与 `probe_lmux_reconnect.py`，以及 Coding 的 `test_hosted_two_turn_boundary`、`test_hosted_local`、`test_hosted_execution`、`test_lmux_interaction_receipt` 和 `test_hosted_user_choice`。覆盖旧端口、满邮箱隔离、执行投影覆盖消费、审批失效、未知回执和恢复。
- 14 通过。[帧与作用域](../../../../tests/appservice/probe_event_frames.py)验证最坏转义往返、超限与代理码点隔离、单读及等待时撤权。[终端预算](../../../../tests/harnesstui/probe_lmux_poll_budget.py)验证空闲单读、逐条旧端、短帧余量、多成员、跳号、交互、时间预算与跨代迟到。[连续对话](../../../../tests/coding/probe_lmux_event_delivery.py)复核上述两组最终样本。
- 2 通过。本地构建 wheel 安装到隔离环境，[Linux PTY](../../../../tests/coding/probe_lmux_first_use.py)的 `test_first_message_and_reconnect` 分别测试正常首条消息和故意跳号、阻止误发、F5 刷新保留草稿、明确发送、分离重挂及历史核对。与进程内突发样本分开计数。
- Ruff、5 个变更源文件 mypy、当前依赖图校验通过。V1 格式、单读兼容路径、邮箱容量、空闲读取频率和现有门禁保持不变。未开展全平台、真实提供方或 GUI 端到端对照。
