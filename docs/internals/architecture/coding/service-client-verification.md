# 11I6 · GUI 与 lmux 服务端活动观察实测

- Authority: descriptive — local verification
- Design status: accepted · [组件设计](service-client-adoption.md) · [评审](service-client-review.md)
- Implementation status: integrated in main (fe9354d08) · local verification
- Owner: Coding CLI、AppHost、AppClient 与 HarnessGUI

## 入口与隔离

2027-01-02，Harness 分支 fa22970be，GUI 分支 87d7c5e75。本节记录合入主线前两条任务分支的本地验证，后续交付见[联合验收记录](../appservice/control-handoff-verification.md)。参见[用户操作](../../../zh-CN/user-guide/lmux.md)和[服务端验证](../appservice/service-observation-verification.md)。服务模式的活动源为服务当前成员游标。默认仍使用原直连。接收方无需访问控制记录，分享端要在启动控制连接时选择能力。无自动降级、重新挂接或新后台索引。

[互操作探针](../../../../tests/coding/probe_service_clients.py)通过受管 CLI 启动真实服务，使用终端命令处理器和单独链接的 Rust AppClient 进程。lmux 依次与两个独立 Rust 接收方确认，收到活动后按编号停止第一份。第二份在无控制 View 的情况下又持续观察 16 秒，随后独立停止。反向从 Rust Backend 向 lmux 分享，第一注册关闭后，第二注册仍保持原控制连接，重开第一注册不能延续旧授权。通过命令路径测试，确认协商发出后丢失应答只发送一次，零创建请求。独立观察命令在管理发现前分流。

旧终端与架构回归 174 项首轮通过 167 项。大范围回归与 Rust 编译并行时，冷启动和创建恢复 7 项失败，随后原参数逐项复跑与旧直连探针共 16 项全部通过。未改超时、选择器或门禁。Rust AppClient 编译及 Clippy 通过，桌面桥默认 Clippy 通过。显式面板探针 6 项通过，涉及无工作区接收、迟到响应、视图换代、逐份操作、明确确认与停止反馈、开发模式重复挂载。模拟界面和真实后端分开验证，未以此替代原生窗口人工走查。

## 模块对比

复用 scripts/arch/analyze_import_graph.py，按单包内 module、all、edges 去重，度数按边界外不同邻接模块统计。Coding CLI 内部边 21 → 27，观察子包 286 → 595 行，入度 1 → 1，出度 0 → 0。仅 lmux_command 装配服务与传输。AppHost 包内边 332 → 332。两者参与循环的模块集合分别维持 3、25 个，新增模块不在环内。

该脚本不解析 Rust 或 TS。按源码与清单核对，桌面仍单向引用 AppClient，未增加 crate。AppClient 观察与活注册适配 412 → 668 行，Tauri 活动桥 161 → 253 行，React 面板 117 → 186 行。新增代码集中在有界服务配对、操作独立性和两次确认，未把 GUI 依赖下沉至服务。

## 桌面全套检查边界

npm run check:full 的三轮 Vitest 分别为 202、211、214 项通过，剩余 14、5、2 项均报 5000 毫秒超时。最后一轮为 i18n/ui 与 playback/recovery 各一项，两项单独复跑仍曾超时。失败清单随负载变化，未据此认定无回归。TypeScript 和生产构建完成，另按原脚本逐项执行 Rust 格式、默认及 fixture-bridge 的 Clippy 和 check 均通过。没有更改默认测试要求。
