# 11C3 · Session 运行期生命周期与恢复依赖

- Authority: [ARD-038](../decisions/accepted/ARD-038-harness-overall-architecture.md) · [ARD-039](../decisions/accepted/ARD-039-harness-consumer-contracts.md) · [ARD-008](../decisions/accepted/ARD-008-workspace-upgrade-compatibility.md)
- Design status: proposed
- Implementation status: pending
- Owner: Harness Session

## 整体设计

承接 [11C2](startup-design.md)。基线 0f83d190e 中，Harness 直接导入无环。加入函数内延迟导入后，Session 有两个强连通分量。恢复会话继承 agent_product 的原会话，后者经 agent_adapter 到 agent_product_runtime，再回到 _resume_continuation。退役错误和注册身份判断又使 session_graph_lifecycle、session_runtime_inspection 分别回引 agent_product。另有 Coding 连续性生命周期和已安装插件绑定因共享布局互相引用。四处反向请求都只需局部事实。继续延迟导入仍保留这些回路，为会话引入第二个生命周期控制器会分散原有资源与撤销责任。

内部按事实的所有者收敛。恢复子类仍引用原会话，运行适配和恢复编排共同依赖准入契约。原会话使用生命周期组件的退役错误及检查组件的唯一清单算法。安装绑定仍按需使用 Coding 连续性生命周期，双方依赖布局。保留 agent_adapter 原入口、原执行权、原 session 身份和所有启动移交。仅细化当前职责图中 Session 内部依赖，跨包端口、持久化和部署图不变。无新增全局服务、缓存、外部依赖、SDK 或工作区格式。

## 详细设计

1. 在私有子包 _resume 的 admission 模块集中首输入与历史比对的只读契约，包入口无副作用。迁移 _ActivationPlanSource、_DisplayedResumeHistory、_ActivationSourcePlan，复用原 _ResumePlanRead 和历史头类型。resume_plan_matches_history 顺序比较会话、叶、来源指纹、内容摘要和祖先摘要。require_first_resume_input_plan 保持 needs_final_validation 和非空值（非 None）祖先判断，失败仍由原工厂产生 input.plan_unavailable。ResumePluginEffectInputs 保持 frozen、slots 与四个原字段。agent_product_runtime 三处按原时点延迟取用，准入模块不引用会话、编排或写入者。保留具体激活计划、发布输入、子类等必要的纯类型关系。_resume_continuation 仍负责原生写入者协商、epoch、效果准备、发布和撤回。保持先校验再准备、原回读与历史失配拒绝、首次输入的单次交接。取消和失败沿原异常路径清理，禁止附加读取和重试。
2. session_graph_lifecycle 定义 ResourceCatalogRefreshRetirementError。原会话直接引用同一错误。仍由原图和原会话分别承担旧代退役与刷新编排。保留 staged、pending、claim、回滚、已发布后的可重试债务及关闭时序，错误文本及因果链不改。
3. session_runtime_inspection 持有唯一的模块级 effective_registration_entries(session) 和七字段 _same_registration_identity。两个原方法直接传入同一个会话，复用已有仅类型检查的会话声明。原会话方法不可依赖检查对象已构造。逐次按工具（含原回退）、命令、有效扩展、待退役扩展取值。过滤 disposed，重复且身份相同则后值覆盖并保持首次位置，冲突沿用原 RuntimeError。保留原提供者回调和读取次数，不缓存或另建索引。
4. plugin_lifecycle._continuity_layout 持有 InstalledContinuityStateLayout 与原布局泛型约束，两个原模块引用同一基类。保留现有布局协议、子类具体槽、字段顺序、异常类型与错误码。按原 scope、原账本和审批路径构造，不重新推断旧目录。先私有状态再运行与临时目录，保留私有性检查、可重试分类及失败短路。绑定、资源移交、前代排空、失败回收和重试仍由原调用方负责。导入布局不加载绑定实现。

迁移的旧引用点保留同对象别名，原 __all__ 与消费者（含 AppHost、Coding、resume）保持兼容。内部定义位置可变。保留身份敏感的继承、异常和数据值，跨边界只需已有窄 Protocol。无新增对产品的反向导入。

## 验收与回退

同口径对比含延迟导入图，两组消失，Session 无运行时环且全 Harness 无新增互达对。单列类型边与惰性导出限制。核查导入惰性、别名、注册冲突与退役、首输入拒绝和恢复、取消清理、旧布局和绑定失败。对照 11C2 持久工作区启动、重开及同代读取样本的解析、索引与扫描。既有检查仅在物理定位变化时等价重定位，不扩门禁。若发生身份、准入、资源结算或旧数据差异，暂停新移交，由原持有者完成清理后整组回退实现和检查定位，复测历史重开，无数据迁移。资源算法、其他组件的回路及 lmux 能力另行治理。
