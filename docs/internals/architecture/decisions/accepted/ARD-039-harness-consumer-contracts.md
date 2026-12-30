# ARD-039 — Harness 跨产品操作与工具贡献契约

- Authority: normative — cross-scope refinement of [ARD-038](../accepted/ARD-038-harness-overall-architecture.md)
- Design status: accepted
- [三视角评审记录](../../harness/consumer-review.md)
- Implementation status: implemented locally — [verification and limits](../../harness/consumer-verification.md)
- Owner: Loushang architecture · Harness, AppHost, Coding, HarnessTUI, HarnessWork

## 目标与选择

11B 先稳定接入点。Hosted 构造失败要结算原候选，恢复查询需要判断输入是否已提交，工具贡献要以准入时的身份注册，未激活会话要管理原权限。接入方各自探查 Harness 的内部字段，会使 Session、Transcript 和权限组件难以独立演进。基线 995eaac8d 是 11A 已接受设计所在的本地提交。

| 选项 | 兼容与权力范围 | 演进成本 |
| --- | --- | --- |
| 只冻结私有清单 | 保存全部身份，调用方仍能接触清理候选、内部投影和呈现器 | 对稳定历史锚点适合，不能解除活跃路径的耦合 |
| 统一集成门面 | 消费方可能同时得到读取、执行和清理能力，扩大导入范围 | 需要另一层映射，容易生成平行配置 |
| 按原组件提供操作，声明与行为分开 | 精确值、代次和撤销仍由原组件校验。调用者只取得所需结果或操作 | 增加少量正式支持面，逐个消费路径迁移和验证 |

选择第三项。保留现有 [Session 装配](../../harness/current-owner-map.md)、[Resume](../../appservice/README.md#accepted-resume-contract)、[能力挂载](../../harness/capability-dependency-and-mount-lifecycle.md) 与 [编程适配](../../harness/programming-adapters-detail.md) 的调用顺序、授权和身份要求。静态导入按“调用者 → 职责组件 → 内部实现”，不穿过 Harness 根门面。最小操作用函数，既有行为集合用原 Protocol，具体准入和历史值保留类型。无跨产品公共大包，无新进程、持久字段、产品命令或网络接口。

## 组件和详细设计

以下为同版一起评审的四条变更路径。操作名相对 loushang.harness。每条均可撤回该入口和对应调用处，保留原数据、原组件和原调用顺序。

### C1 · 构造与结算

AppHost 的 canonical transcript catalog 在构造异常时只需取得本 manager 对应的无参异步清理操作。session.bootstrap_services 增加 construction_cleanup_for_manager(error, manager)，使用 _cleanup 中原 getter 提取真实 custody，保持原 candidate.session_manager 与 manager 的 is 检查。没有匹配返回 None，调用方不覆盖原处置操作。不得读取异常上的自定义属性。恢复移交失败时，同模块提供 retain_session_disposal(session)，只返回新建一次的原 SessionConstructionCleanup 实例的绑定 retry_cleanup。AppHost 在 await 前保存操作，失败仍保留同一实例，下次继续；成功再清除。不重套一层任务，不改变取消屏蔽、子运行先释放、原异常和附注、Writer 关闭顺序。构造阶段使用已加载的构造服务，避免在故障时首次加载重型模块。

AppHost 与 HarnessWork 对已派发磁盘操作的等待改从 journal.owned 取得原 settled_io。保留原函数身份、原生完成回执、异常优先级和取消语义。无需借此取得目录租约。HarnessTUI controller 通过 session.operations.bind_session_operations 取得原当前 Session 访问器及操作解析器，保留内部旧名和动态切换语义。无独立缓存。

### C2 · 恢复读取

AppHost 的 _coding_hosted_history、_session_projection 与 session_control 使用现有 session.resume_history 和 transcript.resume_contracts。前者补充原 Header 预览、检查函数和对已选历史的模型结果观察值及操作。后者复用原 Query、Result 和 ActivationAttempt 类型。历史 pickle 路径、异常类型和兼容锚点保持原对象，不在导入时扫描、准备 Session 或打开 Writer。

在 transcript.resume_contracts 提供 observe_coding_resume_input(read_records, query, *, current_session_id, retained)。内部沿用原 observe_detached_resume_input、Coding 摘要和 v2 投影构造原 Result。调用方仍持有已授权的只读记录提供者。保留惰性读取，原绑定在线时直接转交，不执行离线读取。无匹配、冲突、无法确定和已记录等结论完全交由原算法，保留原异常边界。查询不触发激活、提交、重试或重复查询。其余私有历史基类和 Writer 证明留在原路径，不整体公开。无新 Session 与 Transcript 间反向依赖。

### C3 · 工具贡献与工作区

Coding 的 Arch 和 LSP 共用 session.tool_owner_binding 中保留工具包的注册模板。将两种适配器散落的私有类属性合成各自一份冻结的 ReservedToolPackSpec，集中 owner、plugin、contribution、catalog 标识，工具名有序元组、需求、运行接口名、标签和释放错误类型与错误码。值来自原产品定义，不从清单重新解析。规格是声明，绝不能用作授权。保留原绑定算法与具体产品子类身份。将模板以 ReservedToolPackOwner 支持产品继承，旧内部类型名指同一模板。沿用 ClassVar 规格，不增加实例字段。以 definitions_for_runtime 和 definitions_for_capture 两个钩子取代对私有工厂和方法的依赖。默认捕获使用已声明接口，Arch 保留原工作区标签和按需创建，LSP 保持先检查接口再延迟取 consumer.runtime。休眠描述与激活沿用同一工具名和原工厂。延迟代次同样从该规格取得工具名。

准入对照以原 admission、scope、gate、mode、声明及有序工具名为准。注册仍通过 SessionToolRegistrationPort 一次性认领，保持 type(self) 代次家族、实际子类匹配、原 Receipt 和退出。不得为声明建立第二个注册表，不提前构造专业运行时。标准基础工具和命令的具体代次家族不同，保留现有基类到 11C。

AppHost resource_tools 的工具可用性与选择只需读取 roots，使用调用方本地只读 Protocol。_session_projection 的 detached 路径把该能力与原 WorkspaceReferencePaths 组合，兼容现有根对象。只替换对 bootstrap_construction 私有类型的依赖。原 None、空根、私有根、动态根和资源工具限制不变，不把静态 roots 用作执行许可。

### C4 · 审批与客户端

AppHost 恢复态权限上下文通过 session.approval_interaction.bind_resume_permissions(resolver, settings) 获取同一原 Root 呈现对象绑定的两个操作，按顺序为无参配置快照和接收 action 的异步应用。复用原最小设置协议，保持 resolver、pending、拒绝回退、配置持久化先后与 action 解析。活动态仍调用原 Session。客户端不得替换 presenter 或凭借显示内容获得批准。无新增审批动作、交互代次、审批日志或远端插件路由。

## 验证、代价与回退

按 [11A 路线图](../../harness/overall-roadmap.md) 以分类结果和真实效果检查，清除实际迁出的 Coding 基线条目，保留原检查方法，不增加门禁。验证旧导入、旧工作区、错误和取消、相同 manager 与异对象、恢复前后、重复注册、禁用行为、审批拒绝、跨产品调用和含延迟边的依赖图。若导入引入新重型激活、身份错配、状态泄漏或重复副作用，则停用该变更，先恢复原调用和实现，再校验历史与清理。未结算资源仍由原实例完成，不热替换活跃对象或重放请求。

安装入口与脚本模型分别取证。比较 Embedded、lmux 的初始目录、实际工具选择、文件效果和审批。区分产品未发布、无路由与执行拒绝。未验证的真实模型及缺失命令保留为后续缺口，不用提前激活、额外扫描或客户端执行弥补。当前 G16 控制约束继续有效。若需要新 wire、全量发布标准包或改变首次激活时点，回到各自架构责任方重新决定。
