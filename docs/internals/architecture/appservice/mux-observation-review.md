# 11I · 架构与组件评审

- Authority: acceptance evidence
- Owner: Loushang architecture and AppService
- Design status: accepted
- Implementation status: recorded separately

2027-01-01，方法依据本地干净的 master，版本 e3eee9793c5eb572191bbf88a777b464b7eeb649。三位独立评审者在各自上下文静态复核同一提交 fc6af187fdb0d0c116d99b8fdd8102d8ed86e384 中的 [ARD-042](../decisions/accepted/ARD-042-mux-observation.md)（原 proposed，blob 36b75b8023062fc0848fc8b9bf595203ee591103）与[组件设计](mux-observation-design.md)（blob a0b36690e9f54a3428bd2b65a548b13ec20b55f6）。作者独立执行 7f7d25717 基线，test_client_scope、G11 邮箱隔离和严格请求解码、G16 连接配置共 73 项通过，含审批竞争、控制者丢失、旧协议拒绝和慢读。

| 评审者与视角 | 两份设计结论 | 证据与处理 |
| --- | --- | --- |
| iowner · 职责与寿命 | 均接受 | client_scope 的准入与 fence、_scope_interactions 的唯一归属。应用 fence 同步回收授权，保持原控制结算次序 |
| ideps · 内聚与依赖 | 均接受 | runtime 已维护游标，保留子包到原错误值的单向依赖。用弱引用隔离句柄寿命，验证 managed 直接移除挂接路径。按原精确清单核对文件 |
| icompat · 兼容与恢复 | 均接受 | runtime._require_open 保留 managed 准入。分别验证慢观察、控制邮箱落后、清理失败重试及应用回收。保持旧命令、版本与数据 |

三方均无阻塞。执行代理在本次授权范围内承担跨域架构与 AppService 技术接受责任，接受上述固定版本，按建议验证。只更新状态、位置和阅读路径，语义无变更。G16 原有约束与图继续有效。接受范围止于可信进程内活动观察，不含 IPC、控制移交或 UI 开通。
