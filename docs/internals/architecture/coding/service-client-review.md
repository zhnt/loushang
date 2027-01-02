# 11I6 · 架构适用性与详细组件设计评审

- Authority: acceptance evidence
- Design status: accepted
- Implementation status: not-started at acceptance
- Owner: 应用架构、Coding、AppHost、AppClient 与 GUI

2027-01-02，架构方法取本地干净 master e3eee9793c5eb572191bbf88a777b464b7eeb649。对照 11I5 代码 120c8c96f 与独立 GUI 1501e82e3，每轮三名独立评审者在独立上下文审阅同一不可变[设计](service-client-adoption.md)。首版 399d23af78c8636b5c1dcd1159cc2d2f12e4e73a，blob 81637c1a31c78b4f764c4f41dc99c2844071de3a。复审 14ea69ff85884864c9aacb2d6a2801d084adaf37，blob 7c92d80ba97e8a833fc6577831c843e2a69ce727。

| 评审者 | 首轮架构 / 详设 | 复审架构 / 详设 | 核查与处理 |
| --- | --- | --- | --- |
| kowner · 职责 | 接受 / 阻塞 | 接受 / 接受 | frontend.rs 的控制注册需要活工作区，独立接收方仅持操作与随机注册。修订分离双端存活条件 |
| kdeps · 内聚与依赖 | 接受 / 阻塞 | 接受 / 接受 | coordinator 可能重试已进入协商的失败。AppServer 标记首次发送，连接租约保留该事实，协调器拒绝重试 |
| kcompat · 兼容恢复 | 接受 / 阻塞 | 接受 / 接受 | 独立 GUI 不要求控制 View，确认原面板和心跳。限定 Rust 后续兼容重连需重新取得介绍 |

执行代理 Codex 对照客户端与协调器后接受第二版两项设计，三方阻塞关闭。实施验收包括独立接收跨租期、面板重开隔离、协商后断线仅一次及未重放创建。只在本地工作树启用显式路径。
