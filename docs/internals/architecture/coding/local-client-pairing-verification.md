# 11I3 · 本地双向配对实现与验证

- Authority: descriptive — local behavior and evidence
- Design status: [ARD-045](../decisions/accepted/ARD-045-local-client-pairing.md) · [详细设计](local-client-pairing.md) · [独立评审](local-client-pairing-review.md)
- Implementation status: integrated in main (fe9354d08) · local verification
- Owner: Coding CLI, HarnessTUI, AppServer and HarnessGUI

## 当前实现

终端基于 11I2 的 d405a67d2。GUI 按原有分支治理独立构建。两端的共同契约为一次 Linux 本地配对和 11I2 只读活动帧。无需同时安装两个版本的 Python 包或新增守护进程。使用步骤见[终端指南](../../../zh-CN/user-guide/lmux.md)。

- 终端在原交互循环处理 /activity，按需开启配对任务。工作区继续控制自己的输入与审批。独立 observe 直接进入临时接收模式，不解析已有连接或请求控制。
- 桌面在原生主窗口的 Host 设置中打开配对面板。显示观察信息时不代替自己的会话，不装配第二个 AppClient。分享以现有注册、工作区和 epoch 为准，原注册关闭后同一 View 的其他窗口也不能延续分享。控制轮询完整成功时仅在有拉取请求时读取有序游标。注册锁正忙时保守拒绝本次交付，允许手动重新配对。
- 两端各限一对。接收方等待 120 秒，使用本机内核提供的对端 UID 和 PID 核对进程。码只定位接收端。可信同账户是前提。控制端仍然独占当前 Mux，观察端只得到序号和变化提示。断连或换代须重新配对。
- 旧的专用程序方案已撤回。没有新可执行程序、HTTP 路由、工作区迁移、持续监听、自动发现或门禁。停止后即可回到原路径。

## 后续 WebUI 接入边界

可复用 Rust app-client 的本地配对、帧校验和活动投影。后续由本机 Web 服务持有观察端点，浏览器通过已认证的同源页面收取按标签页授权的只读变化提示。须另行设计浏览器会话绑定、来源校验、过期、断页撤权与慢端隔离。服务器上的本机用户身份无法代替浏览器用户授权。当前未启用 Web 或远程配对。

## 版本与验证

2027-01-02。接受提交 b87f49a26 在双向实现之前。终端 845e28dc4（harness/gui-lmux-11i3），桌面 1501e82e3（feature/gui-mux-observation-11i3，基线树与 7f7d25717 一致）。当前依赖图新增 Coding 到 AppServer 的边，仅由 lmux_command 在明确配对时装配原协议。G11、G14、G16 和既有依赖清单无修改。

| 范围 | 结果 |
| --- | --- |
| Python 受管离线回归 | 291 通过。含全部 test_hosted_mux*.py、test_lmux_command.py、11I1–11I3 显式探针、G11、G14、G16、Hosted 基线、Coding 行数、AppHost A02 与 A03/A04。保留 not live 和 --skip-host-runtime |
| 协议跨进程 | Python 控制方与 Rust 观察方验证变化后刷新撤权。Rust 控制方与 Python 观察方验证最大 u64、原输入连续、断连和回收。独立 Rust 帧校验 2 通过 |
| 桌面工作区 | 临时本地工作区的实际 Backend 打开两个注册共享同一控制连接。错误 epoch 拒绝，空闲轮次响应，原注册关闭后立即重建同 ID、同 epoch 仍不能恢复旧授权 |
| GUI | npm run check:full 通过，含 216 项测试、TypeScript、Vite、Rust fmt、默认与 fixture-bridge 的 Clippy 和 check。另行运行面板 3 项通过。早期并发重载时出现前端超时及 lmux 冷启动 busy，空闲按原限制复跑均通过 |
| 原生 | Linux 调试二进制含内嵌页面构建通过。在临时只读 WebKit 运行库、独立 D-Bus、无输入设备的 Weston 桌面启动 15 秒，窗口创建并提交帧，按计划超时退出。有 GTK/GDK 设备与图形警告，未验收原生人工点击或发布安装包 |
| 静态检查 | 采用仓库 --follow-imports=silent 的 mypy 检查 9 个变更源文件均通过。Ruff、当前依赖图再生成校验、文档检查和差异空白检查通过。额外跟随全部导入的 mypy 留下 5 条未改文件诊断，已在 11I2 d405a67d2 独立缓存对照文件、行号与错误一致。涉及 channel/json_codec、channel/host、harnesswork/integrations/agent_session、coding/composition/runtime_admission 和 coding/interaction/goal |

桌面工作树的 gui/README.md 给出独立探针构建命令。将 observation_pipe 和 observation_view 的绝对路径分别作为 LOUSHANG_OBSERVER_PROBE 与 LOUSHANG_VIEW_PROBE 传给受管测试入口，显式选取 tests/coding/probe_gui_observation.py、tests/coding/probe_activity_view.py。没有启用默认测试路由。以上证据不覆盖跨机器、恶意同账户进程、其他 OS 或 Web。
