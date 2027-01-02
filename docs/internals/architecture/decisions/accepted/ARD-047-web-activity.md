# ARD-047 · 受信本机 WebUI 的独立访问与活动观察

前台 Web 的同机双确认移交另见 [ARD-048](ARD-048-control-handoff.md)。见[验收](../../appservice/control-handoff-verification.md)。

- Authority: normative — cross-scope
- Design status: accepted · [评审与接受](../../appservice/web-activity-review.md)
- Implementation status: [integrated in main (fe9354d08) · local verification](../../appservice/web-activity-verification.md)
- Owner: 应用架构、Rust AppClient 与 HarnessGUI

## 架构决策

同账户 Linux 上，用户可以独立启动一个浏览器窗口观察 GUI 或 lmux，也能分享本标签页当前控制的 Mux。一个活动监听进程只签入一个标签页。再开一个已授权标签页时独立启动第二个进程。窗口没有控制 View 时仍能接收。所有观察都经 [ARD-046](../accepted/ARD-046-service-observation.md) 的 AppServer 入口与 AppService 授权。浏览器只有本次 Web 会话身份，无法持有底层认证、配对票据、挂接、回执和真实游标。确认仅适用于本端当前操作，控制移交另案。

**隔离的最小单位是浏览器文档背后的独立客户端。** 现有 [Web Host](../../gui-web-host-interface.md) 允许无登录访问。同一个 Backend 的 View 注册、服务发现和目录授权可复用，一个进程内配对还会被内核对端检查拒绝。给旧 HTTP 路由增加一个观察字段，或把可猜测的 viewId 当作身份，均无法隔离两个标签页。共享多租户代理还须在每次调用和资源池中重建所有权。采用一次启动、一个新回环端口、一次签入、一个 Backend 的显式前台模式，按进程复用原资源上限和退出清理。代价是第二个标签页要另启实例，刷新或断线过期后要重新登录与配对。相同可信账户、浏览器和发行资源为前提，不能防御恶意同权进程、同源脚本注入或浏览器扩展。拒绝跨机和反向代理场景。

    浏览器文档 → 限源且认证的 Rust Web 适配器 → Rust AppClient → 本机 AppServer → AppService
    原生主窗口 → Tauri 适配器                 ↗

Web 负责来源、登录和转发有效期。AppClient 负责本机配对、注册核验与只读投影。应用端仍是签发、撤销和控制代次的唯一权威。Harness、模型、通用协议和产品运行时无变更。新模式仅由命令行显式启用。旧监听、管理模式、桌面和工作区均无迁移。停止新进程即可回退。此决策只补充 ARD-046 的 Web 空缺，既有普通 Web 无登录契约不扩展到新端口。[组件设计](../../appservice/web-activity-design.md)
