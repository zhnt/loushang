# 11I5 · 架构适用性与详细设计评审

- Authority: acceptance evidence
- Design status: accepted
- Implementation status: not-started at acceptance
- Owner: 应用架构、AppHost、AppServer 与 AppService

2027-01-02，依据本地干净 master 的架构方法 e3eee9793c5eb572191bbf88a777b464b7eeb649。每轮三名独立评审者在各自上下文阅读同一不可变版本的[架构适用性及组件设计](service-observation-design.md)。第一轮 0dde531f9e30b863a4f0a17e115f64b92140638d，blob 79918fde55ddd2302003ba4804506d23819c6bdb。修订版 6bdbc2b143f55b33dc25a2726cd61a530544da88，blob 3eaabc28552c323320688c9b57e58ec6335f6947。

| 评审者 | 首轮架构 / 详设 | 复审架构 / 详设 | 依据与处理 |
| --- | --- | --- | --- |
| kowner · 职责与生命周期 | 接受 / 接受 | 接受 / 接受 | 核对 client_scope 的挂接与授权、原管道提交点。核实 TCP 认证与 Unix 进程校验分离，普通客户无新增工厂 |
| kdeps · 内聚与依赖 | 接受 / 阻塞 | 接受 / 接受 | AppHost 直接返回原始 AppClientScopeV1。首版可能使普通 scope 获得签发能力。修订为应用 owner 绑定，确切 scope 与接收流双重校验，管理与接收端口分离，阻塞关闭 |
| kcompat · 兼容与恢复 | 接受 / 接受 | 接受 / 接受 | 核对 local 的七个控制席位及停机保留位，明确两模式共享。确认撤权先于回执、失败保留清理额度 |

执行代理 Codex 核对 [ARD-046](../decisions/accepted/ARD-046-service-observation.md)、G11、G14 和 G16 对原生 I/O 与控制协议的限制，代表本任务承担跨域技术接受责任。接受修订版的两部分设计。仅同步状态与阅读路径。实施须验证旧模式及隧道隔离、普通 scope 与错误身份拒绝、重复兑换、活注册与失效、迟到交付及混合满载停机。实测另记。
