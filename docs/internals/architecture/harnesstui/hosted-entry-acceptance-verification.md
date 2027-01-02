# 11J2f · 跨入口能力验收

- Authority: descriptive — Current
- Design status: not-applicable
- Implementation status: 本地 `6376ae461、a5a521c23`，2027-01-02，Linux
- Owner: Coding、HarnessTUI、AppHost、AppService、AppServer

[设计](hosted-entry-acceptance.md) · [独立评审与技术接受](hosted-entry-acceptance-review.md) · [ARD-049](../decisions/accepted/ARD-049-hosted-client-parity.md) · [入口探针](../../../../tests/coding/probe_entry_acceptance.py)

## 验收边界

基线 `33a3b7304`。每个入口用独立工作区和会话执行同一组固定模型意图。按调用核对工具定义，真实执行 read、grep、edit，最后请求 bash。审批前同时核对命令、风险说明、目标目录、超时和完整参数，要求编辑已生效且检查文件尚不存在。允许后检查命令退出码和单行文件字节。拒绝后检查工具错误、文件未生成及编辑保留。连续两次追问，逐项核对三组消息、四个调用标识、工具返回与顺序。回复由固定模型生成，任务结论来自记录和文件。没有连接外部模型，也没有使用已有服务。

| 入口 | 经过的真实边界 | 未覆盖范围 |
| --- | --- | --- |
| Embedded | Coding 原生会话、交互审批解析器、持久化会话管理器 | 完整终端按键和绘制 |
| lmux | HostedMuxShell 编辑器、详情翻页、审批命令、单个附件读取、Python Local AppClient、受管 Coding | 此样本从已建 Mux 接入，启动新 Mux 另验 |
| GUI 共享客户端 | Rust AppClient 独立进程、真实流、提交与审批回执、执行终态及历史。核对实例、连接代、Mux、成员、会话与当前唯一审批 | React 实际点击和窗口可见性 |

两条 Hosted 路径分别启动真实本机 AppServer。提交使用既有协商路径，终端使用 start_turn，Rust 使用 execution/submit。答复审批之前都没有直接调用待审工具。

## 同机单次观测

六项均通过。下表单位为毫秒，斜线依次表示工具轮和两次追问。每个样本重建会话。准备计时从入口夹具创建至可提交，含受管服务、绑定和 Rust 子进程准备，排除 Python 解释器启动和客户端外壳绘制。首事件取 Embedded 的会话回调或 Hosted 服务端首次返回非空内容批次，包含用户回显与运行状态，不能当作首字或屏幕响应。回合完成以原生 prompt 返回、终端投影收敛或 Rust 终态及回执齐全为准。释放列从最后一轮完成至会话 dispose，或至客户端关闭、服务连接归零及效果核验完成，未含外围夹具退出。

| 路径 | 准备 | 首事件 | 回合完成 | 释放 |
| --- | ---: | --- | --- | ---: |
| Embedded 批准 | 5142 | 152/35/26 | 489/78/66 | 19 |
| Embedded 拒绝 | 5171 | 133/29/39 | 375/75/118 | 29 |
| lmux 批准 | 5835 | 165/48/47 | 726/181/204 | 13 |
| lmux 拒绝 | 5238 | 168/50/44 | 642/203/193 | 13 |
| Rust 批准 | 6194 | 503/277/255 | 1651/287/262 | 3 |
| Rust 拒绝 | 4883 | 201/256/250 | 768/263/257 | 4 |

在已有服务方法外计数，未创建另一条读取链路。以下均为所列方法的次数，未统计全部网络帧或 UI 绘制次数。用例间采样节奏和事件层级不同，不以耗时排名。

| 路径 | 约 0.5 秒空闲 | 三轮事件 | 三轮读取与附加操作 |
| --- | --- | --- | --- |
| Embedded | 501 ms，回调 0 | 允许 75/11/11，拒绝 71/11/11 个原生事件 | 一个测试侧监听，退出前取消 |
| lmux | 510 ms，5 次附件读 | 两组均 15/5/5 个附件事件 | 允许 35/10/10、拒绝 32/10/10 次附件读。运行中各轮 jobs 各 1 次 |
| Rust | 501 ms，5 次执行读和 5 次成员读取 | 两组均 15/4/4 个执行内容事件，另有 3/3/3 个执行元数据事件 | 执行读取与成员读取各为允许 12/2/2、拒绝 7/2/2。执行快照和发布轮数各为允许 10/2/2、拒绝 7/2/2。另有附件补读 0/1/1 |

终端探针按空闲 100 ms、运行中约 20 ms 驱动现有 poll，Rust 由 AppClient 自行轮询。Rust 在准备阶段另有一次成员读取和一次执行快照。其 [poll](../../../../gui/app-client/src/app_client/attachment.rs) 在事件后可用快照重新定位游标，必要时补读审批，故内容事件数和附件路径不要求相等。两端三轮各提交一次，只有第一轮答复一次审批。读取时观察到绑定层普通监听及执行内容监听数量分别为 lmux (1, 0)、Rust (1, 1)。关闭后两类监听恢复进入前的数量，本机连接计数均归零。后续可单独评估成员读取和快照成本，保留成员变更、审批缺口和控制代校验。

## 恢复、兼容与读取边界

同一工作树显式运行 104 项离线回归，全部通过。按注入点解读结果。

| 验证层 | 证据与结论 |
| --- | --- |
| 终端状态和读取 | `probe_lmux_reconnect`、`probe_lmux_interactions`、`probe_lmux_poll_budget`、`probe_lmux_event_delivery` 覆盖失步与回车、草稿保留、待审顺序、切换成员后旧决定、短帧预算及突发事件。`test_hosted_mux_profile` 单独核对落后附件恢复 |
| 受管产品 | `probe_harness_consumers` 的审批与重挂用例核对拒绝无写入、允许仅写一次。`probe_lmux_goal`、`probe_lmux_goal_binding`、`probe_goal_negotiation`、`probe_remote_goals` 核对 Goal 协商、绑定、旧端及原操作查证 |
| 服务换代 | `test_managed_lifecycle` 覆盖旧代隔离。`test_lmux_command` 的显式重启验证换实例后恢复原 Mux。`test_execution_recovery` 在执行客户端注入丢回执和查证中换实例，按原提交查证，换实例不能续用旧回执或自动改用旧提交方式 |
| 资源与数据 | `test_runtime` 的单附件落后隔离、`probe_mux_observation` 的快慢通道、`test_execution_snapshot` 的快照期间溢出验证各自的背压边界。`test_workspace_storage_compatibility` 单验旧工作区，不从重挂结果推断存储兼容 |

服务层故障没有在每个终端窗口各注入一次。独立入口仍由各自一个读取组件协调。没有在 GUI 和终端间开放第二个控制者。

[安装版 lmux PTY](../../../../tests/coding/probe_lmux_first_use.py) 的 `test_first_message_and_reconnect` 两项单独通过。复用上阶段本地 wheel，逐一比较本工作树 2390 个 Python 源文件均相同。使用临时独立服务和终端。首条回复正常，注入失步后回车阻止发送，F5 同步保留草稿，显式再回车才发送。分离后重挂同一成员，按顺序核对每条用户消息和回复各一份。

## 原生窗口、前端与 Web

- 当前 GUI 源码独立导出。前端用离线 npm 缓存和 Vite desktop 模式构建。在隔离目录复用本机第三方依赖的构建缓存，重新编译 harness-gui 与 loushang-app-client，启用 tauri/custom-protocol。Rust AppClient 原测试 32 项通过，默认构建仍有 `dial_code` 未使用导入提示。
- 原生桌面使用 Weston headless 与独立 D-Bus 环境。首次启动缺 Weston 私有库，其后 WebKit 未找到固定路径下的子进程，改用进程内库路径和只读文件系统视图映射已有辅助程序。使用 [桌面验收夹具](../../../../scripts/gui/run_live_apphost_acceptance.py) 的非联网模式。第二个附件建立后断开本地传输，GUI 重读记录、重挂，随后由夹具向执行服务提交固定任务，等待完成。结束测试进程后可重挂同一 Mux，独立对端可用。无头环境有键盘、无障碍与托盘告警。未核验像素、人工审批、点击发送和用户正常关闭窗口。
- Vitest 使用单 worker 跑 nativeLiveClient、webLiveClient、turnControls、sessionControls、playback/conversation。首次临时目录超额，切换至私有磁盘临时目录。编译并行时 97 通过、3 超过 5 秒。独立复跑原三项均通过，超时保持 5 秒，合计覆盖 100 项。三项涉及失败后重试、跨工作区草稿和任务推进。
- Web 前端夹具核对丢失回执时按原连接查证、丢轮询后撤销决定、明确响应审批和工作区作用域。[Rust Web 访问探针](../../../../gui/tests/web_access_probe.rs) 的两项离线测试通过。临时清单直接引用原测试和四项依赖，33 项外部依赖的版本及校验值与 Web 锁文件一致。覆盖来源、路由、管理动作许可、单次登录、过期及排队回收。没有在真实浏览器中重做三轮任务。

## 本地复现

Linux、Rust 2021、离线 Cargo 缓存和项目开发虚拟环境。取新的私有磁盘目录，避免把不同特性集的 serde_json 混在一起。以下命令从工作树根目录执行。受管测试按工作区要求在沙箱外运行，`PYTHON` 指向项目虚拟环境，`RUNTIME` 指向工作区指定的磁盘测试目录。

```bash
out=$(mktemp -d /var/tmp/entry-acceptance.XXXXXXXX)
set -eu
cargo build --locked --offline --lib --manifest-path gui/app-client/Cargo.toml --target-dir "$out/rust"
deps="$out/rust/debug/deps"
set -- "$deps"/libserde_json-*.rlib
test "$#" -eq 1
rustc --edition=2021 tests/coding/entry_acceptance/desktop.rs -L "dependency=$deps" \
  --extern "loushang_app_client=$out/rust/debug/libloushang_app_client.rlib" \
  --extern "serde_json=$1" -o "$out/desktop-probe"
LOUSHANG_ENTRY_PROBE="$out/desktop-probe" LOUSHANG_RUNTIME_DIR="$RUNTIME" \
  PYTHONPATH="$PWD/src" "$PYTHON" scripts/dev/run_pytest.py \
  tests/coding/probe_entry_acceptance.py -s -q -m "not live" --skip-host-runtime
```

恢复与兼容的同一组选择器如下。沿用上面的解释器、PYTHONPATH、运行目录和受管脚本。

```bash
LOUSHANG_RUNTIME_DIR="$RUNTIME" PYTHONPATH="$PWD/src" "$PYTHON" scripts/dev/run_pytest.py \
  tests/harnesstui/probe_lmux_reconnect.py \
  tests/harnesstui/probe_lmux_interactions.py \
  tests/harnesstui/probe_lmux_poll_budget.py \
  tests/harnesstui/probe_lmux_goal_binding.py \
  tests/coding/probe_lmux_goal.py \
  tests/coding/probe_lmux_event_delivery.py \
  tests/coding/probe_harness_consumers.py::test_managed_tool_approval_and_reconnect \
  tests/apphost/test_managed_lifecycle.py \
  tests/coding/test_workspace_storage_compatibility.py \
  tests/coding/test_lmux_command.py::test_stop_and_explicit_restart_restore_mux_without_recreating_it \
  tests/apphost/probe_goal_negotiation.py \
  tests/appserver/probe_remote_goals.py \
  tests/appserver/test_execution_recovery.py \
  tests/appservice/test_runtime.py::test_G11_MAILBOX_BOUND_isolates_one_lagged_attachment \
  tests/appserver/probe_mux_observation.py::test_slow_and_fast_channels_are_independent_on_same_attachment \
  tests/harnesstui/test_hosted_mux_profile.py::test_G11_HOSTED_PROFILE_controller_submits_and_recovers_lagged_attachment \
  tests/appservice/test_execution_snapshot.py::test_overflow_during_snapshot_fails_instead_of_claiming_a_complete_view \
  -q -m "not live" --skip-host-runtime
```

验收探针按文件显式选择。没有改动生产源码、PR 检查、工作区存储或客户端默认值。回退仅撤下测试与文档。
