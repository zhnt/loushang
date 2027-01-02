# 11I · Mux 活动观察组件设计

[11I2 · ARD-043 私有进程观察](../decisions/accepted/ARD-043-local-mux-observation.md) · [详细设计](../appserver/mux-observation-design.md) · [三视角评审](../appserver/mux-observation-review.md)

后继范围仅涉及下文组件第 1、2 条。11I2 增加专用观察协议，原 grant 仍然不在 wire 上。MuxObservationV1 定义迁至 appserver.observation，原包重导出。其余身份、投影和撤权约束继续有效。

- Authority: normative — component contract under [ARD-042](../decisions/accepted/ARD-042-mux-observation.md)
- Design status: accepted
- Implementation status: [local — trusted in-process observation only](mux-observation-verification.md)
- Owner: AppService

## 调用与边界

仅限同一应用、同一事件循环内合作的可信代码。应用装配持有 ScopedAppServiceV1，由它为已获准的接收者显式调用 grant_mux_observation(scope, attachment)，每次返回独立的 MuxObservationV1 Protocol。应用保留同一对象以便随时 close，接收者只得该对象。持有者可转交引用，关闭影响该份的所有别名。应用负责约束接收者与释放，不能安全隔离恶意 Python 或阻止已交付值被保存。禁止交给插件、跨线程或远端。无 scope、旧服务缺方法或请求不受支持时拒绝，禁止以 attach、snapshot 或非 scoped 客户端替代。

- read() 同步返回不可变 tuple[int, ...]，按该挂接确定的成员顺序，每项为 Session owner 已观察的最高 cursor（含快照），空 Mux 返回空元组。仅同一授权内同一位置可比较。允许跳变、重复，无时间、文本、名称、ID、审批、运行结论、控制凭证。成员数量及活动节奏本身也属授权数据。
- close() 同步、幂等，立即回收本份名额。关闭后 read 报 STALE_ATTACHMENT。不得传入读取范围或选择其他 Mux。无回调、阻塞 I/O、后台轮询、订阅、队列或额外快照。控制端 read_events 仍独享原邮箱。

## 组件及不变量

1. client_scope.py 保留唯一控制表。签发只放在应用 owner，要求精确原生 scope 属于该应用且已登记、挂接是其当前返回对象（同值副本亦拒绝）。复用 scope 的 _attachment 和开放检查。新能力不挂在客户端、默认门面或 wire 上。
2. appservice/observation 子包定义窄 Protocol 和私有授权集合，依赖标准库和原错误值。每个 _Controller 按需持有一组至多 8 份有效授权，与 8 个控制作用域限额独立。上限使单次撤权开销有界。集合只管理签发、逐份关闭和整组失效。读路径由 client_scope 注入同步取值函数，子包不反向导入控制、运行时或 Product。失效时断开引用，外部长期持有的旧句柄不能保活应用。无进程级注册表、持久凭证或二次索引。
3. 签发和每次 read 在一次无挂起、无外部调用的步骤中验证 owner、scope、service 开放含 managed 准入，双表同一 controller、未 fenced、无清理，原 attachment 当前有效。核对 runtime 挂接与 Mux 归属、active、代次、成员修订及顺序、原存活 Session 身份。直接从 runtime 的原成员和 _latest_cursor 投影，禁止调用 display_title、扫描工作区、重建插件清单或读取交互表。仅检查该控制作用域的有限挂接和目标成员，最多 32 个 Mux、64 个 Session。原生身份检查留在 AppService 内。
4. 控制端刷新、detach、成员或 Mux 变更在原操作获准置 fence 时同步整组撤销，即使后续失败也不恢复。作用域关闭、应用 fence 同样撤销，不等待异步清理。应用装配撤回单份或接收者离开只 close 该份。底层挂接失效、落后、成员失配均拒绝继续读取，重新控制后须重新授权。服务关闭后不得签发或返回数据。既有 _ScopeInteractions 独占问题结算，观察只读不参与决策，已准入答复、无主拒绝和重试清理遵循 G16。
5. 错误复用 AppServiceError。身份、过代、失效和错误来源统一 STALE_ATTACHMENT，关闭路径允许 SERVICE_CLOSED，容量满或 managed 临时不可用为 OPERATION_UNAVAILABLE，临时不可用时不交付值。无异步在途交付，read 返回即为交付，撤销只阻止之后的读。整体退出按 ARD-042，无数据迁移。

## 验证边界

用原 G16 和 G11 回归校验多 Mux、旧端严格解码、控制排他及审批竞争。显式离线探针在真实 AppService 上覆盖双读、跳读、消息不被消费、并发控制和关闭、授权上限与释放、拒绝外部和过代对象、控制端落后、成员变更、刷新、审批与停机。保持现有源文件清单等值核对，仅同步实际包路径。无新增 PR 测试路由。验证不代表 IPC、网络、桌面联调或并发写入。
