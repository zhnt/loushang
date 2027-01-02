# 11I7 · 前台 WebUI 接入实测

- Authority: descriptive — local verification
- Design status: [ARD-047](../decisions/accepted/ARD-047-web-activity.md) · [详细设计](web-activity-design.md) · [三视角接受](web-activity-review.md)
- Implementation status: integrated in main (fe9354d08) · local verification
- Owner: HarnessGUI 与 AppClient

## 接入与回退

GUI 本地提交 3ecf2900d，使用已接受设计 b0246e932。Linux 交互终端以 loushang-web --service-activity 显式启动独立回环服务。开发时 --dist 指向受信发行资源。一次签入一页，新增页面另启进程。默认 Web、托管服务和桌面命令均保留。真实流程需在两端核对 PID 再确认，只共享顺序与变化，不含服务游标值。停用时退出该页和进程，无持久迁移。

## 本机验证

使用真实 Chromium、Rust Web 与[受管终端探针](../../../../tests/coding/probe_web_activity.py)，不调用模型。单独启动无工作区的页面、同浏览器第二页重用登录码被拒、活动面板无直连入口、关闭页面结束进程均通过。双向测试先从真实受管 lmux 向浏览器分享，页面确认、取得只读显示并退出。随后用本地 AppClient 建立一个无模型请求的会话，浏览器选中会话，反向分享给 lmux，双方确认，浏览器确认停止，终端仍能操作。连续两次通过，33.85 秒和 34.86 秒。调试中曾遇到折叠侧栏导致无法选择会话，以及一次等待分享确认按钮超时，后者未在两次复跑中重现。

Web 锁文件构建、Clippy、前端类型与生产构建通过。两个手动 Rust 探针覆盖来源、重复头、代理、路由、并发登录、跨进程凭据隔离、请求取消、八项满额、失效后禁止分派和关闭排队。自动化浏览器覆盖页面离开和再开隔离，未实测所有浏览器的后退缓存与扩展。未扩大 PR 门禁。

## 依赖与资源

源码统计含注释空行。Web Rust 927 → 1322 行，新增 access、lifetime、policy 集中处理新增授权。原 Tauri 活动桥 253 → 18 行，通用操作集合 265 行归入 AppClient frontend。两端共用同一份逐操作状态与心跳，每个操作只留一份最新变化。Python 模块分析脚本不支持 Rust，按锁文件和源码核实，业务 crate 间 AppClient 入度 2、出度 0，Web 与 Tauri 各入度 0、出度 1。两端均只依赖 AppClient，无跨 crate 环或新增第三方依赖。Web 使用已有控制 View，未增加事件订阅、索引或历史读取。

原始 npm run check:full 已通过，包括 216 个前端测试、原生格式化与两种配置检查。11I6 的两个超时场景在本轮通过。原有 Web Rust 测试 9 项全部通过。
