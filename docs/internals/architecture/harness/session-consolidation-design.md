# 11C · Session 整体收口设计

- Authority: [ARD-038 §3.1](../decisions/accepted/ARD-038-harness-overall-architecture.md) · [ARD-039](../decisions/accepted/ARD-039-harness-consumer-contracts.md) · [ARD-008](../decisions/accepted/ARD-008-workspace-upgrade-compatibility.md)
- Design status: proposed
- Implementation status: pending
- Owner: Harness Session with Coding and HarnessTUI

## 整体与范围

以 95e17f891 为基线。延续已接受的[装配](assembly-design.md)、[启动](startup-design.md)、[运行与恢复](lifecycle-design.md)三段设计与图中原 AgentProductSession 装配点。落实 [11B 待核对清单](consumer-inventory.md#保留原因与下一次核对)。内部已无 Session 运行时强连通分量，仍有两个调用方知道过多内部细节。

- Coding 的标准工具和命令分别靠私有基类属性表达产品声明。它们共用准入与代次回收机制，注册操作、消费者约束和代次家族各自独立。改用声明驱动的原模板。照搬专业工具包按 type(self) 分组会破坏原代次关系。
- HarnessTUI 直接穿过 Session 取私有 Transcript 来投影已提交历史。把检查和投影继续留在原写入者作用域，仅提供从原接续结果投影的查询。复制记录或把校验交给 UI 会改变检查时点与身份。

允许方向为 Coding 的原适配子类 → Session 标准包模板 → 原注册端口和代次绑定；HarnessTUI → Session 的只读视图操作 → 同一接续会话和 Transcript。无相反导入。当前图只细化上述两处接口，保持跨层依赖、产品选择、部署、持久化、命令和权限边界。撤销、发布、私有存储、Worker 关闭及平台回执沿用原责任人。保留 AppHost 具体 Writer、运行时继承、泛型计划和证明等精确身份依赖，避免导出写入能力。无独立管理器、缓存或新工作区版本。

## 详细设计

1. 在现有 session.tool_owner_binding 内，StandardCommandPackOwner 和 WorkspaceToolPackOwner 供产品继承，原私有名称仍指同一类。原 _StandardPackOwner 复用绑定与作用域检查。两种具体模板各读一个冻结、仅关键字、带槽的 ClassVar 规格 StandardCommandPackSpec、WorkspaceToolPackSpec。共同字段由内部规格共享，含 owner、plugin、catalog、显示标签、代次家族原对象与零参释放错误工厂。命令另含 contribution 与既有有序命令名；工具另含原包名到有序工具名的只读映射和原工作区工具 profile。Coding 在原模块用既有声明初始化一次，只读包装已有字典，保留两个独立家族对象及原异常码。原子类、实例槽、签名和具体命令注册表身份不变。只迁移声明，不解析清单、不重新计算工具集合。规格不携带准入结果。
2. 保留原检查顺序与短路。工具按真实准入选择包名，核对精确需求及工具选项。命令保持无消费者、标准集合且只接收真实注册表。两者均以原凭据、gate、scope 和原一次性认领路径绑定。工具仍使用 SessionToolRegistrationPort，先匹配捕获再构造定义，部分失败先使操作失效再回滚。两个阶段的绑定和 RegistrationScopeGeneration 使用同一个原家族对象。保留撤销顺序、失败重试与处置错误。既有 Coding 私有导入清单只移除实际退出的一条，沿用原精确扫描和断言。
3. 以轻量的 session.resume_view 作为通用查询入口。沿用 _resume.admission 的原 _DisplayedResumeHistory 为 DisplayedResumeHistory，组合 Transcript 原 _ResumeViewHistory 为 SelectedResumeHistory，复用原 require_resume_history_extension。保持作用域参数使用较宽的显示历史类型。声明只读 ObservedResumeInput Protocol，含 session、attempt_id、input_record_id、input_lookup_query 四个原观察属性。会话精确上界只在类型检查时需要。不得为查询加载 Session 恢复编排或 Coding 专用历史读取器。
4. project_committed_resume_history 只接收原接续结果、目标、显示历史、惰性身份变化判断及投影函数，直接交给同一 session 的 _resume_transcript._project_committed_resume_history_view。严格保留原 attempt 和 record、已提交证明、路径、会话和分支校验顺序，仍在原同步作用域内按需判断 query、投影一次，原错误透传。HarnessTUI 用上述类型与操作替代两个私有模块导入和穿透调用。UI 继续持有当前 query、视图和恢复流程。无额外历史读取、重放、写入者创建或关闭。既有 Session 和 Transcript 模块保留原类型、方法与私有导入锚点。新入口不加入根包或 SDK 聚合导出。

## 统一验收与回退

从 11B 到最终候选核对完整含延迟导入图、装配回引、类型边及消费者清单。核对导入惰性、工具和命令的原注册与代次、权限拒绝、失效和失败重试、真实恢复、UI 视图投影、取消、移交与逆序释放。复核 Worker 关闭权和不可替换的证明。用旧版与候选对照持久工作区、禁用路径和同代读取，不增加发现、解析或索引。复用已有检查及本地探针，记录限制，不增加门禁。若发生额外权限、重复效果、代次错配或历史差异，暂停新移交，原持有者结算后成组撤回模板和调用者或视图与调用者。必要时再按 11C3、11C2、11C1 逆序回退，复测旧工作区，无数据回写或迁移。
