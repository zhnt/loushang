# ARD-043 · 私有进程通道上的 Mux 活动观察

[11I4 · ARD-046](ARD-046-service-observation.md) 单独定义服务端授权的活动观察目标。本文原部署、控制与审批规则继续有效。

[11I3 · ARD-045 双向显式配对](../../decisions/accepted/ARD-045-local-client-pairing.md) · [详细设计](../../coding/local-client-pairing.md) · [独立评审](../../coding/local-client-pairing-review.md)

11I3 补充经显式配对的控制端活动来源与准备回调。原始 AppService 工厂及管道、协议、撤权规则保持有效。

- Authority: normative — cross-scope target
- Design status: accepted
- Implementation status: [local — private process pipes](../../appserver/mux-observation-verification.md)
- Owner: AppServer, AppService and trusted application composition

## 要解决的问题

同一应用的操作端仍独占控制。经明确同意，宿主选定的本地子进程可以判断哪些成员的活动游标有变化，不能看文本、标识或授权材料。读取的效果仅限交付一次有界快照。成员数量与变化节奏也属授权信息。应用停机、控制失效与接收端离开有各自的时序。

[ARD-042](../accepted/ARD-042-mux-observation.md) 中“仅可信进程内”仅对下述部署扩展。原始 view 始终留在服务进程。[G16](../../appserver/detachable-local-workspace-g16.md) 本地记录、权限与独占控制，G14 stdio 及 app/v1 操作集和默认入口全部保持原样。

| 选择 | 权限与成本 | 决定 |
| --- | --- | --- |
| 复用控制连接或第二次 attach | 控制端口能写，另一次挂接会争用当前代次 | 排除 |
| 已运行的任意客户端凭本机记录接入 | 本机准入不能代表同意向该进程共享该 Mux，需要独立配对和身份来源 | 暂缓 |
| 为获准子进程分配私有双向管道 | 端点由宿主唯一分配，无监听器、共享密钥分发或跨连接索引，代价是仅覆盖宿主明确配对的进程 | 选择 |

    宿主选定接收进程与专用管道 → 单次同意（确切端点、原控制 scope 与挂接）
                              │
    子进程只读客户端 ⇄ AppServer 观察协议 → AppService 原 grant 和游标
    控制客户端       ⇄ 原控制协议         → 同一代控制与审批

## 信任与责任

接收身份是宿主核实的进程实例独占的管道端点。宿主必须控制启动、对端继承和端点生命周期，确保接收端可信、无额外继承或转交，应用方明确同意共享给该实例，并在授权前约束进程数量。做不到时不装配。禁止网络、共享 stdio、凭 PID 或客户端自报身份授权，禁止把 G16 私密记录或控制端口分发给观察者。通道本身由宿主提供私密性和完整性。没有通用的远端身份认证、进程内恶意代码隔离或收回已交付信息的承诺。

AppServer 只绑定应用授予的单一来源，负责版本、流量、交付屏障与清理。AppService 继续裁定代次、成员、8 份上限及观察撤权。应用不得为观察发起 attach、开放 legacy 或构造第二份 Session。每份连接仅服务一个授权，关闭无控制副作用。应用撤权同步阻止新提交，已进入私有管道的至多一份未确认响应可能稍后到达。重新连接必须重新确认。客户端无数据时只能显示不可用，不推断执行结论或自动转为控制。

[组件设计](../../appserver/mux-observation-design.md) 负责精确协议与验证。退出时撤权、等待关闭、由宿主收回进程与句柄。无迁移或门禁改变。11I2 只提供可显式装配的双端能力及本地进程证据。GUI、lmux 入口和独立启动客户端的配对待后续设计，控制移交另案。
