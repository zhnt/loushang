# 11J2e · Hosted Goal 与可选能力

## 架构适用性

沿用 [ARD-049](../decisions/accepted/ARD-049-hosted-client-parity.md) 和 [入口盘点](hosted-contract-inventory.md)。验收对象为已有成员上的 Coding managed lmux。用户要在原会话创建、核对进展、控制、复审，重挂后确认最后一次执行。AppHost 的 Product binding 持有目标和工作，AppService 持有成员与控制代，AppServer 持有请求关联。终端只保留在途交互及一次复审的显示凭据。GUI 继续用 Rust AppClient 及复合快照。无需新的 ARD、wire、服务、通用能力目录或私有跨端桥。

[执行快照](../../../../src/loushang/appservice/execution_service.py)会换流及消费副本，不能在附件读者旁探测。[交互分派](../../../../src/loushang/appservice/execution_goal.py)的 status 只解析当前绑定、检查实例与控制权，在读取前后校验成员，不创建执行或更换流。它证明该成员的交互 Goal 现状，不承诺命令、复审或历史权限。恢复可独立存在。命令仅在显式请求后按当前状态及目标提交，服务按各自可选端口、策略和绑定最终准入。没有可验证的预绑定执行型目标，lmux 不展示启动或批次进度按钮。交互进展只显示 Goal revision、epoch、未收敛标志、原 command ID、动作与状态，不伪造批次进度。

## 组件与时序

1. 复用 Rust 已用的 sessionThinking + interactiveGoalRecovery 精确回显。由 managed 连接选择扩展，普通 Local、stdio、默认 Remote 不变。仅在原 hello 通过、已发扩展、等待回显时对端关闭，且非 activity 连接，允许在原截止时间内完整释放后，用同一目录、实例和 Product 再认证一次原 thinking 握手，业务前降级，Goal 关闭。认证失败、错帧、超时、取消、失效或已就绪均不重试。activity 连接要求完整协商。Remote 标记扩展协商已开始，只有接收回显的干净 AppConnectionEOFError 可降级。Local 透传阶段，ManagedConnectionLease 持有两次认证的资源和单次额度，降级前重查原租约和期限。coordinator 一旦该租约已开始扩展协商，失败即结束，禁止以就绪重试重置额度。握手成功只标识协议可达。
2. [Python RemoteExecutionClient](../../../../src/loushang/appserver/execution/remote.py) 以既有 ExecutionCall、codec、单一 send 实现六项交互映射，并为已具备执行快照的调用者补 goal_start、goal_progress，分别要求调用者核对对应支持位，沿用原 FIND/INTERRUPT 和原 ID。仅对扩展已协商的远程对象允许发送新增操作。复用类型化请求构造和关联校验收敛重复代码，保留原签名、控制槽、可空结果和预算。命令与复审提交核对 goal、command ID 和动作，读取复审核对 goal，进度核对 execution，异常不宣告成功。无基础 Protocol 扩张，无执行重试。
3. Coding 在装配点选择入口，要求已协商的执行客户端。其他入口保持原命令路由。mux 内独立 goal 子包只借用已有可选 Protocol 和 Shell 的 view_target、动作队列、文本分页。保留 `/goal` 本地路径，未协商明确不可用，不向模型转发。识别 status（默认）、create 目标、run、step、pause、resume、cancel、review、accept 确认码、reject 确认码 理由、recovery。只在显式查询时读取，无启动探测、后台轮询、额外订阅或空闲采样。
4. 状态和恢复各一次独立查询。创建、控制及查看复审先读一次 status。ready 或冷态 not_ready 允许显式 create 触发原服务准备，返回已有目标只陈述事实，创建无提交 ID，不宣称因果。控制只面向 present，绑定本次查询所见 goal_id，服务判定实际可执行性。review 还需 review_available 并核对 revision、epoch。分页展示变更、截断和检查事实，末尾附本次随机确认码。只允许完整呈现后用该码确认一次，截断不可接受。拒绝必须有理由。服务复核原 token，客户端不打印 token、目标、理由或原始错误。确认码与 token 仅留内存，不写命令历史。新 Goal 操作替换旧复审，重新绑定即失效。
5. 单 Shell 最多一项在途。排队和每次 await 后核对附件、代、成员、窗口、实例、请求代次、输入修订及详情占用。发送前失效放弃，发送后失效不污染新视图。写操作每次明确意图只发一次，命令和决定各生成一个 ID。发送前在状态栏置入可抄录的命令号，含随机数及原实例、Mux、成员、会话、Goal、动作与该随机数的摘要，仅用于关联。明确拒绝与结果未知分别提示，未知时用 `/goal status <命令号>` 核对最后命令及作用域摘要，回显不符、未记下或未及显示、被覆盖、仅有恢复历史均不得推断成功，断线重挂仍按原成员查询，必要时 recovery 只读历史，不能自动恢复运行或复用旧决定。服务只提供最后命令，被覆盖后未知仍为未知。无新持久日志。
6. 插件、Arch/LSP、模型与资源沿用原目录、激活和失效路径。新增代码不引用其实现，不扫描项目或重建索引。

## 验收与回退

显式离线探针覆盖协商成功与旧端降级和降级后再断开时的连接总数、关联错误、借用连接、冷启动、事件连续性、失效窗口、未知结果与重挂、复审及恢复。复跑已有模型、资源、插件、禁用路径与目录复用用例。核对预算、子包依赖与循环、文档和静态检查，不改 PR 门禁。回退可在 Coding 撤下入口并恢复 managed 默认握手，不需迁移数据。
