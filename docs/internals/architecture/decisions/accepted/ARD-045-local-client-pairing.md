# ARD-045 · GUI 与 lmux 双向显式配对

[11I4 · ARD-046](ARD-046-service-observation.md) 单独定义服务端授权的活动观察目标。本文原部署、控制与审批规则继续有效。

- Authority: normative — accepted
- Design status: accepted
- Implementation status: [local](../../coding/local-client-pairing-verification.md)
- Owner: AppServer, HarnessTUI, Coding CLI and HarnessGUI

## 用户任务与范围

11I3 用户选择两个方向都支持，已独立启动的客户端也能显式配对。Linux 上同一可信账户内，普通本地桌面与 lmux 可分别持有自己的工作区，又可临时只读观察另一端当前控制的一个 Mux。也允许不持有控制连接的接收端。每端同时只做一次分享或观察。审批、正文、标题、标识、写操作和运行结果不进入观察协议。配对不代表可操纵对方工作区。原有同一 Mux 控制排他不变。

本决定替代 [ARD-044](../superseded/ARD-044-gui-lmux-observation.md) 的专用程序与启动方案，保留其控制端按新轮询确认的原则。两种方向共用一个操作模型，避免第三种程序及两套生命周期。保留 [ARD-043](../accepted/ARD-043-local-mux-observation.md) 原宿主私有管道，单独扩展其本地配对和控制端投影来源。保持 [ARD-042](../accepted/ARD-042-mux-observation.md) 服务级授权路径、默认控制、审批与恢复行为。

    显式观察方产生一次地址 → 用户交给当前控制方 → 控制方核对接收进程
    观察方只读拉取 ⇄ 本地单连接 ⇄ 控制方原轮询确认 ← 当前唯一控制链
    两端均可停止，任何失效均须重新配对

## 边界

共享 G16 凭据、第二次 attach、按名称自动发现与常驻代理均无必要。选择接收方主动等待、发送方显式输入短期地址。地址公开可见，不能单独获得数据。以 Linux 内核核实的同 UID、接收 PID、存活的一次端点和操作者确认作为接收方授权。信任操作人从目标窗口直接复制并核对地址，信任同账户本地进程及本机命名空间，不防恶意同权进程、转交或本地冒充活动。接收侧明确等待后接受首个同账户发送方，只显示无身份的活动提示，不能作为可信运行、审批或重试依据。

桌面范围为日常本地 Host 工作区，特殊启动直连、隧道、Web 与远程均不开放。未来 WebUI 应由本机 Web 后端复用协议消费者和已授权的投影来源。浏览器须另行设计认证会话与来源校验、标签页授权和撤权，不暴露套接字、回执或桌面命令。没有新 HTTP 路由、持久化、PR 门禁或默认监听。

详见[配对组件设计](../../coding/local-client-pairing.md)。
