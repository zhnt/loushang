# 11I4 · 多客户端服务端授权整体架构评审与接受

- Authority: acceptance evidence
- Design status: accepted
- Implementation status: not-started
- Owner: Loushang 跨应用架构，AppService、AppServer、AppHost 与客户端

## 范围与版本

2027-01-02，三名独立评审者在各自上下文静态审阅同一份 [ARD-046](../decisions/accepted/ARD-046-service-observation.md)。候选提交 `c03c1ebbb879ae0b769cc5df33232484213ab1cb`，原路径为 `decisions/proposed/ARD-046-service-observation.md`，blob 为 `908a4dd404d1bb814d9bf2d416a6f404f7c24b2d`。方法基线为本地干净的 master，提交 `e3eee9793c5eb572191bbf88a777b464b7eeb649`。

对照本地 11I3 终端与架构分支 `716c535cc` 和独立 GUI 分支 `1501e82e3`。GUI 的 `gui/app-client/src/frontend/activity.rs` 仅用作原注册身份的核对依据。两部分[既有证据](../coding/local-client-pairing-verification.md)不代表已合入 main 或已实现服务端独立接入。

## 独立结论

| 评审者 | 结论与核对 | 采纳的后续验证 |
| --- | --- | --- |
| kowner · 职责与生命周期 | 接受。[Host 停机](../../../../src/loushang/apphost/local.py)、[原控制记录](../../../../src/loushang/appservice/client_scope.py)与[交付屏障](../../../../src/loushang/appserver/observation/server.py)各有唯一责任方。配对完成后无需经控制端传送活动 | 11I5 验证注册存活证明独立于读回执、空闲到期回收、并发兑换仅一方成功和撤销与提交竞态 |
| kdeps · 内聚与依赖 | 接受。按角色注入 Protocol 符合 [G11](../../../../tests/architecture/test_hosted_application_g11.py)。原挂接校验和同步提交可复用。[G16](../../../../tests/architecture/test_detachable_local_workspace_g16.py) 的本机传输实现已到文件行数上限 | 11I5 详细设计须核实物理传输归属，保持既有约束。验证拉取无法续期，观察不分配控制作用域或挤占停机容量 |
| kcompat · 兼容与恢复 | 接受。[授权上限](../../../../src/loushang/appservice/observation/_grants.py)、[控制连接保留位](../../../../src/loushang/appserver/local.py)和原挂接失效顺序保留。旧端拒绝与撤销未确认可区分 | 11I5 验证签发或撤权确认丢失、混合额度耗尽时停机和回退后审批。11I6 核对同名注册重建、活动来源提示与未确认状态 |

## 复核与决定

执行代理 Codex 复核原事实。AppService 每代至多八份视图。AppServer 原 `local.py` 与 `_local_peer.py` 分别为 561 和 244 行，均已达到现有限制。新连接仍需独立的传输设计。没有调整约束或扩大门禁。

执行代理在本工作树通过仓库测试入口运行 `not live` 和 `--skip-host-runtime` 选择下的两组既有观察探针、client_scope、local_auth 及 G11、G14、G16 架构用例，共 134 项通过。该结果仅验证旧契约。新意向与租期、接收身份连续性、慢端压力下的控制延迟及实际双端接入仍待后续验证。

三方无阻塞。Codex 作为本次授权任务的跨域技术接受方，接受上述固定版本的整体架构。归档仅变更位置、状态、证据与阅读路径，正文语义不变。既有三种部署继续适用原决定。后续详细设计、WebUI、控制权移交和默认入口变更均不在本次接受范围内。
